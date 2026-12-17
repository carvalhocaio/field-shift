"""Gemini with a time limit on each call.

Without a limit a call that never gets an answer waits forever: an eval run
sat for ten hours on one judge request. The installed google-genai sends async
calls through aiohttp, whose timeout raises a plain TimeoutError that its own
retry does not cover, so the new attempt happens here.

`register()` puts this class in ADK's model registry for `gemini-.*`, so the
agent nodes and the eval judge, which both name their model by string, get the
same limit.
"""

import logging
from collections.abc import AsyncGenerator
from typing import Any

from google.adk.models import Gemini, LlmRequest, LlmResponse
from google.adk.models.registry import LLMRegistry
from google.genai import types
from pydantic import Field

from field_shift.settings import get_settings

logger = logging.getLogger(__name__)

GEMINI_PATTERN = r"gemini-.*"


class TimedGemini(Gemini):
    timeout_seconds: float = Field(
        default_factory=lambda: get_settings().model_timeout_seconds, gt=0
    )
    attempts: int = Field(default_factory=lambda: get_settings().model_attempts, ge=1)

    @classmethod
    def supported_models(cls) -> list[str]:
        return [GEMINI_PATTERN]

    def model_post_init(self, context: Any) -> None:
        super().model_post_init(context)
        kwargs = dict(self.client_kwargs or {})
        options = types.HttpOptions.model_validate(kwargs.get("http_options") or {})
        if options.timeout is None:
            options.timeout = int(self.timeout_seconds * 1000)
        if options.retry_options is None and self.retry_options is None:
            # 429 and 503 come back as errors, which google-genai retries.
            options.retry_options = types.HttpRetryOptions(attempts=self.attempts)
        kwargs["http_options"] = options
        self.client_kwargs = kwargs

    async def generate_content_async(
        self, llm_request: LlmRequest, stream: bool = False
    ) -> AsyncGenerator[LlmResponse, None]:
        for attempt in range(1, self.attempts + 1):
            # Gemini edits the request it sends, so each attempt gets a copy.
            request = llm_request.model_copy(deep=True)
            answered = False
            try:
                async for response in super().generate_content_async(request, stream):
                    answered = True
                    yield response
                return
            except TimeoutError:
                # Half a streamed answer cannot be taken back.
                if answered or attempt == self.attempts:
                    raise
                logger.warning(
                    "%s sem resposta em %.0f s; tentativa %d de %d",
                    self.model,
                    self.timeout_seconds,
                    attempt + 1,
                    self.attempts,
                )


def register() -> None:
    """Makes every `gemini-*` model name resolve to TimedGemini."""
    LLMRegistry.register(TimedGemini)
