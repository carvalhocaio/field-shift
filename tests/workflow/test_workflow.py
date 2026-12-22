import json

from field_shift.agents.workflow import build_workflow
from field_shift.settings import Settings
from tests.conftest import DEMO_LAT, DEMO_LON
from tests.scripted import Conversation, ScriptedLlm, reply_text, run_workflow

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
READY = json.dumps({"status": "pronto", "pergunta": ""})
QUESTION = "Onde fica o talhão e o que você planta depois da soja?"
ASK = json.dumps({"status": "perguntar", "pergunta": QUESTION})
ANSWER = json.dumps({"status": "responder", "pergunta": ""})


def _models(
    intake: list[str], profiles: list[dict] = (), reports: int = 1
) -> dict[str, ScriptedLlm]:
    return {
        "intake": ScriptedLlm(model="scripted", replies=intake),
        "extract": ScriptedLlm(
            model="scripted", replies=[json.dumps(p) for p in profiles]
        ),
        "strategist": ScriptedLlm(model="scripted", replies=["rascunho"] * reports),
        "reviewer": ScriptedLlm(
            model="scripted", replies=[f"relatório {i + 1}" for i in range(reports)]
        ),
        "answer": ScriptedLlm(model="scripted", replies=["resposta direta"]),
    }


async def test_the_graph_hands_nasa_backed_numbers_to_the_llm_nodes(
    replay_settings: Settings,
) -> None:
    models = _models([READY], [PROFILE])
    run = await run_workflow(
        build_workflow(replay_settings, models), message="Planto soja e milho..."
    )

    analysis = json.loads(run.state["analysis_json"])
    alternatives = analysis["comparacao"]["alternatives"]
    assert analysis["perfil"]["field_name"] == "Talhão 7"
    assert len(alternatives) == 3
    assert all("algodao_2a" not in a["system"].values() for a in alternatives)
    assert analysis["clima"]["inicio_das_chuvas"] is not None
    assert "SMAP" in analysis["solo"]["source"]
    safrinha = analysis["comparacao"]["current"]["water"][1]
    assert "SMAP" in safrinha["soil_carryover_source"]
    groundwater = analysis["agua_subterranea"]
    assert "GRACE" in groundwater["source"]
    assert analysis["manchas"] is None  # a point, not a boundary
    assert groundwater["direction"] == "queda"
    assert analysis["comparacao"]["current"]["margin_r_ha"] is not None
    assert analysis["comparacao"]["economics"]
    for plan in analysis["comparacao"]["two_year_plans"]:
        assert plan["years"][0] == analysis["comparacao"]["current"]["system"]

    (seen,) = models["strategist"].seen_texts()
    assert json.loads(seen[-1]) == analysis
    (review_request,) = models["reviewer"].requests
    assert '"comparacao"' in review_request.config.system_instruction
    assert run.state["report"] == "relatório 1"
    assert reply_text(run) == "relatório 1"


async def test_a_missing_piece_ends_the_turn_with_a_question_and_no_analysis(
    replay_settings: Settings,
) -> None:
    models = _models([ASK])
    run = await Conversation(build_workflow(replay_settings, models)).say(
        "Quero ideias de rotação para minha soja."
    )

    assert reply_text(run) == QUESTION
    assert models["extract"].requests == []
    assert run.outputs_of("climate") == []
    assert "report" not in run.state
    assert models["strategist"].requests == []


async def test_the_intake_reads_the_whole_conversation_before_deciding(
    replay_settings: Settings,
) -> None:
    models = _models([ASK, READY], [PROFILE])
    chat = Conversation(build_workflow(replay_settings, models))

    await chat.say("Quero ideias de rotação para minha soja.")
    second = await chat.say("Fica em Lucas do Rio Verde; depois vem milho safrinha.")

    seen = models["intake"].seen_texts()[1]
    assert "Quero ideias de rotação para minha soja." in seen
    # Its own earlier decision, question included, is part of what it reads.
    assert json.loads(seen[1])["pergunta"] == QUESTION
    (extracted_from,) = models["extract"].seen_texts()
    assert "Quero ideias de rotação para minha soja." in extracted_from
    assert reply_text(second) == "relatório 1"


async def test_a_profile_the_scorer_cannot_use_becomes_a_question(
    replay_settings: Settings,
) -> None:
    broken = PROFILE | {
        "current_rotation": {"verao": "algodao_1a", "safrinha": "milho_safrinha"}
    }
    models = _models([READY], [broken])

    run = await Conversation(build_workflow(replay_settings, models)).say("...")

    assert "sobrepõem no calendário" in reply_text(run)
    assert run.outputs_of("climate") == []


async def test_a_later_change_of_priorities_reuses_the_nasa_data(
    replay_settings: Settings,
) -> None:
    income_first = PROFILE | {"priorities": {"renda": 1.0, "solo": 0.1, "pragas": 0.1}}
    models = _models([READY, READY], [PROFILE, income_first], reports=2)
    chat = Conversation(build_workflow(replay_settings, models))

    first = await chat.say("Talhão completo...")
    second = await chat.say("E se renda for o que mais importa?")

    assert first.outputs_of("climate") == [
        {"years": "2005-2024", "rain": "GPM IMERG diário (grade de 0,1°, ~10 km)"}
    ]
    assert second.outputs_of("climate") == [{"reused": True}]
    assert second.outputs_of("vegetation") == [{"reused": True}]
    assert (
        json.loads(second.state["analysis_json"])["perfil"]["priorities"]["renda"]
        == 1.0
    )
    assert reply_text(second) == "relatório 2"


async def test_a_question_about_the_report_gets_a_direct_answer(
    replay_settings: Settings,
) -> None:
    models = _models([READY, ANSWER], [PROFILE])
    chat = Conversation(build_workflow(replay_settings, models))

    await chat.say("Talhão completo...")
    second = await chat.say("Por que a crotalária ficou à frente?")

    assert reply_text(second) == "resposta direta"
    assert second.outputs_of("climate") == []
    assert len(models["strategist"].requests) == 1  # only the first report
    (request,) = models["answer"].requests
    # It reads the analysis and the report it was given, then the question.
    assert '"comparacao"' in request.config.system_instruction
    assert "relatório 1" in request.config.system_instruction
    (seen,) = models["answer"].seen_texts()
    assert seen[-1] == "Por que a crotalária ficou à frente?"
    assert second.state["report"] == "relatório 1"


async def test_a_question_before_any_report_goes_to_the_analysis(
    replay_settings: Settings,
) -> None:
    models = _models([ANSWER], [PROFILE])

    run = await Conversation(build_workflow(replay_settings, models)).say("...")

    assert reply_text(run) == "relatório 1"
    assert models["answer"].requests == []


async def test_a_field_boundary_averages_the_pixels_inside_it(
    replay_settings: Settings,
) -> None:
    square = [
        [-12.793, -56.207],
        [-12.793, -56.193],
        [-12.807, -56.193],
        [-12.807, -56.207],
    ]
    with_boundary = PROFILE | {"latitude": -13.0, "boundary": square}
    models = _models([READY], [with_boundary])

    run = await Conversation(build_workflow(replay_settings, models)).say("...")

    analysis = json.loads(run.state["analysis_json"])
    assert analysis["perfil"]["latitude"] == DEMO_LAT  # centroid, not the model's
    assert analysis["vegetacao"]["pixels"] == 39
    assert analysis["vegetacao"]["area_ha"] == 236.3
    patches = analysis["manchas"]
    assert patches["pixels"] == 2625
    assert patches["weak_where"] == "noroeste"
    assert run.outputs_of("vegetation") == [
        {"observations": analysis["vegetacao"]["observations"], "pixels": 39}
    ]


async def test_a_crop_outside_the_catalog_is_named_not_asked_again(
    replay_settings: Settings,
) -> None:
    wheat = PROFILE | {
        "current_rotation": {"verao": "soja"},
        "unknown_crops": ["trigo"],
    }
    models = _models([READY], [wheat])

    run = await Conversation(build_workflow(replay_settings, models)).say("...")

    reply = reply_text(run)
    assert "Ainda não sei avaliar trigo" in reply
    assert "Milho safrinha" in reply
    assert run.outputs_of("climate") == []


async def test_a_northern_hemisphere_field_stops_before_the_nasa_data(
    replay_settings: Settings,
) -> None:
    iowa = PROFILE | {"latitude": 42.03, "longitude": -93.62}
    models = _models([READY], [iowa])

    run = await Conversation(build_workflow(replay_settings, models)).say("...")

    assert "hemisfério norte" in reply_text(run)
    assert run.outputs_of("climate") == []


def test_the_northern_tropics_are_analysed() -> None:
    from field_shift.agents.workflow import profile_problem
    from field_shift.profile import FieldProfile

    roraima = FieldProfile.model_validate(
        PROFILE | {"latitude": 2.8, "longitude": -60.7}
    )
    assert profile_problem(roraima) is None
    iowa = FieldProfile.model_validate(PROFILE | {"latitude": 42.03})
    assert profile_problem(iowa) is not None


async def test_without_daily_imerg_the_monthly_series_is_used(
    replay_settings: Settings, monkeypatch
) -> None:
    import httpx

    from field_shift import analysis

    async def down(*args, **kwargs):
        raise httpx.ConnectError("Giovanni down")

    monkeypatch.setattr(analysis, "fetch_daily_rain", down)
    run = await run_workflow(
        build_workflow(replay_settings, _models([READY], [PROFILE])), message="..."
    )

    assert run.outputs_of("climate") == [
        {"years": "2005-2024", "rain": "GPM IMERG mensal (grade de 0,1°, ~10 km)"}
    ]
    gaps = json.loads(run.state["analysis_json"])["comparacao"]["data_gaps"]
    assert any("série diária do GPM IMERG" in gap for gap in gaps)


async def test_without_gldas_there_is_no_groundwater_and_the_report_goes_on(
    replay_settings: Settings, monkeypatch
) -> None:
    import httpx

    from field_shift import analysis

    async def down(*args, **kwargs):
        raise httpx.ConnectError("Giovanni down")

    monkeypatch.setattr(analysis, "fetch_groundwater", down)
    run = await run_workflow(
        build_workflow(replay_settings, _models([READY], [PROFILE])), message="..."
    )

    assert run.outputs_of("groundwater") == [{"direction": None}]
    analysis = json.loads(run.state["analysis_json"])
    assert analysis["agua_subterranea"] is None
    assert run.state["report"] == "relatório 1"


async def test_the_form_analysis_is_the_one_the_conversation_hands_the_llm(
    replay_settings: Settings,
) -> None:
    """Same profile, same analysis: the form needs no model to get it."""
    from field_shift.analysis import analyze_field
    from field_shift.profile import FieldProfile

    run = await run_workflow(
        build_workflow(replay_settings, _models([READY], [PROFILE])), message="..."
    )
    direct = await analyze_field(FieldProfile.model_validate(PROFILE), replay_settings)

    assert direct == json.loads(run.state["analysis_json"])
