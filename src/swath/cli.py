"""Talks to the workflow from the terminal.

`python -m swath.cli "..."` answers one message (the demo message if none);
`--chat` keeps a session open, so the agent can ask for what is missing and you
can change priorities after the report. Conversations are stored in the same
database `adk web` uses, so `--chat --resume [id]` picks one up on another day
and `--sessions` lists them.
"""

import argparse
import asyncio
import sys
from collections.abc import Callable
from datetime import datetime

from dotenv import load_dotenv
from google.adk import Runner, Workflow
from google.adk.cli.utils.service_factory import create_session_service_from_options
from google.adk.sessions import BaseSessionService, Session
from google.genai import types

from swath.agents.workflow import build_workflow
from swath.settings import REPO_ROOT, get_settings

APP_NAME = "swath"
USER_ID = "cli"
AGENTS_DIR = REPO_ROOT / "src"
DEMO_MESSAGE = (
    "Tenho um talhão de 800 ha perto de Lucas do Rio Verde, MT, nas coordenadas "
    "-12.8, -56.2. Planto soja no verão e milho safrinha, e o solo fica descoberto "
    "na seca. Quero melhorar a palhada e os nematoides estão aumentando. Renda "
    "importa, mas não quero algodão: não tenho estrutura. Não tenho gado."
)


def session_service(uri: str | None = None) -> BaseSessionService:
    """The store `adk web` uses for this app, or the one the URI names."""
    return create_session_service_from_options(
        base_dir=AGENTS_DIR,
        session_service_uri=uri or get_settings().session_uri,
    )


async def stored_sessions(service: BaseSessionService) -> list[Session]:
    """Every conversation with this app, from the terminal or `adk web`,
    most recent last, with its state."""
    listed = await service.list_sessions(app_name=APP_NAME, user_id=None)
    sessions = []
    for s in sorted(listed.sessions, key=lambda s: s.last_update_time):
        full = await service.get_session(
            app_name=APP_NAME, user_id=s.user_id, session_id=s.id
        )
        sessions.append(full or s)
    return sessions


def describe(session: Session) -> str:
    when = datetime.fromtimestamp(session.last_update_time).strftime("%d/%m/%Y %H:%M")
    profile = session.state.get("profile") or {}
    field = profile.get("field_name") or profile.get("municipality") or "sem perfil"
    return f"{session.id}  {when}  {field}"


class Chat:
    """One stored session; every `send` runs the graph for one more turn."""

    def __init__(
        self,
        service: BaseSessionService | None = None,
        session: Session | None = None,
        workflow: Workflow | None = None,
    ) -> None:
        self._service = service or session_service()
        self._runner = Runner(
            app_name=APP_NAME,
            node=workflow or build_workflow(),
            session_service=self._service,
        )
        self._user_id = session.user_id if session else USER_ID
        self._session_id: str | None = session.id if session else None

    @property
    def session_id(self) -> str | None:
        return self._session_id

    async def send(
        self, message: str, on_step: Callable[[str], None] | None = None
    ) -> str:
        """Runs one turn; on_step hears each graph node as it starts."""
        if self._session_id is None:
            session = await self._service.create_session(
                app_name=APP_NAME, user_id=self._user_id
            )
            self._session_id = session.id
        content = types.Content(role="user", parts=[types.Part(text=message)])
        reply = ""
        async for event in self._runner.run_async(
            user_id=self._user_id, session_id=self._session_id, new_message=content
        ):
            if event.node_info and event.node_info.name:
                print(f"· {event.node_info.name}", file=sys.stderr)
                if on_step:
                    on_step(event.node_info.name)
            if event.content and event.is_final_response():
                reply = "".join(p.text or "" for p in event.content.parts or [])
        await self._log_profile()
        return reply

    async def _log_profile(self) -> None:
        stored = await self._service.get_session(
            app_name=APP_NAME, user_id=self._user_id, session_id=self._session_id or ""
        )
        profile = stored.state.get("profile") if stored else None
        if profile:
            print(
                f"· perfil: rotação {profile['current_rotation']}, "
                f"prioridades {profile['priorities']}, "
                f"restrições {profile['constraints']}",
                file=sys.stderr,
            )


async def resume(service: BaseSessionService, session_id: str | None) -> Session:
    """The session with this id, or the most recent one."""
    sessions = await stored_sessions(service)
    if session_id is None:
        if not sessions:
            raise SystemExit("Nenhuma conversa guardada ainda: rode sem --resume.")
        return sessions[-1]
    for s in sessions:
        if s.id == session_id:
            return s
    raise SystemExit(f"Conversa {session_id} não encontrada; veja --sessions.")


async def chat_loop(resume_id: str | None, resuming: bool) -> None:
    service = session_service()
    session = await resume(service, resume_id) if resuming else None
    chat = Chat(service, session)
    if session:
        print(f"Retomando a conversa {describe(session)}.")
    print("Descreva o seu talhão (linha vazia ou Ctrl-D para sair).")
    try:
        while True:
            try:
                message = input("\nvocê> ").strip()
            except EOFError:
                return
            if not message:
                return
            print(f"\n{await chat.send(message)}")
    finally:
        if chat.session_id:
            print(
                f"\nConversa guardada: {chat.session_id}. Para retomar: "
                "make retomar (a mais recente) ou "
                f"swath --chat --resume {chat.session_id}",
                file=sys.stderr,
            )


async def list_sessions() -> None:
    sessions = await stored_sessions(session_service())
    if not sessions:
        print("Nenhuma conversa guardada.")
    for s in sessions:
        print(describe(s))


def main() -> None:
    # The Gemini client reads GOOGLE_API_KEY from the process environment.
    load_dotenv(REPO_ROOT / ".env")
    parser = argparse.ArgumentParser(prog="swath")
    parser.add_argument("message", nargs="*", help="mensagem única (sem --chat)")
    parser.add_argument(
        "--serve", action="store_true", help="sobe a página do mapa e API"
    )
    parser.add_argument("--chat", action="store_true", help="conversa de vários turnos")
    parser.add_argument(
        "--resume",
        nargs="?",
        const="",
        metavar="ID",
        help="com --chat, retoma a conversa ID ou, sem ID, a mais recente",
    )
    parser.add_argument("--sessions", action="store_true", help="lista as conversas")
    args = parser.parse_args()
    if args.serve:
        from swath.map.server import main as serve_main

        serve_main()
    elif args.sessions:
        asyncio.run(list_sessions())
    elif args.chat:
        asyncio.run(chat_loop(args.resume or None, args.resume is not None))
    elif args.resume is not None:
        parser.error("--resume só vale com --chat")
    else:
        print(asyncio.run(Chat().send(" ".join(args.message) or DEMO_MESSAGE)))


if __name__ == "__main__":
    main()
