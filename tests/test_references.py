import re
from html.parser import HTMLParser

from field_shift.domain import climate
from field_shift.domain import rotations as rot
from field_shift.domain.catalog_sources import coverage
from field_shift.domain.crops import SOURCED_FIELDS, load_catalog, load_sources
from field_shift.domain.economics import load_estimate_sources
from field_shift.references import num, page, pct


class _Checker(HTMLParser):
    """Collects ids and in-page links, and fails on unbalanced tags."""

    VOID = frozenset({"meta", "br", "img", "link", "input", "hr"})

    def __init__(self) -> None:
        super().__init__()
        self.stack: list[str] = []
        self.ids: set[str] = set()
        self.anchors: list[str] = []

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        values = dict(attrs)
        if values.get("id"):
            self.ids.add(values["id"])
        href = values.get("href") or ""
        if href.startswith("#"):
            self.anchors.append(href[1:])
        if tag not in self.VOID:
            self.stack.append(tag)

    def handle_endtag(self, tag: str) -> None:
        assert self.stack and self.stack[-1] == tag, f"</{tag}> fecha {self.stack[-1:]}"
        self.stack.pop()


def _text(html: str) -> str:
    return re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", html))


def test_numbers_are_written_as_a_brazilian_reader_writes_them() -> None:
    assert (num(1400.0), num(0.35), num(3226), num(2.5)) == (
        "1.400",
        "0,35",
        "3.226",
        "2,5",
    )
    assert (pct(0.3), pct(0.95)) == ("30%", "95%")


def test_the_page_is_well_formed_and_every_link_lands() -> None:
    checker = _Checker()
    checker.feed(page())
    checker.close()

    assert checker.stack == []
    assert set(checker.anchors) <= checker.ids


def test_every_catalog_value_and_source_is_on_the_page() -> None:
    html = page()
    text = _text(html)
    sourced, total = coverage()

    assert f"{sourced} de {total}" in text
    for crop in load_catalog().values():
        assert f'id="cultura-{crop.id}"' in html
        for field in SOURCED_FIELDS:
            for ref in crop.refs.get(field, []):
                assert f'href="#ref-{ref.source}"' in html
    for source in load_sources().values():
        assert f'id="ref-{source.id}"' in html
    assert 'id="ref-conab_custos"' in html and 'id="ref-ibge_pam_municipios"' in html
    for key in load_estimate_sources():
        assert f'id="ref-{key}"' in html and f'href="#ref-{key}"' in html
    for crop in load_catalog().values():
        for caveat in crop.host_caveats.values():
            assert caveat in text


def test_the_rules_show_the_numbers_the_score_uses() -> None:
    text = _text(page())

    assert f"máxima de {num(climate.HEAT_STRESS_C)} °C" in text
    assert f"{pct(rot.EFFECTIVE_RAIN)} da chuva" in text
    assert f"{pct(rot.WATER_FIT_WEIGHT)} vem da cultura com a pior razão" in text
    assert f"a partir de {num(rot.YEAR_WATER_MM)} mm" in text
    assert f"a partir de {num(rot.FULL_STRAW_T_HA)} t/ha" in text
    assert f"hospedeira de {num(rot.FALLOW_NEMATODE_HOST)}" in text
    assert f"pesa {pct(rot.BEST_BREAK_WEIGHT)}" in text
