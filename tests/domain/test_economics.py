import pytest

from field_shift.domain.crops import load_catalog
from field_shift.domain.economics import (
    PRICE_GROUP,
    FarmerPrice,
    crop_economics,
    load_estimates,
    load_table,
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


def test_a_field_in_mato_grosso_uses_the_nearest_panel_and_state_prices():
    economics = crop_economics(*LUCAS)

    soy = economics["soja"]
    assert soy.cost_source.startswith("CONAB, painel Sorriso-MT")
    weekly = load_table()["weekly_prices"]["soja"]["MT"]
    assert soy.price_source.startswith(
        "CONAB, preço recebido pelo produtor em MT, média de 52 semanas"
    )
    assert soy.price_r_kg == weekly["r_per_kg"]
    assert soy.margin_low_r_ha < soy.margin_r_ha < soy.margin_high_r_ha
    # CONAB does not quote sunflower: its price stays the IBGE one.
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
    assert own["soja"].price_source == "produtor, R$ 150.00/saca de 60 kg"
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


def test_cotton_from_conab_is_lint_against_the_lint_yield():
    table = load_table()
    sheet = table["costs"]["algodao_1a"]["sorriso_mt"]
    lint = table["weekly_prices"]["algodao_1a"]["MT"]["r_per_kg"]

    cotton = crop_economics(*LUCAS)["algodao_1a"]

    assert cotton.yield_kg_ha == sheet["yield_kg_ha"]
    assert cotton.revenue_r_ha == round(sheet["yield_kg_ha"] * lint)
    assert "/@ de pluma" in cotton.price_source
