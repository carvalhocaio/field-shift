from datetime import date

import pytest

from field_shift.data.smap import SoilMoistureSample, SoilMoistureSeries
from field_shift.domain.climate import ClimateSummary
from field_shift.domain.rotations import (
    SAFRINHA_SOIL_CARRYOVER_MM,
    Constraints,
    Priorities,
    RotationSystem,
    compare,
    soil_carryover,
)
from field_shift.domain.soil import readily_available_mm, summarize_soil

WILTING = 0.165


def _series(values: dict[date, float]) -> SoilMoistureSeries:
    return SoilMoistureSeries(
        wilting_point_m3_m3=WILTING,
        porosity_m3_m3=0.45,
        samples=[SoilMoistureSample(d, v) for d, v in sorted(values.items())],
    )


def test_readily_available_water_is_half_of_what_lies_above_wilting_point() -> None:
    assert readily_available_mm(0.365, WILTING) == pytest.approx(100.0)
    assert readily_available_mm(0.10, WILTING) == 0.0


def test_the_summary_keeps_the_mean_and_the_driest_year_per_month() -> None:
    soil = summarize_soil(
        _series(
            {
                date(2020, 5, 1): 0.365,
                date(2020, 5, 11): 0.365,
                date(2021, 5, 1): 0.265,
            }
        )
    )

    assert soil is not None
    assert soil.readily_available_mm[5] == 75  # mean of 100 and 50
    assert soil.driest_year_mm[5] == 50
    assert (soil.first_year, soil.last_year) == (2020, 2021)


def test_the_safrinha_draws_on_smap_water_in_its_first_dry_month(
    demo_climate: ClimateSummary,
) -> None:
    soil = summarize_soil(
        _series({date(2020, m, 1): 0.165 + 0.04 * m for m in range(2, 7)})
    )
    months = [2, 3, 4, 5, 6]
    first_dry = next(m for m in months if demo_climate.month(m).water_balance_mm < 0)

    carryover, driest, source = soil_carryover(months, demo_climate, soil)

    assert carryover == soil.readily_available_mm[first_dry]
    assert driest == soil.driest_year_mm[first_dry]
    assert "SMAP" in source
    assert soil_carryover(months, demo_climate, None)[0] == SAFRINHA_SOIL_CARRYOVER_MM


def test_a_drier_soil_leaves_less_water_for_the_safrinha(
    demo_climate: ClimateSummary, demo_vegetation
) -> None:
    def safrinha(rootzone: float):
        soil = summarize_soil(
            _series({date(2020, m, 1): rootzone for m in range(2, 7)})
        )
        result = compare(
            RotationSystem(verao="soja", safrinha="milho_safrinha"),
            demo_climate,
            demo_vegetation,
            Priorities(),
            Constraints(),
            soil=soil,
        )
        return result.current.water[1], result.current.scores["agua"]

    (dry, dry_score), (wet, wet_score) = safrinha(WILTING), safrinha(0.40)

    assert dry.soil_carryover_mm == 0
    assert wet.available_mm - dry.available_mm == wet.soil_carryover_mm
    assert dry_score <= wet_score
