import pytest

from swath.domain.crops import load_catalog
from swath.domain.economics import (
    MAX_PANEL_KM,
    PRICE_GROUP,
    FarmerPrice,
    crop_economics,
    in_brazil,
    load_estimate_sources,
    load_estimates,
    load_municipal,
    load_table,
    local_factor,
    state_of,
)

LUCAS = (-13.05, -55.91)


def test_every_cost_panel_is_located_and_every_market_crop_is_priced():
    table = load_table()
    for crop, sheets in table["costs"].items():
        assert crop in load_catalog()
        for panel, sheet in sheets.items():
            assert panel in table["panels"], (crop, panel)
            assert sheet["yield_kg_ha"] > 0 and sheet["variable_cost_r_ha"] > 0
    for crop in PRICE_GROUP:
        assert {"MT", "GO"} <= table["prices"][crop].keys(), crop


def test_every_catalog_crop_has_a_cost_from_conab_or_an_estimate():
    table, estimates = load_table(), load_estimates()
    missing = [
        c for c in load_catalog() if not table["costs"].get(c) and c not in estimates
    ]
    assert missing == []
    assert not set(estimates) & {c for c, s in table["costs"].items() if s}


def test_estimate_refs_point_to_known_sources_and_pages():
    sources = load_estimate_sources()
    for cid, spec in load_estimates().items():
        refs_by_field = spec.get("refs", {})
        assert refs_by_field.get("variable_cost_r_ha"), cid
        if "yield_kg_ha" in spec:
            assert refs_by_field.get("yield_kg_ha"), cid
        for field, refs in refs_by_field.items():
            assert field in spec, field
            for ref in refs:
                assert ref["source"] in sources
                assert ref.get("page", 0) >= 1 or ref.get("sheet") or ref.get("web")
                assert ref["note"]


def test_a_sourced_estimate_names_its_source_and_stops_being_an_estimate():
    economics = crop_economics(*LUCAS)

    sesame, cowpea = economics["gergelim"], economics["feijao_caupi"]
    assert sesame.cost_source.startswith("Embrapa Amazônia Oriental")
    assert not sesame.estimate
    # A cost brought to 2026 by a project computation stays an estimate, and
    # says what it was computed from.
    assert cowpea.cost_source.startswith("estimativa do projeto a partir de CONAB")
    assert cowpea.estimate
    assert economics["milheto"].cost_source.startswith(
        "estimativa do projeto a partir de Pesquisa Agropecuária Tropical"
    )
    assert economics["milheto"].estimate
    assert economics["braquiaria"].cost_source.startswith("Agrarian Academy")
    assert not economics["braquiaria"].estimate


def test_a_field_in_mato_grosso_uses_the_nearest_panel_and_local_prices():
    economics = crop_economics(*LUCAS)

    soy = economics["soja"]
    assert soy.cost_source.startswith("CONAB, painel Sorriso-MT")
    weekly = load_table()["weekly_prices"]["soja"]["MT"]
    place, factor = local_factor(LUCAS, "MT", "soja")
    assert place == "Lucas do Rio Verde-MT"
    assert soy.price_source.startswith(
        "CONAB, preço recebido pelo produtor em MT, média de 52 semanas"
    )
    assert "ajustado a Lucas do Rio Verde-MT pelo IBGE PAM" in soy.price_source
    assert soy.price_r_kg == pytest.approx(weekly["r_per_kg"] * factor, abs=1e-4)
    assert soy.margin_low_r_ha < soy.margin_r_ha < soy.margin_high_r_ha
    # CONAB does not quote sunflower, and Lucas grows too little of it for a
    # municipal price: it stays the state's IBGE price.
    assert local_factor(LUCAS, "MT", "girassol") is None
    assert economics["girassol"].price_source == (
        f"IBGE, preço médio recebido em MT em {load_table()['price_year']}"
    )
    assert economics["girassol"].margin_low_r_ha is None
    assert soy.margin_r_ha == pytest.approx(
        soy.revenue_r_ha - soy.variable_cost_r_ha, abs=1
    )
    assert economics["crotalaria"].revenue_r_ha == 0
    assert economics["crotalaria"].estimate


def test_the_farmers_price_replaces_the_reference():
    reference = crop_economics(*LUCAS)
    own = crop_economics(
        *LUCAS,
        [
            FarmerPrice(crop="soja", price_r=150, unit="saca de 60 kg"),
            FarmerPrice(crop="milho_safrinha", price_r=60, unit="saca de 60 kg"),
        ],
    )

    assert own["soja"].price_r_kg == pytest.approx(2.5)
    assert own["soja"].price_source == "produtor, R$ 150,00/saca de 60 kg"
    assert own["soja"].margin_r_ha > reference["soja"].margin_r_ha
    # One corn price is both corn crops' price.
    assert own["milho_verao"].price_r_kg == pytest.approx(1.0)
    assert own["sorgo"].price_source == reference["sorgo"].price_source


def test_cotton_priced_per_arroba_uses_the_conab_lint_yield():
    sheet = load_table()["costs"]["algodao_2a"]["sorriso_mt"]

    cotton = crop_economics(
        *LUCAS, [FarmerPrice(crop="algodao_2a", price_r=120, unit="arroba de pluma")]
    )["algodao_2a"]

    assert cotton.yield_kg_ha == sheet["yield_kg_ha"]
    assert cotton.revenue_r_ha == round(sheet["yield_kg_ha"] / 15 * 120)


def test_a_field_far_from_every_panel_has_no_margin():
    assert crop_economics(40.0, -100.0) == {}


def test_a_field_abroad_has_no_margin_even_near_a_panel():
    # Bolivia, 360 km from Campo Novo do Parecis; Pedro Juan Caballero, across
    # the street from Ponta Porã, which keeps its margin.
    assert crop_economics(-17.5, -61.0) == {}
    assert crop_economics(-22.547, -55.74) == {}
    assert crop_economics(-22.5296, -55.7203)


def test_outline_puts_twin_border_towns_on_their_side():
    assert in_brazil(-30.8908, -55.5328)  # Santana do Livramento
    assert not in_brazil(-30.9053, -55.5508)  # Rivera
    assert in_brazil(-25.5163, -54.5854)  # Foz do Iguaçu
    assert not in_brazil(-25.5097, -54.6111)  # Ciudad del Este


def test_price_is_the_field_states_not_the_nearest_panels():
    # Vilhena-RO: the nearest panel is Campo Novo do Parecis-MT.
    soy = crop_economics(-12.74, -60.15)["soja"]
    assert " em RO," in soy.price_source
    assert state_of(-18.39, -52.55) == "GO"  # Chapadão do Céu
    assert state_of(-18.79, -52.62) == "MS"  # Chapadão do Sul


def test_a_state_without_a_quote_borrows_the_panels_and_says_so():
    # IBGE has no sesame price in Roraima: the nearest panel is in Pará.
    sesame = crop_economics(2.82, -60.67)["gergelim"]
    year = load_table()["price_year"]
    assert sesame.price_source.endswith(f"em PA em {year}; sem cotação em RR")


def test_a_crop_whose_nearest_panel_is_too_far_has_no_margin():
    roraima = crop_economics(2.82, -60.67)  # soy's nearest panel: 1.814 km
    assert "soja" not in roraima
    assert all(
        e.panel_km is None or e.panel_km <= MAX_PANEL_KM for e in roraima.values()
    )


def test_cotton_from_conab_is_lint_against_the_lint_yield():
    table = load_table()
    sheet = table["costs"]["algodao_1a"]["sorriso_mt"]
    _, factor = local_factor(LUCAS, "MT", "algodao")
    lint = table["weekly_prices"]["algodao_1a"]["MT"]["r_per_kg"] * factor

    cotton = crop_economics(*LUCAS)["algodao_1a"]

    assert cotton.yield_kg_ha == sheet["yield_kg_ha"]
    assert cotton.revenue_r_ha == round(sheet["yield_kg_ha"] * lint)
    assert "/@ de pluma" in cotton.price_source


def test_a_crop_ibge_prices_only_takes_the_municipal_price():
    sorriso = (-12.55, -55.71)
    place, factor = local_factor(sorriso, "MT", "gergelim")
    state = load_table()["prices"]["gergelim"]["MT"]["r_per_kg"]

    sesame = crop_economics(*sorriso)["gergelim"]

    assert place == "Sorriso-MT"
    assert sesame.price_source == (
        f"IBGE, preço médio recebido em Sorriso-MT em {load_municipal()['year']}"
    )
    assert sesame.price_r_kg == pytest.approx(state * factor, abs=1e-4)


def test_no_municipal_price_far_from_every_centroid_or_across_a_state_line():
    assert local_factor((-11.5, -53.5), "MT", "soja") is None  # Xingu park
    assert local_factor(LUCAS, "GO", "soja") is None


def test_municipal_ratios_stay_near_the_state_price():
    table = load_municipal()
    factors = [
        f for m in table["municipalities"].values() for f in m["factors"].values()
    ]
    assert len(factors) > 1000
    assert all(0.7 <= f <= 1.3 for f in factors)
