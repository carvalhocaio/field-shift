from datetime import date

import pytest

from field_shift.data.http import JsonClient
from field_shift.data.modis import fetch_ndvi
from field_shift.data.power import fetch_daily_weather
from field_shift.domain.climate import ClimateSummary, summarize_climate
from field_shift.domain.vegetation import VegetationSummary, summarize_vegetation
from field_shift.settings import DataMode, Settings

DEMO_LAT, DEMO_LON = -12.8, -56.2
"""A soy / second-crop corn field near Lucas do Rio Verde (MT), recorded in fixtures."""


@pytest.fixture
def replay_settings() -> Settings:
    return Settings(FIELD_SHIFT_DATA_MODE=DataMode.REPLAY, FIELD_SHIFT_MODEL="unused")


@pytest.fixture
async def demo_climate(replay_settings: Settings) -> ClimateSummary:
    days = await fetch_daily_weather(
        JsonClient(replay_settings),
        DEMO_LAT,
        DEMO_LON,
        replay_settings.climate_start_year,
        replay_settings.climate_end_year,
    )
    return summarize_climate(days, DEMO_LAT, DEMO_LON)


@pytest.fixture
async def demo_vegetation(replay_settings: Settings) -> VegetationSummary:
    since = date(
        replay_settings.climate_end_year - replay_settings.ndvi_years + 1, 1, 1
    )
    observations = await fetch_ndvi(
        JsonClient(replay_settings), DEMO_LAT, DEMO_LON, since
    )
    return summarize_vegetation(observations)
