from pathlib import Path

from google.adk.sessions import InMemorySessionService
from google.adk.sessions.sqlite_session_service import SqliteSessionService

from field_shift.agents.workflow import build_workflow
from field_shift.cli import Chat, describe, resume, session_service, stored_sessions
from field_shift.settings import Settings
from tests.workflow.test_workflow import PROFILE, READY, _models


async def test_a_conversation_is_picked_up_after_the_process_ends(
    tmp_path: Path, replay_settings: Settings
) -> None:
    income_first = PROFILE | {"priorities": {"renda": 1.0, "solo": 0.1, "pragas": 0.1}}
    models = _models([READY, READY], [PROFILE, income_first], reports=2)
    workflow = build_workflow(replay_settings, models)
    uri = f"sqlite:///{tmp_path / 'sessions.db'}"

    first = Chat(session_service(uri), workflow=workflow)
    assert await first.send("Talhão completo...") == "relatório 1"

    # A new service on the same file, as on another day.
    service = session_service(uri)
    session = await resume(service, None)
    assert session.id == first.session_id
    assert "Talhão 7" in describe(session)
    second = Chat(service, session, workflow=workflow)

    assert await second.send("E se renda for o que mais importa?") == "relatório 2"
    [stored] = await stored_sessions(session_service(uri))
    assert stored.state["profile"]["priorities"]["renda"] == 1.0
    assert stored.state["climate"] is not None


async def test_resuming_by_id_and_the_store_uris(tmp_path: Path) -> None:
    uri = f"sqlite:///{tmp_path / 'sessions.db'}"
    service = session_service(uri)
    older = await service.create_session(app_name="field_shift", user_id="cli")
    await service.create_session(app_name="field_shift", user_id="user")

    assert (await resume(service, older.id)).id == older.id
    assert (await resume(service, None)).user_id == "user"
    assert isinstance(service, SqliteSessionService)
    assert isinstance(session_service("memory://"), InMemorySessionService)
