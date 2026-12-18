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
the deterministic nodes in between.
"""

import json
import logging
from collections.abc import Mapping
from datetime import date

import httpx
from google.adk import Agent, Context, Event, Workflow
from google.adk.models import BaseLlm
from google.adk.workflow import JoinNode
from google.genai import types

from field_shift.agents import model, prompts
from field_shift.data.gldas import fetch_groundwater
from field_shift.data.hls import fetch_field_scenes
from field_shift.data.http import FixtureMissingError, JsonClient
from field_shift.data.imerg import (
    EarthdataTokenMissingError,
    fetch_daily_rain,
    fetch_monthly_rain,
)
from field_shift.data.modis import fetch_field_ndvi, fetch_ndvi
from field_shift.data.power import fetch_daily_weather
from field_shift.data.smap import EarthdataTokenMissingError as SmapTokenMissingError
from field_shift.data.smap import fetch_rootzone_moisture
from field_shift.domain.climate import (
    IMERG_DAILY_SOURCE,
    ClimateSummary,
    calendar_warning,
    crop_calendar,
    summarize_climate,
    with_daily_rain,
    with_satellite_rain,
)
from field_shift.domain.crops import Slot, crops_for, load_catalog
from field_shift.domain.economics import crop_economics
from field_shift.domain.groundwater import summarize_groundwater
from field_shift.domain.patches import summarize_patches
from field_shift.domain.rotations import compare, conflict
from field_shift.domain.soil import SoilWater, summarize_soil
from field_shift.domain.vegetation import (
    VegetationSummary,
    summarize_field,
    summarize_vegetation,
)
from field_shift.profile import FieldProfile, IntakeTurn
from field_shift.settings import Settings, get_settings

logger = logging.getLogger(__name__)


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
        days = await fetch_daily_weather(
            client,
            profile.latitude,
            profile.longitude,
            settings.climate_start_year,
            settings.climate_end_year,
        )
        summary = summarize_climate(days, profile.latitude, profile.longitude)
        years = (settings.climate_start_year, settings.climate_end_year)
        unavailable = (
            EarthdataTokenMissingError,
            FixtureMissingError,
            httpx.HTTPError,
            ValueError,
        )
        try:
            daily = with_daily_rain(
                days,
                await fetch_daily_rain(
                    client, settings, profile.latitude, profile.longitude, *years
                ),
            )
        except unavailable as error:
            daily = None
            logger.warning(
                "daily GPM IMERG unavailable (%s: %s); trying monthly",
                type(error).__name__,
                str(error)[:160],
            )
        if daily is not None:
            summary = summarize_climate(
                daily, profile.latitude, profile.longitude
            ).model_copy(
                update={
                    "rain_source": IMERG_DAILY_SOURCE,
                    "power_annual_rain_mm": summary.annual_rain_mm,
                }
            )
        else:
            try:
                monthly_rain = await fetch_monthly_rain(
                    client, settings, profile.latitude, profile.longitude, *years
                )
                summary = with_satellite_rain(summary, monthly_rain)
            except unavailable as error:
                logger.warning(
                    "GPM IMERG unavailable (%s: %s); rain from NASA POWER only",
                    type(error).__name__,
                    str(error)[:160],
                )
        ctx.state["climate"] = summary.model_dump(mode="json")
        return {
            "years": f"{summary.first_year}-{summary.last_year}",
            "rain": summary.rain_source,
        }

    async def vegetation(ctx: Context, profile: FieldProfile) -> dict:
        point = [profile.latitude, profile.longitude, profile.boundary]
        if ctx.state.get("vegetation") and ctx.state.get("vegetation_point") == point:
            return {"reused": True}
        since = date(settings.climate_end_year - settings.ndvi_years + 1, 1, 1)
        if profile.boundary:
            pixels = await fetch_field_ndvi(client, profile.boundary, since)
            summary = summarize_field(pixels, profile.area_ha)
        else:
            observations = await fetch_ndvi(
                client, profile.latitude, profile.longitude, since
            )
            summary = summarize_vegetation(observations)
        ctx.state["vegetation"] = summary.model_dump(mode="json")
        ctx.state["patches"] = await field_patches(profile)
        ctx.state["vegetation_point"] = point
        return {"observations": summary.observations, "pixels": summary.pixels}

    async def field_patches(profile: FieldProfile) -> dict | None:
        """30 m HLS NDVI inside the boundary: weak patches of the last year."""
        if not profile.boundary:
            return None
        year = settings.climate_end_year
        try:
            scenes = await fetch_field_scenes(client, settings, profile.boundary, year)
        except (
            EarthdataTokenMissingError,
            FixtureMissingError,
            httpx.HTTPError,
            ValueError,
        ) as error:
            logger.warning(
                "HLS unavailable (%s: %s); no in-field patches",
                type(error).__name__,
                str(error)[:160],
            )
            return None
        patches = summarize_patches(scenes, year) if scenes else None
        return patches.model_dump(mode="json") if patches else None

    async def soil(ctx: Context, profile: FieldProfile) -> dict:
        point = [profile.latitude, profile.longitude]
        if "soil" in ctx.state and ctx.state.get("soil_point") == point:
            return {"reused": True}
        summary = None
        try:
            series = await fetch_rootzone_moisture(
                client,
                settings,
                profile.latitude,
                profile.longitude,
                settings.climate_start_year,
                settings.climate_end_year,
            )
            summary = summarize_soil(series)
        except (
            SmapTokenMissingError,
            FixtureMissingError,
            LookupError,
            httpx.HTTPError,
        ) as error:
            logger.warning(
                "SMAP unavailable (%s: %s); fixed soil carryover",
                type(error).__name__,
                str(error)[:160],
            )
        ctx.state["soil"] = summary.model_dump(mode="json") if summary else None
        ctx.state["soil_point"] = point
        return {"source": summary.source if summary else None}

    async def groundwater(ctx: Context, profile: FieldProfile) -> dict:
        """Regional groundwater trend: context for irrigation, not a score."""
        point = [profile.latitude, profile.longitude]
        if "groundwater" in ctx.state and ctx.state.get("groundwater_point") == point:
            return {"reused": True}
        trend = None
        try:
            storage = await fetch_groundwater(
                client,
                settings,
                profile.latitude,
                profile.longitude,
                settings.climate_start_year,
                settings.climate_end_year,
            )
            trend = summarize_groundwater(storage)
        except (
            EarthdataTokenMissingError,
            FixtureMissingError,
            httpx.HTTPError,
            ValueError,
        ) as error:
            logger.warning(
                "GLDAS groundwater unavailable (%s: %s); no groundwater trend",
                type(error).__name__,
                str(error)[:160],
            )
        ctx.state["groundwater"] = trend.model_dump(mode="json") if trend else None
        ctx.state["groundwater_point"] = point
        return {"direction": trend.direction if trend else None}

    def rotations(
        ctx: Context,
        profile: FieldProfile,
        climate: ClimateSummary,
        vegetation: VegetationSummary,
    ) -> str:
        stored_soil = ctx.state.get("soil")
        soil_water = SoilWater.model_validate(stored_soil) if stored_soil else None
        comparison = compare(
            profile.current_rotation,
            climate,
            vegetation,
            profile.priorities,
            profile.constraints,
            soil=soil_water,
            nematodes=profile.nematodes,
            soil_test=profile.soil_test,
            economics=crop_economics(
                profile.latitude, profile.longitude, profile.prices
            ),
        )
        analysis = {
            "perfil": profile.model_dump(mode="json"),
            "clima": climate.model_dump(mode="json", exclude={"rainy_season"})
            | {"inicio_das_chuvas": _season(climate)},
            "vegetacao": vegetation.model_dump(mode="json"),
            "manchas": ctx.state.get("patches"),
            "solo": stored_soil,
            "agua_subterranea": ctx.state.get("groundwater"),
            "comparacao": comparison.model_dump(mode="json"),
            "aviso_calendario": calendar_warning(climate),
            "calendario": crop_calendar(climate).model_dump(mode="json"),
        }
        text = json.dumps(analysis, ensure_ascii=False)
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


def _season(climate: ClimateSummary) -> dict | None:
    season = climate.rainy_season
    if season is None:
        return None
    return {
        "media": season.mean_onset,
        "media_primeira_metade": season.early_mean_onset,
        "media_segunda_metade": season.recent_mean_onset,
        "deslocamento_dias": season.shift_days,
        "anos": len(season.onset_by_year),
    }
