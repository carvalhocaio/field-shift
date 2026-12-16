"""Which catalog values come from a publication and which are project estimates.

Run `python -m field_shift.domain.catalog_sources` (or `make catalogo-fontes`)
to rewrite docs/catalogo-fontes.md after changing crops.yaml.
"""

import sys
from pathlib import Path

from field_shift.domain.crops import SOURCED_FIELDS, load_catalog, load_sources

FIELD_NAMES = {
    "water_need_mm": "Água no ciclo (mm)",
    "n_supply": "N deixado",
    "n_demand": "N exigido",
    "residue_t_ha": "Palha (t/ha)",
    "heat_sensitivity": "Sensível a calor",
    "frost_sensitivity": "Sensível a geada",
    "drought_tolerance": "Tolera seca",
    "income": "Renda",
    "forage": "Forragem",
    "nematode_host": "Pratylenchus",
    "heterodera_host": "Cisto (Heterodera)",
    "meloidogyne_host": "Galhas (Meloidogyne)",
}

DOC = Path(__file__).resolve().parents[3] / "docs" / "catalogo-fontes.md"


def _fmt(value: float) -> str:
    return f"{value:g}".replace(".", ",")


def coverage() -> tuple[int, int]:
    """(sourced values, total values) over the fields that score a rotation."""
    crops = load_catalog().values()
    sourced = sum(1 for c in crops for f in SOURCED_FIELDS if c.refs.get(f))
    return sourced, len(crops) * len(SOURCED_FIELDS)


def report() -> str:
    crops = list(load_catalog().values())
    sources = load_sources()
    sourced, total = coverage()
    lines = [
        "# Catálogo de culturas: fontes de cada valor",
        "",
        "Gerado por `make catalogo-fontes` a partir de "
        "`src/field_shift/domain/crops.yaml`. Não edite à mão.",
        "",
        f"{sourced} de {total} valores têm fonte publicada. Os demais são "
        "**estimativas do projeto**: plausíveis para o Cerrado, mas sem revisão "
        "de agrônomo. A fonte confirma a direção e a ordem de grandeza; o número "
        "de 0 a 1 é uma escala do projeto, não um dado do artigo.",
        "",
        "## Cobertura",
        "",
        "`F` = valor com fonte, `F*` = a fonte diverge e a nota explica por que o "
        "valor foi mantido, `est.` = estimativa do projeto.",
        "",
        "| Valor | " + " | ".join(c.id for c in crops) + " |",
        "|---|" + "---|" * len(crops),
    ]
    for field in SOURCED_FIELDS:
        cells = []
        for crop in crops:
            refs = crop.refs.get(field, [])
            mark = "est."
            if refs:
                mark = "F*" if any(r.stance == "diverge" for r in refs) else "F"
            cells.append(f"{_fmt(getattr(crop, field))} {mark}")
        lines.append(f"| {FIELD_NAMES[field]} | " + " | ".join(cells) + " |")

    lines += ["", "## O que cada fonte sustenta", ""]
    for crop in crops:
        if not crop.refs:
            continue
        lines += [f"### {crop.name} (`{crop.id}`)", ""]
        for field in SOURCED_FIELDS:
            for ref in crop.refs.get(field, []):
                flag = " **(diverge)**" if ref.stance == "diverge" else ""
                lines.append(
                    f"- {FIELD_NAMES[field]} = {_fmt(getattr(crop, field))}{flag}: "
                    f"{ref.note} [{ref.source}, p. {ref.page} do PDF]"
                )
        lines.append("")

    lines += ["## Referências", ""]
    for source in sources.values():
        lines.append(f"- `{source.id}`: {source.citation} <{source.url}>")
    return "\n".join(lines) + "\n"


def main(argv: list[str] | None = None) -> None:
    argv = sys.argv[1:] if argv is None else argv
    out = Path(argv[0]) if argv else DOC
    out.write_text(report(), encoding="utf-8")
    sourced, total = coverage()
    print(f"{out}: {sourced} de {total} valores com fonte")


if __name__ == "__main__":
    main()
