from datetime import date

from field_shift.data.economics_build import WEEKS, _week_end, weekly_prices

HEADER = (
    "produto;classificao_produto;id_produto;uf;regiao;ano;mes;"
    "data_inicial_final_semana;semana;dsc_nivel_comercializacao;valor_produto_kg"
)


def _row(product, kind, uf, start, end, level, value):
    return (
        f"{product:<25};{kind:<20};1;{uf:<10};CENTRO-OESTE;2026;1;"
        f"{start} - {end}  ;1;{level};{value}"
    )


def _weeks(n, last=date(2026, 12, 11)):
    from datetime import timedelta

    for i in range(n):
        end = last - timedelta(weeks=i)
        start = end - timedelta(days=4)
        yield start.strftime("%d-%m-%Y"), end.strftime("%d-%m-%Y")


def test_the_week_ends_on_the_friday():
    assert _week_end("09-03-2026 - 13-03-2026  ") == date(2026, 3, 13)


def test_weekly_prices_keep_the_producer_price_of_the_last_year():
    lines = [HEADER]
    for i, (start, end) in enumerate(_weeks(WEEKS + 10)):
        value = "2,40" if i < WEEKS else "9,99"  # older than a year: left out
        lines.append(
            _row("SOJA", "EM GRÃOS", "MT", start, end, "PREÇO RECEBIDO P/ PR", value)
        )
        lines.append(_row("SOJA", "EM GRÃOS", "MT", start, end, "ATACADO", "3,00"))
        lines.append(
            _row("MILHO", "DE PIPOCA", "MT", start, end, "PREÇO RECEBIDO P/ PR", "1,60")
        )
    lines.append(
        _row(
            "SOJA",
            "EM GRÃOS",
            "MT",
            "07-12-2026",
            "11-12-2026",
            "PREÇO RECEBIDO P/ PR",
            "3,00",
        )
    )
    # A state quoted only a few weeks is not a series.
    for start, end in _weeks(5):
        lines.append(
            _row("SOJA", "EM GRÃOS", "GO", start, end, "PREÇO RECEBIDO P/ PR", "2,00")
        )

    prices = weekly_prices("\r\n".join(lines))

    assert set(prices) == {"soja"}
    mt = prices["soja"]["MT"]
    assert mt["weeks"] == WEEKS
    assert mt["latest_week"] == "2026-12-11"
    assert mt["latest_r_per_kg"] == 2.7  # two quotes that week: their mean
    assert mt["low_r_per_kg"] == 2.4 and mt["high_r_per_kg"] == 2.7
    assert 2.4 < mt["r_per_kg"] < 2.41
    assert "GO" not in prices["soja"]
