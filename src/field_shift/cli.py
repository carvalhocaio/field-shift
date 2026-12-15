"""Talks to the workflow from the terminal.

`python -m field_shift.cli "..."` answers one message (the demo message if none);
`python -m field_shift.cli --chat` keeps one session open, so the agent can ask
for what is missing and you can change priorities after the report.
"""

import asyncio
import sys

from dotenv import load_dotenv
from google.adk import Runner
from google.adk.sessions import InMemorySessionService
from google.genai import types

from field_shift.agents.workflow import build_workflow
from field_shift.settings import REPO_ROOT

APP_NAME = "field_shift"
USER_ID = "cli"
DEMO_MESSAGE = (
    "Tenho um talhão de 800 ha perto de Lucas do Rio Verde, MT, nas coordenadas "
    "-12.8, -56.2. Planto soja no verão e milho safrinha, e o solo fica descoberto "
    "na seca. Quero melhorar a palhada e os nematoides estão aumentando. Renda "
    "importa, mas não quero algodão: não tenho estrutura. Não tenho gado."
)


class Chat:
    """One in-memory session; every `send` runs the graph for one more turn."""

    def __init__(self) -> None:
        self._service = InMemorySessionService()
        self._runner = Runner(
            app_name=APP_NAME, node=build_workflow(), session_service=self._service
        )
        self._session_id: str | None = None

    async def send(self, message: str) -> str:
        if self._session_id is None:
            session = await self._service.create_session(
                app_name=APP_NAME, user_id=USER_ID
            )
            self._session_id = session.id
        content = types.Content(role="user", parts=[types.Part(text=message)])
        reply = ""
        async for event in self._runner.run_async(
            user_id=USER_ID, session_id=self._session_id, new_message=content
        ):
            if event.node_info and event.node_info.name:
                print(f"· {event.node_info.name}", file=sys.stderr)
            if event.content and event.is_final_response():
                reply = "".join(p.text or "" for p in event.content.parts or [])
        await self._log_profile()
        return reply

    async def _log_profile(self) -> None:
        stored = await self._service.get_session(
            app_name=APP_NAME, user_id=USER_ID, session_id=self._session_id or ""
        )
        profile = stored.state.get("profile") if stored else None
        if profile:
            print(
                f"· perfil: rotação {profile['current_rotation']}, "
                f"prioridades {profile['priorities']}, "
                f"restrições {profile['constraints']}",
                file=sys.stderr,
            )


async def chat_loop() -> None:
    chat = Chat()
    print("Descreva o seu talhão (linha vazia ou Ctrl-D para sair).")
    while True:
        try:
            message = input("\nvocê> ").strip()
        except EOFError:
            return
        if not message:
            return
        print(f"\n{await chat.send(message)}")


def main() -> None:
    # The Gemini client reads GOOGLE_API_KEY from the process environment.
    load_dotenv(REPO_ROOT / ".env")
    args = sys.argv[1:]
    if args == ["--chat"]:
        asyncio.run(chat_loop())
        return
    print(asyncio.run(Chat().send(" ".join(args) or DEMO_MESSAGE)))


if __name__ == "__main__":
    main()
