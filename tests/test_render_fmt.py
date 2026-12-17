import pytest

from mros.render.fmt import (
    fmt_compact,
    fmt_date,
    fmt_money,
    fmt_num,
    fmt_pct,
    fmt_range,
    fmt_share,
    fmt_value,
    quote,
    typograph,
)

NB = " "
CASES = [
    (fmt_num(1234.5), f"1{NB}234,5"),
    (fmt_num(1234.0), f"1{NB}234"),
    (fmt_num(-14), "−14"),
    (fmt_num(0.0), "0"),
    (fmt_num(1234567.891, 2), f"1{NB}234{NB}567,89"),
    (fmt_money(1234567.8, "RUB"), f"1,2{NB}млн{NB}₽"),
    (fmt_money(850000, "RUB"), f"850{NB}тыс.{NB}₽"),
    (fmt_money(3.4e9, "RUB"), f"3,4{NB}млрд{NB}₽"),
    (fmt_money(950, "RUB"), f"950{NB}₽"),
    (fmt_money(-2e6, "RUB"), f"−2{NB}млн{NB}₽"),
    (fmt_pct(12.5), f"12,5{NB}%"),
    (fmt_share(0.125), f"12,5{NB}%"),
    (fmt_range(10, 15, "%"), f"10–15{NB}%"),
    (fmt_compact(2_500), f"2,5{NB}тыс."),
    (fmt_value(2.4, "ratio"), "×2,4"),
    (fmt_value(31_200_000, "м²"), f"31,2{NB}млн{NB}м²"),
    (fmt_date("2026-11-01"), f"1{NB}ноября{NB}2026"),
    (quote("МТБ"), "«МТБ»"),
]


@pytest.mark.parametrize("got,expected", CASES)
def test_ru_formatting(got, expected):
    assert got == expected


def test_nan_and_none_render_as_dash():
    assert fmt_num(float("nan")) == "—" and fmt_num(None) == "—" and fmt_money(None) == "—"


def test_typograph():
    out = typograph("Рынок в России вырос на 5 % и -3 млн")
    assert f"в{NB}России" in out and f"на{NB}5" in out and f"5{NB}%" in out and "−3" in out
