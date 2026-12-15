"""Runs the workflow once: `uv run python -m field_shift.cli "..."`."""

import asyncio
import sys

from dotenv import load_dotenv
from google.adk import Runner
from google.adk.sessions import InMemorySessionService
from google.genai import types

from field_shift.agents.workflow import build_workflow
from field_shift.settings import REPO_ROOT

DEMO_MESSAGE = (
    "Tenho um talhão de 800 ha perto de Lucas do Rio Verde, MT, nas coordenadas "
    "-12.8, -56.2. Planto soja no verão e milho safrinha, e o solo fica descoberto "
    "na seca. Quero melhorar a palhada e os nematoides estão aumentando. Renda "
    "importa, mas não quero algodão: não tenho estrutura. Não tenho gado."
)


async def run(message: str) -> str:
    service = InMemorySessionService()
    runner = Runner(
        app_name="field_shift", node=build_workflow(), session_service=service
    )
    session = await service.create_session(app_name="field_shift", user_id="cli")
    content = types.Content(role="user", parts=[types.Part(text=message)])
    async for event in runner.run_async(
        user_id="cli", session_id=session.id, new_message=content
    ):
        if event.node_info and event.node_info.name:
            print(f"· {event.node_info.name}", file=sys.stderr)
    stored = await service.get_session(
        app_name="field_shift", user_id="cli", session_id=session.id
    )
    assert stored is not None
    profile = stored.state["profile"]
    print(
        f"· perfil: rotação {profile['current_rotation']}, "
        f"prioridades {profile['priorities']}, restrições {profile['constraints']}",
        file=sys.stderr,
    )
    return stored.state["report"]


def main() -> None:
    # The Gemini client reads GOOGLE_API_KEY from the process environment.
    load_dotenv(REPO_ROOT / ".env")
    message = " ".join(sys.argv[1:]) or DEMO_MESSAGE
    print(asyncio.run(run(message)))


if __name__ == "__main__":
    main()
