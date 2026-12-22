"""The form mode's report: the analysis JSON written out as Markdown, with no model.

It follows the sections the strategist writes in the conversation (see
agents.prompts.STRATEGIST), with fixed sentences around the numbers. Every
number comes from the analysis as it is, rounded for reading; the evidence and
risk lines are the domain's own sentences. It reads less smoothly than the
model's text, and in exchange it cannot cite a number the analysis does not
have.
"""

from collections.abc import Iterable

from field_shift.agents.prompts import DISCLAIMER
from field_shift.domain.climate import MONTH_NAMES
from field_shift.domain.crops import load_catalog
from field_shift.domain.lab import NematodeCount

GOALS = {
    "agua": "água",
    "solo": "solo",
    "nitrogenio": "nitrogênio",
    "pragas": "pragas",
    "renda": "renda",
    "forragem": "forragem",
}
"""Score keys as the report names them, in the order of the summary table."""

IMPORTANT = 0.5
"""A priority at or above this weight is one the farmer cares about."""


def render(analysis: dict) -> str:
    """The whole report, in Markdown, ending with the disclaimer."""
    comparison = analysis["comparacao"]
    sections = [
        _intro(),
        _request(analysis),
        _nasa(analysis),
        _rotations(analysis),
        _two_years(comparison),
        _table(comparison),
        _common(comparison),
        _gaps(comparison),
        f"> {DISCLAIMER}",
    ]
    return "\n\n".join(s for s in sections if s) + "\n"


# ---- number formatting -------------------------------------------------------


def num(value: float, digits: int = 1) -> str:
    """A number the Brazilian way: 1.915,0 and 0,59."""
    text = f"{value:,.{digits}f}"
    return text.replace(",", "_").replace(".", ",").replace("_", ".")


def signed(value: float, digits: int = 2) -> str:
    return ("+" if value > 0 else "") + num(value, digits)


def coord(value: float) -> str:
    """A coordinate with only the decimals it has: -12,8 and -56,20731."""
    return f"{round(value, 5):g}".replace(".", ",")


def reais(value: float) -> str:
    return "R$ " + num(value, 0)


def month(number: int | str) -> str:
    return MONTH_NAMES[int(number) - 1]


def months(numbers: Iterable[int]) -> str:
    names = [month(n) for n in numbers]
    if not names:
        return "nenhum"
    return names[0] if len(names) == 1 else ", ".join(names[:-1]) + " e " + names[-1]


def _bullets(lines: Iterable[str]) -> str:
    return "\n".join(f"- {line}" for line in lines)


def _crop_name(crop_id: str) -> str:
    crop = load_catalog().get(crop_id)
    return crop.name if crop else crop_id


# ---- sections ----------------------------------------------------------------


def _intro() -> str:
    return (
        "# Relatório de rotação de culturas\n\n"
        "Este relatório foi montado direto dos números da análise, sem modelo de "
        "linguagem: cada número abaixo vem dos dados da NASA, do catálogo de "
        "culturas e das planilhas de custo e preço citadas."
    )


def _request(analysis: dict) -> str:
    profile = analysis["perfil"]
    current = analysis["comparacao"]["current"]
    lines = [f"**Talhão:** {profile['field_name']}."]
    lat, lon = coord(profile["latitude"]), coord(profile["longitude"])
    where = f"latitude {lat}, longitude {lon}"
    if profile.get("boundary"):
        area = analysis["vegetacao"].get("area_ha")
        size = f" de {num(area, 1)} ha" if area else ""
        lines.append(f"**Local:** contorno desenhado no mapa{size}, centro em {where}.")
    elif profile["coordinates_source"] == "estimado pelo municipio":
        lines.append(
            f"**Local:** {where}, estimado pelo município. Clima e satélite "
            "dependem do ponto exato: informe as coordenadas do talhão."
        )
    else:
        lines.append(f"**Local:** {where}.")
    lines.append(f"**Rotação atual:** {current['label']}.")
    constraints = profile["constraints"]
    limits = ["com gado" if constraints["has_livestock"] else "sem gado"]
    if constraints["excluded_crops"]:
        names = ", ".join(_crop_name(c) for c in constraints["excluded_crops"])
        limits.append(f"sem {names}")
    lines.append(f"**Restrições:** {'; '.join(limits)}.")
    weights = ", ".join(
        f"{label} {num(profile['priorities'][key], 1)}" for key, label in GOALS.items()
    )
    lines.append(f"**Prioridades (de 0 a 1):** {weights}.")
    if profile.get("farmer_notes"):
        lines.append(f"**Observações:** {profile['farmer_notes']}")
    if profile.get("nematodes"):
        counts = "; ".join(
            NematodeCount.model_validate(n).describe() for n in profile["nematodes"]
        )
        lines.append(
            f"**Laudo nematológico:** {counts}. A nota de pragas usa estas espécies."
        )
    if soil := profile.get("soil_test"):
        values = [
            (label, soil.get(key), unit)
            for key, label, unit in (
                ("clay_pct", "argila", "%"),
                ("organic_matter_pct", "MO", "%"),
                ("ph", "pH", ""),
                ("base_saturation_pct", "V", "%"),
                ("p_mg_dm3", "P", " mg/dm³"),
                ("k_mg_dm3", "K", " mg/dm³"),
            )
        ]
        given = [
            f"{label} {num(v, 1)}{unit}" for label, v, unit in values if v is not None
        ]
        if given:
            lines.append(f"**Análise de solo:** {', '.join(given)}.")
    text = "## Como entendemos seu pedido\n\n" + _bullets(lines)
    if warning := analysis.get("aviso_calendario"):
        text += f"\n\n> **Atenção:** {warning}"
    return text


def _nasa(analysis: dict) -> str:
    climate = analysis["clima"]
    lines = [_rain(climate)]
    dry = [m for m in climate["months"] if m["water_balance_mm"] < 0]
    if dry:
        worst = min(dry, key=lambda m: m["water_balance_mm"])
        lines.append(
            "**Balanço hídrico:** a evapotranspiração (ET0, a água que o solo e as "
            "plantas perdem para o ar) passa da chuva em "
            f"{months(m['month'] for m in dry)}; o maior déficit é em "
            f"{month(worst['month'])}, de {num(worst['water_balance_mm'], 1)} mm. "
            "O veranico mais longo na época das chuvas dura em média "
            f"{num(climate['longest_wet_season_dry_spell_days'], 1)} dias."
        )
    lines.append(_ndvi(analysis["vegetacao"]))
    calendar = analysis.get("calendario") or {}
    if calendar.get("shift_months") and not analysis.get("aviso_calendario"):
        lines.append(
            f"**Janelas de plantio:** {calendar['reason']}. Os meses de cada "
            "cultura na comparação já estão deslocados; confira com as datas de "
            "plantio da região."
        )
    if soil := analysis.get("solo"):
        lines.append(_soil(soil, climate))
    if patches := analysis.get("manchas"):
        lines.append(_patches(patches))
    if water := analysis.get("agua_subterranea"):
        lines.append(_groundwater(water))
    return "## O que os dados da NASA mostram sobre o talhão\n\n" + _bullets(lines)


def _rain(climate: dict) -> str:
    text = (
        f"**Chuva:** {num(climate['annual_rain_mm'], 0)} mm por ano em média "
        f"({climate['first_year']}-{climate['last_year']}), "
        f"do {climate['rain_source']}."
    )
    if "IMERG" in climate["rain_source"]:
        text += (
            " O GPM IMERG mede a chuva por satélite numa grade de ~10 km, mais "
            "próxima do talhão que a do NASA POWER (~50 km)"
        )
        if climate.get("power_annual_rain_mm"):
            text += (
                f", que dá {num(climate['power_annual_rain_mm'], 0)} mm por ano no "
                "mesmo ponto"
            )
        text += "."
    if onset := climate.get("inicio_das_chuvas"):
        shift = onset["deslocamento_dias"]
        trend = (
            "sem mudança entre a primeira e a segunda metade da série"
            if abs(shift) < 1
            else f"{num(abs(shift), 0)} dias mais "
            + ("tarde" if shift > 0 else "cedo")
            + f" na segunda metade da série ({onset['media_primeira_metade']} → "
            f"{onset['media_segunda_metade']})"
        )
        text += (
            f" As chuvas começam em média em {onset['media']} ({onset['anos']} "
            f"anos), {trend}."
        )
    return text


def _ndvi(vegetation: dict) -> str:
    text = (
        "**Cobertura do solo (NDVI do MODIS):** o NDVI é um índice de 0 a 1 medido "
        "por satélite que indica quanta planta verde cobre o solo. Entre "
        f"{vegetation['first_date'][:4]} e {vegetation['last_date'][:4]} "
        f"({vegetation['observations']} imagens), o verde chega ao máximo em "
        f"{month(vegetation['peak_month'])} e fica baixo (NDVI abaixo de 0,45) em "
        f"{months(vegetation['low_cover_months'])}."
    )
    if vegetation["pixels"] > 1:
        area = vegetation.get("area_ha")
        size = f" ({num(area, 1)} ha)" if area else ""
        text += (
            f" O NDVI é a média de {vegetation['pixels']} pixels de 250 m dentro "
            f"do contorno do talhão{size}."
        )
    return text


def _soil(soil: dict, climate: dict) -> str:
    """Water the soil still holds when the rains end, from SMAP."""
    stored = soil["readily_available_mm"]
    dry_months = [m["month"] for m in climate["months"] if m["water_balance_mm"] < 0]
    end = next((str(m) for m in dry_months if str(m) in stored), max(stored, key=int))
    driest = soil["driest_year_mm"].get(end)
    text = (
        f"**Água no solo para a safrinha:** em {month(end)}, quando a chuva já não "
        "cobre a evapotranspiração, o solo ainda guarda em média "
        f"{num(stored[end], 0)} mm de água fácil para as plantas"
    )
    if driest is not None:
        text += f" ({num(driest, 0)} mm no ano mais seco)"
    return text + (
        f". Vem do satélite SMAP, que estima a umidade do primeiro metro de solo "
        f"({soil['first_year']}-{soil['last_year']})."
    )


def _patches(patches: dict) -> str:
    text = (
        "**Dentro do talhão (HLS, 30 m):** o HLS junta os satélites Landsat e "
        "Sentinel-2 com pixels de 30 m (cerca de 0,1 ha); em "
        f"{patches['year']} foram {patches['pixels']} pixels, com "
        f"{patches['clear_scenes']} imagens sem nuvem."
    )
    weak = patches.get("weak_pixels")
    if weak is None:
        return text + " Houve poucas imagens com a lavoura fechada para mapear manchas."
    if weak == 0:
        return text + " A lavoura ficou uniforme, sem parte menos verde."
    spread = (
        "formam uma mancha contínua"
        if (patches.get("weak_clustered_share") or 0) > 0.5
        else "estão espalhados"
    )
    return text + (
        f" Com a lavoura fechada ({months(patches['green_months'])}), o NDVI típico "
        f"do talhão é {num(patches['field_ndvi'], 2)}; {num(patches['weak_ha'], 1)} ha "
        f"({num(patches['weak_share'] * 100, 0)}%) ficaram menos verdes, com NDVI "
        f"médio de {num(patches['weak_ndvi'], 2)}, {patches['weak_where']}, e "
        f"{spread}. Vale caminhar primeiro nessa parte para ver a causa "
        "(compactação, faixa mais arenosa, nematoide, falha de plantio, "
        "encharcamento ou uma área que não é lavoura). As manchas não mudam as notas."
    )


def _groundwater(water: dict) -> str:
    text = (
        "**Água subterrânea da região:** tendência de "
        f"{num(water['trend_mm_per_year'], 1)} mm por ano "
        f"({num(water['change_mm'], 0)} mm entre {water['first_year']} e "
        f"{water['last_year']}), para uma variação de "
        f"{num(water['seasonal_range_mm'], 0)} mm entre as chuvas e a seca de cada "
        "ano. Vem dos satélites GRACE e GRACE-FO, que pesam pela gravidade a água "
        "do solo e dos aquíferos, combinados com um modelo numa grade de ~28 km: "
        "mostra o aquífero da região, não o poço do talhão."
    )
    if water["direction"] == "queda":
        text += (
            " Como a região mostra queda, quem pensa em irrigar ou abrir poço deve "
            "conferir a outorga e medir o nível do poço antes de contar com essa água."
        )
    else:
        text += " A região não mostra queda, o que não garante água para irrigação."
    return text + " Esse dado não muda as notas."


def _rotations(analysis: dict) -> str:
    comparison = analysis["comparacao"]
    priorities = analysis["perfil"]["priorities"]
    parts = ["## Rotação atual e alternativas", _economics(comparison)]
    parts.append(_rotation("Rotação atual", comparison["current"], priorities))
    for i, alternative in enumerate(comparison["alternatives"], 1):
        parts.append(_rotation(f"Alternativa {i}", alternative, priorities))
    return "\n\n".join(p for p in parts if p)


def _economics(comparison: dict) -> str:
    current = comparison["current"]
    if "renda" not in current["scores"]:
        return (
            "A renda não foi avaliada neste talhão (veja as lacunas): a nota total "
            "compara as rotações só pelos outros objetivos."
        )
    lines = [
        f"{e['name']}: preço {e['price_source']}; custo {e['cost_source']}."
        for e in comparison["economics"]
    ]
    text = (
        "**Margem em reais:** a margem é a receita (produtividade de referência "
        "vezes o preço) menos o custo variável da lavoura, em R$/ha por ano. É uma "
        "referência para comparar as rotações, não o lucro esperado da fazenda. "
        "A nota de renda vai de 0 a 1, e 1 é a rotação de maior margem entre as "
        "avaliadas para este talhão. De onde vêm preço e custo:\n\n" + _bullets(lines)
    )
    main = next(
        (e for e in comparison["economics"] if e["crop"] == current["system"]["verao"]),
        None,
    )
    if main and main.get("margin_low_r_ha") is not None:
        text += (
            f"\n\nSó o preço já move a conta: a margem da {main['name'].lower()} vai "
            f"de {reais(main['margin_low_r_ha'])}/ha na semana mais barata do ano a "
            f"{reais(main['margin_high_r_ha'])}/ha na mais cara."
        )
    if any("IBGE" in e["price_source"] for e in comparison["economics"]):
        text += (
            "\n\nAlguns preços vêm do IBGE: informe o preço que você recebe para "
            "refazer a conta."
        )
    return text


def _rotation(title: str, rotation: dict, priorities: dict) -> str:
    scores = rotation["scores"]
    versus = rotation.get("versus_current")
    head = f"### {title}: {rotation['label']}\n\nNota total {num(rotation['total'], 2)}"
    if versus:
        head += f" ({signed(versus['total'], 3)} em relação à rotação atual)"
    if rotation.get("margin_r_ha") is not None:
        head += f"; margem de {reais(rotation['margin_r_ha'])}/ha por ano"
        if rotation.get("margin_versus_current_r_ha") is not None:
            diff = rotation["margin_versus_current_r_ha"]
            head += (
                f" ({reais(abs(diff))}/ha "
                + ("acima" if diff >= 0 else "abaixo")
                + " da rotação atual)"
            )
    head += "."
    important = [k for k in GOALS if priorities.get(k, 0) >= IMPORTANT and k in scores]
    if versus:
        gains = [k for k in important if versus.get(k, 0) > 0]
        why = (
            "Melhora o que você mais quer: "
            + ", ".join(f"{GOALS[k]} {signed(versus[k])}" for k in gains)
            + "."
            if gains
            else "Está entre as de maior nota total para os seus pesos, mesmo sem "
            "melhorar nenhuma das suas prioridades principais."
        )
        benefits = [
            f"{GOALS[k].capitalize()}: {num(scores[k], 2)} ({signed(versus[k])})"
            for k in GOALS
            if k in scores and versus.get(k, 0) > 0
        ]
        losses = [
            f"{GOALS[k]} {num(abs(versus[k]), 2)} abaixo da rotação atual"
            for k in GOALS
            if k in scores and versus.get(k, 0) < 0
        ]
    else:
        why = (
            "É o que você planta hoje. Nas suas prioridades principais: "
            + (
                ", ".join(f"{GOALS[k]} {num(scores[k], 2)}" for k in important)
                or "nenhuma"
            )
            + "."
        )
        benefits = [
            f"{GOALS[k].capitalize()}: {num(scores[k], 2)}"
            for k in GOALS
            if k in scores and scores[k] >= 0.7
        ]
        losses = []
    risks = [*rotation["risks"]]
    if losses:
        risks.insert(0, "Perdas: " + "; ".join(losses) + ".")
    return "\n\n".join(
        [
            head,
            f"**Por que foi sugerida**\n\n{why}",
            "**Evidência**\n\n" + _bullets(rotation["evidence"]),
            "**Benefícios**\n\n" + (_bullets(benefits) or "- Nenhum ganho de nota."),
            "**Riscos e o que validar no campo**\n\n"
            + (_bullets(risks) or "- Nenhum risco específico nos dados."),
        ]
    )


def _two_years(comparison: dict) -> str:
    plans = comparison.get("two_year_plans") or []
    if not plans:
        return ""
    parts = [
        "## Plano de dois anos\n\nA rotação atual no ano 1 e outra no ano 2, "
        "alternando. O ano de quebra reduz a população de nematoides, e a soja do "
        "ano seguinte volta com menos pressão."
    ]
    for plan in plans:
        versus = plan["versus_current"]
        head = (
            f"### {plan['label']}\n\nNota {num(plan['total'], 2)} "
            f"({signed(versus['total'], 3)} em relação à rotação atual)"
        )
        if plan.get("margin_r_ha") is not None:
            diff = plan.get("margin_versus_current_r_ha") or 0
            head += (
                f"; margem de {reais(plan['margin_r_ha'])}/ha por ano "
                f"({reais(abs(diff))}/ha {'acima' if diff >= 0 else 'abaixo'} da "
                "rotação atual)"
            )
        head += "."
        losses = [
            f"{GOALS[k]} {num(abs(v), 2)} abaixo da rotação atual"
            for k, v in versus.items()
            if k in GOALS and v < 0
        ]
        lines = [*plan["evidence"]]
        if losses:
            lines.append("Perdas: " + "; ".join(losses) + ".")
        if plan.get("versus_best_one_year", 0) < 0:
            lines.append(
                "Uma das alternativas, repetida todo ano, tem nota maior "
                f"({num(abs(plan['versus_best_one_year']), 3)} acima): o plano troca "
                "parte dessa nota por manter a rotação atual em metade dos anos."
            )
        parts.append(
            head
            + "\n\n"
            + _bullets(lines)
            + "\n\n**Riscos**\n\n"
            + _bullets(plan["risks"])
        )
    return "\n\n".join(parts)


def _table(comparison: dict) -> str:
    rows = [comparison["current"], *comparison["alternatives"]]
    rows += comparison.get("two_year_plans") or []
    goals = [k for k in GOALS if k in comparison["current"]["scores"]]
    money = any(r.get("margin_r_ha") is not None for r in rows)
    header = ["Rotação", "Nota", *(GOALS[k].capitalize() for k in goals)]
    if money:
        header.append("Margem (R$/ha/ano)")
    lines = ["| " + " | ".join(header) + " |", "|" + "---|" * len(header)]
    for row in rows:
        cells = [row["label"], num(row["total"], 2)]
        cells += [num(row["scores"][k], 2) for k in goals]
        if money:
            margin = row.get("margin_r_ha")
            cells.append(num(margin, 0) if margin is not None else "-")
        lines.append("| " + " | ".join(cells) + " |")
    return "## Tabela-resumo\n\n" + "\n".join(lines)


def _common(comparison: dict) -> str:
    lines = [*comparison.get("regional_rules", []), *comparison.get("common_risks", [])]
    if not lines:
        return ""
    return "## O que vale para todas as rotações\n\n" + _bullets(lines)


def _gaps(comparison: dict) -> str:
    gaps = comparison.get("data_gaps") or []
    if not gaps:
        return ""
    return "## Lacunas de informação\n\n" + _bullets(gaps)
