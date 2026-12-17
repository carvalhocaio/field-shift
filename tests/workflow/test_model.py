import asyncio
from collections.abc import AsyncGenerator

import pytest
from aiohttp import web
from google.adk.models import Gemini, LlmRequest, LlmResponse
from google.adk.models.registry import LLMRegistry
from google.genai import types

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


async def test_the_limit_reaches_the_http_call():
    """A server that never answers: each attempt stops at the limit."""
    hits = 0

    async def silent(request: web.Request) -> web.Response:
        nonlocal hits
        hits += 1
        await asyncio.sleep(30)
        return web.json_response({})

    app = web.Application()
    app.router.add_post("/{tail:.*}", silent)
    runner = web.AppRunner(app)
    await runner.setup()
    site = web.TCPSite(runner, "127.0.0.1", 0)
    await site.start()
    port = site._server.sockets[0].getsockname()[1]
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
        with pytest.raises(TimeoutError):
            await asyncio.wait_for(_collect(llm), timeout=10)
    finally:
        await runner.cleanup()
    assert hits == 2


def test_gemini_names_resolve_to_the_timed_model():
    model_module.register()

    assert LLMRegistry.resolve("gemini-flash-latest") is TimedGemini
    assert isinstance(LLMRegistry.new_llm("gemini-flash-latest"), TimedGemini)
