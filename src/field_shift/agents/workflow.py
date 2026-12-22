"""The Field Shift graph.

    START → intake (LLM) → gate ─ perguntar → ask
                                └ pronto → extract (LLM) → check ─ perguntar → ask
                                                                 └ pronto → analyze
    analyze ─┬─ climate (NASA POWER + GPM IMERG) ─┐
             ├─ vegetation (MODIS + HLS) ─────────┤
             ├─ soil (SMAP L4) ───────────────────┼─ nasa_data (join)
             └─ groundwater (GLDAS + GRACE-FO) ───┘
    nasa_data → rotations (scoring) → strategist (LLM) → reviewer (LLM)

Only the LLM nodes talk to the model; every number they explain is produced by
the deterministic nodes in between, which run the steps of field_shift.analysis
(analyze_field runs the same steps with no model).
"""

import json
from collections.abc import Mapping

from google.adk import Agent, Context, Event, Workflow
from google.adk.models import BaseLlm
from google.adk.workflow import JoinNode
from google.genai import types

from field_shift import analysis
from field_shift.agents import model, prompts
from field_shift.data.http import JsonClient
from field_shift.domain.climate import ClimateSummary
from field_shift.domain.crops import Slot, crops_for, load_catalog
from field_shift.domain.rotations import conflict
from field_shift.domain.vegetation import VegetationSummary
from field_shift.profile import FieldProfile, IntakeTurn
from field_shift.settings import Settings, get_settings


def build_workflow(
    settings: Settings | None = None,
    models: Mapping[str, BaseLlm] | None = None,
) -> Workflow:
    """`models` swaps the model of a named LLM node (tests script them)."""
    settings = settings or get_settings()
    model.register()
    client = JsonClient(settings)
    config = types.GenerateContentConfig(temperature=0.2)
    models = models or {}

    def model_for(name: str) -> str | BaseLlm:
        return models.get(name, settings.agent_model)

    # The two intake nodes read the whole session (graph LLM nodes see only
    # their input by default), and must not vary between runs.
    deterministic = types.GenerateContentConfig(temperature=0.0)
    intake = Agent(
        name="intake",
        model=model_for("intake"),
        instruction=prompts.INTAKE,
        output_schema=IntakeTurn,
        output_key="intake_turn",
        include_contents="default",
        generate_content_config=deterministic,
    )
    # A separate extractor, rather than an optional profile on IntakeTurn:
    # with an optional field Gemini sometimes said "pronto" and sent no profile.
    extract = Agent(
        name="extract",
        model=model_for("extract"),
        instruction=prompts.EXTRACT,
        output_schema=FieldProfile,
        output_key="profile",
        include_contents="default",
        generate_content_config=deterministic,
    )
    strategist = Agent(
        name="strategist",
        model=model_for("strategist"),
        instruction=prompts.STRATEGIST,
        output_key="draft",
        generate_content_config=config,
    )
    reviewer = Agent(
        name="reviewer",
        model=model_for("reviewer"),
        instruction=prompts.REVIEWER,
        output_key="report",
        generate_content_config=config,
    )

    # Questions about a report already delivered get a direct reply: the
    # farmer asked for the full report once, and gets it again on request.
    answer = Agent(
        name="answer",
        model=model_for("answer"),
        instruction=prompts.ANSWER,
        output_key="answer",
        include_contents="default",
        generate_content_config=config,
    )

    def gate(ctx: Context, node_input: dict) -> Event:
        """Asks for what is missing, answers about the report, or analyses."""
        status = IntakeTurn.model_validate(node_input).status
        if status == "responder" and not ctx.state.get("analysis_json"):
            status = "pronto"  # nothing to answer about yet
        return Event(route=status)

    def check(ctx: Context, profile: FieldProfile) -> Event:
        """Turns a profile the scorer cannot use into a question."""
        problem = profile_problem(profile)
        if problem is None:
            return Event(route="pronto")
        ctx.state["intake_turn"] = {"status": "perguntar", "pergunta": problem}
        return Event(route="perguntar")

    def ask(ctx: Context) -> Event:
        """Ends the turn with the intake's question as the agent's reply."""
        question = ctx.state["intake_turn"]["pergunta"] or prompts.FALLBACK_QUESTION
        return Event(
            content=types.Content(role="model", parts=[types.Part(text=question)])
        )

    def analyze() -> None:
        """Entry of the analysis branch; fans out to the NASA fetchers."""

    async def climate(ctx: Context, profile: FieldProfile) -> dict:
        cached = ctx.state.get("climate")
        if cached and (cached["latitude"], cached["longitude"]) == (
            profile.latitude,
            profile.longitude,
        ):
            return {"reused": True}  # same field later in the session
        summary = await analysis.climate_summary(client, settings, profile)
        ctx.state["climate"] = summary.model_dump(mode="json")
        return {
            "years": f"{summary.first_year}-{summary.last_year}",
            "rain": summary.rain_source,
        }

    async def vegetation(ctx: Context, profile: FieldProfile) -> dict:
        point = [profile.latitude, profile.longitude, profile.boundary]
        if ctx.state.get("vegetation") and ctx.state.get("vegetation_point") == point:
            return {"reused": True}
        summary = await analysis.vegetation_summary(client, settings, profile)
        patches = await analysis.field_patches(client, settings, profile)
        ctx.state["vegetation"] = summary.model_dump(mode="json")
        ctx.state["patches"] = patches.model_dump(mode="json") if patches else None
        ctx.state["vegetation_point"] = point
        return {"observations": summary.observations, "pixels": summary.pixels}

    async def soil(ctx: Context, profile: FieldProfile) -> dict:
        point = [profile.latitude, profile.longitude]
        if "soil" in ctx.state and ctx.state.get("soil_point") == point:
            return {"reused": True}
        summary = await analysis.soil_water(client, settings, profile)
        ctx.state["soil"] = summary.model_dump(mode="json") if summary else None
        ctx.state["soil_point"] = point
        return {"source": summary.source if summary else None}

    async def groundwater(ctx: Context, profile: FieldProfile) -> dict:
        """Regional groundwater trend: context for irrigation, not a score."""
        point = [profile.latitude, profile.longitude]
        if "groundwater" in ctx.state and ctx.state.get("groundwater_point") == point:
            return {"reused": True}
        trend = await analysis.groundwater_trend(client, settings, profile)
        ctx.state["groundwater"] = trend.model_dump(mode="json") if trend else None
        ctx.state["groundwater_point"] = point
        return {"direction": trend.direction if trend else None}

    def rotations(
        ctx: Context,
        profile: FieldProfile,
        climate: ClimateSummary,
        vegetation: VegetationSummary,
    ) -> str:
        payload = analysis.analysis_payload(
            profile,
            climate,
            vegetation,
            ctx.state.get("patches"),
            ctx.state.get("soil"),
            ctx.state.get("groundwater"),
        )
        text = json.dumps(payload, ensure_ascii=False)
        ctx.state["analysis_json"] = text
        return text

    nasa_data = JoinNode(name="nasa_data")
    return Workflow(
        name="field_shift",
        edges=[
            ("START", intake, gate),
            (gate, {"perguntar": ask, "pronto": extract, "responder": answer}),
            (extract, check),
            (check, {"perguntar": ask, "pronto": analyze}),
            (analyze, (climate, vegetation, soil, groundwater), nasa_data),
            (nasa_data, rotations, strategist, reviewer),
        ],
    )


TROPIC_OF_CANCER = 23.44
"""North of it winters are cold, not dry: the catalog's tropical crops and its
rain-driven windows no longer describe the season."""

NORTHERN_HEMISPHERE = (
    "No hemisfério norte só comparo rotações na faixa tropical, até 23° N, como "
    "as savanas de Roraima: lá a estação chuvosa marca o plantio, como no "
    "Cerrado, só que seis meses depois. Mais ao norte o que limita o plantio é o "
    "inverno frio, e as culturas e janelas que uso (soja no verão chuvoso, "
    "safrinha até o começo da seca) não valem. Se tiver um talhão nos trópicos, "
    "me diga onde fica."
)


def unknown_crops_question(crops: list[str]) -> str:
    """Says what the catalog covers instead of asking the farmer to repeat a
    crop it cannot score, which would loop."""
    named = " e ".join(crops)
    by_slot = {
        slot: ", ".join(c.name for c in crops_for(slot))
        for slot in (Slot.VERAO, Slot.SAFRINHA)
    }
    return (
        f"Ainda não sei avaliar {named}: não tenho os dados de água, palha, "
        "nitrogênio e pragas dessa cultura. Sei comparar, no verão, "
        f"{by_slot[Slot.VERAO]}; depois do verão, {by_slot[Slot.SAFRINHA]}. "
        f"Quer que eu considere o período de {named} como pousio, ou como uma "
        "dessas culturas?"
    )


def profile_problem(profile: FieldProfile) -> str | None:
    """A question for the farmer if the extracted profile cannot be scored."""
    catalog = load_catalog()
    named = [*profile.current_rotation.crop_ids(), *profile.constraints.excluded_crops]
    unknown = [c for c in named if c not in catalog]
    if unknown:
        return (
            f"Não reconheci {', '.join(unknown)} entre as culturas que sei avaliar. "
            "Pode me dizer de novo o que planta no verão e depois dele?"
        )
    if profile.latitude >= TROPIC_OF_CANCER:
        return NORTHERN_HEMISPHERE
    if profile.unknown_crops:
        return unknown_crops_question(profile.unknown_crops)
    if profile.current_rotation.verao is None:
        return "O que você planta no verão, na época das chuvas?"
    if conflict(profile.current_rotation):
        return (
            "Do jeito que entendi, as culturas da sua rotação se sobrepõem no "
            "calendário. Pode me contar em que meses planta e colhe cada uma?"
        )
    return None
