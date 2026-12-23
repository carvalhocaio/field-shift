import json

import pytest
from fastapi.testclient import TestClient

from swath import __version__
from swath.api.app import create_app
from swath.map.server import describe_boundary
from swath.profile import FieldProfile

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


def test_health_ready_and_security_headers(replay_settings) -> None:
    client = TestClient(create_app(settings=replay_settings))

    health = client.get("/health")
    assert health.status_code == 200
    assert health.json() == {"ok": True, "version": __version__}
    assert health.headers["x-content-type-options"] == "nosniff"
    assert health.headers["x-frame-options"] == "DENY"
    assert "referrer-policy" in health.headers

    ready = client.get("/ready")
    assert ready.status_code == 200
    payload = ready.json()
    assert payload["ok"] is True
    assert payload["catalog_crops"] >= 13
    assert payload["municipalities"] > 100


def test_the_server_serves_the_page_and_measures_the_field(replay_settings) -> None:
    client = TestClient(create_app(settings=replay_settings))

    page_res = client.get("/")
    assert page_res.status_code == 200
    assert "leaflet-geoman" in page_res.text and 'integrity="sha256-' in page_res.text
    assert 'href="/references"' in page_res.text

    refs_html = client.get("/references")
    assert refs_html.status_code == 200
    assert refs_html.headers["content-type"].startswith("text/html")
    assert "Catálogo de culturas" in refs_html.text

    refs_json = client.get("/api/references")
    assert refs_json.status_code == 200
    refs_data = refs_json.json()
    assert refs_data["coverage"]["total"] >= 140
    assert len(refs_data["crops"]) >= 13
    assert len(refs_data["products"]) == 6

    muni = client.get("/api/municipios?q=Lucas")
    assert muni.status_code == 200
    items = muni.json()["items"]
    assert any(
        item["nome"] == "Lucas do Rio Verde" and item["uf"] == "MT" for item in items
    )

    talhao = client.post("/api/talhao", json={"type": "Polygon", "coordinates": [RING]})
    assert (talhao.status_code, talhao.json()["pixels"]) == (200, 39)

    bad_json = client.post("/api/talhao", content=b"nao json")
    assert (bad_json.status_code, bad_json.json()) == (
        400,
        {"error": "o contorno não é GeoJSON"},
    )
    bad_ring = client.post("/api/talhao", json={"coordinates": [[[1, 2]]]})
    assert bad_ring.status_code == 400


def test_the_conversation_streams_the_steps_and_the_reply(replay_settings) -> None:
    from google.adk.sessions import InMemorySessionService

    from swath.agents.workflow import build_workflow
    from swath.map.conversation import AgentBridge
    from tests.workflow.test_workflow import PROFILE, READY, _models

    workflow = build_workflow(replay_settings, _models([READY], [PROFILE]))
    bridge = AgentBridge(InMemorySessionService(), workflow)
    client = TestClient(create_app(settings=replay_settings, bridge=bridge))

    response = client.post("/api/conversa", json={"mensagem": "Planto soja e milho..."})
    assert response.status_code == 200
    lines = [json.loads(line) for line in response.text.splitlines()]

    steps = [line["etapa"] for line in lines if "etapa" in line]
    assert "climate" in steps and "reviewer" in steps
    assert lines[-1]["resposta"] == "relatório 1" and lines[-1]["sessao"]

    empty = client.post("/api/conversa", json={"mensagem": " "})
    assert empty.status_code == 400


def test_the_form_gets_the_analysis_with_no_model_and_streams(replay_settings) -> None:
    from tests.test_form import FORM

    client = TestClient(create_app(settings=replay_settings))

    res = client.post("/api/relatorio", json=FORM)
    bad = client.post("/api/relatorio", json=FORM | {"rotacao": {"verao": "trigo"}})

    assert res.status_code == 200
    body = res.json()
    analysis = body["analise"]
    assert analysis["perfil"]["field_name"] == "Talhão 7"
    assert len(analysis["comparacao"]["alternatives"]) == 3
    assert bad.status_code == 400 and "trigo" in bad.json()["error"]
    assert body["relatorio"].startswith("# Relatório de rotação de culturas")

    streamed = client.post("/api/relatorio?stream=1", json=FORM)
    assert streamed.status_code == 200
    events = [json.loads(line) for line in streamed.text.splitlines()]
    steps = [e["etapa"] for e in events if "etapa" in e]
    assert {"climate", "vegetation", "soil", "rotations"} <= set(steps)
    assert events[-1]["analise"]["perfil"]["field_name"] == "Talhão 7"


def test_rate_limit_blocks_excessive_requests(replay_settings) -> None:
    from tests.test_form import FORM

    limited = replay_settings.model_copy(update={"rate_limit_per_min": 2})
    client = TestClient(create_app(settings=limited))

    assert client.post("/api/relatorio", json=FORM).status_code == 200
    assert client.post("/api/relatorio", json=FORM).status_code == 200
    blocked = client.post("/api/relatorio", json=FORM)
    assert blocked.status_code == 429
    assert "aguarde" in blocked.json()["error"]


def test_without_a_gemini_key_only_the_form_is_offered(
    replay_settings, monkeypatch
) -> None:
    for name in ("GOOGLE_API_KEY", "GOOGLE_GENAI_USE_VERTEXAI"):
        monkeypatch.delenv(name, raising=False)
    monkeypatch.delenv("GOOGLE_GENAI_USE_ENTERPRISE", raising=False)

    client = TestClient(create_app(settings=replay_settings))
    config_res = client.get("/api/config")
    chat_res = client.post("/api/conversa", json={"mensagem": "Planto soja"})

    config = config_res.json()
    assert config["version"] == __version__
    assert config["conversa"] is False
    assert config["earthdata"] is True  # replay needs no token
    assert {"id": "soja", "nome": "Soja"} in config["culturas"]["verao"]
    assert {c["id"] for c in config["culturas"]["entressafra"]} == {"braquiaria"}
    assert config["demo_field"]["rotacao"]["verao"] == "soja"
    assert chat_res.status_code == 503
    assert "formulário funciona sem ela" in chat_res.json()["error"]


def test_the_page_has_the_form_and_the_conversation(replay_settings) -> None:
    client = TestClient(create_app(settings=replay_settings))
    page = client.get("/").text

    for needed in ('id="farm"', 'id="tab-chat"', "/api/relatorio", "/api/config"):
        assert needed in page


def test_spa_static_dir_serves_routes_and_blocks_traversal(
    replay_settings, tmp_path
) -> None:
    static = tmp_path / "public"
    static.mkdir()
    (static / "index.html").write_text("<html><body>SWATH_SPA</body></html>")
    (static / "_nuxt").mkdir()
    (static / "_nuxt" / "app.js").write_text("console.log('swath');")
    secret = tmp_path / "secret.txt"
    secret.write_text("TOP_SECRET")

    client = TestClient(create_app(settings=replay_settings, static_dir=static))

    for route in ("/", "/references", "/about", "/contributing"):
        res = client.get(route)
        assert res.status_code == 200
        assert "SWATH_SPA" in res.text

    asset = client.get("/_nuxt/app.js")
    assert asset.status_code == 200
    assert "console.log('swath')" in asset.text

    traversal = client.get("/../secret.txt")
    assert traversal.status_code == 200
    assert "TOP_SECRET" not in traversal.text
    assert "SWATH_SPA" in traversal.text


def test_gzip_compresses_json_but_skips_streaming_and_caches_nuxt_assets(
    replay_settings, tmp_path
) -> None:
    from tests.test_form import FORM

    static = tmp_path / "public"
    static.mkdir()
    (static / "index.html").write_text("<html><body>SWATH_SPA</body></html>")
    (static / "_nuxt").mkdir()
    (static / "_nuxt" / "app.js").write_text("console.log('swath');" * 80)

    client = TestClient(create_app(settings=replay_settings, static_dir=static))

    refs = client.get("/api/references", headers={"Accept-Encoding": "gzip"})
    assert refs.status_code == 200
    assert refs.headers.get("content-encoding") == "gzip"

    stream = client.post(
        "/api/relatorio?stream=1",
        json=FORM,
        headers={"Accept-Encoding": "gzip"},
    )
    assert stream.status_code == 200
    assert "content-encoding" not in stream.headers

    index_res = client.get("/")
    assert index_res.headers.get("cache-control") == "no-cache"

    asset_res = client.get("/_nuxt/app.js")
    assert asset_res.headers.get("cache-control") == (
        "public, max-age=31536000, immutable"
    )


def test_byok_test_endpoint_and_conversation_without_server_key(
    replay_settings, monkeypatch
) -> None:
    from google.adk.sessions import InMemorySessionService

    from swath.api import app as api_app
    from swath.map.conversation import AgentBridge
    from tests.scripted import ScriptedLlm
    from tests.workflow.test_workflow import PROFILE, READY

    for name in ("GOOGLE_API_KEY", "GOOGLE_GENAI_USE_VERTEXAI"):
        monkeypatch.delenv(name, raising=False)
    monkeypatch.delenv("GOOGLE_GENAI_USE_ENTERPRISE", raising=False)
    monkeypatch.setenv("SWATH_DATA_MODE", "replay")

    async def fake_test(cfg):
        return {
            "ok": True,
            "provider": cfg.provider,
            "model": cfg.model,
            "latency_ms": 42,
        }

    monkeypatch.setattr(api_app, "test_llm_connection", fake_test)

    def fake_build_llm(cfg):
        return ScriptedLlm(
            model=cfg.model,
            replies=[READY, json.dumps(PROFILE), "rascunho", "ok"],
        )

    monkeypatch.setattr(api_app, "build_llm", fake_build_llm)

    # Pre-seed an AgentBridge with InMemorySessionService so no disk SQLite is touched.
    bridge = AgentBridge(InMemorySessionService())
    client = TestClient(create_app(settings=replay_settings, bridge=bridge))

    cfg = client.get("/api/config").json()
    assert {p["id"] for p in cfg["byok_providers"]} == {
        "gemini",
        "openai",
        "anthropic",
        "openrouter",
        "groq",
    }

    bad_test = client.post(
        "/api/conversa/testar",
        json={"provider": "unknown", "model": "x", "api_key": "k"},
    )
    assert bad_test.status_code == 400

    ok_test = client.post(
        "/api/conversa/testar",
        json={"provider": "openai", "model": "gpt-4o-mini", "api_key": "sk-test"},
    )
    assert ok_test.status_code == 200
    assert ok_test.json()["ok"] is True

    conversa = client.post(
        "/api/conversa",
        json={
            "mensagem": "Planto soja e milho em Lucas do Rio Verde.",
            "llm": {
                "provider": "openai",
                "model": "gpt-4o-mini",
                "api_key": "sk-test",
            },
        },
    )
    assert conversa.status_code == 200
    events = [json.loads(line) for line in conversa.text.splitlines()]
    assert events[-1]["resposta"] == "ok"
