"""Numbers and months the way the report reads them in Brazilian Portuguese.

The domain's evidence, risk and gap sentences go to the farmer as they are, in
the conversation (through the LLM) and in the form's report, so they use the
decimal comma, the thousands dot and month names, never Python's defaults.
"""

from collections.abc import Iterable

MONTH_NAMES = (
    "janeiro",
    "fevereiro",
    "março",
    "abril",
    "maio",
    "junho",
    "julho",
    "agosto",
    "setembro",
    "outubro",
    "novembro",
    "dezembro",
)


def decimal(value: float, digits: int = 1) -> str:
    """1.915,0 and 0,59: decimal comma, thousands dot."""
    text = f"{value:,.{digits}f}"
    return text.replace(",", "_").replace(".", ",").replace("_", ".")


def month_name(month: int) -> str:
    return MONTH_NAMES[int(month) - 1]


def during(months: Iterable[int]) -> str:
    """When, in words: "em março", "de outubro a janeiro", "em fevereiro e de
    junho a outubro". Months follow the given order, so a cycle that crosses
    the year (10, 11, 12, 1) reads as one stretch."""
    runs: list[list[int]] = []
    for m in months:
        if runs and m == runs[-1][-1] % 12 + 1:
            runs[-1].append(m)
        else:
            runs.append([m])
    parts = []
    single = False  # the previous part was a lone month, already after "em"
    for run in runs:
        if len(run) >= 3:
            parts.append(f"de {month_name(run[0])} a {month_name(run[-1])}")
            single = False
            continue
        for m in run:
            parts.append(month_name(m) if single else f"em {month_name(m)}")
            single = True
    if not parts:
        return "em nenhum mês"
    return parts[0] if len(parts) == 1 else ", ".join(parts[:-1]) + " e " + parts[-1]
