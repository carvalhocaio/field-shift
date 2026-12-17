from datetime import date

import pytest

from field_shift.data.giovanni import parse_timeseries
from field_shift.data.gldas import cell_center, fetch_groundwater, groundwater_url
from field_shift.data.http import JsonClient

SERIES = (
    "param_short_name,GWS_tavg\n"
    "unit,mm\n"
    "undef,-9999\n"
    "\n"
    "Timestamp (UTC),Data\n"
    "2024-01-01 00:00,1213.38\n"
    "2024-01-02 00:00,-9999\n"
    "2024-01-03 00:00,NaN\n"
)


def test_a_giovanni_series_keeps_only_real_values() -> None:
    assert parse_timeseries(SERIES, "mm") == {date(2024, 1, 1): 1213.38}
    with pytest.raises(ValueError, match="unit"):
        parse_timeseries(SERIES, "mm/day")


def test_points_in_one_0_25_degree_cell_ask_for_the_same_series() -> None:
    assert cell_center(-12.55, -55.75) == (-12.625, -55.625)
    assert cell_center(-12.8, -56.2) == (-12.875, -56.125)
    assert groundwater_url(-12.76, -56.01, 2005, 2024) == groundwater_url(
        -12.99, -56.24, 2005, 2024
    )
    assert "GLDAS_CLSM025_DA1_D_2_2_GWS_tavg" in groundwater_url(-12.8, -56.2, 1, 2)


async def test_the_recorded_series_covers_every_day(replay_settings) -> None:
    storage = await fetch_groundwater(
        JsonClient(replay_settings), replay_settings, -12.8, -56.2, 2005, 2024
    )

    assert len(storage) == 7305
    assert 1000 < min(storage.values()) < max(storage.values()) < 2000
