"""The /references page: every agronomic rule, value and source the agent uses.

It is written for farmers, agronomists and anyone checking a report, not for
programmers: what each satellite product measures, how each part of the score
is computed, every catalog value with its source (or marked as an estimate),
and the full bibliography. The numbers are read from the same constants, YAML
files and catalog the agent uses, so the page cannot drift from the code.
"""

from functools import lru_cache
from html import escape
from importlib.resources import files
from typing import Any

import yaml

from swath.data import economics_build
from swath.domain import (
    climate,
    economics,
    groundwater,
    lab,
    patches,
    soil,
    vegetation,
)
from swath.domain import rotations as rot
from swath.domain.catalog_sources import FIELD_NAMES, coverage
from swath.domain.crops import (
    SOURCED_FIELDS,
    Crop,
    Slot,
    load_catalog,
    load_sources,
    regional_rules,
)
from swath.settings import Settings

SLOT_NAMES = {
    Slot.VERAO: "verão",
    Slot.SAFRINHA: "safrinha",
    Slot.ENTRESSAFRA: "entressafra",
}
MONTHS = (
    "jan", "fev", "mar", "abr", "mai", "jun",
    "jul", "ago", "set", "out", "nov", "dez",
)  # fmt: skip
PRIORITY_NAMES = {
    "agua": "Água",
    "solo": "Solo",
    "nitrogenio": "Nitrogênio",
    "pragas": "Pragas e nematoides",
    "renda": "Renda",
    "forragem": "Forragem",
}


def num(value: float, digits: int | None = None) -> str:
    """A number as a Brazilian reader writes it: 0,35, 1.400, 2,5."""
    if digits is None:
        text = f"{value:,.10g}" if abs(value) >= 1000 else f"{value:.10g}"
    else:
        text = f"{value:,.{digits}f}"
    return text.replace(",", "_").replace(".", ",").replace("_", ".")


def pct(share: float) -> str:
    return f"{num(share * 100)}%"


def _months(months: list[int]) -> str:
    return ", ".join(MONTHS[m - 1] for m in months)


def _li(items: list[str]) -> str:
    return "<ul>" + "".join(f"<li>{i}</li>" for i in items) + "</ul>"


def _section(anchor: str, title: str, body: str) -> str:
    return f'<section id="{anchor}"><h2>{escape(title)}</h2>{body}</section>'


def _default(name: str) -> int:
    """The period the agent analyses unless the run sets another one."""
    return Settings.model_fields[name].default


def _data_products() -> str:
    rows = [
        (
            climate.POWER_SOURCE,
            "Temperatura máxima e mínima e chuva diárias, de "
            f"{_default('climate_start_year')} a {_default('climate_end_year')}.",
            "Dias de calor e de geada, evapotranspiração de referência e, onde o "
            "IMERG não cobre, a chuva.",
        ),
        (
            climate.IMERG_DAILY_SOURCE,
            "Chuva diária estimada por satélite.",
            "Substitui a chuva do POWER quando cobre pelo menos "
            f"{pct(climate.MIN_DAILY_COVERAGE)} dos dias; marca o início das chuvas.",
        ),
        (
            "MODIS MOD13Q1 (NDVI, pixels de 250 m, a cada 16 dias)",
            f"O verde da vegetação nos últimos {_default('ndvi_years')} anos.",
            "Confere se o ponto é lavoura e se o calendário informado bate com o "
            "verde observado.",
        ),
        (
            patches.SOURCE,
            "O verde de cada pedaço de 30 m do talhão.",
            "Mostra manchas mais fracas dentro do talhão; aparece no relatório, não "
            "muda a nota.",
        ),
        (
            soil.SoilWater.model_fields["source"].default,
            "Umidade do solo até 1 m de profundidade.",
            "A água guardada no solo que a cultura da safrinha encontra quando a "
            "chuva para.",
        ),
        (
            groundwater.SOURCE,
            "A água armazenada no subsolo e no aquífero.",
            "A tendência de queda ou alta ao longo dos anos; aparece no relatório, "
            "não muda a nota.",
        ),
    ]
    body = (
        "<p>Todos os dados de satélite são públicos e vêm da NASA. Eles descrevem "
        "o ponto do talhão em média, ao longo de vários anos: não são uma previsão "
        "da próxima safra.</p><table><thead><tr><th>Produto</th><th>O que mede</th>"
        "<th>Para que o agente usa</th></tr></thead><tbody>"
        + "".join(
            f"<tr><td>{escape(a)}</td><td>{escape(b)}</td><td>{escape(c)}</td></tr>"
            for a, b, c in rows
        )
        + "</tbody></table>"
    )
    return _section("dados", "Dados de satélite", body)


def _climate() -> str:
    onset_day = climate._as_day_month(climate.CATALOG_ONSET_OFFSET_DAYS)
    items = [
        f"<b>Dia de calor</b>: máxima de {num(climate.HEAT_STRESS_C)} °C ou mais. "
        f"<b>Dia de risco de geada</b>: mínima de {num(climate.FROST_RISK_C)} °C "
        "ou menos. As contagens são médias por mês, nos anos do registro.",
        "<b>Evapotranspiração de referência</b> (a água que uma grama bem irrigada "
        "perderia): método de Hargreaves (FAO-56), com as temperaturas do dia e a "
        "radiação que chega ao topo da atmosfera.",
        "<b>Início das chuvas</b>: o primeiro dia, a cada ano, em que "
        f"{climate.ONSET_WINDOW_DAYS} dias seguidos somam "
        f"{num(climate.ONSET_MIN_MM)} mm "
        f"ou mais e os {climate.ONSET_FOLLOW_DAYS} dias seguintes somam "
        f"{num(climate.ONSET_FOLLOW_MIN_MM)} mm ou mais, para não confundir uma "
        "chuva isolada com o começo da estação.",
        "<b>Calendário</b>: as janelas de plantio do catálogo foram escritas para o "
        f"Cerrado, onde as chuvas começam em média por volta de {onset_day}. Em "
        "outro ponto, cada mês de atraso (ou adiantamento) no início médio das "
        "chuvas move todas as janelas em um mês, até "
        f"{rot_months(climate.MAX_CALENDAR_SHIFT)}. No hemisfério norte as estações "
        "ficam seis meses à frente.",
        "<b>Inverno chuvoso</b>: onde os três meses mais secos têm "
        f"{num(climate.DRY_WINTER_MM)} mm de chuva ou mais por mês, a época de plantio "
        "não é marcada pela chuva; as janelas ficam as do catálogo e o relatório "
        "abre com um aviso.",
        "No hemisfério norte o agente só compara rotações na faixa tropical, até "
        "23° N.",
    ]
    return _section("clima", "Clima e calendário", _li(items))


def rot_months(count: int) -> str:
    return f"{count} {'mês' if count == 1 else 'meses'}"


def _water() -> str:
    items = [
        f"<b>Chuva que a cultura aproveita</b>: {pct(rot.EFFECTIVE_RAIN)} da chuva "
        "média dos meses em que ela ocupa o talhão; o resto escorre ou evapora.",
        "<b>Reserva do solo</b>: a cultura que entra depois da de verão começa com a "
        "água guardada no solo no primeiro mês seco da sua janela, medida pelo SMAP: "
        f"{pct(soil.READILY_AVAILABLE_FRACTION)} da água acima do ponto de murcha, "
        "a parte que a planta tira sem sofrer (FAO-56). Sem SMAP, o agente usa "
        f"{num(rot.SAFRINHA_SOIL_CARRYOVER_MM)} mm.",
        "<b>Razão de água</b> de cada cultura: (chuva aproveitada + reserva) ÷ água "
        "que ela consome no ciclo (catálogo). Abaixo de "
        f"{num(rot.WATER_RISK_RATIO)}, o relatório aponta déficit hídrico provável.",
        "<b>Nota de água</b>: "
        f"{pct(rot.WATER_FIT_WEIGHT)} vem da cultura com a pior razão, em que a "
        f"tolerância à seca compensa até {pct(rot.DROUGHT_SOFTENING)} do que falta; "
        f"os outros {pct(1 - rot.WATER_FIT_WEIGHT)} premiam sistemas que consomem "
        f"menos água no ano (nota zero a partir de {num(rot.YEAR_WATER_MM)} mm).",
    ]
    return _section("agua", "Água", _li(items))


def _soil() -> str:
    items = [
        "<b>Nota de solo</b>: "
        f"{pct(rot.EROSIVE_COVER_WEIGHT)} pela parte da chuva do ano que cai sobre "
        "solo coberto por cultura viva (a chuva forte em solo nu é a que causa "
        f"erosão), {pct(rot.COVERED_MONTHS_WEIGHT)} pelos meses do ano com cultura "
        f"viva e {pct(rot.STRAW_WEIGHT)} pela palha que as culturas deixam somada no "
        f"ano (nota cheia a partir de {num(rot.FULL_STRAW_T_HA)} t/ha).",
        "<b>Análise de solo</b> (quando o produtor informa): com saturação por bases "
        f"abaixo de {num(lab.LOW_BASE_SATURATION_PCT)}%, o relatório diz que a "
        "calagem vem antes de qualquer escolha de rotação. A textura segue a Embrapa: "
        f"arenosa abaixo de {num(lab.SANDY_CLAY_PCT)}% de argila, argilosa acima de "
        f"{num(lab.CLAYEY_CLAY_PCT)}%. Se a argila do laudo indica um solo muito "
        "diferente do que o SMAP modela, o relatório avisa que a reserva de água "
        "pode estar errada.",
        "<b>Nota de nitrogênio</b>: o nitrogênio que as culturas deixam menos o que "
        "elas exigem, nos valores de 0 a 1 do catálogo, levado para a escala de 0 a 1 "
        "(saldo &minus;1 dá 0, saldo 0 dá 0,5, saldo +1 dá 1).",
    ]
    return _section("solo", "Solo e nitrogênio", _li(items))


def _pests() -> str:
    items = [
        "<b>Nematoide de referência</b>: sem laudo, o nematoide das lesões "
        "(<i>Pratylenchus brachyurus</i>), o principal problema da soja no Mato "
        "Grosso, representa todos. Com laudo, contam as espécies que ele confirma "
        "entre as que o catálogo pontua: lesões, cisto (<i>Heterodera glycines</i>) "
        "e galhas (<i>Meloidogyne</i>).",
        "<b>Nota de pragas</b>: "
        f"{num(rot.FAMILY_WEIGHT)} por família de planta além da primeira, "
        f"{num(rot.SUPPRESSOR_BONUS)} se alguma cultura do sistema suprime "
        f"nematoides e até {num(rot.BREAK_WEIGHT)} pelo que cresce depois do verão: "
        "quanto pior hospedeira essa cultura, maior a nota (nota máxima 1).",
        "<b>Pousio</b> não é uma quebra limpa: plantas voluntárias e mato continuam "
        "hospedando, e o pousio conta como hospedeira de "
        f"{num(rot.FALLOW_NEMATODE_HOST)}.",
        "<b>Nematoide de cisto confirmado no laudo</b>: a própria soja do verão "
        "passa a contar como hospedeira, porque a Embrapa quebra esse nematoide "
        "com um verão sem soja (Circular Técnica 202).",
        "<b>Aviso de multiplicação</b>: quando o laudo confirma a espécie, ou quando "
        f"o produtor dá peso {num(rot.NEMATODE_PRIORITY)} ou mais às pragas, o "
        "relatório aponta cada cultura depois do verão com hospedabilidade de "
        f"{num(rot.NEMATODE_HOST_RISK)} ou mais, nomeando a espécie que ela "
        "multiplica.",
    ]
    for crop in load_catalog().values():
        for caveat in crop.host_caveats.values():
            items.append(
                f"<b>{escape(crop.name)}, com o nematoide confirmado no laudo</b>: "
                f"{escape(caveat)}"
            )
    return _section("pragas", "Pragas e nematoides", _li(items))


def _income() -> str:
    municipal = yaml.safe_load(
        economics_build.MUNICIPAL_OUTPUT.read_text(encoding="utf-8")
    )
    items = [
        "<b>Margem</b> por hectare = produtividade &times; preço &minus; "
        "custo variável "
        "(semente, adubo, defensivos, operações). Custos fixos, como máquinas e "
        "terra, ficam de fora: não mudam com a rotação escolhida.",
        "<b>Só no Brasil</b>: custos e preços são da CONAB e do IBGE, então um "
        "talhão fora do contorno do país (IBGE, malha territorial de qualidade "
        "máxima) fica sem margem, e a renda não entra na nota.",
        "<b>Produtividade e custo</b>: os da planilha da CONAB do painel mais "
        "próximo do talhão que tem a cultura. Um painel a mais de "
        f"{num(economics.FAR_PANEL_KM)} km é apontado como lacuna; a mais de "
        f"{num(economics.MAX_PANEL_KM)} km a cultura fica sem margem. As culturas "
        "sem planilha da CONAB (plantas de cobertura, gergelim, caupi) usam os "
        "números da tabela abaixo; os sem fonte são estimativas do projeto, "
        "marcadas no relatório.",
        "<b>Preço</b>, nesta ordem: o que o produtor informa; senão a média das "
        "últimas 52 semanas do preço recebido no estado (CONAB), com a pior e a "
        "melhor semana; senão o preço médio do estado no último ano do IBGE "
        "(Produção Agrícola Municipal). O estado é o do talhão, pela malha dos "
        "estados do IBGE; se ele não tem cotação da cultura, vale o estado do "
        "painel da CONAB mais próximo, e o relatório avisa.",
        "<b>Preço no município</b>: o preço do estado é multiplicado pela razão entre "
        "o preço do município e o do estado no IBGE "
        f"({municipal['year']}), quando um município do mesmo estado que planta a "
        f"cultura tem o centro a até {num(economics.MUNICIPAL_KM)} km do talhão. "
        f"Municípios com menos de {num(economics_build.MIN_MUNICIPAL_T)} t colhidas "
        f"e razões mais de {pct(economics_build.MAX_FACTOR_GAP)} longe de 1 ficam de "
        f"fora. Hoje são {num(len(municipal['municipalities']))} municípios.",
        "<b>Nota de renda</b>: a margem do sistema dividida pela melhor margem entre "
        "os sistemas possíveis no mesmo talhão (a mais rentável vale 1). Sem "
        "margem (sem painel da CONAB perto ou sem preço de alguma cultura), a renda "
        "não é avaliada e a nota total pesa só os outros objetivos.",
        "<b>Nota de forragem</b>: só conta quando o produtor tem gado; é o maior "
        "valor de forragem entre as culturas do sistema.",
    ]
    return _section("renda", "Renda e forragem", _li(items) + _estimates())


def _where(ref: dict) -> str:
    """Where in the source a ref's number is: a PDF page, a spreadsheet tab or
    the text of a web page."""
    if "sheet" in ref:
        return f"aba {escape(ref['sheet'])} da planilha"
    if ref.get("web"):
        return "texto da página"
    return f"p. {ref['page']} do PDF"


def _estimates() -> str:
    """Cost and yield of the crops without a CONAB sheet, with their sources."""
    catalog = load_catalog()
    fields = (("yield_kg_ha", "kg/ha"), ("variable_cost_r_ha", "R$/ha"))
    rows = []
    for cid, spec in economics.load_estimates().items():
        cells = []
        for field, unit in fields:
            if field not in spec:
                cells.append("<td>sem venda</td>")
                continue
            refs = spec.get("refs", {}).get(field, [])
            notes = "".join(
                f'<li>{escape(r["note"])} <a href="#ref-{escape(r["source"])}">'
                f"[{escape(r['source'])}, {_where(r)}]</a></li>"
                for r in refs
            )
            value = f"{num(spec[field])} {unit}"
            if any(r.get("computed") for r in refs):
                cells.append(
                    f'<td class="est">{value}: estimativa do projeto, a partir de:'
                    f"<ul>{notes}</ul></td>"
                )
            elif notes:
                cells.append(f'<td class="src">{value}<ul>{notes}</ul></td>')
            else:
                cells.append(f'<td class="est">{value}: estimativa do projeto</td>')
        rows.append(f"<tr><th>{escape(catalog[cid].name)}</th>{''.join(cells)}</tr>")
    return (
        "<h3>Culturas sem planilha da CONAB</h3>"
        '<div class="wide"><table><thead><tr><th>Cultura</th>'
        "<th>Produtividade</th><th>Custo variável</th></tr></thead>"
        f"<tbody>{''.join(rows)}</tbody></table></div>"
    )


def _total() -> str:
    defaults = rot.Priorities()
    weights = ", ".join(
        f"{PRIORITY_NAMES[k]} {num(v)}" for k, v in defaults.model_dump().items()
    )
    items = [
        "<b>Nota do sistema</b> = média das seis notas pesada pelas prioridades do "
        "produtor &times; viabilidade. As prioridades vão de 0 (ignorar) a 1; quando o "
        f"produtor não diz, o agente usa: {weights}.",
        "<b>Viabilidade</b> (de 0 a 1) desconta o que pode fazer a cultura falhar, "
        "multiplicado cultura a cultura: falta de água (a razão de água, com "
        f"{num(rot.VIABILITY_DROUGHT_CREDIT)} de crédito por unidade de tolerância à "
        "seca, tira até metade), calor (uma cultura totalmente sensível perde "
        f"{pct(rot.HEAT_PENALTY)} com {num(rot.HEAT_FULL_DAYS)} dias de calor no "
        f"ciclo) e geada (perde {pct(rot.FROST_PENALTY)} com "
        f"{num(rot.FROST_FULL_DAYS)} dias de risco).",
        "<b>Avisos de clima</b>: uma cultura com sensibilidade ao calor de "
        f"{num(rot.HEAT_RISK_SENSITIVITY)} ou mais recebe aviso a partir de "
        f"{num(rot.HEAT_RISK_DAYS)} dias de calor no ciclo; com sensibilidade à geada "
        f"de {num(rot.FROST_RISK_SENSITIVITY)} ou mais, a partir de "
        f"{num(rot.FROST_RISK_DAYS)} dia de risco.",
        "<b>Calendário</b>: duas culturas só formam um sistema se não ocupam o "
        f"talhão juntas por mais de {rot_months(rot.MAX_TRANSITION_OVERLAP)} (a "
        "passagem da colheita para o plantio); a cobertura de entressafra é semeada "
        "junto com a safrinha e só pode acompanhar as culturas que o catálogo "
        "permite.",
        "<b>Plano de dois anos</b>: a rotação atual num ano e outra no seguinte. As "
        "notas são a média dos dois anos, menos a de pragas: o ano com a melhor "
        f"quebra de nematoides pesa {pct(rot.BEST_BREAK_WEIGHT)}, porque uma safra "
        "sem hospedeira deixa a soja voltar no ano seguinte com menos pressão "
        "(Embrapa Soja, Circular Técnica 202). O plano só aparece se superar "
        f"repetir a rotação atual por pelo menos {num(rot.MIN_TWO_YEAR_GAIN)}.",
        "<b>Lavoura de fato</b>: o calendário informado só é conferido com o NDVI "
        "se o ponto se comporta como lavoura anual (pico de verde de "
        f"{num(vegetation.CROPLAND_PEAK_NDVI)} ou mais e queda de "
        f"{num(vegetation.CROPLAND_AMPLITUDE_NDVI)} ou mais no ano). Meses com NDVI "
        f"abaixo de {num(vegetation.LOW_COVER_NDVI)} contam como pouca cobertura.",
        "<b>Manchas no talhão</b> (HLS, 30 m): só cenas com pelo menos "
        f"{pct(patches.CLEAR_SHARE)} do talhão sem nuvem; um pedaço é fraco quando "
        f"o seu NDVI na época verde fica {num(patches.WEAK_DROP)} abaixo do talhão.",
        "<b>Água subterrânea</b> (GLDAS e GRACE): a tendência só é chamada de queda "
        f"ou alta com pelo menos {groundwater.MIN_YEARS} anos completos e quando é "
        f"mais de {num(groundwater.T_SIGNIFICANT)} vezes maior que o seu erro.",
    ]
    rules = regional_rules()
    if rules:
        items.append(
            "<b>Regras regionais</b> do catálogo: "
            + "; ".join(escape(r) for r in rules)
        )
    return _section("nota", "Como a nota final é calculada", _li(items))


def _mark(crop: Crop, field: str) -> tuple[str, str]:
    refs = crop.refs.get(field, [])
    if not refs:
        return "est", "estimativa do projeto"
    if any(r.stance == "diverge" for r in refs):
        return "div", "fonte com divergência registrada"
    return "src", "com fonte"


def _catalog() -> str:
    crops = list(load_catalog().values())
    sources = load_sources()
    sourced, total = coverage()
    head = "".join(f"<th>{escape(FIELD_NAMES[f])}</th>" for f in SOURCED_FIELDS)
    rows = []
    for crop in crops:
        cells = []
        for field in SOURCED_FIELDS:
            kind, label = _mark(crop, field)
            cells.append(
                f'<td class="{kind}" title="{label}">{num(getattr(crop, field))}</td>'
            )
        rows.append(f"<tr><th>{escape(crop.name)}</th>{''.join(cells)}</tr>")
    table = (
        '<div class="wide"><table class="catalog"><thead><tr><th>Cultura</th>'
        f"{head}</tr></thead><tbody>{''.join(rows)}</tbody></table></div>"
    )
    details = []
    for crop in crops:
        slots = "; ".join(
            f"{SLOT_NAMES[s]}: {_months(ms)}" for s, ms in crop.slots.items()
        )
        lines = []
        for field in SOURCED_FIELDS:
            value = f"{escape(FIELD_NAMES[field])} = {num(getattr(crop, field))}"
            refs = crop.refs.get(field, [])
            if not refs:
                lines.append(f'<li class="est">{value}: estimativa do projeto.</li>')
            for ref in refs:
                kind = "div" if ref.stance == "diverge" else "src"
                flag = " <b>(diverge)</b>" if kind == "div" else ""
                lines.append(
                    f'<li class="{kind}">{value}{flag}: {escape(ref.note)} '
                    f'<a href="#ref-{ref.source}">{escape(ref.source)}</a>, '
                    f"{ref.where}</li>"
                )
        notes = "".join(f"<li>{escape(n)}</li>" for n in crop.notes)
        details.append(
            f'<details id="cultura-{crop.id}"><summary>{escape(crop.name)} '
            f"<span>({escape(crop.family)}; {slots})</span></summary>"
            f"<ul>{''.join(lines)}</ul>"
            + (f"<p>Notas que o relatório repete:</p><ul>{notes}</ul>" if notes else "")
            + "</details>"
        )
    divergent = [
        (crop, field, ref)
        for crop in crops
        for field in SOURCED_FIELDS
        for ref in crop.refs.get(field, [])
        if ref.stance == "diverge"
    ]
    diverge = _li(
        [
            f"{escape(crop.name)}, {escape(FIELD_NAMES[field])} = "
            f"{num(getattr(crop, field))}: {escape(ref.note)} "
            f'<a href="#ref-{ref.source}">{escape(ref.source)}</a>'
            for crop, field, ref in divergent
        ]
    )
    used = {r.source for c in crops for refs in c.refs.values() for r in refs}
    body = (
        f"<p><b>{sourced} de {total}</b> valores têm fonte publicada; os outros "
        f"{total - sourced} são <b>estimativas do projeto</b>, plausíveis para o "
        "Cerrado mas sem revisão de agrônomo. Sem um agrônomo para revisar, a regra "
        "é seguir a fonte publicada: onde ela contradiz o valor, o valor muda para o "
        "que ela mediu. A fonte confirma a direção e a ordem de grandeza; a escala "
        "de 0 a 1 é do projeto, não um dado do artigo.</p>"
        "<p>Água em mm consumidos no ciclo; palha em t/ha; os demais valores vão de "
        "0 a 1 (nos nematoides, 0 é não hospedeira ou supressora e 1 é ótima "
        "hospedeira). Hospedabilidade varia com a cultivar e a espécie do nematoide: "
        "confirme com um laudo nematológico.</p>"
        '<p class="legend"><span class="src">com fonte</span> '
        '<span class="div">fonte com divergência</span> '
        '<span class="est">estimativa</span></p>'
        + table
        + "<h3>Cada valor e a sua fonte</h3>"
        + "".join(details)
        + "<h3>Divergências registradas</h3><p>Casos em que a fonte não contradiz o "
        "valor ou as fontes discordam entre si; o valor ficou e a nota explica por "
        "quê.</p>"
        + diverge
        + f"<p>{len(used)} de {len(sources)} referências do catálogo sustentam algum "
        "valor.</p>"
    )
    return _section("catalogo", "Catálogo de culturas", body)


def _bibliography() -> str:
    economics_sources = yaml.safe_load(
        files("swath.domain").joinpath("economics.yaml").read_text("utf-8")
    )["sources"]
    municipal = yaml.safe_load(
        economics_build.MUNICIPAL_OUTPUT.read_text(encoding="utf-8")
    )
    entries = [(s.id, s.citation, s.url) for s in load_sources().values()] + [
        (key, s["citation"], s["url"]) for key, s in economics_sources.items()
    ]
    entries.append(("ibge_pam_municipios", municipal["citation"], municipal["url"]))
    entries += [
        (key, s["citation"], s["url"])
        for key, s in economics.load_estimate_sources().items()
    ]
    items = [
        f'<li id="ref-{escape(key)}"><code>{escape(key)}</code> {escape(citation)} '
        f'<a href="{escape(url)}" rel="noopener">{escape(url)}</a></li>'
        for key, citation, url in entries
    ]
    return _section("referencias", "Referências", f"<ol>{''.join(items)}</ol>")


STYLE = """
:root { --ink: #1f2a1f; --muted: #5d6b5d; --line: #d9dfd4; --accent: #3d7a3a;
        --soft: #fbfcf9; --bubble: #eef3ea; --est: #fdf3df; --div: #f6e3e3; }
* { box-sizing: border-box; }
body { margin: 0; font: 15px/1.55 system-ui, sans-serif; color: var(--ink);
       background: var(--soft); }
header, main { max-width: 1100px; margin: 0 auto; padding: 0 20px; }
header { padding-top: 20px; }
header a { color: var(--accent); }
h1 { font-size: 24px; margin: 8px 0; }
h2 { font-size: 19px; margin: 32px 0 8px; padding-top: 8px;
     border-top: 1px solid var(--line); }
h3 { font-size: 16px; margin: 20px 0 8px; }
nav ul { display: flex; flex-wrap: wrap; gap: 6px 16px; padding: 0; list-style: none; }
nav a, main a { color: var(--accent); }
li { margin: 4px 0; }
table { border-collapse: collapse; font-size: 13px; background: #fff; }
th, td { border: 1px solid var(--line); padding: 4px 6px; text-align: left;
         vertical-align: top; }
thead th { background: var(--bubble); }
.wide { overflow-x: auto; }
.catalog td { text-align: right; white-space: nowrap; }
td.est, li.est, .legend .est { background: var(--est); }
td.div, li.div, .legend .div { background: var(--div); }
.legend span { padding: 2px 8px; border: 1px solid var(--line); margin-right: 6px; }
.legend .src { background: #fff; }
details { border: 1px solid var(--line); border-radius: 6px; background: #fff;
          margin: 6px 0; padding: 6px 10px; }
summary { cursor: pointer; font-weight: 600; }
summary span { font-weight: 400; color: var(--muted); }
details li.est, details li.div { padding: 0 4px; }
code { font: 12px ui-monospace, monospace; background: var(--bubble);
       padding: 1px 3px; }
ol li { overflow-wrap: anywhere; }
footer { color: var(--muted); font-size: 13px; padding: 24px 0 40px; }
"""


@lru_cache(maxsize=1)
def page() -> str:
    """The whole /references page, built once per process."""
    sections = [
        _data_products(),
        _climate(),
        _water(),
        _soil(),
        _pests(),
        _income(),
        _total(),
        _catalog(),
        _bibliography(),
    ]
    nav = [
        ("dados", "Dados de satélite"),
        ("clima", "Clima e calendário"),
        ("agua", "Água"),
        ("solo", "Solo e nitrogênio"),
        ("pragas", "Pragas e nematoides"),
        ("renda", "Renda e forragem"),
        ("nota", "Nota final"),
        ("catalogo", "Catálogo de culturas"),
        ("referencias", "Referências"),
    ]
    links = "".join(f'<li><a href="#{a}">{escape(t)}</a></li>' for a, t in nav)
    return (
        '<!DOCTYPE html><html lang="pt-BR"><head><meta charset="utf-8">'
        '<meta name="viewport" content="width=device-width, initial-scale=1">'
        "<title>Swath: referências</title>"
        f"<style>{STYLE}</style></head><body><header>"
        '<p><a href="/">Voltar ao mapa e à conversa</a></p>'
        "<h1>Referências: o que o agente sabe e de onde vem</h1>"
        "<p>Esta página reúne todo o conhecimento agronômico que o agente usa para "
        "comparar rotações: os dados de satélite, as regras de cada nota, os "
        "valores de cada cultura e as publicações que os sustentam. Os números do "
        "relatório saem destas regras, calculadas sem inteligência artificial; o "
        "modelo de linguagem só entende o pedido e explica o resultado.</p>"
        f"<nav><ul>{links}</ul></nav></header><main>"
        + "".join(sections)
        + "<footer>Gerada a partir do catálogo e das regras que o agente usa no "
        "momento: quando um valor ou uma regra muda, esta página muda junto. Projeto "
        "de estudo, sem vínculo com a NASA.</footer></main></body></html>"
    )


@lru_cache(maxsize=1)
def data() -> dict[str, Any]:
    """Structured agronomic rules, catalog coverage, divergences and bibliography."""
    catalog = list(load_catalog().values())
    sources = load_sources()
    sourced, total = coverage()

    products = [
        {
            "source": climate.POWER_SOURCE,
            "measures": (
                f"Temperatura máxima/mínima e chuva diárias "
                f"({_default('climate_start_year')}-{_default('climate_end_year')})"
            ),
            "role": "Calor, geada, ET₀ e chuva de reserva onde o IMERG não cobre",
        },
        {
            "source": climate.IMERG_DAILY_SOURCE,
            "measures": "Chuva diária estimada por satélite (~10 km)",
            "role": "Substitui a chuva do POWER e marca o início das chuvas",
        },
        {
            "source": "MODIS MOD13Q1 (NDVI, 250 m, 16 dias)",
            "measures": f"Verde da vegetação nos últimos {_default('ndvi_years')} anos",
            "role": "Confere se o ponto é lavoura e o calendário declarado",
        },
        {
            "source": patches.SOURCE,
            "measures": "Verde de cada pixel de 30 m dentro do talhão",
            "role": "Aponta manchas mais fracas (contexto para visita em campo)",
        },
        {
            "source": soil.SoilWater.model_fields["source"].default,
            "measures": "Umidade da zona radicular (0-100 cm)",
            "role": "Reserva de água disponível para a safrinha",
        },
        {
            "source": groundwater.GroundwaterTrend.model_fields["source"].default,
            "measures": "Tendência da água subterrânea regional (2005-2024)",
            "role": "Contexto para irrigação (não entra nas notas)",
        },
    ]

    crops_data = []
    divergences = []
    for crop in catalog:
        values = {field: getattr(crop, field) for field in SOURCED_FIELDS}
        refs_out: dict[str, list[dict[str, str]]] = {}
        for field in SOURCED_FIELDS:
            field_refs = crop.refs.get(field, [])
            refs_out[field] = [
                {
                    "source": ref.source,
                    "where": ref.where,
                    "stance": ref.stance,
                    "note": ref.note,
                }
                for ref in field_refs
            ]
            for ref in field_refs:
                if ref.stance == "diverge":
                    divergences.append(
                        {
                            "crop_id": crop.id,
                            "crop_name": crop.name,
                            "field": field,
                            "field_label": FIELD_NAMES[field],
                            "value": getattr(crop, field),
                            "source": ref.source,
                            "where": ref.where,
                            "note": ref.note,
                        }
                    )
        crops_data.append(
            {
                "id": crop.id,
                "name": crop.name,
                "slots": [s.value for s in crop.slots],
                "values": values,
                "refs": refs_out,
                "host_caveats": crop.host_caveats,
            }
        )

    economics_sources = yaml.safe_load(
        files("swath.domain").joinpath("economics.yaml").read_text("utf-8")
    )["sources"]
    municipal = yaml.safe_load(
        economics_build.MUNICIPAL_OUTPUT.read_text(encoding="utf-8")
    )
    bibliography = [
        {"id": s.id, "citation": s.citation, "url": s.url} for s in sources.values()
    ] + [
        {"id": key, "citation": s["citation"], "url": s["url"]}
        for key, s in economics_sources.items()
    ]
    bibliography.append(
        {
            "id": "ibge_pam_municipios",
            "citation": municipal["citation"],
            "url": municipal["url"],
        }
    )
    bibliography += [
        {"id": key, "citation": s["citation"], "url": s["url"]}
        for key, s in economics.load_estimate_sources().items()
    ]

    return {
        "coverage": {"sourced": sourced, "total": total},
        "products": products,
        "rules": {
            "heat_stress_c": climate.HEAT_STRESS_C,
            "frost_c": climate.FROST_RISK_C,
            "effective_rain": rot.EFFECTIVE_RAIN,
            "water_fit_weight": rot.WATER_FIT_WEIGHT,
            "year_water_mm": rot.YEAR_WATER_MM,
            "full_straw_t_ha": rot.FULL_STRAW_T_HA,
            "fallow_nematode_host": rot.FALLOW_NEMATODE_HOST,
            "best_break_weight": rot.BEST_BREAK_WEIGHT,
            "min_base_saturation_pct": lab.LOW_BASE_SATURATION_PCT,
            "modis_pixel_ha": vegetation.MODIS_PIXEL_HA,
        },
        "field_names": FIELD_NAMES,
        "crops": crops_data,
        "divergences": divergences,
        "bibliography": bibliography,
    }
