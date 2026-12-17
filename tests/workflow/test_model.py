import asyncio
from collections.abc import AsyncGenerator

import httpx
import pytest
from google.adk.models import Gemini, LlmRequest, LlmResponse
from google.adk.models.registry import LLMRegistry
from google.genai import _api_client, types

from field_shift.agents import model as model_module
from field_shift.agents.model import TimedGemini


def _request() -> LlmRequest:
    return LlmRequest(
        model="gemini-flash-latest",
        contents=[types.Content(role="user", parts=[types.Part(text="oi")])],
    )


def _answer(text: str) -> LlmResponse:
    return LlmResponse(
        content=types.Content(role="model", parts=[types.Part(text=text)])
    )


async def _collect(llm: TimedGemini) -> list[LlmResponse]:
    return [r async for r in llm.generate_content_async(_request())]


def _scripted(monkeypatch, steps: list[str]) -> list[str]:
    """Replaces Gemini's call: "timeout" raises, any other text is an answer."""
    calls: list[str] = []

    async def fake(self, llm_request, stream=False) -> AsyncGenerator[LlmResponse]:
        step = steps[len(calls)]
        calls.append(step)
        for part in step.split("+"):
            if part == "timeout":
                raise TimeoutError
            yield _answer(part)

    monkeypatch.setattr(Gemini, "generate_content_async", fake)
    return calls


async def test_a_call_that_times_out_is_made_again(monkeypatch):
    calls = _scripted(monkeypatch, ["timeout", "relatório"])
    llm = TimedGemini(model="gemini-flash-latest", attempts=3)

    responses = await _collect(llm)

    assert [r.content.parts[0].text for r in responses] == ["relatório"]
    assert len(calls) == 2


async def test_gives_up_after_the_last_attempt(monkeypatch):
    calls = _scripted(monkeypatch, ["timeout", "timeout"])
    llm = TimedGemini(model="gemini-flash-latest", attempts=2)

    with pytest.raises(TimeoutError):
        await _collect(llm)
    assert len(calls) == 2


async def test_half_a_streamed_answer_is_not_retried(monkeypatch):
    calls = _scripted(monkeypatch, ["começo+timeout", "inteiro"])
    llm = TimedGemini(model="gemini-flash-latest", attempts=3)

    with pytest.raises(TimeoutError):
        await _collect(llm)
    assert calls == ["começo+timeout"]


@pytest.mark.parametrize("transport", ["aiohttp", "httpx"])
async def test_the_limit_reaches_the_http_call(monkeypatch, transport):
    """A server that never answers: each attempt stops at the limit.

    google-genai sends async calls through aiohttp when it is installed (the
    eval group brings it) and through httpx otherwise (`adk web`, the CI).
    """
    if transport == "aiohttp":
        pytest.importorskip("aiohttp")
    else:
        monkeypatch.setattr(_api_client, "has_aiohttp", False)
    hits = 0

    async def silent(reader: asyncio.StreamReader, writer: asyncio.StreamWriter):
        nonlocal hits
        hits += 1
        await reader.read(1024)
        await asyncio.sleep(30)
        writer.close()

    server = await asyncio.start_server(silent, "127.0.0.1", 0)
    port = server.sockets[0].getsockname()[1]
    try:
        llm = TimedGemini(
            model="gemini-flash-latest",
            timeout_seconds=0.3,
            attempts=2,
            client_kwargs={
                "api_key": "teste",
                "http_options": {"base_url": f"http://127.0.0.1:{port}"},
            },
        )
        with pytest.raises((TimeoutError, httpx.TimeoutException)):
            await asyncio.wait_for(_collect(llm), timeout=10)
    finally:
        server.close()
    assert hits == 2


def test_gemini_names_resolve_to_the_timed_model():
    model_module.register()

    assert LLMRegistry.resolve("gemini-flash-latest") is TimedGemini
    assert isinstance(LLMRegistry.new_llm("gemini-flash-latest"), TimedGemini)
