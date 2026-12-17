from datetime import date, timedelta

import pytest

from field_shift.domain.groundwater import summarize_groundwater


def _series(level, years=range(2005, 2025), swing=300.0) -> dict[date, float]:
    """Daily storage: a yearly level plus a wet-season peak of `swing` mm."""
    days = {}
    for year in years:
        day = date(year, 1, 1)
        while day.year == year:
            wet = 1.0 if day.month in (1, 2, 3, 4) else 0.0
            days[day] = level(year) + swing * wet
            day += timedelta(days=1)
    return days


def test_a_steady_fall_is_called_a_fall_with_its_size() -> None:
    trend = summarize_groundwater(_series(lambda y: 1500 - 5 * (y - 2005)))

    assert trend.direction == "queda"
    assert trend.trend_mm_per_year == pytest.approx(-5.0)
    assert trend.change_mm == pytest.approx(-95.0)
    assert trend.seasonal_range_mm == 300.0
    assert trend.recent_mean_mm < trend.early_mean_mm
    assert trend.lowest_year == 2024


def test_noise_without_a_slope_is_stable() -> None:
    wobble = [0, 40, -35, 20, -10, 30, -40, 15, -20, 35] * 2
    trend = summarize_groundwater(_series(lambda y: 1400 + wobble[y - 2005]))

    assert trend.direction == "estavel"


def test_too_few_full_years_gives_no_trend() -> None:
    assert (
        summarize_groundwater(_series(lambda y: 1400, years=range(2018, 2024))) is None
    )
    assert summarize_groundwater({}) is None
