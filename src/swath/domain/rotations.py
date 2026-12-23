"""Deterministic rotation scoring: every number the agents explain comes from here.

A rotation system is one agricultural year with up to three slots
(verao -> safrinha -> entressafra). Candidates are enumerated from the catalog,
checked for calendar conflicts, scored against the field's NASA-derived
climatology, then ranked by the farmer's priority weights. Two-year plans pair
the current year with another one and are reported when alternating beats
repeating the current rotation.
"""

from collections.abc import Mapping, Sequence
from itertools import product

from pydantic import BaseModel, Field

from swath.domain.climate import (
    IMERG_SOURCE,
    POWER_SOURCE,
    ClimateSummary,
    calendar_warning,
    crop_calendar,
)
from swath.domain.crops import (
    Crop,
    Slot,
    crops_for,
    load_catalog,
    regional_rules,
)
from swath.domain.economics import FAR_PANEL_KM, CropEconomics, in_brazil
from swath.domain.lab import (
    LOW_BASE_SATURATION_PCT,
    NEMATODE_NAMES,
    SCORED_NEMATODES,
    WILTING_POINT_MISMATCH,
    Nematode,
    NematodeCount,
    SoilTest,
    texture,
    wilting_point_from_clay,
)
from swath.domain.soil import SoilWater
from swath.domain.text import decimal, during, month_name
from swath.domain.vegetation import (
    MODIS_PIXEL_HA,
    VegetationSummary,
    looks_like_cropland,
)

EFFECTIVE_RAIN = 0.8
SAFRINHA_SOIL_CARRYOVER_MM = 80.0
"""Water stored in the profile at the end of the rains that a second crop can use."""
WATER_RISK_RATIO = 0.8
"""An annual-crop pixel greens up in the rains and browns in the dry season;
one that never greens (city, road) or never browns (forest) is not a field."""
MAX_TRANSITION_OVERLAP = 1
FALLOW_NEMATODE_HOST = 0.5
"""Fallow is not a clean break: volunteer plants and weeds keep hosting."""
NEMATODE_PRIORITY = 0.7
NEMATODE_HOST_RISK = 0.8
"""A shared month is a harvest/sowing hand-over, two would be a real conflict."""
BEST_BREAK_WEIGHT = 0.7
"""Two-year pest score: weight of the year with the better nematode break. One
season of non-host crops lets soybean return the next summer (Embrapa Soja,
Circular Técnica 202, 2024), so a clean break every other year counts for
most of a break every year."""
MIN_TWO_YEAR_GAIN = 0.01
"""Shown only if it beats repeating the current rotation by this much."""
TWO_YEAR_PLANS = 2

# Score weights. /references shows these same numbers, so change them here only.
WATER_FIT_WEIGHT = 0.6
"""Water score: weight of the worst crop's rain fit; the rest is total demand."""
DROUGHT_SOFTENING = 0.5
"""Share of a crop's rain shortfall its drought tolerance makes up, at tolerance 1."""
YEAR_WATER_MM = 1400.0
"""A year whose crops need this much water scores 0 on total demand."""
EROSIVE_COVER_WEIGHT = 0.4
COVERED_MONTHS_WEIGHT = 0.3
STRAW_WEIGHT = 0.3
FULL_STRAW_T_HA = 15.0
"""Straw over the year that scores 1 on the soil's straw part."""
FAMILY_WEIGHT = 0.25
"""Pest score added per plant family beyond the first."""
SUPPRESSOR_BONUS = 0.4
BREAK_WEIGHT = 0.35
"""Pest score of a break after summer that hosts no nematode at all."""
HEAT_RISK_DAYS = 10.0
HEAT_RISK_SENSITIVITY = 0.4
FROST_RISK_DAYS = 1.0
FROST_RISK_SENSITIVITY = 0.6
"""A crop at least this sensitive gets a risk line from this many days a cycle."""
VIABILITY_DROUGHT_CREDIT = 0.2
"""Viability: rain fit credited per unit of drought tolerance."""
HEAT_FULL_DAYS = 30.0
HEAT_PENALTY = 0.4
"""Viability lost by a fully heat-sensitive crop at HEAT_FULL_DAYS hot days."""
FROST_FULL_DAYS = 5.0
FROST_PENALTY = 0.6
"""Viability lost by a fully frost-sensitive crop at FROST_FULL_DAYS frost days."""
REFERENCE_MARGIN_R_HA = 10_000.0
"""Margin that scores 1 on income when no comparison sets one (assess called
alone). compare() uses the best margin among this field's candidates instead,
so income reads as "share of the most profitable rotation here"."""


def reais(value: float) -> str:
    """R$ with the Brazilian thousands separator."""
    return f"R$ {value:,.0f}".replace(",", ".")


class Priorities(BaseModel):
    """0-1 weights the farmer gives each goal; 0 ignores it."""

    agua: float = Field(
        0.5, ge=0, le=1, description="usar menos água / reduzir risco hídrico"
    )
    solo: float = Field(
        0.5, ge=0, le=1, description="cobertura, palha, erosão, matéria orgânica"
    )
    nitrogenio: float = Field(0.3, ge=0, le=1, description="balanço de nitrogênio")
    pragas: float = Field(
        0.3, ge=0, le=1, description="quebrar ciclos de pragas e nematoides"
    )
    renda: float = Field(0.7, ge=0, le=1, description="renda por hectare")
    forragem: float = Field(0.0, ge=0, le=1, description="alimento para o gado")


class Constraints(BaseModel):
    has_livestock: bool = False
    excluded_crops: list[str] = Field(default_factory=list)


class RotationSystem(BaseModel):
    verao: str | None = None
    safrinha: str | None = None
    entressafra: str | None = None

    def crop_ids(self) -> list[str]:
        return [c for c in (self.verao, self.safrinha, self.entressafra) if c]

    def label(self) -> str:
        catalog = load_catalog()
        parts = [catalog[c].name for c in self.crop_ids()]
        return " → ".join(parts) + ("" if self.entressafra else " → pousio")


class CropWater(BaseModel):
    crop: str
    months: list[int]
    need_mm: float
    available_mm: float
    ratio: float
    heat_stress_days: float
    """Days with Tmax >= 35 °C in the crop's months, whatever the crop."""
    heat_sensitivity: float
    """0-1: how much those hot days hurt this crop (heat-tolerant covers ~0.1)."""
    frost_risk_days: float
    frost_sensitivity: float
    soil_carryover_mm: float = 0.0
    """Water left in the soil that a second crop starts with (0 for the first)."""
    soil_carryover_driest_year_mm: float | None = None
    soil_carryover_source: str | None = None


class RotationAssessment(BaseModel):
    system: RotationSystem
    label: str
    is_current: bool = False
    total: float
    scores: dict[str, float]
    """0-1 per goal: agua, solo, nitrogenio, pragas, renda, forragem."""
    viability: float
    """0-1 climate risk multiplier applied to the weighted score."""
    covered_months: list[int]
    bare_months: list[int]
    water: list[CropWater]
    evidence: list[str]
    risks: list[str]
    versus_current: dict[str, float] | None = None
    """Alternatives only: each goal score minus the current rotation's (and the
    total), so gains and losses are stated, not inferred."""
    margin_r_ha: float | None = None
    """Yearly margin over variable cost (R$/ha), when prices and costs exist."""
    margin_versus_current_r_ha: float | None = None


class TwoYearAssessment(BaseModel):
    """Two different one-year systems alternated on the same field."""

    years: list[RotationSystem]
    label: str
    total: float
    scores: dict[str, float]
    """Mean of the two years per goal, except pragas (best break weighs most)."""
    viability: float
    year_totals: list[float]
    """Each year's own total, as if it were repeated every year."""
    evidence: list[str]
    risks: list[str]
    versus_current: dict[str, float] | None = None
    versus_best_one_year: float
    """Total minus the best single rotation repeated every year: negative when
    some alternative, repeated, would score higher than alternating."""
    margin_r_ha: float | None = None
    """Mean yearly margin over the two years (R$/ha)."""
    margin_versus_current_r_ha: float | None = None


class Comparison(BaseModel):
    current: RotationAssessment
    alternatives: list[RotationAssessment]
    two_year_plans: list[TwoYearAssessment] = Field(default_factory=list)
    """The current rotation in year 1 and another system in year 2, when
    alternating beats repeating the current rotation; empty otherwise."""
    candidates_evaluated: int
    regional_rules: list[str]
    """Constraints common to every rotation (e.g. soybean-free period)."""
    common_risks: list[str]
    """Risks that every compared rotation shares (usually from the summer crop
    they all keep), lifted out so the report states them once."""
    data_gaps: list[str]
    economics: list[CropEconomics] = Field(default_factory=list)
    """Margin of each crop in the compared rotations, with price and cost source."""


def shifted(months: list[int], shift: int) -> list[int]:
    """The same window moved by whole months, wrapping around the year."""
    return [(m - 1 + shift) % 12 + 1 for m in months]


def occupied_months(system: RotationSystem, shift: int = 0) -> dict[str, list[int]]:
    """Months each crop holds the field, with the catalog's windows moved by
    shift months (crop_calendar) to follow this point's rainy season."""
    catalog = load_catalog()
    slots = {
        Slot.VERAO: system.verao,
        Slot.SAFRINHA: system.safrinha,
        Slot.ENTRESSAFRA: system.entressafra,
    }
    return {
        cid: shifted(catalog[cid].slots[slot], shift)
        for slot, cid in slots.items()
        if cid
    }


def conflict(system: RotationSystem) -> str | None:
    """Why the system cannot exist on one field in one year, if it cannot."""
    catalog = load_catalog()
    if system.verao and Slot.VERAO not in catalog[system.verao].slots:
        return f"{system.verao} não é cultura de verão"
    if system.safrinha and Slot.SAFRINHA not in catalog[system.safrinha].slots:
        return f"{system.safrinha} não é cultura de safrinha"
    if system.entressafra:
        cover = catalog[system.entressafra]
        if Slot.ENTRESSAFRA not in cover.slots:
            return f"{system.entressafra} não é cobertura de entressafra"
        if system.safrinha and system.safrinha not in cover.consortium_with:
            return f"{cover.name} não se consorcia com {system.safrinha}"
    months = occupied_months(system)
    first = set(months.get(system.verao, [])) if system.verao else set()
    second = set(months.get(system.safrinha, [])) if system.safrinha else set()
    cover_months = (
        set(months.get(system.entressafra, [])) if system.entressafra else set()
    )
    # The cover is sown into the second crop, so only the first crop can clash with it.
    if (
        len(first & second) > MAX_TRANSITION_OVERLAP
        or len(first & cover_months) > MAX_TRANSITION_OVERLAP
    ):
        return "ciclos se sobrepõem no calendário"
    return None


def soil_carryover(
    months: list[int], climate: ClimateSummary, soil: SoilWater | None
) -> tuple[float, float | None, str]:
    """Stored water a second crop draws on once the rains stop: SMAP's readily
    available water in the first dry month of its window, or a fixed guess."""
    dry = [m for m in months if climate.month(m).water_balance_mm < 0]
    month = dry[0] if dry else months[-1]
    if soil is None or month not in soil.readily_available_mm:
        return SAFRINHA_SOIL_CARRYOVER_MM, None, "valor fixo do modelo"
    return (
        soil.readily_available_mm[month],
        soil.driest_year_mm[month],
        f"{soil.source}, mês {month}",
    )


def crop_water(
    crop: Crop,
    months: list[int],
    climate: ClimateSummary,
    after_first_crop: bool,
    soil: SoilWater | None = None,
) -> CropWater:
    rain = sum(climate.month(m).rain_mm for m in months)
    carryover, driest, source = (
        soil_carryover(months, climate, soil) if after_first_crop else (0.0, None, None)
    )
    available = EFFECTIVE_RAIN * rain + carryover
    return CropWater(
        soil_carryover_mm=carryover,
        soil_carryover_driest_year_mm=driest,
        soil_carryover_source=source,
        crop=crop.id,
        months=months,
        need_mm=crop.water_need_mm,
        available_mm=round(available, 0),
        ratio=round(available / crop.water_need_mm, 2),
        heat_stress_days=round(
            sum(climate.month(m).heat_stress_days for m in months), 1
        ),
        heat_sensitivity=crop.heat_sensitivity,
        frost_risk_days=round(sum(climate.month(m).frost_risk_days for m in months), 1),
        frost_sensitivity=crop.frost_sensitivity,
    )


def assess(
    system: RotationSystem,
    climate: ClimateSummary,
    vegetation: VegetationSummary | None,
    priorities: Priorities,
    constraints: Constraints,
    is_current: bool = False,
    soil: SoilWater | None = None,
    nematodes: Sequence[NematodeCount] = (),
    economics: Mapping[str, CropEconomics] | None = None,
    reference_margin: float = REFERENCE_MARGIN_R_HA,
) -> RotationAssessment:
    catalog = load_catalog()
    crops = [catalog[c] for c in system.crop_ids()]
    months = occupied_months(system, crop_calendar(climate).shift_months)
    water = [
        crop_water(
            catalog[cid], ms, climate, after_first_crop=cid != system.verao, soil=soil
        )
        for cid, ms in months.items()
    ]
    covered = sorted({m for ms in months.values() for m in ms})
    bare = [m for m in range(1, 13) if m not in covered]
    evidence: list[str] = []
    risks: list[str] = []

    # Water: worst crop fit, softened by drought tolerance, plus total demand.
    fits = []
    for w, crop in zip(water, crops, strict=True):
        fit = min(1.0, w.ratio)
        fits.append(fit + crop.drought_tolerance * (1 - fit) * DROUGHT_SOFTENING)
        evidence.append(
            f"{crop.name}, {during(w.months)}: chuva efetiva+reserva"
            f" ≈ {w.available_mm:.0f} mm"
            f" vs necessidade ≈ {w.need_mm:.0f} mm (razão {decimal(w.ratio, 2)})"
        )
        if w.ratio < WATER_RISK_RATIO:
            risks.append(
                f"Déficit hídrico provável para {crop.name}: só {w.ratio:.0%} da "
                f"necessidade coberta pela chuva média {during(w.months)}."
            )
        if (
            w.heat_stress_days >= HEAT_RISK_DAYS
            and crop.heat_sensitivity >= HEAT_RISK_SENSITIVITY
        ):
            risks.append(
                f"{crop.name}: ~{w.heat_stress_days:.0f} dias/ciclo com máxima ≥ 35 °C."
            )
        if (
            w.frost_risk_days >= FROST_RISK_DAYS
            and crop.frost_sensitivity >= FROST_RISK_SENSITIVITY
        ):
            risks.append(
                f"{crop.name}: ~{decimal(w.frost_risk_days, 1)} dias/ciclo com "
                "mínima ≤ 2 °C."
            )
    total_need = sum(c.water_need_mm for c in crops)
    agua = WATER_FIT_WEIGHT * min(fits, default=1.0) + (1 - WATER_FIT_WEIGHT) * max(
        0.0, 1 - total_need / YEAR_WATER_MM
    )

    # Soil: rain-weighted cover (erosive rains on bare soil) + straw.
    rain_total = sum(m.rain_mm for m in climate.months) or 1
    erosive_cover = sum(climate.month(m).rain_mm for m in covered) / rain_total
    residue = sum(c.residue_t_ha for c in crops)
    solo = (
        EROSIVE_COVER_WEIGHT * erosive_cover
        + COVERED_MONTHS_WEIGHT * len(covered) / 12
        + STRAW_WEIGHT * min(1.0, residue / FULL_STRAW_T_HA)
    )
    evidence.append(
        f"Cobertura viva em {len(covered)}/12 meses; "
        f"protege {erosive_cover:.0%} da chuva "
        f"anual; palha estimada {residue:.0f} t/ha."
    )
    if bare:
        evidence.append(f"Sem cultura viva {during(bare)}.")

    n_balance = sum(c.n_supply for c in crops) - sum(c.n_demand for c in crops)
    nitrogenio = max(0.0, min(1.0, (n_balance + 1) / 2))

    # Pests: family diversity, a suppressor crop, and above all what grows in the
    # break after the summer crop: a good nematode host there keeps the soybean
    # nematode population fed all year instead of breaking its cycle.
    # Without a lab report, the root-lesion nematode stands for them all.
    confirmed = confirmed_nematodes(nematodes)
    species = confirmed or [Nematode.PRATYLENCHUS]
    families = {c.family for c in crops}
    suppressor = any(c.nematode_suppressor for c in crops)
    break_crops = [catalog[c] for c in (system.safrinha, system.entressafra) if c]

    def crop_host(crop: Crop) -> float:
        return max(crop.host(s) for s in species)

    break_host = max(map(crop_host, break_crops), default=FALLOW_NEMATODE_HOST)
    summer_crop = catalog[system.verao] if system.verao else None
    if summer_crop and Nematode.HETERODERA in confirmed:
        # The cyst nematode multiplies on the summer soybean itself: Embrapa
        # (Circular Técnica 202) breaks it with one summer of a non-host crop.
        break_host = max(break_host, summer_crop.heterodera_host)
    pragas = min(
        1.0,
        FAMILY_WEIGHT * (len(families) - 1)
        + (SUPPRESSOR_BONUS if suppressor else 0.0)
        + BREAK_WEIGHT * (1 - break_host),
    )

    def species_host(s: Nematode) -> float:
        return max((c.host(s) for c in break_crops), default=FALLOW_NEMATODE_HOST)

    evidence.append(
        "Hospedabilidade depois do verão"
        f"{' (espécies do laudo)' if confirmed else ''}: "
        + "; ".join(
            f"{NEMATODE_NAMES[s]} {decimal(species_host(s), 1)}" for s in species
        )
        + " (0 = não hospeda/supressora, 1 = ótima hospedeira)."
    )
    cares = confirmed or priorities.pragas >= NEMATODE_PRIORITY
    if cares and break_host >= NEMATODE_HOST_RISK:
        hosts = ", ".join(
            c.name for c in break_crops if crop_host(c) >= NEMATODE_HOST_RISK
        )
        if confirmed:
            # One sentence per species, naming only the crops that feed it:
            # corn feeds the root-lesion nematode, not the cyst nematode.
            for s in confirmed:
                feeding = [
                    c.name for c in break_crops if c.host(s) >= NEMATODE_HOST_RISK
                ]
                if feeding:
                    risks.append(
                        f"O laudo confirma {NEMATODE_NAMES[s]}, e "
                        f"{', '.join(feeding)} multiplica(m) esse nematoide depois "
                        "do verão: o sistema tende a manter ou aumentar a população."
                    )
        else:
            risks.append(
                f"Nematoides são prioridade, mas {hosts} multiplica(m) "
                "Pratylenchus na entressafra: o sistema tende a manter ou aumentar a "
                "população. Confirmar a espécie com análise nematológica."
            )
    for crop in crops:
        for found in confirmed:
            caveat = crop.host_caveats.get(found)
            if caveat and caveat not in risks:
                risks.append(caveat)
    summer = catalog[system.verao] if system.verao else None
    if (
        summer
        and Nematode.HETERODERA in confirmed
        and summer.heterodera_host >= NEMATODE_HOST_RISK
    ):
        risks.append(
            f"{summer.name} é hospedeira do nematoide de cisto, confirmado no laudo: "
            "usar cultivar resistente à raça presente na área."
        )

    margins = crop_margins(crops, economics)
    margin = sum(m.margin_r_ha for m in margins) if margins is not None else None
    if margin is not None and margins is not None:
        renda = min(1.0, max(0.0, margin / max(reference_margin, 1.0)))
        parts = "; ".join(f"{m.name} {reais(m.margin_r_ha)}" for m in margins)
        evidence.append(
            f"Renda: margem sobre o custo variável ≈ {reais(margin)}/ha/ano "
            f"({parts or 'pousio'})."
        )
    else:
        # No margin, no income score: the total weighs only the other goals.
        renda = None
    forragem = (
        max((c.forage for c in crops), default=0.0)
        if constraints.has_livestock
        else 0.0
    )

    scores = {
        "agua": agua,
        "solo": solo,
        "nitrogenio": nitrogenio,
        "pragas": pragas,
        "forragem": forragem,
    }
    if renda is not None:
        scores["renda"] = renda

    viability = 1.0
    for w, crop in zip(water, crops, strict=True):
        fit = min(1.0, w.ratio + crop.drought_tolerance * VIABILITY_DROUGHT_CREDIT)
        viability *= 0.5 + 0.5 * fit
        heat = min(1.0, w.heat_stress_days / HEAT_FULL_DAYS)
        viability *= 1 - crop.heat_sensitivity * heat * HEAT_PENALTY
        frost = min(1.0, w.frost_risk_days / FROST_FULL_DAYS)
        viability *= 1 - crop.frost_sensitivity * frost * FROST_PENALTY

    weighted = _weighted(scores, priorities)

    if is_current and vegetation and looks_like_cropland(vegetation):
        observed = vegetation.low_cover_months
        evidence.append(
            f"NDVI MODIS ({vegetation.first_date:%Y}-{vegetation.last_date:%Y}): "
            f"cobertura baixa (NDVI < 0,45) {during(observed)}; pico de verde em "
            f"{month_name(vegetation.peak_month)}."
        )
        # Sowing and harvest months are legitimately brown, so only the middle of
        # each cycle must look green, and only declared fallow must look bare.
        should_be_green = {m for ms in months.values() for m in ms[1:-1]}
        disagree = sorted(
            (should_be_green & set(observed)) | (set(bare) - set(observed))
        )
        if disagree:
            risks.append(
                "O NDVI observado não bate com o calendário informado "
                f"{during(disagree)}: confirmar datas reais de plantio/colheita."
            )

    for crop in crops:
        risks.extend(f"{crop.name}: {note}" for note in crop.notes)

    return RotationAssessment(
        system=system,
        label=system.label(),
        is_current=is_current,
        total=round(weighted * viability, 3),
        scores={k: round(v, 2) for k, v in scores.items()},
        viability=round(viability, 2),
        covered_months=covered,
        bare_months=bare,
        water=water,
        evidence=evidence,
        risks=risks,
        margin_r_ha=margin,
    )


def crop_margins(
    crops: Sequence[Crop], economics: Mapping[str, CropEconomics] | None
) -> list[CropEconomics] | None:
    """Each crop's margin, or None when any crop of the system has none."""
    if not economics or not all(c.id in economics for c in crops):
        return None
    return [economics[c.id] for c in crops]


def best_margin(
    systems: Sequence[RotationSystem], economics: Mapping[str, CropEconomics] | None
) -> float:
    """The highest yearly margin among the systems: income 1 on this field."""
    catalog = load_catalog()
    totals = [
        sum(m.margin_r_ha for m in margins)
        for s in systems
        if (margins := crop_margins([catalog[c] for c in s.crop_ids()], economics))
        is not None
    ]
    return max(totals, default=REFERENCE_MARGIN_R_HA)


def _weighted(scores: dict[str, float], priorities: Priorities) -> float:
    weights = priorities.model_dump()
    weight_sum = sum(weights[k] for k in scores) or 1
    return sum(weights[k] * scores[k] for k in scores) / weight_sum


def assess_two_years(
    first: RotationAssessment,
    second: RotationAssessment,
    priorities: Priorities,
) -> TwoYearAssessment:
    """Scores two one-year assessments alternated on the same field."""
    years = (first, second)
    scores = {
        goal: sum(a.scores[goal] for a in years) / 2
        for goal in first.scores
        if goal in second.scores
    }
    best, worst = sorted(a.scores["pragas"] for a in years)[::-1]
    scores["pragas"] = BEST_BREAK_WEIGHT * best + (1 - BEST_BREAK_WEIGHT) * worst
    viability = sum(a.viability for a in years) / 2
    label = f"Ano 1: {first.label}; ano 2: {second.label}"

    def by_year(goal: str, name: str) -> str:
        return (
            f"{name}: {decimal(first.scores[goal], 2)} no ano 1 e "
            f"{decimal(second.scores[goal], 2)} no ano 2"
        )

    evidence = [
        by_year("pragas", "Pragas")
        + f" (nota do plano {decimal(scores['pragas'], 2)}): uma safra de verão sem "
        "hospedeira reduz a população de nematoides e deixa a soja voltar no ano "
        "seguinte com menos pressão (Embrapa Soja, Circular Técnica 202).",
        by_year("agua", "Água") + f" (média {decimal(scores['agua'], 2)}).",
    ]
    if "renda" in scores:
        evidence.insert(
            1,
            by_year("renda", "Renda")
            + f" (média {decimal(scores['renda'], 2)})"
            + (
                f"; margem de {reais(first.margin_r_ha)}/ha no ano 1 e "
                f"{reais(second.margin_r_ha)}/ha no ano 2."
                if first.margin_r_ha is not None and second.margin_r_ha is not None
                else "."
            ),
        )
    risks = list(dict.fromkeys([*first.risks, *second.risks]))
    year_margins = [a.margin_r_ha for a in years if a.margin_r_ha is not None]
    return TwoYearAssessment(
        margin_r_ha=(
            round(sum(year_margins) / 2) if len(year_margins) == len(years) else None
        ),
        years=[first.system, second.system],
        label=label,
        total=round(_weighted(scores, priorities) * viability, 3),
        scores={k: round(v, 2) for k, v in scores.items()},
        viability=round(viability, 2),
        year_totals=[first.total, second.total],
        evidence=evidence,
        risks=risks,
        versus_best_one_year=0.0,
    )


def best_two_year_plans(
    current: RotationAssessment,
    candidates: Sequence[RotationAssessment],
    priorities: Priorities,
    limit: int = TWO_YEAR_PLANS,
) -> list[TwoYearAssessment]:
    """The farmer's rotation in year 1 and a different system in year 2.

    Kept only when alternating beats repeating the current rotation every year,
    best first, with a distinct second crop in each partner year."""
    best_single = max(a.total for a in [current, *candidates])
    plans = []
    for partner in candidates:
        if partner.system.verao is None or partner.system == current.system:
            continue
        plan = assess_two_years(current, partner, priorities)
        plan.versus_best_one_year = round(plan.total - best_single, 3)
        if plan.total - current.total >= MIN_TWO_YEAR_GAIN:
            plans.append(plan)
    plans.sort(key=lambda p: p.total, reverse=True)
    chosen: list[TwoYearAssessment] = []
    seen_second: set[str | None] = {current.system.safrinha}
    for plan in plans:
        key = plan.years[1].safrinha
        if key in seen_second:
            continue
        chosen.append(plan)
        seen_second.add(key)
        if len(chosen) == limit:
            break
    return chosen


def enumerate_systems(constraints: Constraints) -> list[RotationSystem]:
    excluded = set(constraints.excluded_crops)

    def options(slot: Slot) -> list[str | None]:
        return [None, *(c.id for c in crops_for(slot) if c.id not in excluded)]

    systems = []
    for verao, safrinha, entressafra in product(
        options(Slot.VERAO), options(Slot.SAFRINHA), options(Slot.ENTRESSAFRA)
    ):
        system = RotationSystem(verao=verao, safrinha=safrinha, entressafra=entressafra)
        if verao and conflict(system) is None:
            systems.append(system)
    return systems


def confirmed_nematodes(nematodes: Sequence[NematodeCount]) -> list[Nematode]:
    """Species in the lab report that the catalog can score, in report order."""
    species = dict.fromkeys(n.species for n in nematodes)
    return [s for s in species if s in SCORED_NEMATODES]


def lab_gaps(
    nematodes: Sequence[NematodeCount],
    soil_test: SoilTest | None,
    soil: SoilWater | None,
) -> list[str]:
    """What the missing (or partial) lab reports leave generic."""
    gaps = []
    if not nematodes:
        gaps.append(
            "Sem laudo nematológico: a nota de pragas usa a hospedabilidade ao "
            "nematoide das lesões (Pratylenchus brachyurus), padrão do catálogo."
        )
    unscored = [n for n in nematodes if n.species not in SCORED_NEMATODES]
    if unscored:
        names = " e ".join(NEMATODE_NAMES[n.species] for n in unscored)
        gaps.append(
            f"O laudo cita {names}, que o catálogo ainda não pontua: confirmar com "
            "o agrônomo quais culturas multiplicam esse nematoide."
        )
    if soil_test is None:
        gaps.append(
            "Sem análise de solo do talhão: textura e fertilidade (MO, P, K, V%) "
            "não foram conferidas."
        )
    elif soil_test.clay_pct is not None and soil is not None:
        expected = wilting_point_from_clay(soil_test.clay_pct)
        if abs(expected - soil.wilting_point_m3_m3) > WILTING_POINT_MISMATCH:
            gaps.append(
                f"A análise de solo indica textura {texture(soil_test.clay_pct)} "
                f"({soil_test.clay_pct:.0f}% de argila), mas o modelo do SMAP supõe "
                "um solo com ponto de murcha de "
                f"{decimal(soil.wilting_point_m3_m3, 2)} "
                f"m³/m³ (o esperado para essa argila seria ~{decimal(expected, 2)}): a "
                "reserva de água da safrinha pode não representar este talhão."
            )
    return gaps


def compare(
    current: RotationSystem,
    climate: ClimateSummary,
    vegetation: VegetationSummary | None,
    priorities: Priorities,
    constraints: Constraints,
    alternatives: int = 3,
    soil: SoilWater | None = None,
    nematodes: Sequence[NematodeCount] = (),
    soil_test: SoilTest | None = None,
    economics: Mapping[str, CropEconomics] | None = None,
) -> Comparison:
    """Scores the current system and every feasible candidate, then keeps the
    best alternatives with distinct second crops so the comparison stays diverse."""
    problem = conflict(current)
    if problem:
        raise ValueError(f"rotação atual inválida: {problem}")
    systems = [s for s in enumerate_systems(constraints) if s != current]
    reference = best_margin([current, *systems], economics)
    current_assessment = assess(
        current,
        climate,
        vegetation,
        priorities,
        constraints,
        True,
        soil=soil,
        nematodes=nematodes,
        economics=economics,
        reference_margin=reference,
    )

    ranked = sorted(
        (
            assess(
                s,
                climate,
                None,
                priorities,
                constraints,
                soil=soil,
                nematodes=nematodes,
                economics=economics,
                reference_margin=reference,
            )
            for s in systems
        ),
        key=lambda a: a.total,
        reverse=True,
    )
    chosen: list[RotationAssessment] = []
    seen_second: set[str | None] = {current.safrinha}
    for candidate in ranked:
        key = candidate.system.safrinha
        if key in seen_second:
            continue
        chosen.append(candidate)
        seen_second.add(key)
        if len(chosen) == alternatives:
            break

    warning = calendar_warning(climate)
    calendar = crop_calendar(climate)
    gaps = [
        *([warning] if warning else []),
        *(
            [
                f"Janelas de plantio ajustadas à chuva do ponto: {calendar.reason}. "
                "Os meses de cada cultura nas evidências já estão deslocados; "
                "confirmar com as datas de plantio da região."
            ]
            if calendar.shift_months and not warning
            else []
        ),
        *lab_gaps(nematodes, soil_test, soil),
        "NDVI MODIS de 250 m mistura talhões vizinhos, estradas e reservas.",
    ]
    # The cropland test expects the Cerrado's bare dry season; where winter
    # crops keep the field green it would call a farm a forest.
    if vegetation and not warning and not looks_like_cropland(vegetation):
        values = vegetation.monthly_ndvi.values()
        gaps.append(
            f"O NDVI médio do ponto varia só entre {decimal(min(values), 2)} e "
            f"{decimal(max(values), 2)} ao longo do ano, sem o ciclo verde-seco de uma "
            "lavoura anual: o pixel pode "
            "ser cidade, estrada ou mata. Conferir as coordenadas."
        )
    if vegetation and vegetation.pixels_not_cropland:
        gaps.append(
            f"{vegetation.pixels_not_cropland} dos {vegetation.pixels} pixels de "
            "250 m dentro do contorno do talhão não têm o ciclo de uma lavoura "
            "anual (reserva, sede, estrada ou contorno desenhado largo demais). "
            "O NDVI médio mistura essas áreas."
        )
    if vegetation and vegetation.area_ha and vegetation.area_ha < MODIS_PIXEL_HA:
        gaps.append(
            f"O talhão tem {decimal(vegetation.area_ha, 1)} ha, menos que um pixel "
            f"do MODIS ({decimal(MODIS_PIXEL_HA, 1)} ha): o NDVI vem do pixel mais "
            "próximo do centro e inclui áreas vizinhas, então diz pouco sobre "
            "este talhão."
        )
    if climate.rainy_season is None:
        gaps.append("Não foi possível estimar o início das chuvas por ano.")
    if soil is None:
        gaps.append(
            "A água guardada no solo para a safrinha é um valor fixo do modelo "
            f"({SAFRINHA_SOIL_CARRYOVER_MM:.0f} mm): a umidade do solo do SMAP não "
            "estava disponível para este ponto."
        )
    gauge = "comparar com o pluviômetro da fazenda."
    if climate.rain_source == POWER_SOURCE:
        gaps.append(
            "A chuva, o início das chuvas e os veranicos vieram só do NASA POWER "
            "(grade de ~50 km), porque o GPM IMERG (~10 km) não estava disponível "
            f"para este ponto: {gauge}"
        )
    elif climate.rain_source == IMERG_SOURCE:
        gaps.append(
            "O início das chuvas e os veranicos vieram do NASA POWER (grade de "
            "~50 km): a série diária do GPM IMERG não estava disponível, só a "
            f"mensal. A chuva por satélite é uma estimativa: {gauge}"
        )
    else:
        gaps.append(
            "A chuva, o início das chuvas e os veranicos vêm do GPM IMERG diário, "
            "uma estimativa por satélite numa grade de ~10 km, não a chuva medida "
            f"no talhão: {gauge}"
        )
    for alternative in chosen:
        if alternative.margin_r_ha is not None and current_assessment.margin_r_ha:
            alternative.margin_versus_current_r_ha = round(
                alternative.margin_r_ha - current_assessment.margin_r_ha
            )
        alternative.versus_current = {
            goal: round(score - current_assessment.scores[goal], 2)
            for goal, score in alternative.scores.items()
            if goal in current_assessment.scores
        } | {"total": round(alternative.total - current_assessment.total, 3)}

    two_year = best_two_year_plans(current_assessment, ranked, priorities)
    for plan in two_year:
        if plan.margin_r_ha is not None and current_assessment.margin_r_ha:
            plan.margin_versus_current_r_ha = round(
                plan.margin_r_ha - current_assessment.margin_r_ha
            )
        plan.versus_current = {
            goal: round(score - current_assessment.scores[goal], 2)
            for goal, score in plan.scores.items()
            if goal in current_assessment.scores
        } | {"total": round(plan.total - current_assessment.total, 3)}

    compared = [current_assessment, *chosen]
    assessments: list[RotationAssessment | TwoYearAssessment] = [*compared, *two_year]
    common = [
        r for r in current_assessment.risks if all(r in a.risks for a in compared)
    ]
    for assessment in assessments:
        assessment.risks = [r for r in assessment.risks if r not in common]
    if (
        soil_test
        and soil_test.base_saturation_pct is not None
        and soil_test.base_saturation_pct < LOW_BASE_SATURATION_PCT
    ):
        common.append(
            f"Saturação por bases (V%) de {soil_test.base_saturation_pct:.0f}%, "
            f"abaixo de {LOW_BASE_SATURATION_PCT:.0f}%: corrigir a acidez do solo "
            "vem antes da escolha da rotação; a calagem deve ser definida com o "
            "agrônomo."
        )

    compared_crops = {
        cid
        for a in assessments
        for system in (a.years if isinstance(a, TwoYearAssessment) else [a.system])
        for cid in system.crop_ids()
    }
    used = [e for cid, e in (economics or {}).items() if cid in compared_crops]
    gaps.extend(
        income_gaps(
            used,
            priced=current_assessment.margin_r_ha is not None,
            abroad=not in_brazil(climate.latitude, climate.longitude),
        )
    )

    return Comparison(
        current=current_assessment,
        alternatives=chosen,
        two_year_plans=two_year,
        candidates_evaluated=len(systems) + 1,
        regional_rules=regional_rules(),
        common_risks=common,
        data_gaps=gaps,
        economics=used,
    )


def income_gaps(
    used: Sequence[CropEconomics], priced: bool, abroad: bool = False
) -> list[str]:
    """What the reader should know about the income numbers."""
    if abroad:
        return [
            "Renda não avaliada: o talhão fica fora do Brasil, e os custos da "
            "CONAB e os preços da CONAB e do IBGE são do Brasil; sem margem, a "
            "nota total conta só os outros objetivos."
        ]
    if not priced:
        return [
            "Renda não avaliada: sem custo da CONAB perto do talhão ou sem preço "
            "de alguma cultura, não há margem, e a nota total conta só os outros "
            "objetivos."
        ]
    gaps = [
        "Renda é a margem sobre o custo variável (sem depreciação, arrendamento "
        "nem frete próprio), com produtividade e custo de referência, não os da "
        "fazenda: o resultado real depende da produtividade e do preço de venda."
    ]
    if any(e.price_source.startswith("IBGE") for e in used):
        gaps.append(
            "Alguns preços são a média recebida no último ano do IBGE; "
            "informar o preço que a fazenda recebe deixa a renda mais certa."
        )
    local = [e for e in used if "ajustado a" in e.price_source]
    if local:
        gaps.append(
            "O preço do estado foi levado ao município pela diferença média do "
            "último ano do IBGE (Produção Agrícola Municipal): a diferença de "
            "uma safra para outra pode ser outra."
        )
    borrowed = [e for e in used if "sem cotação em" in e.price_source]
    if borrowed:
        gaps.append(
            "Sem cotação no estado do talhão, o preço é o do estado do painel da "
            "CONAB mais próximo: " + ", ".join(e.name for e in borrowed) + "."
        )
    far = [e for e in used if e.panel_km and e.panel_km > FAR_PANEL_KM]
    if far:
        gaps.append(
            "Custo de painel da CONAB distante do talhão: "
            + "; ".join(f"{e.name} ({e.cost_source})" for e in far)
            + "."
        )
    estimated = [e.name for e in used if e.estimate]
    if estimated:
        gaps.append(
            "Custo sem planilha da CONAB, estimado pelo projeto: "
            + ", ".join(estimated)
            + "."
        )
    return gaps
