"""Runs the agent for the map page, so the field and the conversation share one page.

The HTTP server answers on its own threads; the agent and its session store live
on one event loop in a background thread, and each turn's progress comes back
through a queue the request thread drains.
"""

import asyncio
import queue
import threading
from collections.abc import Iterator
from dataclasses import dataclass

from google.adk import Workflow
from google.adk.models import BaseLlm
from google.adk.sessions import BaseSessionService

from swath.agents.providers import sanitize_error
from swath.agents.workflow import build_workflow
from swath.cli import APP_NAME, Chat, session_service

USER_ID = "mapa"


@dataclass
class Step:
    name: str


@dataclass
class Reply:
    text: str
    session_id: str


@dataclass
class Failure:
    message: str


class AgentBridge:
    """One event loop for every conversation started from the page."""

    def __init__(
        self,
        service: BaseSessionService | None = None,
        workflow: Workflow | None = None,
    ) -> None:
        self._loop = asyncio.new_event_loop()
        threading.Thread(target=self._loop.run_forever, daemon=True).start()
        self._service = service
        self._workflow = workflow

    def turn(
        self,
        message: str,
        session_id: str | None,
        llm: BaseLlm | None = None,
        secret: str | None = None,
    ) -> Iterator[Step | Reply | Failure]:
        """Yields each node as it starts, then the reply (or what went wrong)."""
        events: queue.Queue = queue.Queue()
        future = asyncio.run_coroutine_threadsafe(
            self._turn(message, session_id, events, llm=llm), self._loop
        )
        future.add_done_callback(lambda _: events.put(None))
        while (item := events.get()) is not None:
            yield item
        if error := future.exception():
            clean = sanitize_error(f"{type(error).__name__}: {error}", secret)
            yield Failure(clean)

    async def _turn(
        self,
        message: str,
        session_id: str | None,
        events: queue.Queue,
        llm: BaseLlm | None = None,
    ) -> None:
        service = self._service = self._service or session_service()
        session = None
        if session_id:
            session = await service.get_session(
                app_name=APP_NAME, user_id=USER_ID, session_id=session_id
            )
        if session is None:
            session = await service.create_session(app_name=APP_NAME, user_id=USER_ID)
        if llm is not None:
            models = dict.fromkeys(
                ("intake", "extract", "strategist", "reviewer", "answer"), llm
            )
            workflow = build_workflow(models=models)
        else:
            workflow = self._workflow = self._workflow or build_workflow()
        chat = Chat(service, session, workflow=workflow)
        reply = await chat.send(message, on_step=lambda name: events.put(Step(name)))
        events.put(Reply(reply, session.id))
