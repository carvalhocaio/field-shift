"""The deterministic analysis of one field: NASA data in, the comparison out.

Every number of a report comes from here. The conversation (agents.workflow)
runs these steps as graph nodes, with the LLM nodes around them;
`analyze_field` runs them straight from a profile, with no model at all. Both
build the analysis with `analysis_payload`, so the same profile gives the same
analysis either way.

Each source behind an Earthdata token (GPM IMERG, HLS, SMAP, GLDAS) is
optional: without it the step logs why and goes on with what NASA POWER and
MODIS give, which need no token.
"""

import asyncio
import logging
from collections.abc import Callable, Coroutine
from dataclasses import dataclass
from datetime import date
from typing import Any

import httpx

from swath.data.gldas import fetch_groundwater
from swath.data.hls import fetch_field_scenes
from swath.data.http import FixtureMissingError, JsonClient
from swath.data.imerg import (
    EarthdataTokenMissingError,
    fetch_daily_rain,
    fetch_monthly_rain,
)
from swath.data.modis import fetch_field_ndvi, fetch_ndvi
from swath.data.power import fetch_daily_weather
from swath.data.smap import EarthdataTokenMissingError as SmapTokenMissingError
from swath.data.smap import fetch_rootzone_moisture
from swath.domain.climate import (
    IMERG_DAILY_SOURCE,
    ClimateSummary,
    calendar_warning,
    crop_calendar,
    summarize_climate,
    with_daily_rain,
    with_satellite_rain,
)
from swath.domain.economics import crop_economics
from swath.domain.groundwater import GroundwaterTrend, summarize_groundwater
from swath.domain.patches import FieldPatches, summarize_patches
from swath.domain.rotations import compare
from swath.domain.soil import SoilWater, summarize_soil
from swath.domain.vegetation import (
    VegetationSummary,
    summarize_field,
    summarize_vegetation,
)
from swath.profile import FieldProfile
from swath.settings import Settings, get_settings

logger = logging.getLogger(__name__)

UNAVAILABLE = (
    EarthdataTokenMissingError,
    FixtureMissingError,
    httpx.HTTPError,
    ValueError,
)
"""What an optional source raises when it cannot answer: the step goes on without it."""


def _skip(what: str, fallback: str, error: Exception) -> None:
    logger.warning(
        "%s unavailable (%s: %s); %s",
        what,
        type(error).__name__,
        str(error)[:160],
        fallback,
    )


async def climate_summary(
    client: JsonClient, settings: Settings, profile: FieldProfile
) -> ClimateSummary:
    """NASA POWER for every day, with GPM IMERG rain when Earthdata answers:
    the daily series if it can, else the monthly one, else POWER's rain."""
    years = (settings.climate_start_year, settings.climate_end_year)
    days = await fetch_daily_weather(
        client, profile.latitude, profile.longitude, *years
    )
    summary = summarize_climate(days, profile.latitude, profile.longitude)
    try:
        daily = with_daily_rain(
            days,
            await fetch_daily_rain(
                client, settings, profile.latitude, profile.longitude, *years
            ),
        )
    except UNAVAILABLE as error:
        _skip("daily GPM IMERG", "trying monthly", error)
    else:
        if daily is not None:
            return summarize_climate(
                daily, profile.latitude, profile.longitude
            ).model_copy(
                update={
                    "rain_source": IMERG_DAILY_SOURCE,
                    "power_annual_rain_mm": summary.annual_rain_mm,
                }
            )
    try:
        monthly_rain = await fetch_monthly_rain(
            client, settings, profile.latitude, profile.longitude, *years
        )
    except UNAVAILABLE as error:
        _skip("GPM IMERG", "rain from NASA POWER only", error)
        return summary
    return with_satellite_rain(summary, monthly_rain)


async def vegetation_summary(
    client: JsonClient, settings: Settings, profile: FieldProfile
) -> VegetationSummary:
    """MODIS NDVI of the pixels inside the boundary, or of the point."""
    since = date(settings.climate_end_year - settings.ndvi_years + 1, 1, 1)
    if profile.boundary:
        boundary = [(p[0], p[1]) for p in profile.boundary]
        pixels = await fetch_field_ndvi(client, boundary, since)
        return summarize_field(pixels, profile.area_ha)
    observations = await fetch_ndvi(client, profile.latitude, profile.longitude, since)
    return summarize_vegetation(observations)


async def field_patches(
    client: JsonClient, settings: Settings, profile: FieldProfile
) -> FieldPatches | None:
    """30 m HLS NDVI inside the boundary: weak patches of the last year."""
    if not profile.boundary:
        return None
    year = settings.climate_end_year
    boundary = [(p[0], p[1]) for p in profile.boundary]
    try:
        scenes = await fetch_field_scenes(client, settings, boundary, year)
    except UNAVAILABLE as error:
        _skip("HLS", "no in-field patches", error)
        return None
    return summarize_patches(scenes, year) if scenes else None


async def soil_water(
    client: JsonClient, settings: Settings, profile: FieldProfile
) -> SoilWater | None:
    """SMAP root-zone moisture; without it the scorer uses a fixed carryover."""
    try:
        series = await fetch_rootzone_moisture(
            client,
            settings,
            profile.latitude,
            profile.longitude,
            settings.climate_start_year,
            settings.climate_end_year,
        )
        return summarize_soil(series)
    except (
        SmapTokenMissingError,
        FixtureMissingError,
        LookupError,
        httpx.HTTPError,
    ) as error:
        _skip("SMAP", "fixed soil carryover", error)
        return None


async def groundwater_trend(
    client: JsonClient, settings: Settings, profile: FieldProfile
) -> GroundwaterTrend | None:
    """Regional groundwater trend: context for irrigation, not a score."""
    try:
        storage = await fetch_groundwater(
            client,
            settings,
            profile.latitude,
            profile.longitude,
            settings.climate_start_year,
            settings.climate_end_year,
        )
    except UNAVAILABLE as error:
        _skip("GLDAS groundwater", "no groundwater trend", error)
        return None
    return summarize_groundwater(storage)


def analysis_payload(
    profile: FieldProfile,
    climate: ClimateSummary,
    vegetation: VegetationSummary,
    patches: dict | None,
    soil: dict | None,
    groundwater: dict | None,
) -> dict:
    """The comparison and everything a report may cite, as one JSON object.

    patches, soil and groundwater come as the JSON the workflow keeps in its
    session state (None when the source did not answer)."""
    comparison = compare(
        profile.current_rotation,
        climate,
        vegetation,
        profile.priorities,
        profile.constraints,
        soil=SoilWater.model_validate(soil) if soil else None,
        nematodes=profile.nematodes,
        soil_test=profile.soil_test,
        economics=crop_economics(profile.latitude, profile.longitude, profile.prices),
    )
    return {
        "perfil": profile.model_dump(mode="json"),
        "clima": climate.model_dump(mode="json", exclude={"rainy_season"})
        | {"inicio_das_chuvas": _season(climate)},
        "vegetacao": vegetation.model_dump(mode="json"),
        "manchas": patches,
        "solo": soil,
        "agua_subterranea": groundwater,
        "comparacao": comparison.model_dump(mode="json"),
        "aviso_calendario": calendar_warning(climate),
        "calendario": crop_calendar(climate).model_dump(mode="json"),
    }


@dataclass
class _Sources:
    climate: ClimateSummary
    vegetation: VegetationSummary
    patches: FieldPatches | None
    soil: SoilWater | None
    groundwater: GroundwaterTrend | None


async def _tracked[T](
    name: str,
    coro: Coroutine[Any, Any, T],
    on_step: Callable[[str], None] | None,
) -> T:
    if on_step is not None:
        on_step(name)
    return await coro


async def analyze_field(
    profile: FieldProfile,
    settings: Settings | None = None,
    client: JsonClient | None = None,
    on_step: Callable[[str], None] | None = None,
) -> dict:
    """The whole analysis of one field, with no model: what the form uses."""
    settings = settings or get_settings()
    client = client or JsonClient(settings)
    sources = _Sources(
        *await asyncio.gather(
            _tracked("climate", climate_summary(client, settings, profile), on_step),
            _tracked(
                "vegetation", vegetation_summary(client, settings, profile), on_step
            ),
            _tracked("patches", field_patches(client, settings, profile), on_step),
            _tracked("soil", soil_water(client, settings, profile), on_step),
            _tracked(
                "groundwater", groundwater_trend(client, settings, profile), on_step
            ),
        )
    )
    if on_step is not None:
        on_step("rotations")
    return analysis_payload(
        profile,
        sources.climate,
        sources.vegetation,
        _json(sources.patches),
        _json(sources.soil),
        _json(sources.groundwater),
    )


def _json(model) -> dict | None:
    return model.model_dump(mode="json") if model else None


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
