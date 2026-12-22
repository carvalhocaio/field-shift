from datetime import date

import pytest

from field_shift.domain.crops import load_catalog
from field_shift.domain.economics import crop_economics
from field_shift.domain.lab import Nematode, NematodeCount
from field_shift.domain.rotations import (
    BEST_BREAK_WEIGHT,
    Constraints,
    Priorities,
    RotationAssessment,
    RotationSystem,
    assess,
    best_two_year_plans,
    compare,
    conflict,
    income_gaps,
    looks_like_cropland,
)
from field_shift.domain.vegetation import VegetationSummary
from tests.conftest import DEMO_LAT, DEMO_LON

CURRENT = RotationSystem(verao="soja", safrinha="milho_safrinha")
ECONOMICS = crop_economics(DEMO_LAT, DEMO_LON)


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
        economics=ECONOMICS,
    )
    soil = compare(
        CURRENT,
        demo_climate,
        demo_vegetation,
        Priorities(agua=0, solo=1, nitrogenio=0, pragas=1, renda=0),
        Constraints(),
        economics=ECONOMICS,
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


async def test_a_nematode_host_in_the_break_lowers_the_pest_score(
    demo_climate, demo_vegetation
) -> None:
    nematodes = Priorities(pragas=1.0)
    suppressor = compare(
        RotationSystem(verao="soja", safrinha="crotalaria"),
        demo_climate,
        demo_vegetation,
        nematodes,
        Constraints(),
    ).current
    host = compare(
        RotationSystem(verao="soja", safrinha="sorgo", entressafra="braquiaria"),
        demo_climate,
        demo_vegetation,
        nematodes,
        Constraints(),
    ).current

    assert suppressor.scores["pragas"] > host.scores["pragas"] + 0.4
    assert any("Pratylenchus na entressafra" in r for r in host.risks)
    assert not any("Pratylenchus na entressafra" in r for r in suppressor.risks)


async def test_the_host_warning_needs_the_farmer_to_care_about_nematodes(
    demo_climate, demo_vegetation
) -> None:
    host = compare(
        RotationSystem(verao="soja", safrinha="sorgo", entressafra="braquiaria"),
        demo_climate,
        demo_vegetation,
        Priorities(pragas=0.1),
        Constraints(),
    ).current

    assert not any("Pratylenchus na entressafra" in r for r in host.risks)


async def test_regional_rules_are_stated_once_not_per_rotation(
    demo_climate, demo_vegetation
) -> None:
    result = compare(
        CURRENT, demo_climate, demo_vegetation, Priorities(), Constraints()
    )

    assert any("Vazio sanitário" in rule for rule in result.regional_rules)
    for assessment in [result.current, *result.alternatives]:
        assert not any("Vazio sanitário" in r for r in assessment.risks)


async def test_risks_shared_by_every_compared_rotation_are_stated_once(
    demo_climate, demo_vegetation
) -> None:
    result = compare(
        CURRENT, demo_climate, demo_vegetation, Priorities(), Constraints()
    )

    assert any("Pratylenchus brachyurus e Heterodera" in r for r in result.common_risks)
    for assessment in [result.current, *result.alternatives]:
        assert not set(assessment.risks) & set(result.common_risks)


async def test_alternatives_state_their_gains_and_losses_against_the_current(
    demo_climate, demo_vegetation
) -> None:
    result = compare(
        RotationSystem(verao="soja", safrinha="algodao_2a"),
        demo_climate,
        demo_vegetation,
        Priorities(renda=1.0),
        Constraints(),
        economics=ECONOMICS,
    )

    assert result.current.versus_current is None
    for alternative in result.alternatives:
        delta = alternative.versus_current
        assert delta is not None
        assert delta["renda"] == pytest.approx(
            alternative.scores["renda"] - result.current.scores["renda"], abs=0.011
        )
    assert any(a.versus_current["renda"] < 0 for a in result.alternatives)


async def test_a_field_smaller_than_a_modis_pixel_is_reported_as_a_data_gap(
    demo_climate, demo_vegetation
) -> None:
    small = demo_vegetation.model_copy(update={"area_ha": 2.7})

    result = compare(CURRENT, demo_climate, small, Priorities(), Constraints())

    [gap] = [g for g in result.data_gaps if "menos que um pixel" in g]
    assert "2,7 ha" in gap


async def test_a_wet_winter_puts_the_calendar_warning_first(
    demo_climate, demo_vegetation
) -> None:
    wet = demo_climate.model_copy(
        update={
            "months": [
                m.model_copy(update={"rain_mm": max(m.rain_mm, 120.0)})
                for m in demo_climate.months
            ]
        }
    )

    result = compare(CURRENT, wet, demo_vegetation, Priorities(), Constraints())

    assert "120 mm por mês" in result.data_gaps[0]
    plain = compare(CURRENT, demo_climate, demo_vegetation, Priorities(), Constraints())
    assert not any("calendário do Cerrado" in g for g in plain.data_gaps)


async def test_two_year_plans_keep_the_current_rotation_in_year_one(
    demo_climate,
) -> None:
    result = compare(CURRENT, demo_climate, None, Priorities(), Constraints())

    assert result.two_year_plans
    seconds = [p.years[1].safrinha for p in result.two_year_plans]
    assert len(set(seconds)) == len(seconds)
    for plan in result.two_year_plans:
        assert plan.years[0] == CURRENT
        assert plan.years[1] != CURRENT
        assert plan.total > result.current.total
        assert plan.versus_current["total"] == round(
            plan.total - result.current.total, 3
        )


async def test_the_better_break_year_weighs_most_in_the_pest_score(
    demo_climate,
) -> None:
    result = compare(CURRENT, demo_climate, None, Priorities(), Constraints())
    plan = result.two_year_plans[0]
    first, second = (
        assess(y, demo_climate, None, Priorities(), Constraints()) for y in plan.years
    )

    best, worst = sorted([first.scores["pragas"], second.scores["pragas"]])[::-1]
    expected = BEST_BREAK_WEIGHT * best + (1 - BEST_BREAK_WEIGHT) * worst
    mean = (first.scores["pragas"] + second.scores["pragas"]) / 2
    assert plan.scores["pragas"] == pytest.approx(expected, abs=0.01)
    assert plan.scores["pragas"] > mean
    assert plan.scores["agua"] == pytest.approx(
        (first.scores["agua"] + second.scores["agua"]) / 2, abs=0.01
    )


async def test_a_cyst_nematode_report_puts_a_non_host_summer_in_year_two(
    demo_climate,
) -> None:
    report = [NematodeCount(species=Nematode.HETERODERA, soil_per_200cm3=120)]
    result = compare(
        CURRENT,
        demo_climate,
        None,
        Priorities(pragas=0.8),
        Constraints(),
        nematodes=report,
    )

    catalog = load_catalog()
    best = result.two_year_plans[0]
    assert catalog[best.years[1].verao].heterodera_host == 0


def test_no_plan_when_nothing_beats_repeating_the_current_rotation() -> None:
    current = _fake(CURRENT, total=0.9)
    partner = _fake(RotationSystem(verao="soja", safrinha="crotalaria"), total=0.5)

    assert best_two_year_plans(current, [partner], Priorities()) == []


def _fake(system: RotationSystem, total: float) -> RotationAssessment:
    scores = dict.fromkeys(Priorities().model_dump(), total)
    return RotationAssessment(
        system=system,
        label=system.label(),
        total=total,
        scores=scores,
        viability=1.0,
        covered_months=[],
        bare_months=[],
        water=[],
        evidence=[],
        risks=[],
    )


async def test_income_is_the_share_of_the_best_margin_on_the_field(
    demo_climate,
) -> None:
    from field_shift.domain.economics import crop_economics
    from tests.conftest import DEMO_LAT, DEMO_LON

    economics = crop_economics(DEMO_LAT, DEMO_LON)
    result = compare(
        CURRENT,
        demo_climate,
        None,
        Priorities(agua=0, solo=0, nitrogenio=0, pragas=0, renda=1),
        Constraints(),
        economics=economics,
    )

    best = result.alternatives[0]
    assert best.scores["renda"] == 1.0
    assert result.current.margin_r_ha == sum(
        economics[c].margin_r_ha for c in CURRENT.crop_ids()
    )
    assert result.current.scores["renda"] == pytest.approx(
        result.current.margin_r_ha / best.margin_r_ha, abs=0.01
    )
    assert best.margin_versus_current_r_ha == (
        best.margin_r_ha - result.current.margin_r_ha
    )
    assert {e.crop for e in result.economics} >= set(CURRENT.crop_ids())
    assert any("município" in gap and "IBGE" in gap for gap in result.data_gaps)
    assert not any("índice relativo" in gap for gap in result.data_gaps)


async def test_without_margins_income_is_not_scored(demo_climate) -> None:
    """No margin, no income score: the total weighs only the other goals."""
    result = compare(CURRENT, demo_climate, None, Priorities(), Constraints())

    assert result.current.margin_r_ha is None
    assert result.economics == []
    assert "renda" not in result.current.scores
    assert any(gap.startswith("Renda não avaliada") for gap in result.data_gaps)
    others = {k: v for k, v in Priorities().model_dump().items() if k != "renda"}
    expected = sum(others[k] * v for k, v in result.current.scores.items()) / sum(
        others.values()
    )
    assert result.current.total == pytest.approx(
        expected * result.current.viability, abs=0.005
    )


async def test_a_late_rainy_season_moves_every_crop_window(
    demo_climate, demo_vegetation
) -> None:
    from field_shift.domain.rotations import occupied_months, shifted

    assert shifted([11, 12, 1], 2) == [1, 2, 3]
    season = demo_climate.rainy_season.model_copy(update={"mean_offset_days": 72})
    late = demo_climate.model_copy(update={"rainy_season": season})

    result = compare(CURRENT, late, demo_vegetation, Priorities(), Constraints())

    expected = occupied_months(CURRENT, 1)
    assert [w.months for w in result.current.water] == list(expected.values())
    assert any("atrasadas em 1 mês" in g for g in result.data_gaps)
    plain = compare(CURRENT, demo_climate, demo_vegetation, Priorities(), Constraints())
    assert not any("Janelas de plantio" in g for g in plain.data_gaps)


def test_a_field_abroad_says_why_income_is_not_scored():
    gaps = income_gaps([], priced=False, abroad=True)
    assert gaps[0].startswith("Renda não avaliada: o talhão fica fora do Brasil")


@pytest.mark.parametrize(
    ("source", "says", "never"),
    [
        ("NASA POWER (grade de ~50 km)", "vieram só do NASA POWER", "GPM IMERG diário"),
        (
            "GPM IMERG mensal (grade de 0,1°, ~10 km)",
            "a série diária do GPM IMERG não estava disponível",
            "vieram só do NASA POWER",
        ),
        (
            "GPM IMERG diário (grade de 0,1°, ~10 km)",
            "vêm do GPM IMERG diário",
            "NASA POWER",
        ),
    ],
)
def test_the_rain_gap_names_where_onset_and_dry_spells_came_from(
    demo_climate, demo_vegetation, source: str, says: str, never: str
) -> None:
    climate = demo_climate.model_copy(update={"rain_source": source})

    gaps = compare(
        CURRENT, climate, demo_vegetation, Priorities(), Constraints()
    ).data_gaps
    rain = [g for g in gaps if "veranicos" in g]

    assert len(rain) == 1
    assert says in rain[0] and "pluviômetro da fazenda" in rain[0]
    assert not any(never in g for g in gaps)
