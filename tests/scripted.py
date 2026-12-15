from collections.abc import AsyncGenerator
from dataclasses import dataclass
from typing import Any

from google.adk import Runner, Workflow
from google.adk.agents import LlmAgent
from google.adk.events import Event
from google.adk.models import BaseLlm, LlmRequest, LlmResponse
from google.adk.sessions import BaseSessionService, InMemorySessionService
from google.genai import types
from pydantic import Field

APP_NAME = "field_shift_probe"
USER_ID = "caio"


class ScriptedLlm(BaseLlm):
    replies: list[str]
    requests: list[LlmRequest] = Field(default_factory=list)

    async def generate_content_async(
        self, llm_request: LlmRequest, stream: bool = False
    ) -> AsyncGenerator[LlmResponse]:
        self.requests.append(llm_request)
        text = self.replies.pop(0)
        yield LlmResponse(
            content=types.Content(role="model", parts=[types.Part(text=text)])
        )

    def seen_texts(self) -> list[list[str]]:
        return [
            [part.text or "" for content in request.contents for part in content.parts]
            for request in self.requests
        ]


def scripted_agent(name: str, *replies: str, **kwargs: Any) -> LlmAgent:
    return LlmAgent(
        name=name,
        model=ScriptedLlm(model="scripted", replies=list(replies)),
        instruction=f"You are {name}.",
        **kwargs,
    )


@dataclass(frozen=True)
class WorkflowRun:
    events: list[Event]
    state: dict[str, Any]

    def outputs_of(self, node_name: str) -> list[Any]:
        return [
            event.output
            for event in self.events
            if event.output is not None and event.node_info.name == node_name
        ]


async def run_workflow(
    workflow: Workflow,
    session_service: BaseSessionService | None = None,
    message: str = "go",
) -> WorkflowRun:
    service = session_service or InMemorySessionService()
    runner = Runner(app_name=APP_NAME, node=workflow, session_service=service)
    session = await service.create_session(app_name=APP_NAME, user_id=USER_ID)
    content = types.Content(role="user", parts=[types.Part(text=message)])
    events = [
        event
        async for event in runner.run_async(
            user_id=USER_ID, session_id=session.id, new_message=content
        )
    ]
    stored = await service.get_session(
        app_name=APP_NAME, user_id=USER_ID, session_id=session.id
    )
    assert stored is not None
    return WorkflowRun(events=events, state=dict(stored.state))


class Conversation:
    """One session, many user turns: each `say` runs the graph once more."""

    def __init__(self, workflow: Workflow) -> None:
        self._service = InMemorySessionService()
        self._runner = Runner(
            app_name=APP_NAME, node=workflow, session_service=self._service
        )
        self._session_id: str | None = None

    async def say(self, message: str) -> WorkflowRun:
        if self._session_id is None:
            session = await self._service.create_session(
                app_name=APP_NAME, user_id=USER_ID
            )
            self._session_id = session.id
        content = types.Content(role="user", parts=[types.Part(text=message)])
        events = [
            event
            async for event in self._runner.run_async(
                user_id=USER_ID, session_id=self._session_id, new_message=content
            )
        ]
        stored = await self._service.get_session(
            app_name=APP_NAME, user_id=USER_ID, session_id=self._session_id
        )
        assert stored is not None
        return WorkflowRun(events=events, state=dict(stored.state))


def reply_text(run: WorkflowRun) -> str:
    """The text the farmer sees at the end of the turn."""
    texts = [
        part.text
        for event in run.events
        if event.content and event.is_final_response()
        for part in event.content.parts or []
        if part.text
    ]
    return texts[-1] if texts else ""
