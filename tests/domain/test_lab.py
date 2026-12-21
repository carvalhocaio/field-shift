from field_shift.domain.economics import crop_economics
from field_shift.domain.lab import Nematode, NematodeCount, SoilTest
from field_shift.domain.rotations import (
    Constraints,
    Priorities,
    RotationSystem,
    compare,
)
from field_shift.domain.soil import SoilWater
from tests.conftest import DEMO_LAT, DEMO_LON

CURRENT = RotationSystem(verao="soja", safrinha="milho_safrinha")
CYST = [NematodeCount(species=Nematode.HETERODERA, soil_per_200cm3=120)]
SMAP = SoilWater(
    first_year=2016,
    last_year=2024,
    wilting_point_m3_m3=0.165,
    readily_available_mm=dict.fromkeys(range(1, 13), 90.0),
    driest_year_mm=dict.fromkeys(range(1, 13), 60.0),
)


async def test_the_lab_species_decides_which_break_crop_feeds_the_nematode(
    demo_climate, demo_vegetation
) -> None:
    """Corn multiplies the root-lesion nematode but not the cyst nematode,
    which multiplies on the summer soybean itself."""
    default = compare(
        CURRENT, demo_climate, demo_vegetation, Priorities(), Constraints()
    ).current
    cyst = compare(
        CURRENT,
        demo_climate,
        demo_vegetation,
        Priorities(),
        Constraints(),
        nematodes=CYST,
        economics=crop_economics(DEMO_LAT, DEMO_LON),
    )

    assert any("cisto (Heterodera glycines) 0.0" in e for e in cyst.current.evidence)
    assert any("cultivar resistente" in r for r in cyst.common_risks)
    corn_summer = RotationSystem(verao="milho_verao", safrinha="crotalaria")
    no_soy = compare(
        corn_summer,
        demo_climate,
        demo_vegetation,
        Priorities(),
        Constraints(),
        nematodes=CYST,
    ).current
    assert no_soy.scores["pragas"] > cyst.current.scores["pragas"] + 0.3
    assert cyst.current.scores["pragas"] < default.scores["pragas"]


async def test_a_confirmed_nematode_is_a_risk_even_if_not_a_priority(
    demo_climate, demo_vegetation
) -> None:
    root_knot = [NematodeCount(species=Nematode.MELOIDOGYNE, roots_per_10g=800)]

    cowpea = compare(
        RotationSystem(verao="soja", safrinha="feijao_caupi"),
        demo_climate,
        demo_vegetation,
        Priorities(pragas=0.0),
        Constraints(),
        nematodes=root_knot,
    ).current

    assert any("O laudo confirma nematoide de galhas" in r for r in cowpea.risks)


async def test_with_cyst_in_the_report_the_crotalaria_species_matters(
    demo_climate, demo_vegetation
) -> None:
    """C. ochroleuca hosts the cyst nematode and C. spectabilis does not, so the
    report names the species only when the lab confirms that nematode."""
    crotalaria = RotationSystem(verao="milho_verao", safrinha="crotalaria")

    def risks(nematodes: list[NematodeCount]) -> list[str]:
        return compare(
            crotalaria,
            demo_climate,
            demo_vegetation,
            Priorities(),
            Constraints(),
            nematodes=nematodes,
        ).current.risks

    assert any("não C. ochroleuca" in r for r in risks(CYST))
    assert not any("não C. ochroleuca" in r for r in risks([]))


async def test_missing_reports_and_unscored_species_are_data_gaps(
    demo_climate, demo_vegetation
) -> None:
    none = compare(CURRENT, demo_climate, demo_vegetation, Priorities(), Constraints())
    reniform = compare(
        CURRENT,
        demo_climate,
        demo_vegetation,
        Priorities(),
        Constraints(),
        nematodes=[NematodeCount(species=Nematode.ROTYLENCHULUS)],
        soil_test=SoilTest(clay_pct=40),
    )

    assert any("Sem laudo nematológico" in g for g in none.data_gaps)
    assert any("Sem análise de solo" in g for g in none.data_gaps)
    assert any("reniforme" in g and "não pontua" in g for g in reniform.data_gaps)
    assert not any("Sem laudo" in g or "Sem análise" in g for g in reniform.data_gaps)


async def test_a_sandy_lab_result_flags_a_clayey_smap_soil(
    demo_climate, demo_vegetation
) -> None:
    def gaps(clay: float) -> list[str]:
        return compare(
            CURRENT,
            demo_climate,
            demo_vegetation,
            Priorities(),
            Constraints(),
            soil=SMAP,
            soil_test=SoilTest(clay_pct=clay),
        ).data_gaps

    assert any("textura arenosa (10% de argila)" in g for g in gaps(10))
    assert not any("ponto de murcha" in g for g in gaps(40))


async def test_low_base_saturation_is_stated_once_for_the_field(
    demo_climate, demo_vegetation
) -> None:
    result = compare(
        CURRENT,
        demo_climate,
        demo_vegetation,
        Priorities(),
        Constraints(),
        soil_test=SoilTest(base_saturation_pct=38),
    )

    assert any("V%) de 38%" in r for r in result.common_risks)
    assert not any("V%" in r for r in result.current.risks)


async def test_a_risk_names_only_the_species_the_break_crop_feeds(
    demo_climate, demo_vegetation
) -> None:
    both = [
        *CYST,
        NematodeCount(species=Nematode.PRATYLENCHUS, roots_per_10g=450),
    ]

    current = compare(
        CURRENT,
        demo_climate,
        demo_vegetation,
        Priorities(),
        Constraints(),
        nematodes=both,
    ).current

    laudo = [r for r in current.risks if r.startswith("O laudo confirma")]
    assert len(laudo) == 1
    assert "lesões" in laudo[0]
    assert "cisto" not in laudo[0]
