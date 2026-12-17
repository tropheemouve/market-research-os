# PESTEL template

Per factor 3–5 items (M-B3 task 1). Every item cites claims; an item with no claim is a hypothesis and is listed in «Пробелы и допущения».

## Matrix

| Factor | Item (RU, one line) | Direction (+/−) | Strength 1–5 | Horizon | Claims | Implication for the decision |
|---|---|---|---|---|---|---|
| P — Политические | | | | | [C####] | |
| E — Экономические | | | | | | |
| S — Социальные | | | | | | |
| T — Технологические | | | | | | |
| E — Экологические | | | | | | |
| L — Правовые | | | | | | |

**Strength scale (working convention):** 1 = background, no effect on the decision; 3 = changes a parameter of the model (price, cost, timing); 5 = can block or enable entry by itself. A strength-5 negative item is a candidate blocking factor for the M-B3 gate.

**Horizon:** use explicit periods (e.g. «до 1 года», «1–3 года», «3+ лет») rather than "short/long".

**Implication** is mandatory: "so what for this decision". An item without an implication is removed.

## Trend vs fad test (M-B3 task 3)

| Signal | Trend (years) | Fad (months) |
|---|---|---|
| 5-year search interest (Google Trends; Вордстат via human) | Sustained rise or plateau after rise | Spike and decay |
| Search volume dynamics by cluster | Several related queries grow together | One query spikes |
| Investments / funding | Repeated rounds over years, several players | One announced round, press-driven |
| Vacancies | Growing roles across several employers | None or one employer |
| Regulation / standards | Being written or adopted | Absent |

Record the series as claims (with year), compute growth with `mros calc cagr`, and state the verdict: тренд / мода / недостаточно данных.

## Why-now paragraph

One paragraph, 3–5 sentences: what changed in the last 1–3 years (technology, regulation, behaviour, prices, infrastructure), why it makes the solution possible or necessary now, and what would make the window close. Every sentence ends with a claim id.

## Macro block (M-B3 task 5)

| Indicator | Value | Year | Source claim | Why it matters here |
|---|---|---|---|---|
| Exchange rate (if costs and revenue differ in currency) | | | | |
| Inflation | | | | |
| Key/policy rate (credit-financed purchases) | | | | |
| Real incomes / purchasing power of the target group | | | | |

## Chart data (`stages/F1/data/pestel.json`)

```json
{
  "type": "pestel",
  "title": "<вывод словами, не меньше трёх слов>",
  "subtitle": "сила 1–5 · горизонт · знак влияния",
  "source_ids": ["C0031", "C0032"],
  "data": {"factors": [
    {"key": "P", "name_ru": "Политические", "items": [
      {"text": "<пункт>", "sign": "-", "strength": 4, "horizon": "1–3 года"}
    ]}
  ]}
}
```

Embed in the report with a fenced block whose info string is `chart` and content `data: data/pestel.json`.
