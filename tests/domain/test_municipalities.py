from swath.domain.municipalities import municipality_count, search_municipalities


def test_municipality_search_is_accent_insensitive_and_prefix_first() -> None:
    assert municipality_count() > 1000

    # Accent-insensitive match
    san = search_municipalities("sao jose do rio claro")
    assert any(item["uf"] == "MT" for item in san)

    # Prefix match comes first
    lucas = search_municipalities("lucas", limit=5)
    assert len(lucas) <= 5
    assert lucas[0]["nome"].startswith("Lucas")

    # Empty or non-positive limit returns []
    assert search_municipalities("   ") == []
    assert search_municipalities("Lucas", limit=0) == []
