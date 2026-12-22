import copy
import re

import pytest

from field_shift.agents.prompts import DISCLAIMER
from field_shift.analysis import analyze_field
from field_shift.form import form_profile
from field_shift.report import render
from tests.test_form import FORM

TEMPLATE_NUMBERS = {0.0, 0.1, 0.45, 1.0, 10.0, 28.0, 30.0, 50.0, 250.0}
"""Numbers the template itself writes: scales, grid sizes and pixel sizes."""


@pytest.fixture
async def analysis(replay_settings) -> dict:
    return await analyze_field(form_profile(FORM), replay_settings)


def _numbers(value) -> list[float]:
    """Every number in the analysis, including those inside its sentences."""
    if isinstance(value, bool) or value is None:
        return []
    if isinstance(value, int | float):
        return [float(value)]
    if isinstance(value, str):
        return [float(n) for n in re.findall(r"\d+(?:\.\d+)?", value)]
    items = value.values() if isinstance(value, dict) else value
    found = [n for item in items for n in _numbers(item)]
    if isinstance(value, dict):
        found += [float(k) for k in value if k.isdigit()]
    return found


def _shown(report: str) -> list[tuple[float, int]]:
    """Each number of the report (Brazilian format), with its decimals."""
    shown = []
    for token in re.findall(r"\d{1,3}(?:\.\d{3})+(?:,\d+)?|\d+(?:,\d+)?", report):
        whole, _, decimals = token.replace(".", "").partition(",")
        shown.append((float(f"{whole}.{decimals or 0}"), len(decimals)))
    return shown


def _sentences(value) -> list[str]:
    """The analysis's own sentences, which the report copies as they are."""
    if isinstance(value, str):
        return [value] if len(value) > 15 else []
    if isinstance(value, dict | list):
        items = value.values() if isinstance(value, dict) else value
        return [s for item in items for s in _sentences(item)]
    return []


async def test_every_number_of_the_report_is_in_the_analysis(analysis) -> None:
    """The check the reviewer makes in the conversation, on the template's text."""
    report = render(analysis)
    for sentence in sorted(_sentences(analysis), key=len, reverse=True):
        report = report.replace(sentence, "")
    known = {abs(n) for n in _numbers(analysis)}
    known |= {n * 100 for n in known}  # shares shown as percentages

    invented = [
        value
        for value, digits in _shown(report)
        if value not in TEMPLATE_NUMBERS
        and not any(round(k, digits) == value for k in known)
    ]

    assert invented == []


async def test_the_report_has_the_sections_the_strategist_writes(analysis) -> None:
    report = render(analysis)
    comparison = analysis["comparacao"]

    for title in (
        "## Como entendemos seu pedido",
        "## O que os dados da NASA mostram sobre o talhão",
        "## Plano de dois anos",
        "## Tabela-resumo",
        "## Lacunas de informação",
    ):
        assert title in report
    for rotation in (comparison["current"], *comparison["alternatives"]):
        section = report.split(f": {rotation['label']}\n", 1)[1].split("\n### ", 1)[0]
        for heading in (
            "Por que foi sugerida",
            "Evidência",
            "Benefícios",
            "Riscos e o que validar no campo",
        ):
            assert f"**{heading}**" in section
    assert report.rstrip().endswith(f"> {DISCLAIMER}")
    assert "R$ 2.309/ha abaixo da rotação atual" in report  # a loss, said as one
    assert "renda 0,51 abaixo da rotação atual" in report


async def test_what_the_analysis_lacks_the_report_does_not_mention(analysis) -> None:
    lean = copy.deepcopy(analysis)
    lean["solo"] = lean["agua_subterranea"] = None
    lean["comparacao"]["two_year_plans"] = []
    for rotation in (
        lean["comparacao"]["current"],
        *lean["comparacao"]["alternatives"],
    ):
        del rotation["scores"]["renda"]

    report = render(lean)

    assert "SMAP" not in report and "GRACE" not in report
    assert "Plano de dois anos" not in report
    assert "A renda não foi avaliada" in report
    assert "| Renda |" not in report


async def test_lab_results_patches_and_a_calendar_warning_are_shown(analysis) -> None:
    rich = copy.deepcopy(analysis)
    rich["perfil"]["nematodes"] = [
        {"species": "heterodera_glycines", "soil_per_200cm3": 120}
    ]
    rich["perfil"]["soil_test"] = {"clay_pct": 42, "base_saturation_pct": 38}
    rich["aviso_calendario"] = "O catálogo usa o calendário do Cerrado."
    rich["manchas"] = {
        "year": 2024,
        "pixels": 2600,
        "clear_scenes": 14,
        "green_months": [1, 2],
        "field_ndvi": 0.82,
        "weak_pixels": 310,
        "weak_ha": 27.9,
        "weak_share": 0.12,
        "weak_ndvi": 0.61,
        "weak_where": "no canto nordeste",
        "weak_clustered_share": 0.7,
    }

    report = render(rich)
    request = report.split("## O que os dados")[0]

    assert "nematoide de cisto (Heterodera glycines): 120 por 200 cm³" in request
    assert "argila 42,0%, V 38,0%" in request
    assert "> **Atenção:** O catálogo usa o calendário do Cerrado." in request
    assert "27,9 ha (12%) ficaram menos verdes" in report
    assert "no canto nordeste, e formam uma mancha contínua" in report
