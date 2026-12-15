"""The Field Shift graph.

    START → intake (LLM) ─┬─ climate (NASA POWER) ─┐
                          └─ vegetation (MODIS) ───┴─ nasa_data (join)
    nasa_data → rotations (scoring) → strategist (LLM) → reviewer (LLM)

Only the three LLM nodes talk to the model; every number they explain is produced
by the deterministic nodes in between.
"""

import json
from collections.abc import Mapping
from datetime import date

from google.adk import Agent, Context, Workflow
from google.adk.models import BaseLlm
from google.adk.workflow import JoinNode
from google.genai import types

from field_shift.agents import prompts
from field_shift.data.http import JsonClient
from field_shift.data.modis import fetch_ndvi
from field_shift.data.power import fetch_daily_weather
from field_shift.domain.climate import ClimateSummary, summarize_climate
from field_shift.domain.rotations import compare
from field_shift.domain.vegetation import VegetationSummary, summarize_vegetation
from field_shift.profile import FieldProfile
from field_shift.settings import Settings, get_settings


def build_workflow(
    settings: Settings | None = None,
    models: Mapping[str, BaseLlm] | None = None,
) -> Workflow:
    """`models` swaps the model of a named LLM node (tests script them)."""
    settings = settings or get_settings()
    client = JsonClient(settings)
    config = types.GenerateContentConfig(temperature=0.2)
    models = models or {}

    def model_for(name: str) -> str | BaseLlm:
        return models.get(name, settings.agent_model)

    intake = Agent(
        name="intake",
        model=model_for("intake"),
        instruction=prompts.INTAKE,
        output_schema=FieldProfile,
        output_key="profile",
        # Extraction must not vary between runs: same message, same weights.
        generate_content_config=types.GenerateContentConfig(temperature=0.0),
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

    async def climate(ctx: Context, profile: FieldProfile) -> dict:
        days = await fetch_daily_weather(
            client,
            profile.latitude,
            profile.longitude,
            settings.climate_start_year,
            settings.climate_end_year,
        )
        summary = summarize_climate(days, profile.latitude, profile.longitude)
        ctx.state["climate"] = summary.model_dump(mode="json")
        return {"years": f"{summary.first_year}-{summary.last_year}"}

    async def vegetation(ctx: Context, profile: FieldProfile) -> dict:
        since = date(settings.climate_end_year - settings.ndvi_years + 1, 1, 1)
        observations = await fetch_ndvi(
            client, profile.latitude, profile.longitude, since
        )
        summary = summarize_vegetation(observations)
        ctx.state["vegetation"] = summary.model_dump(mode="json")
        return {"observations": summary.observations}

    def rotations(
        ctx: Context,
        profile: FieldProfile,
        climate: ClimateSummary,
        vegetation: VegetationSummary,
    ) -> str:
        comparison = compare(
            profile.current_rotation,
            climate,
            vegetation,
            profile.priorities,
            profile.constraints,
        )
        analysis = {
            "perfil": profile.model_dump(mode="json"),
            "clima": climate.model_dump(mode="json", exclude={"rainy_season"})
            | {"inicio_das_chuvas": _season(climate)},
            "vegetacao": vegetation.model_dump(mode="json"),
            "comparacao": comparison.model_dump(mode="json"),
        }
        text = json.dumps(analysis, ensure_ascii=False)
        ctx.state["analysis_json"] = text
        return text

    nasa_data = JoinNode(name="nasa_data")
    return Workflow(
        name="field_shift",
        edges=[
            ("START", intake, (climate, vegetation), nasa_data),
            (nasa_data, rotations, strategist, reviewer),
        ],
    )


def _season(climate: ClimateSummary) -> dict | None:
    season = climate.rainy_season
    if season is None:
        return None
    return {
        "media_primeira_metade": season.early_mean_onset,
        "media_segunda_metade": season.recent_mean_onset,
        "deslocamento_dias": season.shift_days,
        "anos": len(season.onset_by_year),
    }
