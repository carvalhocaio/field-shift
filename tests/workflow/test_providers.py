import json

import httpx
import pytest
from google.adk.models import LlmRequest
from google.genai import types
from pydantic import BaseModel, SecretStr, ValidationError

from swath.agents.model import TimedGemini
from swath.agents.providers import (
    AnthropicLlm,
    ByokConfig,
    OpenAICompatibleLlm,
    ProviderCallError,
    build_llm,
)


class _DummySchema(BaseModel):
    status: str


def test_byok_config_validates_allowlist_model_and_key() -> None:
    cfg = ByokConfig(
        provider=" OpenAI ",
        model="gpt-4o-mini",
        api_key=SecretStr("sk-test-12345"),
    )
    assert cfg.provider == "openai"
    assert cfg.model == "gpt-4o-mini"

    with pytest.raises(ValidationError):
        ByokConfig(
            provider="custom-ssrf",
            model="gpt-4o-mini",
            api_key=SecretStr("sk-test"),
        )

    with pytest.raises(ValidationError):
        ByokConfig(
            provider="openai",
            model="bad model with spaces",
            api_key=SecretStr("sk-test"),
        )

    with pytest.raises(ValidationError):
        ByokConfig(provider="openai", model="gpt-4o-mini", api_key=SecretStr("   "))


def test_build_llm_selects_correct_adapter_and_hides_secret() -> None:
    gemini = build_llm(
        ByokConfig(
            provider="gemini",
            model="gemini-2.5-flash",
            api_key=SecretStr("AIza-secret-xyz"),
        )
    )
    assert isinstance(gemini, TimedGemini)
    assert gemini.client_kwargs is not None
    assert gemini.client_kwargs["api_key"] == "AIza-secret-xyz"

    openai_llm = build_llm(
        ByokConfig(
            provider="openrouter",
            model="openai/gpt-4o-mini",
            api_key=SecretStr("sk-or-secret-xyz"),
        )
    )
    assert isinstance(openai_llm, OpenAICompatibleLlm)
    assert "sk-or-secret-xyz" not in repr(openai_llm)

    claude = build_llm(
        ByokConfig(
            provider="anthropic",
            model="claude-sonnet-4-5",
            api_key=SecretStr("sk-ant-secret-xyz"),
        )
    )
    assert isinstance(claude, AnthropicLlm)
    assert "sk-ant-secret-xyz" not in repr(claude)


async def test_openai_compatible_llm_handles_schema_and_redacts_errors() -> None:
    captured: dict[str, object] = {}

    def handler(request: httpx.Request) -> httpx.Response:
        captured["url"] = str(request.url)
        captured["auth"] = request.headers.get("authorization")
        captured["body"] = json.loads(request.content)
        return httpx.Response(
            200,
            json={
                "choices": [
                    {"message": {"content": '```json\n{"status": "pronto"}\n```'}}
                ]
            },
        )

    llm = OpenAICompatibleLlm(
        model="gpt-4o-mini",
        provider="openai",
        endpoint="https://api.openai.com/v1/chat/completions",
        api_key=SecretStr("sk-my-secret-token"),
        transport=httpx.MockTransport(handler),
    )
    req = LlmRequest(
        model="gpt-4o-mini",
        contents=[types.Content(role="user", parts=[types.Part(text="Olá")])],
        config=types.GenerateContentConfig(
            system_instruction="Você é o intake.",
            response_schema=_DummySchema,
            temperature=0.0,
        ),
    )

    responses = [r async for r in llm.generate_content_async(req)]
    assert responses[0].content is not None
    assert responses[0].content.parts is not None
    assert responses[0].content.parts[0].text == '{"status": "pronto"}'
    assert captured["auth"] == "Bearer sk-my-secret-token"
    body = captured["body"]
    assert isinstance(body, dict)
    assert body["response_format"] == {"type": "json_object"}

    def error_handler(_: httpx.Request) -> httpx.Response:
        return httpx.Response(500, text="upstream failed with sk-my-secret-token")

    failing = OpenAICompatibleLlm(
        model="gpt-4o-mini",
        provider="openai",
        endpoint="https://api.openai.com/v1/chat/completions",
        api_key=SecretStr("sk-my-secret-token"),
        transport=httpx.MockTransport(error_handler),
    )
    with pytest.raises(ProviderCallError) as exc_info:
        async for _ in failing.generate_content_async(req):
            pass
    assert "sk-my-secret-token" not in str(exc_info.value)
    assert "[REDACTED]" in str(exc_info.value)


async def test_anthropic_llm_sends_messages_and_handles_401() -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        assert request.headers["x-api-key"] == "sk-ant-123"
        assert request.headers["anthropic-version"] == "2023-06-01"
        body = json.loads(request.content)
        assert body["system"] == "System note"
        return httpx.Response(
            200,
            json={"content": [{"type": "text", "text": "ok"}]},
        )

    llm = AnthropicLlm(
        model="claude-sonnet-4-5",
        api_key=SecretStr("sk-ant-123"),
        transport=httpx.MockTransport(handler),
    )
    req = LlmRequest(
        model="claude-sonnet-4-5",
        contents=[types.Content(role="user", parts=[types.Part(text="Teste")])],
        config=types.GenerateContentConfig(system_instruction="System note"),
    )
    responses = [r async for r in llm.generate_content_async(req)]
    assert responses[0].content is not None
    assert responses[0].content.parts is not None
    assert responses[0].content.parts[0].text == "ok"

    def unauth_handler(_: httpx.Request) -> httpx.Response:
        return httpx.Response(401, json={"error": {"message": "invalid x-api-key"}})

    bad_llm = AnthropicLlm(
        model="claude-sonnet-4-5",
        api_key=SecretStr("sk-ant-bad"),
        transport=httpx.MockTransport(unauth_handler),
    )
    with pytest.raises(ProviderCallError) as exc_info:
        async for _ in bad_llm.generate_content_async(req):
            pass
    assert exc_info.value.status_code == 401
