import pytest

from mros.checks.numbers import Num, matches, parse_numbers

CASES = [
    ("1 234,5 млн ₽", [1_234_500_000.0]),
    ("1 234,5 млн ₽", [1_234_500_000.0]),
    ("12,5 %", [12.5]),
    ("12,5%", [12.5]),
    ("3 млрд", [3e9]),
    ("×2,4", [2.4]),
    ("10–15 %", [10.0, 15.0]),
    ("2,9–3,4 млрд ₽", [2.9e9, 3.4e9]),
    ("−14%", [-14.0]),
    ("850 тыс. ₽", [850_000.0]),
    ("350 тысяч рублей", [350_000.0]),
    ("5 000 домов", [5000.0]),
    ("±10 п.п.", [10.0]),
    ("1,2 трлн", [1.2e12]),
]
SKIPPED = ["в 2026 году", "1 ноября 2026", "3-й квартал", "12 интервью", "этап M-B5 и фаза F1", "C0012 и S0003"]


@pytest.mark.parametrize("text,expected", CASES)
def test_parse_ru_formats(text, expected):
    assert [n.value for n in parse_numbers(text)] == pytest.approx(expected)


@pytest.mark.parametrize("text", SKIPPED)
def test_non_market_numbers_are_skipped(text):
    assert parse_numbers(text) == []


def test_percent_flag_and_range_inherits_unit():
    a, b = parse_numbers("10–15 %")
    assert a.pct and b.pct
    first = parse_numbers("2,9–3,4 млрд")[0]
    assert first.scale == 1e9 and first.decimals == 1


def test_matching_respects_display_precision():
    n = Num("1,2 млн", 1.2e6, 1, 1e6, False, False)
    assert matches(n, [1_234_567]) and not matches(n, [1_300_000])
    pct = Num("60 %", 60.0, 0, 1.0, True, False)
    assert matches(pct, [0.6]) and matches(pct, [60]) and not matches(pct, [0.7])
    neg = Num("14 %", 14.0, 0, 1.0, True, False)
    assert matches(neg, [-14])
