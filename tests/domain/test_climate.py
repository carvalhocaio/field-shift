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


def test_imerg_replaces_monthly_rain_and_keeps_power_for_comparison(
    demo_climate,
) -> None:
    from datetime import date

    from field_shift.domain.climate import IMERG_SOURCE, with_satellite_rain

    years = range(demo_climate.first_year, demo_climate.last_year + 1)
    monthly = {
        date(y, m, 1): (300.0 if m in (12, 1, 2) else 10.0)
        for y in years
        for m in range(1, 13)
    }

    merged = with_satellite_rain(demo_climate, monthly)

    assert merged.rain_source == IMERG_SOURCE
    assert merged.month(1).rain_mm == 300.0
    assert merged.month(1).water_balance_mm == round(300.0 - merged.month(1).et0_mm, 1)
    assert merged.annual_rain_mm == 990
    assert merged.power_annual_rain_mm == demo_climate.annual_rain_mm
    assert merged.rainy_season == demo_climate.rainy_season  # daily, from POWER


def test_too_few_imerg_years_leave_the_power_climatology(demo_climate) -> None:
    from datetime import date

    from field_shift.domain.climate import POWER_SOURCE, with_satellite_rain

    one_year = {date(2020, m, 1): 100.0 for m in range(1, 13)}

    assert with_satellite_rain(demo_climate, one_year).rain_source == POWER_SOURCE


async def test_the_cerrado_calendar_holds_only_with_a_dry_winter(demo_climate) -> None:
    from field_shift.domain.climate import calendar_warning

    assert calendar_warning(demo_climate) is None
    north = demo_climate.model_copy(update={"latitude": 42.0})
    assert "hemisfério norte" in calendar_warning(north)


def _onset_moved(climate, days: float):
    season = climate.rainy_season.model_copy(update={"mean_offset_days": days})
    return climate.model_copy(update={"rainy_season": season})


async def test_the_catalog_windows_follow_the_mean_start_of_the_rains(
    demo_climate,
) -> None:
    from field_shift.domain.climate import crop_calendar

    assert demo_climate.rainy_season.mean_offset_days < 60
    assert crop_calendar(demo_climate).shift_months == 0
    # Western Bahia: the rains start around Oct 26, a month after Mato Grosso.
    late = crop_calendar(_onset_moved(demo_climate, 72))
    assert late.shift_months == 1
    assert "atrasadas em 1 mês" in late.reason
    assert crop_calendar(_onset_moved(demo_climate, 200)).shift_months == 2


async def test_a_wet_winter_keeps_the_catalog_windows(demo_climate) -> None:
    from field_shift.domain.climate import crop_calendar

    wet = _onset_moved(demo_climate, 72).model_copy(
        update={
            "months": [
                m.model_copy(update={"rain_mm": max(m.rain_mm, 120.0)})
                for m in demo_climate.months
            ]
        }
    )
    assert crop_calendar(wet).shift_months == 0


async def test_the_northern_hemisphere_moves_the_windows_six_months(
    demo_climate,
) -> None:
    from field_shift.domain.climate import calendar_warning, crop_calendar

    mirrored = demo_climate.model_copy(
        update={
            "latitude": 12.8,
            "months": [
                demo_climate.month((m + 5) % 12 + 1).model_copy(update={"month": m})
                for m in range(1, 13)
            ],
        }
    )
    assert crop_calendar(mirrored).shift_months == 6
    assert "6 meses" in calendar_warning(mirrored)


async def test_daily_imerg_moves_the_daily_indicators_too(replay_settings) -> None:
    from field_shift.data.http import JsonClient
    from field_shift.data.imerg import fetch_daily_rain
    from field_shift.data.power import fetch_daily_weather
    from field_shift.domain.climate import with_daily_rain
    from tests.conftest import DEMO_LAT, DEMO_LON

    client = JsonClient(replay_settings)
    days = await fetch_daily_weather(client, DEMO_LAT, DEMO_LON, 2005, 2024)
    rain = await fetch_daily_rain(
        client, replay_settings, DEMO_LAT, DEMO_LON, 2005, 2024
    )

    merged = with_daily_rain(days, rain)

    assert merged is not None
    power = summarize_climate(days, DEMO_LAT, DEMO_LON)
    imerg = summarize_climate(merged, DEMO_LAT, DEMO_LON)
    assert imerg.annual_rain_mm == pytest.approx(1915, abs=5)
    assert imerg.annual_rain_mm > power.annual_rain_mm + 300
    assert imerg.rainy_season is not None
    assert [d.tmax_c for d in merged] == [d.tmax_c for d in days]
    # A series missing most days does not replace POWER's.
    assert with_daily_rain(days, dict(list(rain.items())[:100])) is None
