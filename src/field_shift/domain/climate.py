"""Turns NASA POWER daily weather into the monthly climatology rotations need."""

import math
from collections import defaultdict
from datetime import date, timedelta
from statistics import fmean

from pydantic import BaseModel

HEAT_STRESS_C = 35.0
FROST_RISK_C = 2.0
DRY_DAY_MM = 1.0
ONSET_WINDOW_DAYS = 5
ONSET_MIN_MM = 30.0
ONSET_FOLLOW_DAYS = 30
ONSET_FOLLOW_MIN_MM = 60.0


class DailyWeather(BaseModel):
    day: date
    rain_mm: float
    tmax_c: float
    tmin_c: float
    root_zone_wetness: float


class MonthClimate(BaseModel):
    month: int
    rain_mm: float
    et0_mm: float
    water_balance_mm: float
    heat_stress_days: float
    frost_risk_days: float
    root_zone_wetness: float


class SeasonTrend(BaseModel):
    """How the start of the rainy season moved over the record."""

    onset_by_year: dict[int, date]
    early_mean_onset: str
    recent_mean_onset: str
    shift_days: float
    """Positive: the rains start later in the recent half of the record."""


POWER_SOURCE = "NASA POWER (grade de ~50 km)"
IMERG_DAILY_SOURCE = "GPM IMERG diário (grade de 0,1°, ~10 km)"
IMERG_SOURCE = "GPM IMERG mensal (grade de 0,1°, ~10 km)"
MIN_DAILY_COVERAGE = 0.95
"""Share of the record's days IMERG must cover to replace POWER's rain."""


class ClimateSummary(BaseModel):
    latitude: float
    longitude: float
    first_year: int
    last_year: int
    months: list[MonthClimate]
    annual_rain_mm: float
    annual_rain_recent_vs_early_pct: float
    longest_wet_season_dry_spell_days: float
    """Mean, per season, of the longest run of dry days between December and March."""
    rainy_season: SeasonTrend | None
    rain_source: str = POWER_SOURCE
    """Where rain comes from. With daily IMERG every rain figure does; with
    monthly IMERG only monthly rain and the water balance do, and the daily
    indicators (rainy-season onset, dry spells) stay on NASA POWER."""
    power_annual_rain_mm: float | None = None
    """NASA POWER annual rain, kept for comparison when IMERG replaced it."""

    def month(self, number: int) -> MonthClimate:
        return self.months[number - 1]


def extraterrestrial_radiation_mm(latitude: float, day_of_year: int) -> float:
    """FAO-56 Ra, expressed as equivalent evaporation (mm/day)."""
    phi = math.radians(latitude)
    dr = 1 + 0.033 * math.cos(2 * math.pi * day_of_year / 365)
    delta = 0.409 * math.sin(2 * math.pi * day_of_year / 365 - 1.39)
    ws = math.acos(max(-1.0, min(1.0, -math.tan(phi) * math.tan(delta))))
    ra_mj = (
        (24 * 60 / math.pi)
        * 0.0820
        * dr
        * (
            ws * math.sin(phi) * math.sin(delta)
            + math.cos(phi) * math.cos(delta) * math.sin(ws)
        )
    )
    return 0.408 * ra_mj


def hargreaves_et0_mm(day: DailyWeather, latitude: float) -> float:
    tmean = (day.tmax_c + day.tmin_c) / 2
    spread = max(day.tmax_c - day.tmin_c, 0.0)
    ra = extraterrestrial_radiation_mm(latitude, day.day.timetuple().tm_yday)
    return 0.0023 * (tmean + 17.8) * math.sqrt(spread) * ra


def summarize_climate(
    days: list[DailyWeather], latitude: float, longitude: float
) -> ClimateSummary:
    if not days:
        raise ValueError("no weather days to summarize")
    years = sorted({d.day.year for d in days})
    per_month: dict[tuple[int, int], list[DailyWeather]] = defaultdict(list)
    for d in days:
        per_month[(d.day.year, d.day.month)].append(d)

    months = []
    for m in range(1, 13):
        buckets = [per_month[(y, m)] for y in years if per_month[(y, m)]]
        rain = fmean(sum(x.rain_mm for x in b) for b in buckets)
        et0 = fmean(sum(hargreaves_et0_mm(x, latitude) for x in b) for b in buckets)
        months.append(
            MonthClimate(
                month=m,
                rain_mm=round(rain, 1),
                et0_mm=round(et0, 1),
                water_balance_mm=round(rain - et0, 1),
                heat_stress_days=round(
                    fmean(sum(x.tmax_c >= HEAT_STRESS_C for x in b) for b in buckets), 1
                ),
                frost_risk_days=round(
                    fmean(sum(x.tmin_c <= FROST_RISK_C for x in b) for b in buckets), 1
                ),
                root_zone_wetness=round(
                    fmean(x.root_zone_wetness for b in buckets for x in b), 2
                ),
            )
        )

    annual = {y: sum(d.rain_mm for d in days if d.day.year == y) for y in years}
    half = len(years) // 2
    early, recent = years[:half] or years, years[half:] or years
    early_rain = fmean(annual[y] for y in early)
    recent_rain = fmean(annual[y] for y in recent)

    return ClimateSummary(
        latitude=latitude,
        longitude=longitude,
        first_year=years[0],
        last_year=years[-1],
        months=months,
        annual_rain_mm=round(fmean(annual.values()), 0),
        annual_rain_recent_vs_early_pct=round(100 * (recent_rain / early_rain - 1), 1),
        longest_wet_season_dry_spell_days=round(_mean_wet_season_dry_spell(days), 1),
        rainy_season=_rainy_season_trend(days, latitude),
    )


def _mean_wet_season_dry_spell(days: list[DailyWeather]) -> float:
    by_season: dict[int, list[DailyWeather]] = defaultdict(list)
    for d in days:
        if d.day.month == 12:
            by_season[d.day.year + 1].append(d)
        elif d.day.month <= 3:
            by_season[d.day.year].append(d)
    spells = []
    for season_days in by_season.values():
        longest = run = 0
        for d in sorted(season_days, key=lambda x: x.day):
            run = run + 1 if d.rain_mm < DRY_DAY_MM else 0
            longest = max(longest, run)
        spells.append(longest)
    return fmean(spells) if spells else 0.0


def _rainy_season_trend(
    days: list[DailyWeather], latitude: float
) -> SeasonTrend | None:
    """Onset: first day from Aug 15 with >= 30 mm in 5 days and >= 60 mm in the
    following 30 days. Southern hemisphere (Cerrado calendar) only."""
    if latitude >= 0:
        return None
    rain = {d.day: d.rain_mm for d in days}
    onsets: dict[int, date] = {}
    for year in sorted({d.day.year for d in days}):
        start = date(year, 8, 15)
        for offset in range(0, 150):
            day = start + timedelta(days=offset)
            window = [
                rain.get(day + timedelta(days=i)) for i in range(ONSET_WINDOW_DAYS)
            ]
            follow = [
                rain.get(day + timedelta(days=ONSET_WINDOW_DAYS + i))
                for i in range(ONSET_FOLLOW_DAYS)
            ]
            if any(v is None for v in window + follow):
                break
            if sum(window) >= ONSET_MIN_MM and sum(follow) >= ONSET_FOLLOW_MIN_MM:
                onsets[year] = day
                break
    if len(onsets) < 4:
        return None
    years = sorted(onsets)
    half = len(years) // 2

    def mean_offset(ys: list[int]) -> float:
        return fmean((onsets[y] - date(y, 8, 15)).days for y in ys)

    early, recent = mean_offset(years[:half]), mean_offset(years[half:])
    return SeasonTrend(
        onset_by_year=onsets,
        early_mean_onset=_as_day_month(early),
        recent_mean_onset=_as_day_month(recent),
        shift_days=round(recent - early, 1),
    )


def _as_day_month(offset_days: float) -> str:
    return (date(2001, 8, 15) + timedelta(days=round(offset_days))).strftime("%d/%m")


def with_daily_rain(
    days: list[DailyWeather], rain: dict[date, float]
) -> list[DailyWeather] | None:
    """POWER days with IMERG's daily rain in place of POWER's, or None when
    IMERG misses too many days for the daily indicators to be trusted."""
    covered = sum(d.day in rain for d in days)
    if not days or covered < MIN_DAILY_COVERAGE * len(days):
        return None
    return [
        d.model_copy(update={"rain_mm": rain[d.day]}) if d.day in rain else d
        for d in days
    ]


def with_satellite_rain(
    summary: ClimateSummary, monthly_rain: dict[date, float]
) -> ClimateSummary:
    """Replaces monthly rain and water balance with GPM IMERG totals.

    A month enters the climatology only with at least half the years observed;
    the annual figures use only complete years.
    """
    years = range(summary.first_year, summary.last_year + 1)
    months = []
    for current in summary.months:
        values = [
            monthly_rain[date(y, current.month, 1)]
            for y in years
            if date(y, current.month, 1) in monthly_rain
        ]
        if len(values) * 2 < len(years):
            return summary
        rain = fmean(values)
        months.append(
            current.model_copy(
                update={
                    "rain_mm": round(rain, 1),
                    "water_balance_mm": round(rain - current.et0_mm, 1),
                }
            )
        )
    annual = {
        y: sum(monthly_rain[date(y, m, 1)] for m in range(1, 13))
        for y in years
        if all(date(y, m, 1) in monthly_rain for m in range(1, 13))
    }
    if not annual:
        return summary
    complete = sorted(annual)
    half = len(complete) // 2
    early, recent = complete[:half] or complete, complete[half:] or complete
    change = fmean(annual[y] for y in recent) / fmean(annual[y] for y in early) - 1
    return summary.model_copy(
        update={
            "months": months,
            "annual_rain_mm": round(fmean(annual.values()), 0),
            "annual_rain_recent_vs_early_pct": round(100 * change, 1),
            "rain_source": IMERG_SOURCE,
            "power_annual_rain_mm": summary.annual_rain_mm,
        }
    )


DRY_WINTER_MM = 40.0
"""Mean June-August rain below which a point has the Cerrado's dry winter.
Recorded Cerrado fields get 4 to 14 mm a month in those months."""


def calendar_warning(climate: ClimateSummary) -> str | None:
    """Why the catalog's Cerrado calendar (rainy summer, safrinha until the
    dry season, dry winter fallow) may not hold here, or None if it does."""
    if climate.latitude >= 0:
        return (
            "O ponto fica no hemisfério norte, onde as estações são invertidas: "
            "o calendário do catálogo, que é o do Cerrado, não vale aqui."
        )
    winter = fmean(climate.month(m).rain_mm for m in (6, 7, 8))
    if winter < DRY_WINTER_MM:
        return None
    return (
        "O catálogo usa o calendário do Cerrado: verão chuvoso e inverno seco, com "
        f"menos de {DRY_WINTER_MM:.0f} mm por mês de junho a agosto. Aqui chovem "
        f"{winter:.0f} mm por mês nesses meses, então as janelas de plantio e o "
        "pousio de inverno podem ser outros, e culturas de inverno (trigo, aveia) "
        "não estão no catálogo. Use a comparação com cautela."
    )
