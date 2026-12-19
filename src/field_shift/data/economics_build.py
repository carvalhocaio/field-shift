"""Builds domain/economics.yaml from CONAB cost sheets and IBGE farm prices.

Run with `make economia`. The analysis only reads the YAML, so a run of the
agent never depends on CONAB or IBGE being up.

- Cost and expected yield: the latest sheet (2024 or later) of each CONAB
  cost panel, from the historical series spreadsheets on gov.br. The CONAB
  data portal would be the natural source, but its certificate names another
  host, so it is not used.
- Price received by the farmer: the CONAB weekly series per state (Preços
  Agropecuários, "preço recebido pelo produtor"), averaged over the last 52
  weeks, with the range and the latest week. The municipal file has no recent
  producer prices, so the state is the finest level kept. IMEA's regional
  prices for Mato Grosso are not published for download.
- Fallback price, for crops CONAB does not quote (sunflower, sesame): IBGE
  Produção Agrícola Municipal (table 5457), production value divided by
  quantity, per state, for the latest year.
- Regional price: the same IBGE table per municipality, written as the ratio
  of the municipal price to the state's (domain/municipal_prices.yaml). The
  analysis applies it to the state price of the nearest municipality, so the
  CONAB weekly average keeps its recency and gains the local difference.
  Only municipalities that produced at least MIN_MUNICIPAL_T of the crop are
  kept: a price from a few tonnes is noise. A ratio more than MAX_FACTOR_GAP
  away from 1 is dropped as a data error.
- Panel location: IBGE centroid of the panel's municipality.
"""

import csv
import io
import re
import unicodedata
from datetime import date, datetime, timedelta
from pathlib import Path
from statistics import fmean
from typing import Any

import httpx
import yaml

DOMAIN = Path(__file__).resolve().parents[1] / "domain"
OUTPUT = DOMAIN / "economics.yaml"
MUNICIPAL_OUTPUT = DOMAIN / "municipal_prices.yaml"
MIN_MUNICIPAL_T = 500.0
MAX_FACTOR_GAP = 0.3
"""A municipal price more than 30% off its state's is taken for a data error."""

CONAB = (
    "https://www.gov.br/conab/pt-br/atuacao/informacoes-agropecuarias/"
    "custos-de-producao/arquivos-custo-de-producao/agricolas/"
)
SHEETS = {
    "soja": "serie-historica-custos-soja-1997-a-2026.xls",
    "milho_verao": "milho/milho_1a_safra_serie_historica_1997-2026.xls",
    "milho_safrinha": "milho/milho_2a_safra_serie_historica_2005-2026.xls",
    "algodao": "serie-historica-custos-algodao-em-pluma-1998-a-2026.xlsx",
    "sorgo": "seriehistoricacustossorgo2013a2026.xls",
    "girassol": "serie-historica-custos-girassol-1a-e-2a-safras-2013-a-2024.xls",
}
CATALOG_SHEET = {
    "soja": "soja",
    "milho_verao": "milho_verao",
    "milho_safrinha": "milho_safrinha",
    "algodao_1a": "algodao",
    "algodao_2a": "algodao",
    "sorgo": "sorgo",
    "girassol": "girassol",
}
MIN_YEAR = 2024
"""Older sheets are left out: their costs predate the 2021-22 input price rise."""

IBGE = "https://servicodados.ibge.gov.br/api"
PAM_TABLE = 5457
PAM_PRODUCTS = {
    "soja": 40124,
    "milho": 40122,
    "algodao": 40099,  # herbáceo, em caroço
    "sorgo": 40125,
    "girassol": 40114,
    "gergelim": 83395,
    "feijao": 40112,
}
CATALOG_PRICE = {
    "soja": "soja",
    "milho_verao": "milho",
    "milho_safrinha": "milho",
    "algodao_1a": "algodao",
    "algodao_2a": "algodao",
    "sorgo": "sorgo",
    "girassol": "girassol",
    "gergelim": "gergelim",
    "feijao_caupi": "feijao",
}
CONAB_PRICES = (
    "https://portaldeinformacoes.conab.gov.br/downloads/arquivos/PrecosSemanalUF.txt"
)
PRODUCER_LEVEL = "PREÇO RECEBIDO P/ PR"
CONAB_PRODUCTS = {
    "soja": ("SOJA", "EM GRÃOS"),
    "milho": ("MILHO", "EM GRÃOS"),
    "sorgo": ("SORGO GRANIFERO", "EM GRÃOS"),
    "algodao": ("ALGODAO EM PLUMA", "TIPO BÁSICO - SLM 41"),
    "feijao": ("FEIJAO", "CAUPI"),
}
"""Catalog price group -> (product, classification) in the CONAB file. Cotton
is lint, which matches the lint yield of CONAB's cotton cost sheets."""
WEEKS = 52
UF_CODES = {
    "RO": 11, "AC": 12, "AM": 13, "RR": 14, "PA": 15, "AP": 16, "TO": 17,
    "MA": 21, "PI": 22, "CE": 23, "RN": 24, "PB": 25, "PE": 26, "AL": 27,
    "SE": 28, "BA": 29, "MG": 31, "ES": 32, "RJ": 33, "SP": 35, "PR": 41,
    "SC": 42, "RS": 43, "MS": 50, "MT": 51, "GO": 52, "DF": 53,
}  # fmt: skip
PANEL_ALIASES = {
    "P. do Leste": "Primavera do Leste",
    "C. Novo do Parecis": "Campo Novo do Parecis",
    "C. N. do Parecis": "Campo Novo do Parecis",
    "S. Luiz Gonzaga": "São Luiz Gonzaga",
    "M. Cândido Rondon": "Marechal Cândido Rondon",
    "C. do Sul": "Chapadão do Sul",
    "2-Ijuí": "Ijuí",
}
PANEL_SHEET = re.compile(r"^(?:OGM-)?(?P<city>.+)-(?P<uf>[A-Z]{2})-(?P<year>\d{4})")


def _slug(text: str) -> str:
    plain = unicodedata.normalize("NFKD", text).encode("ascii", "ignore").decode()
    return re.sub(r"[^a-z0-9]+", "_", plain.lower()).strip("_")


def _number(value: Any) -> float | None:
    if isinstance(value, int | float):
        return float(value)
    return None


def _rows(content: bytes, name: str):
    """(sheet name, rows) of a CONAB workbook, skipping the index sheet."""
    if name.endswith(".xlsx"):
        import openpyxl

        book = openpyxl.load_workbook(io.BytesIO(content), read_only=True)
        for sheet in book.sheetnames[1:]:
            yield sheet, [list(r) for r in book[sheet].iter_rows(values_only=True)]
    else:
        import xlrd

        book = xlrd.open_workbook(file_contents=content, on_demand=True)
        for sheet in book.sheet_names()[1:]:
            page = book.sheet_by_name(sheet)
            yield sheet, [page.row_values(r) for r in range(page.nrows)]


def _read_sheet(rows: list[list[Any]]) -> dict[str, Any] | None:
    sheet: dict[str, Any] = {}
    for row in rows:
        text = " ".join(str(c).strip() for c in row if c not in (None, ""))
        values = [v for v in (_number(c) for c in row) if v is not None]
        if m := re.search(r"SAFRA - (\d{4}/\d{2})", text):
            sheet.setdefault("safra", m[1])
        if m := re.search(r"Mês/Ano:\s*(\S+)", text):
            sheet["reference_month"] = m[1]
        if m := re.search(r"Produtividade Média:\s*([\d.]+,\d+)\s*kg", text):
            sheet["yield_kg_ha"] = float(m[1].replace(".", "").replace(",", "."))
        if text.upper().startswith("CUSTO VARI") and values:
            sheet["variable_cost_r_ha"] = round(values[0], 2)
    needed = {"safra", "yield_kg_ha", "variable_cost_r_ha"}
    return sheet if needed <= sheet.keys() else None


def conab_costs(client: httpx.Client) -> dict[str, dict[str, dict[str, Any]]]:
    """Latest usable sheet per (sheet group, panel)."""
    costs: dict[str, dict[str, dict[str, Any]]] = {}
    for group, path in SHEETS.items():
        response = client.get(CONAB + path)
        response.raise_for_status()
        latest: dict[str, dict[str, Any]] = {}
        for name, rows in _rows(response.content, path):
            m = PANEL_SHEET.match(name.strip())
            if not m or int(m["year"]) < MIN_YEAR:
                continue
            sheet = _read_sheet(rows)
            if sheet is None:
                continue
            city = PANEL_ALIASES.get(m["city"], m["city"])
            panel = f"{_slug(city)}_{m['uf'].lower()}"
            previous = latest.get(panel)
            if previous and previous["year"] >= int(m["year"]):
                continue
            latest[panel] = {
                "year": int(m["year"]),
                "city": city,
                "uf": m["uf"],
                "sheet": name.strip(),
                **sheet,
            }
        costs[group] = latest
    return costs


def panel_locations(client: httpx.Client, panels: dict[str, tuple[str, str]]):
    """IBGE centroid of each panel municipality."""
    by_uf: dict[str, list[dict]] = {}
    located = {}
    for panel, (city, uf) in sorted(panels.items()):
        if uf not in by_uf:
            url = f"{IBGE}/v1/localidades/estados/{uf}/municipios"
            by_uf[uf] = client.get(url).raise_for_status().json()
        match = [m for m in by_uf[uf] if _slug(m["nome"]) == _slug(city)]
        if len(match) != 1:
            raise ValueError(f"municipio do painel não encontrado: {city}-{uf}")
        code = match[0]["id"]
        meta = client.get(f"{IBGE}/v3/malhas/municipios/{code}/metadados")
        center = meta.raise_for_status().json()[0]["centroide"]
        located[panel] = {
            "name": f"{match[0]['nome']}-{uf}",
            "uf": uf,
            "ibge": code,
            "latitude": round(center["latitude"], 4),
            "longitude": round(center["longitude"], 4),
        }
    return located


def ibge_prices(client: httpx.Client) -> tuple[int, dict[str, dict[str, Any]]]:
    """Price received (R$/kg) and yield (kg/ha) per product and state, latest year."""
    periods = client.get(f"{IBGE}/v3/agregados/{PAM_TABLE}/periodos")
    year = max(int(p["id"]) for p in periods.raise_for_status().json())
    states = ",".join(str(c) for c in UF_CODES.values())
    products = ",".join(str(c) for c in PAM_PRODUCTS.values())
    url = (
        f"{IBGE}/v3/agregados/{PAM_TABLE}/periodos/{year}/variaveis/112|214|215"
        f"?localidades=N3[{states}]&classificacao=782[{products}]"
    )
    data = client.get(url).raise_for_status().json()
    code_uf = {str(v): k for k, v in UF_CODES.items()}
    raw = {
        (product, code_uf[code]): v
        for (product, code), v in _pam_values(data, year).items()
    }
    prices: dict[str, dict[str, Any]] = {}
    for (product, uf), v in sorted(raw.items()):
        # 214: quantity (t); 215: value (R$ 1000); 112: yield (kg/ha).
        if v.get("214", 0) > 0 and "215" in v:
            prices.setdefault(product, {})[uf] = {
                "r_per_kg": round(v["215"] / v["214"], 4),
                "yield_kg_ha": round(v["112"]) if "112" in v else None,
            }
    return year, prices


def _pam_values(data: list[dict], year: int) -> dict[tuple[str, str], dict[str, float]]:
    """(product, locality id) -> {variable id: value} from a PAM response."""
    product_of = {str(v): k for k, v in PAM_PRODUCTS.items()}
    raw: dict[tuple[str, str], dict[str, float]] = {}
    for variable in data:
        for result in variable["resultados"]:
            (category,) = result["classificacoes"][0]["categoria"]
            for series in result["series"]:
                value = series["serie"].get(str(year), "")
                key = (product_of[category], str(series["localidade"]["id"]))
                try:
                    raw.setdefault(key, {})[variable["id"]] = float(value)
                except ValueError:
                    continue
    return raw


def municipal_factors(
    data: list[dict],
    centroids: dict[str, dict[str, Any]],
    uf: str,
    year: int,
    state_prices: dict[str, dict[str, Any]],
) -> dict[str, dict[str, Any]]:
    """Each municipality's price as a ratio of its state's, per product."""
    out: dict[str, dict[str, Any]] = {}
    for (product, code), v in sorted(_pam_values(data, year).items()):
        state = state_prices.get(product, {}).get(uf)
        if not state or v.get("214", 0) < MIN_MUNICIPAL_T or "215" not in v:
            continue
        if code not in centroids:
            continue
        factor = v["215"] / v["214"] / state["r_per_kg"]
        if abs(factor - 1) > MAX_FACTOR_GAP:
            continue
        entry = out.setdefault(code, {**centroids[code], "uf": uf, "factors": {}})
        entry["factors"][product] = round(factor, 3)
    return out


def municipal_prices(
    client: httpx.Client, year: int, state_prices: dict[str, dict[str, Any]]
) -> dict[str, dict[str, Any]]:
    products = ",".join(str(c) for c in PAM_PRODUCTS.values())
    out: dict[str, dict[str, Any]] = {}
    for uf, code in UF_CODES.items():
        meta = client.get(
            f"{IBGE}/v3/malhas/estados/{code}/metadados",
            params={"intrarregiao": "municipio"},
        ).raise_for_status()
        names = client.get(f"{IBGE}/v1/localidades/estados/{code}/municipios")
        name_of = {str(m["id"]): m["nome"] for m in names.raise_for_status().json()}
        centroids = {
            m["id"]: {
                "name": name_of.get(m["id"], m["id"]),
                "latitude": round(m["centroide"]["latitude"], 4),
                "longitude": round(m["centroide"]["longitude"], 4),
            }
            for m in meta.json()
        }
        data = client.get(
            f"{IBGE}/v3/agregados/{PAM_TABLE}/periodos/{year}/variaveis/214|215"
            f"?localidades=N6[N3[{code}]]&classificacao=782[{products}]"
        ).raise_for_status()
        out.update(municipal_factors(data.json(), centroids, uf, year, state_prices))
    return out


def _week_end(text: str) -> date:
    """'09-03-2026 - 13-03-2026' -> the Friday that closes the week."""
    return datetime.strptime(text.split(" - ")[-1].strip(), "%d-%m-%Y").date()


def weekly_prices(text: str) -> dict[str, dict[str, dict[str, Any]]]:
    """Mean of the last WEEKS weeks of the price received per price group and
    state (R$/kg), with its range and the latest week."""
    wanted = {v: k for k, v in CONAB_PRODUCTS.items()}
    weeks: dict[tuple[str, str], dict[date, list[float]]] = {}
    for row in csv.DictReader(io.StringIO(text), delimiter=";"):
        field = {k: (v or "").strip() for k, v in row.items()}
        if field["dsc_nivel_comercializacao"] != PRODUCER_LEVEL:
            continue
        group = wanted.get((field["produto"], field["classificao_produto"]))
        if group is None:
            continue
        try:
            value = float(field["valor_produto_kg"].replace(",", "."))
        except ValueError:
            continue
        if value <= 0:
            continue
        end = _week_end(field["data_inicial_final_semana"])
        weeks.setdefault((group, field["uf"]), {}).setdefault(end, []).append(value)
    prices: dict[str, dict[str, dict[str, Any]]] = {}
    for (group, uf), series in sorted(weeks.items()):
        last = max(series)
        kept = {
            d: fmean(v) for d, v in series.items() if d > last - timedelta(weeks=WEEKS)
        }
        if len(kept) < WEEKS // 2:
            continue  # a state quoted only now and then
        prices.setdefault(group, {})[uf] = {
            "r_per_kg": round(fmean(kept.values()), 4),
            "low_r_per_kg": round(min(kept.values()), 4),
            "high_r_per_kg": round(max(kept.values()), 4),
            "latest_r_per_kg": round(kept[last], 4),
            "first_week": min(kept).isoformat(),
            "latest_week": last.isoformat(),
            "weeks": len(kept),
        }
    return prices


def conab_prices(client: httpx.Client) -> dict[str, dict[str, dict[str, Any]]]:
    response = client.get(CONAB_PRICES)
    response.raise_for_status()
    return weekly_prices(response.content.decode("latin-1"))


def build() -> dict[str, Any]:
    with httpx.Client(
        timeout=120, follow_redirects=True, headers={"User-Agent": "field-shift"}
    ) as client:
        costs = conab_costs(client)
        panels = {
            panel: (sheet["city"], sheet["uf"])
            for group in costs.values()
            for panel, sheet in group.items()
        }
        locations = panel_locations(client, panels)
        year, prices = ibge_prices(client)
        municipal = municipal_prices(client, year, prices)
        weekly = conab_prices(client)
    return {
        "municipal": {
            "year": year,
            "min_t": MIN_MUNICIPAL_T,
            "citation": (
                f"IBGE, Produção Agrícola Municipal {year}, tabela {PAM_TABLE}: "
                "valor da produção dividido pela quantidade, por município, "
                "como razão do preço médio do estado"
            ),
            "url": f"https://sidra.ibge.gov.br/tabela/{PAM_TABLE}",
            "municipalities": municipal,
        },
        "generated": date.today().isoformat(),
        "sources": {
            "conab_custos": {
                "citation": (
                    "CONAB, Custos de Produção, séries históricas por cultura "
                    "(planilhas por painel e safra)"
                ),
                "url": CONAB.rstrip("/"),
            },
            "conab_precos": {
                "citation": (
                    "CONAB, Preços Agropecuários, série semanal por UF do preço "
                    f"recebido pelo produtor, média das últimas {WEEKS} semanas"
                ),
                "url": CONAB_PRICES,
            },
            "ibge_pam": {
                "citation": (
                    f"IBGE, Produção Agrícola Municipal {year}, tabela {PAM_TABLE}: "
                    "valor da produção dividido pela quantidade produzida, por UF"
                ),
                "url": f"https://sidra.ibge.gov.br/tabela/{PAM_TABLE}",
            },
        },
        "panels": locations,
        "costs": {
            crop: {
                panel: {
                    k: v for k, v in sheet.items() if k not in ("city", "uf", "year")
                }
                for panel, sheet in costs[group].items()
            }
            for crop, group in CATALOG_SHEET.items()
        },
        "price_year": year,
        "prices": {crop: prices[product] for crop, product in CATALOG_PRICE.items()},
        "weekly_prices": {
            crop: weekly[product]
            for crop, product in CATALOG_PRICE.items()
            if product in weekly
        },
    }


HEADER = """\
# Gerado por `make economia` (field_shift.data.economics_build). Não edite à mão:
# rode o comando de novo para atualizar. Estimativas para culturas sem
# planilha da CONAB ficam em economics_estimates.yaml.
"""


MUNICIPAL_HEADER = """\
# Gerado por `make economia` (field_shift.data.economics_build). Não edite à mão.
# Razão entre o preço médio recebido em cada município e o do estado (IBGE PAM).
"""


def main() -> None:
    table = build()
    municipal = table.pop("municipal")
    OUTPUT.write_text(
        HEADER + yaml.safe_dump(table, allow_unicode=True, sort_keys=False)
    )
    MUNICIPAL_OUTPUT.write_text(
        MUNICIPAL_HEADER
        + yaml.safe_dump(
            municipal,
            allow_unicode=True,
            sort_keys=False,
            width=100,
            default_flow_style=None,
        )
    )
    costs = sum(len(v) for v in table["costs"].values())
    print(
        f"{OUTPUT.relative_to(DOMAIN.parents[2])}: {costs} custos, "
        f"{len(table['panels'])} painéis, preços IBGE {table['price_year']}, "
        f"preços semanais da CONAB para {len(table['weekly_prices'])} culturas, "
        f"{len(municipal['municipalities'])} municípios com preço do IBGE"
    )


if __name__ == "__main__":
    main()
