from datetime import date, timedelta

import pytest

from field_shift.domain.climate import (
    DailyWeather,
    extraterrestrial_radiation_mm,
    summarize_climate,
)


def test_extraterrestrial_radiation_matches_fao56_tables() -> None:
    # FAO-56 Annex 2, Table 2.6: 10°S in mid-January ≈ 16.1 mm/day.
    assert extraterrestrial_radiation_mm(-10, 15) == pytest.approx(16.1, abs=0.3)


def _year(rain_by_month: dict[int, float], year: int = 2020) -> list[DailyWeather]:
    days, day = [], date(year, 1, 1)
    while day.year == year:
        days.append(
            DailyWeather(
                day=day,
                rain_mm=rain_by_month.get(day.month, 0.0),
                tmax_c=36.0 if day.month == 9 else 30.0,
                tmin_c=1.0 if day.month == 7 else 18.0,
                root_zone_wetness=0.5,
            )
        )
        day += timedelta(days=1)
    return days


def test_monthly_climatology_counts_rain_heat_and_frost() -> None:
    summary = summarize_climate(_year({1: 10.0}), latitude=-13, longitude=-56)

    assert summary.month(1).rain_mm == 310.0
    assert summary.month(9).heat_stress_days == 30
    assert summary.month(7).frost_risk_days == 31
    assert summary.month(1).water_balance_mm < summary.month(1).rain_mm


async def test_recorded_field_has_a_cerrado_rain_regime(demo_climate) -> None:
    wet = demo_climate.month(1).rain_mm
    dry = demo_climate.month(7).rain_mm

    assert 1200 < demo_climate.annual_rain_mm < 2000
    assert wet > 150 > 20 > dry
    assert demo_climate.rainy_season is not None
