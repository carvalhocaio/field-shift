from field_shift.domain.catalog_sources import DOC, coverage, report
from field_shift.domain.crops import SOURCED_FIELDS, load_catalog, load_sources


def test_every_ref_points_to_a_registered_source_and_a_scored_field():
    sources = load_sources()
    for crop in load_catalog().values():
        for field, refs in crop.refs.items():
            assert field in SOURCED_FIELDS, (crop.id, field)
            assert refs, (crop.id, field)
            for ref in refs:
                assert ref.source in sources, (crop.id, field, ref.source)
                assert ref.web or ref.page >= 1


def test_every_registered_source_is_cited():
    cited = {
        ref.source
        for crop in load_catalog().values()
        for refs in crop.refs.values()
        for ref in refs
    }
    assert cited == set(load_sources())


def test_nematode_hosts_of_soy_and_crotalaria_are_sourced():
    catalog = load_catalog()
    for field in ("nematode_host", "heterodera_host"):
        assert catalog["soja"].refs.get(field)
    for field in ("nematode_host", "meloidogyne_host"):
        assert catalog["crotalaria"].refs.get(field)


def test_coverage_counts_only_scored_fields():
    sourced, total = coverage()
    assert total == len(load_catalog()) * len(SOURCED_FIELDS)
    assert 0 < sourced < total


def test_committed_report_matches_the_catalog():
    assert DOC.read_text(encoding="utf-8") == report(), (
        "docs/catalogo-fontes.md is stale: run make catalogo-fontes"
    )


def test_a_ref_has_either_a_pdf_page_or_a_web_page():
    import pytest
    from pydantic import ValidationError

    from field_shift.domain.crops import Ref

    base = {"source": "s", "stance": "apoia", "note": "n"}
    assert Ref(**base, page=3).where == "p. 3 do PDF"
    assert Ref(**base, web=True).where == "texto da página"
    for bad in ({}, {"page": 3, "web": True}):
        with pytest.raises(ValidationError):
            Ref(**base, **bad)
