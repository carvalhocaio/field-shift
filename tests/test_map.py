import json
import threading
import urllib.error
import urllib.request
from http.server import ThreadingHTTPServer

import pytest

from field_shift.map.server import Handler, describe_boundary
from field_shift.profile import FieldProfile

# The square of tests/domain/test_field.py, as GeoJSON [lon, lat].
RING = [
    [-56.207, -12.793],
    [-56.193, -12.793],
    [-56.193, -12.807],
    [-56.207, -12.807],
    [-56.207, -12.793],
]


def test_the_page_reports_what_the_agent_will_compute() -> None:
    field = describe_boundary(RING)

    assert field["area_ha"] == 236.3
    assert field["pixels"] == len(field["pixel_centers"]) == 39
    assert field["warnings"] == []
    pasted = json.loads(field["geojson"])
    assert pasted == {"type": "Polygon", "coordinates": [RING]}
    assert field["geojson"] in field["message"]
    # What the extract node would store from that GeoJSON.
    profile = FieldProfile.model_validate(
        {
            "field_name": "Talhão",
            "latitude": 0,
            "longitude": 0,
            "coordinates_source": "informado",
            "boundary": [[lat, lon] for lon, lat in RING],
            "current_rotation": {"verao": "soja"},
            "priorities": {},
            "constraints": {},
        }
    )
    assert profile.area_ha == pytest.approx(field["area_ha"], abs=0.05)
    assert [round(profile.latitude, 5), round(profile.longitude, 5)] == field[
        "centroid"
    ]


def test_a_field_smaller_than_a_pixel_is_flagged() -> None:
    tiny = [[-56.2, -12.8], [-56.199, -12.8], [-56.199, -12.801], [-56.2, -12.801]]

    field = describe_boundary(tiny)

    assert field["pixels"] == 0
    assert "menos que um pixel" in field["warnings"][0]


def test_the_whole_farm_is_flagged() -> None:
    farm = [[-56.4, -12.6], [-56.0, -12.6], [-56.0, -13.0], [-56.4, -13.0]]

    assert "10 km" in describe_boundary(farm)["warnings"][0]


@pytest.fixture
def server():
    httpd = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
    thread = threading.Thread(target=httpd.serve_forever, daemon=True)
    thread.start()
    yield f"http://127.0.0.1:{httpd.server_address[1]}"
    httpd.shutdown()
    httpd.server_close()


def _post(url: str, body: bytes) -> tuple[int, dict]:
    request = urllib.request.Request(url, data=body, method="POST")
    try:
        with urllib.request.urlopen(request) as response:
            return response.status, json.loads(response.read())
    except urllib.error.HTTPError as error:
        return error.code, json.loads(error.read())


def test_the_server_serves_the_page_and_measures_the_field(server: str) -> None:
    with urllib.request.urlopen(server) as response:
        page = response.read().decode()
    assert "leaflet-geoman" in page and 'integrity="sha256-' in page
    assert 'href="/references"' in page
    with urllib.request.urlopen(f"{server}/references#catalogo") as response:
        assert response.headers["Content-Type"].startswith("text/html")
        assert "Catálogo de culturas" in response.read().decode()

    status, field = _post(
        f"{server}/api/talhao",
        json.dumps({"type": "Polygon", "coordinates": [RING]}).encode(),
    )
    assert (status, field["pixels"]) == (200, 39)

    assert _post(f"{server}/api/talhao", b"nao json") == (
        400,
        {"error": "o contorno não é GeoJSON"},
    )
    assert _post(f"{server}/api/talhao", b'{"coordinates": [[[1, 2]]]}')[0] == 400


def test_the_conversation_streams_the_steps_and_the_reply(
    server: str, replay_settings
) -> None:
    from google.adk.sessions import InMemorySessionService

    from field_shift.agents.workflow import build_workflow
    from field_shift.map.conversation import AgentBridge
    from tests.workflow.test_workflow import PROFILE, READY, _models

    workflow = build_workflow(replay_settings, _models([READY], [PROFILE]))
    Handler.bridge = AgentBridge(InMemorySessionService(), workflow)
    try:
        body = json.dumps({"mensagem": "Planto soja e milho..."}).encode()
        request = urllib.request.Request(f"{server}/api/conversa", data=body)
        with urllib.request.urlopen(request) as response:
            lines = [json.loads(line) for line in response.read().splitlines()]
    finally:
        Handler.bridge = None

    steps = [line["etapa"] for line in lines if "etapa" in line]
    assert "climate" in steps and "reviewer" in steps
    assert lines[-1]["resposta"] == "relatório 1" and lines[-1]["sessao"]
    assert _post(f"{server}/api/conversa", b'{"mensagem": " "}')[0] == 400


def test_the_form_gets_the_analysis_with_no_model(server: str, replay_settings) -> None:
    from tests.test_form import FORM

    Handler.settings = replay_settings
    try:
        status, body = _post(f"{server}/api/relatorio", json.dumps(FORM).encode())
        bad, error = _post(
            f"{server}/api/relatorio",
            json.dumps(FORM | {"rotacao": {"verao": "trigo"}}).encode(),
        )
    finally:
        Handler.settings = None

    assert status == 200
    analysis = body["analise"]
    assert analysis["perfil"]["field_name"] == "Talhão 7"
    assert len(analysis["comparacao"]["alternatives"]) == 3
    assert bad == 400 and "trigo" in error["error"]
    assert body["relatorio"].startswith("# Relatório de rotação de culturas")


def test_without_a_gemini_key_only_the_form_is_offered(
    server: str, replay_settings, monkeypatch
) -> None:
    for name in ("GOOGLE_API_KEY", "GOOGLE_GENAI_USE_VERTEXAI"):
        monkeypatch.delenv(name, raising=False)
    monkeypatch.delenv("GOOGLE_GENAI_USE_ENTERPRISE", raising=False)
    Handler.settings = replay_settings
    try:
        with urllib.request.urlopen(f"{server}/api/config") as response:
            config = json.loads(response.read())
        chat = _post(f"{server}/api/conversa", b'{"mensagem": "Planto soja"}')
    finally:
        Handler.settings = None

    assert config["conversa"] is False
    assert config["earthdata"] is True  # replay needs no token
    assert {"id": "soja", "nome": "Soja"} in config["culturas"]["verao"]
    assert {c["id"] for c in config["culturas"]["entressafra"]} == {"braquiaria"}
    assert chat[0] == 503 and "formulário funciona sem ela" in chat[1]["error"]


def test_the_page_has_the_form_and_the_conversation(server: str) -> None:
    with urllib.request.urlopen(server) as response:
        page = response.read().decode()

    for needed in ('id="farm"', 'id="tab-chat"', "/api/relatorio", "/api/config"):
        assert needed in page
