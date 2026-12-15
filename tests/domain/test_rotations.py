from datetime import date

import pytest

from field_shift.domain.rotations import (
    Constraints,
    Priorities,
    RotationSystem,
    compare,
    conflict,
    looks_like_cropland,
)
from field_shift.domain.vegetation import VegetationSummary

CURRENT = RotationSystem(verao="soja", safrinha="milho_safrinha")


@pytest.mark.parametrize(
    ("system", "feasible"),
    [
        (CURRENT, True),
        (RotationSystem(verao="soja", safrinha="algodao_2a"), True),
        (RotationSystem(verao="algodao_1a", safrinha="milho_safrinha"), False),
        (RotationSystem(verao="algodao_1a", entressafra="braquiaria"), False),
        (
            RotationSystem(verao="soja", safrinha="gergelim", entressafra="braquiaria"),
            False,
        ),
        (
            RotationSystem(verao="soja", safrinha="sorgo", entressafra="braquiaria"),
            True,
        ),
        (RotationSystem(verao="milho_safrinha"), False),
    ],
)
def test_calendar_and_consortium_rules(system: RotationSystem, feasible: bool) -> None:
    assert (conflict(system) is None) is feasible


async def test_compare_returns_three_distinct_second_crops(
    demo_climate, demo_vegetation
) -> None:
    result = compare(
        CURRENT, demo_climate, demo_vegetation, Priorities(), Constraints()
    )

    seconds = [a.system.safrinha for a in result.alternatives]
    assert len(result.alternatives) == 3
    assert len(set(seconds)) == 3
    assert "milho_safrinha" not in seconds
    assert all(0 <= a.total <= 1 for a in [result.current, *result.alternatives])


async def test_the_recorded_ndvi_confirms_the_declared_soy_corn_calendar(
    demo_climate, demo_vegetation
) -> None:
    result = compare(
        CURRENT, demo_climate, demo_vegetation, Priorities(), Constraints()
    )

    assert looks_like_cropland(demo_vegetation)
    assert not [r for r in result.current.risks if "não bate" in r]
    assert result.current.bare_months == [7, 8, 9]


async def test_priorities_change_the_ranking(demo_climate, demo_vegetation) -> None:
    income = compare(
        CURRENT,
        demo_climate,
        demo_vegetation,
        Priorities(agua=0, solo=0, nitrogenio=0, pragas=0, renda=1),
        Constraints(),
    )
    soil = compare(
        CURRENT,
        demo_climate,
        demo_vegetation,
        Priorities(agua=0, solo=1, nitrogenio=0, pragas=1, renda=0),
        Constraints(),
    )

    assert income.alternatives[0].system != soil.alternatives[0].system
    assert (
        income.alternatives[0].scores["renda"] >= soil.alternatives[0].scores["renda"]
    )


async def test_excluded_crops_never_come_back(demo_climate, demo_vegetation) -> None:
    result = compare(
        CURRENT,
        demo_climate,
        demo_vegetation,
        Priorities(),
        Constraints(excluded_crops=["crotalaria", "algodao_2a"]),
    )

    used = {c for a in result.alternatives for c in a.system.crop_ids()}
    assert not used & {"crotalaria", "algodao_2a"}


async def test_a_pixel_that_never_browns_is_reported_as_a_data_gap(
    demo_climate,
) -> None:
    forest = VegetationSummary(
        first_date=date(2022, 1, 1),
        last_date=date(2024, 12, 31),
        observations=69,
        monthly_ndvi=dict.fromkeys(range(1, 13), 0.8),
        low_cover_months=[],
        peak_month=1,
    )

    result = compare(CURRENT, demo_climate, forest, Priorities(), Constraints())

    assert any("pixel" in gap for gap in result.data_gaps)
    assert not [r for r in result.current.risks if "NDVI" in r]


def test_an_impossible_current_rotation_is_rejected(demo_climate) -> None:
    with pytest.raises(ValueError, match="inválida"):
        compare(
            RotationSystem(verao="algodao_1a", safrinha="milho_safrinha"),
            demo_climate,
            None,
            Priorities(),
            Constraints(),
        )
