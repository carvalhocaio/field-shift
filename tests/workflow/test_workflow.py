import json

from field_shift.agents.workflow import build_workflow
from field_shift.settings import Settings
from tests.conftest import DEMO_LAT, DEMO_LON
from tests.scripted import ScriptedLlm, run_workflow

PROFILE = {
    "field_name": "Talhão 7",
    "latitude": DEMO_LAT,
    "longitude": DEMO_LON,
    "coordinates_source": "informado",
    "current_rotation": {"verao": "soja", "safrinha": "milho_safrinha"},
    "priorities": {"solo": 0.9, "pragas": 0.8, "renda": 0.5},
    "constraints": {"has_livestock": False, "excluded_crops": ["algodao_2a"]},
    "farmer_notes": "",
}


async def test_the_graph_hands_nasa_backed_numbers_to_the_llm_nodes(
    replay_settings: Settings,
) -> None:
    intake = ScriptedLlm(model="scripted", replies=[json.dumps(PROFILE)])
    strategist = ScriptedLlm(model="scripted", replies=["rascunho"])
    reviewer = ScriptedLlm(model="scripted", replies=["relatório final"])
    workflow = build_workflow(
        replay_settings,
        {"intake": intake, "strategist": strategist, "reviewer": reviewer},
    )

    run = await run_workflow(workflow, message="Planto soja e milho safrinha...")

    analysis = json.loads(run.state["analysis_json"])
    alternatives = analysis["comparacao"]["alternatives"]
    assert analysis["perfil"]["field_name"] == "Talhão 7"
    assert len(alternatives) == 3
    assert all("algodao_2a" not in a["system"].values() for a in alternatives)
    assert analysis["clima"]["inicio_das_chuvas"] is not None

    (seen,) = strategist.seen_texts()
    assert json.loads(seen[0]) == analysis
    (review_request,) = reviewer.requests
    assert '"comparacao"' in review_request.config.system_instruction
    assert run.state["report"] == "relatório final"
