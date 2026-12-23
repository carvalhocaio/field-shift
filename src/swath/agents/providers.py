"""BYOK (Bring Your Own Key) multi-provider LLM adapters for Swath."""

from __future__ import annotations

import json
import re
import time
from collections.abc import AsyncGenerator
from typing import Any

import httpx
from google.adk.models import BaseLlm, LlmCapabilities, LlmRequest, LlmResponse
from google.genai import types
from google.genai.errors import APIError as GenaiAPIError
from pydantic import BaseModel, Field, SecretStr, field_validator

from swath.agents.model import TimedGemini
from swath.settings import get_settings

_MODEL_RE = re.compile(r"^[A-Za-z0-9._:/-]+$")

BYOK_PROVIDERS: tuple[dict[str, Any], ...] = (
    {
        "id": "gemini",
        "label": "Google Gemini",
        "default_model": "gemini-2.5-flash",
        "models": ["gemini-2.5-flash", "gemini-2.5-pro", "gemini-flash-latest"],
        "key_placeholder": "AIza...",
    },
    {
        "id": "openai",
        "label": "OpenAI",
        "default_model": "gpt-4o-mini",
        "models": ["gpt-4o-mini", "gpt-4o", "gpt-5-mini"],
        "key_placeholder": "sk-...",
    },
    {
        "id": "anthropic",
        "label": "Anthropic (Claude)",
        "default_model": "claude-sonnet-4-5",
        "models": ["claude-sonnet-4-5", "claude-3-5-haiku-latest"],
        "key_placeholder": "sk-ant-...",
    },
    {
        "id": "openrouter",
        "label": "OpenRouter",
        "default_model": "openai/gpt-4o-mini",
        "models": [
            "openai/gpt-4o-mini",
            "anthropic/claude-sonnet-4.5",
            "google/gemini-2.5-flash",
        ],
        "key_placeholder": "sk-or-...",
    },
    {
        "id": "groq",
        "label": "Groq",
        "default_model": "llama-3.3-70b-versatile",
        "models": ["llama-3.3-70b-versatile", "openai/gpt-oss-120b"],
        "key_placeholder": "gsk_...",
    },
)

_ALLOWED_PROVIDERS = frozenset(p["id"] for p in BYOK_PROVIDERS)

PROVIDER_ENDPOINTS: dict[str, str] = {
    "openai": "https://api.openai.com/v1/chat/completions",
    "openrouter": "https://openrouter.ai/api/v1/chat/completions",
    "groq": "https://api.groq.com/openai/v1/chat/completions",
    "anthropic": "https://api.anthropic.com/v1/messages",
}


class ProviderConfigError(ValueError):
    """Raised when BYOK provider, model, or key fails validation."""


class ProviderCallError(RuntimeError):
    """Raised when an upstream LLM provider call fails."""

    def __init__(self, message: str, status_code: int = 502) -> None:
        super().__init__(message)
        self.status_code = status_code


class ByokConfig(BaseModel):
    """Validated per-request BYOK credentials (held in memory only)."""

    provider: str
    model: str
    api_key: SecretStr

    @field_validator("provider")
    @classmethod
    def _validate_provider(cls, value: str) -> str:
        normalized = value.strip().lower()
        if normalized not in _ALLOWED_PROVIDERS:
            raise ValueError(f"provedor não suportado: {value}")
        return normalized

    @field_validator("model")
    @classmethod
    def _validate_model(cls, value: str) -> str:
        cleaned = value.strip()
        if not cleaned or len(cleaned) > 120 or not _MODEL_RE.match(cleaned):
            raise ValueError("nome de modelo inválido")
        return cleaned

    @field_validator("api_key")
    @classmethod
    def _validate_api_key(cls, value: SecretStr) -> SecretStr:
        raw = value.get_secret_value().strip()
        if not raw or len(raw) > 512 or any(ch.isspace() for ch in raw):
            raise ValueError("chave de API inválida")
        return SecretStr(raw)


def public_providers_metadata() -> list[dict[str, Any]]:
    """Returns safe provider/model metadata for the frontend selector."""
    return [dict(item) for item in BYOK_PROVIDERS]


def sanitize_error(text: str, secret: str | None) -> str:
    """Strips any secret occurrence from upstream error messages."""
    if not secret:
        return text
    return text.replace(secret, "[REDACTED]")


def _extract_system_instruction(config: types.GenerateContentConfig | None) -> str:
    if config is None or config.system_instruction is None:
        return ""
    instr = config.system_instruction
    if isinstance(instr, str):
        return instr
    if isinstance(instr, types.Content):
        return "\n".join(p.text for p in (instr.parts or []) if p.text)
    if isinstance(instr, list):
        chunks: list[str] = []
        for item in instr:
            if isinstance(item, str):
                chunks.append(item)
            elif isinstance(item, types.Part) and item.text:
                chunks.append(item.text)
            elif isinstance(item, types.Content):
                chunks.extend(p.text for p in (item.parts or []) if p.text)
        return "\n".join(chunks)
    return str(instr)


def _extract_schema_json(config: types.GenerateContentConfig | None) -> str | None:
    if config is None:
        return None
    schema: Any = config.response_json_schema or config.response_schema
    if schema is None:
        return None
    if isinstance(schema, type) and issubclass(schema, BaseModel):
        return json.dumps(schema.model_json_schema(), ensure_ascii=False)
    if isinstance(schema, BaseModel):
        return json.dumps(
            schema.model_dump(mode="json", exclude_none=True), ensure_ascii=False
        )
    if isinstance(schema, dict):
        return json.dumps(schema, ensure_ascii=False)
    return None


def _extract_messages(contents: list[types.Content]) -> list[dict[str, str]]:
    messages: list[dict[str, str]] = []
    for content in contents:
        role = "assistant" if content.role == "model" else "user"
        text = "\n".join(part.text for part in (content.parts or []) if part.text)
        if not text:
            continue
        if messages and messages[-1]["role"] == role:
            messages[-1]["content"] = f"{messages[-1]['content']}\n\n{text}"
        else:
            messages.append({"role": role, "content": text})
    if not messages:
        messages.append({"role": "user", "content": "Olá"})
    elif messages[0]["role"] == "assistant":
        messages.insert(0, {"role": "user", "content": "Contexto da conversa:"})
    return messages


def _strip_json_fences(text: str) -> str:
    stripped = text.strip()
    if stripped.startswith("```"):
        stripped = re.sub(r"^```(?:json)?\s*\n?", "", stripped)
        stripped = re.sub(r"\n?```\s*$", "", stripped)
    return stripped.strip()


def _friendly_http_error(
    status: int, detail: str, secret: str | None
) -> ProviderCallError:
    cleaned = sanitize_error(detail, secret)[:240]
    if status in (401, 403):
        return ProviderCallError(
            "Chave de API inválida ou sem permissão.", status_code=401
        )
    if status == 404:
        return ProviderCallError(
            "Modelo não encontrado neste provedor.", status_code=404
        )
    if status == 429:
        return ProviderCallError(
            "Limite de cota ou requisições atingido no provedor.", status_code=429
        )
    return ProviderCallError(
        f"O provedor respondeu erro {status}: {cleaned}", status_code=502
    )


class OpenAICompatibleLlm(BaseLlm):
    """ADK BaseLlm adapter for OpenAI, OpenRouter, and Groq chat completions."""

    provider: str
    endpoint: str
    api_key: SecretStr
    timeout_seconds: float = 120.0
    transport: Any = Field(default=None, exclude=True, repr=False)

    @property
    def capabilities(self) -> LlmCapabilities:
        return LlmCapabilities(output_schema_and_tools=False)

    async def generate_content_async(
        self, llm_request: LlmRequest, stream: bool = False
    ) -> AsyncGenerator[LlmResponse, None]:
        secret = self.api_key.get_secret_value()
        system = _extract_system_instruction(llm_request.config)
        schema_json = _extract_schema_json(llm_request.config)
        if schema_json:
            schema_note = (
                "Responda EXCLUSIVAMENTE com um objeto JSON válido que siga "
                f"exatamente este JSON Schema, sem markdown:\n{schema_json}"
            )
            system = f"{system}\n\n{schema_note}".strip()

        messages = _extract_messages(llm_request.contents)
        if system:
            messages = [{"role": "system", "content": system}, *messages]

        payload: dict[str, Any] = {
            "model": self.model,
            "messages": messages,
        }
        if llm_request.config and llm_request.config.temperature is not None:
            payload["temperature"] = llm_request.config.temperature
        if llm_request.config and llm_request.config.max_output_tokens is not None:
            payload["max_tokens"] = llm_request.config.max_output_tokens
        if schema_json and self.provider in ("openai", "openrouter"):
            payload["response_format"] = {"type": "json_object"}

        headers = {
            "Authorization": f"Bearer {secret}",
            "Content-Type": "application/json",
        }
        if self.provider == "openrouter":
            headers["HTTP-Referer"] = "https://swath-agro.fly.dev"
            headers["X-Title"] = "Swath"

        async with httpx.AsyncClient(
            timeout=self.timeout_seconds, transport=self.transport
        ) as client:
            try:
                response = await client.post(
                    self.endpoint, json=payload, headers=headers
                )
            except httpx.TimeoutException as err:
                raise ProviderCallError(
                    "Tempo esgotado ao chamar o provedor.", status_code=504
                ) from err
            except httpx.HTTPError as err:
                raise ProviderCallError(
                    sanitize_error(f"Falha de rede: {err}", secret), status_code=502
                ) from err

        if response.status_code >= 400:
            raise _friendly_http_error(response.status_code, response.text, secret)

        data = response.json()
        choices = data.get("choices") or []
        content = (choices[0].get("message") or {}).get("content") if choices else ""
        text = content if isinstance(content, str) else ""
        if schema_json:
            text = _strip_json_fences(text)

        yield LlmResponse(
            content=types.Content(role="model", parts=[types.Part(text=text)])
        )


class AnthropicLlm(BaseLlm):
    """ADK BaseLlm adapter for Anthropic Messages API."""

    api_key: SecretStr
    endpoint: str = PROVIDER_ENDPOINTS["anthropic"]
    timeout_seconds: float = 120.0
    transport: Any = Field(default=None, exclude=True, repr=False)

    @property
    def capabilities(self) -> LlmCapabilities:
        return LlmCapabilities(output_schema_and_tools=False)

    async def generate_content_async(
        self, llm_request: LlmRequest, stream: bool = False
    ) -> AsyncGenerator[LlmResponse, None]:
        secret = self.api_key.get_secret_value()
        system = _extract_system_instruction(llm_request.config)
        schema_json = _extract_schema_json(llm_request.config)
        if schema_json:
            schema_note = (
                "Responda EXCLUSIVAMENTE com um objeto JSON válido que siga "
                f"exatamente este JSON Schema, sem markdown:\n{schema_json}"
            )
            system = f"{system}\n\n{schema_note}".strip()

        max_tokens = 4096
        if llm_request.config and llm_request.config.max_output_tokens is not None:
            max_tokens = llm_request.config.max_output_tokens

        payload: dict[str, Any] = {
            "model": self.model,
            "max_tokens": max_tokens,
            "messages": _extract_messages(llm_request.contents),
        }
        if system:
            payload["system"] = system
        if llm_request.config and llm_request.config.temperature is not None:
            payload["temperature"] = llm_request.config.temperature

        headers = {
            "x-api-key": secret,
            "anthropic-version": "2023-06-01",
            "Content-Type": "application/json",
        }

        async with httpx.AsyncClient(
            timeout=self.timeout_seconds, transport=self.transport
        ) as client:
            try:
                response = await client.post(
                    self.endpoint, json=payload, headers=headers
                )
            except httpx.TimeoutException as err:
                raise ProviderCallError(
                    "Tempo esgotado ao chamar a Anthropic.", status_code=504
                ) from err
            except httpx.HTTPError as err:
                raise ProviderCallError(
                    sanitize_error(f"Falha de rede: {err}", secret), status_code=502
                ) from err

        if response.status_code >= 400:
            raise _friendly_http_error(response.status_code, response.text, secret)

        data = response.json()
        blocks = data.get("content") or []
        text = "".join(
            block.get("text", "")
            for block in blocks
            if isinstance(block, dict) and block.get("type") == "text"
        )
        if schema_json:
            text = _strip_json_fences(text)

        yield LlmResponse(
            content=types.Content(role="model", parts=[types.Part(text=text)])
        )


def build_llm(
    cfg: ByokConfig,
    timeout_seconds: float | None = None,
    attempts: int | None = None,
) -> BaseLlm:
    """Builds an isolated BaseLlm instance for a BYOK request."""
    settings = get_settings()
    timeout = timeout_seconds or settings.model_timeout_seconds
    retries = attempts or settings.model_attempts

    if cfg.provider == "gemini":
        return TimedGemini(
            model=cfg.model,
            client_kwargs={"api_key": cfg.api_key.get_secret_value()},
            timeout_seconds=timeout,
            attempts=retries,
        )
    if cfg.provider == "anthropic":
        return AnthropicLlm(
            model=cfg.model,
            api_key=cfg.api_key,
            timeout_seconds=timeout,
        )
    return OpenAICompatibleLlm(
        model=cfg.model,
        provider=cfg.provider,
        endpoint=PROVIDER_ENDPOINTS[cfg.provider],
        api_key=cfg.api_key,
        timeout_seconds=timeout,
    )


async def test_llm_connection(cfg: ByokConfig) -> dict[str, Any]:
    """Runs a minimal completion to verify BYOK credentials and model access."""
    secret = cfg.api_key.get_secret_value()
    llm = build_llm(cfg, timeout_seconds=20.0, attempts=1)
    request = LlmRequest(
        model=cfg.model,
        contents=[
            types.Content(role="user", parts=[types.Part(text="Responda apenas: ok")])
        ],
        config=types.GenerateContentConfig(temperature=0.0, max_output_tokens=16),
    )
    started = time.monotonic()
    try:
        async for _ in llm.generate_content_async(request, stream=False):
            break
    except ProviderCallError:
        raise
    except GenaiAPIError as err:
        code = getattr(err, "code", None)
        status = code if isinstance(code, int) and code >= 400 else 502
        raise _friendly_http_error(status, str(err), secret) from err
    except TimeoutError as err:
        raise ProviderCallError(
            "Tempo esgotado ao testar o provedor.", status_code=504
        ) from err
    except Exception as err:
        raise ProviderCallError(
            sanitize_error(f"Falha ao conectar ao provedor: {err}", secret),
            status_code=502,
        ) from err

    latency_ms = round((time.monotonic() - started) * 1000)
    return {
        "ok": True,
        "provider": cfg.provider,
        "model": cfg.model,
        "latency_ms": latency_ms,
    }
