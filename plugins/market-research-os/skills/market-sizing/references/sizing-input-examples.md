# Sizing input examples

JSON inputs for `mros calc <name> --in <file>.json --ws <ws> --phase F1`. Key names are exactly those read by `src/mros/calc/sizing.py`.

**The numbers below are illustrative placeholders that show the shape and the arithmetic, not market data.** In a real run every value comes from a claim in the ledger and is cited as `{"value": <number>, "claim": "C####"}`; a value with no claim must first be recorded as a `kind=assumption` claim (`--confidence low`, note why). Shares are decimals in 0–1. Keep one year, one currency and one geo per file.

After each calc, record the output as a derived claim, e.g.:

```bash
mros claim add <ws> --phase F1 --stage M-B5 --statement "SAM bottom-up: <значение> руб./год, <число> клиентов" \
  --kind derived --level 1 --derived-from K0007 --value <value> --unit "RUB/year" --year <год> --currency RUB --geo RU --critical
```

## top_down

Category volume × chain of share filters. Every filter cites a claim; with no filters the calc warns `NO_FILTERS`.

```json
{
  "base": {"value": 500000000000, "claim": "C0021"},
  "unit": "RUB/year",
  "filters": [
    {"name": "сегмент <тип клиентов>", "share": {"value": 0.35, "claim": "C0022"}},
    {"name": "гео <регион>", "share": {"value": 0.12, "claim": "C0023"}}
  ]
}
```

Result keys: `value`, `unit`, `steps[]` (value after each filter). Here: 500 bn × 0.35 × 0.12 → `value` 21 bn.

## bottom_up

SAM = N × p × f × P̄. `N` customers inside the M-A2 boundaries, `p` share with the need (0–1), `f` purchases per year, `price` average ticket.

```json
{
  "N": {"value": 1200000, "claim": "C0031"},
  "p": {"value": 0.15, "claim": "C0032"},
  "f": {"value": 1, "claim": "C0033"},
  "price": {"value": 85000, "claim": "C0034"},
  "unit": "RUB/year"
}
```

Result keys: `customers` (N × p), `purchases` (N × p × f), `value`. Report `customers` next to money. In F1, `p` and `f` are usually assumption claims; in F3 they are the survey-measured shares.

## supply_side

Σ known players' revenues + tail. Use either `tail_share` (tail as a share of the total market, < 1) or `tail_value` (absolute). Player revenue must be revenue **in this market definition**; if only legal-entity revenue is known, record the mismatch in the claim note.

```json
{
  "players": [
    {"name": "<игрок 1>", "revenue": {"value": 4200000000, "claim": "C0041"}},
    {"name": "<игрок 2>", "revenue": {"value": 2900000000, "claim": "C0042"}},
    {"name": "<игрок 3>", "revenue": {"value": 1100000000, "claim": "C0043"}}
  ],
  "tail_share": {"value": 0.4, "claim": "C0044"}
}
```

Result keys: `known`, `tail`, `value`, `players`. Formula with `tail_share`: total = Σ known / (1 − tail_share). Without players the calc warns `NO_PLAYERS`.

## triangulate

Compare independent estimates of the **same layer, year and currency**. Cite the derived claims recorded from the previous calcs.

```json
{
  "values": [
    {"name": "top_down", "value": {"value": 21000000000, "claim": "C0051"}},
    {"name": "bottom_up", "value": {"value": 15300000000, "claim": "C0052"}},
    {"name": "supply_side", "value": {"value": 13700000000, "claim": "C0053"}}
  ]
}
```

Result: `min`, `max`, `ratio` = max/min, `flag`: CONSISTENT (≤2), CHECK (≤3), DIVERGENT (>3). With fewer than 2 values: `INSUFFICIENT`. CHECK/DIVERGENT → find the broken assumption; do not average; add `## Расхождение оценок` to the report.

## tam_sam_som

SAM = TAM × Π(`sam_filters`). SOM from capacity — either sales capacity:

```json
{
  "tam": {"value": 21000000000, "claim": "C0051"},
  "sam_filters": [
    {"name": "наша модель и цена", "share": {"value": 0.6, "claim": "C0061"}},
    {"name": "гео запуска", "share": {"value": 0.3, "claim": "C0062"}}
  ],
  "capacity": {
    "reps": {"value": 4, "claim": "C0063"},
    "deals_per_rep_per_year": {"value": 60, "claim": "C0064"},
    "years": 3,
    "avg_deal": {"value": 85000, "claim": "C0034"}
  }
}
```

(SOM = reps × deals_per_rep_per_year × years × avg_deal) — or channel capacity:

```json
{
  "tam": {"value": 21000000000, "claim": "C0051"},
  "sam_filters": [{"name": "гео запуска", "share": {"value": 0.3, "claim": "C0062"}}],
  "capacity": {"channel_customers": {"value": 900, "claim": "C0065"}, "avg_deal": {"value": 85000, "claim": "C0034"}}
}
```

(SOM = channel_customers × avg_deal; channel_customers comes from channel reach × conversion claims, e.g. a channel test in F5/F6 or a stated assumption in F1.)

Avoid `"som_share": 0.01` — a round share with no capacity gives the warning `ROUND_SHARE_WITHOUT_CAPACITY`. Other warnings: `SOM_EXCEEDS_SAM`, `SOM_MISSING`. Result keys: `tam`, `sam`, `som`, `som_basis`, `som_share_of_sam`, `steps`.

## cagr

```json
{"start": {"value": 9800000000, "claim": "C0071"}, "end": {"value": 13700000000, "claim": "C0072"}, "years": 4}
```

Result: `cagr` = (end/start)^(1/years) − 1. `start` and `end` from one consistent series (same source, definition, currency basis); `years` = number of yearly intervals between them.

## sensitivity

Vary each input low/high in a target calc, others at base. `target` is any calculator name; `base` is that calc's full input; `output` is the result key to track; `vary` maps input name → `[low, high]`.

```json
{
  "target": "bottom_up",
  "output": "value",
  "base": {
    "N": {"value": 1200000, "claim": "C0031"},
    "p": {"value": 0.15, "claim": "C0032"},
    "f": {"value": 1, "claim": "C0033"},
    "price": {"value": 85000, "claim": "C0034"}
  },
  "vary": {
    "p": [0.08, 0.25],
    "f": [0.5, 1.5],
    "price": [60000, 110000]
  }
}
```

Result: `base_output`, `rows[]` (`input`, `low`, `high`, `out_low`, `out_high`, `spread`) sorted by spread, `top_drivers` (first three). Low/high bounds must themselves be justified: the range between sources, a confidence interval from a survey, or a stated assumption. The `top_drivers` become the field validation list.

## Chart data

`stages/F1/data/tam.json` (2–4 levels, values from the tam_sam_som calc):

```json
{
  "type": "tam",
  "title": "<вывод: SAM выше или ниже порога>",
  "subtitle": "руб./год · <год> · база",
  "currency": "RUB",
  "calc_id": "K0009",
  "data": {"levels": [
    {"label": "TAM", "value": 21000000000},
    {"label": "SAM", "value": 3780000000, "note": "модель, цена, гео"},
    {"label": "SOM (3 года)", "value": 61200000, "note": "мощность продаж"}
  ]}
}
```

`stages/F1/data/tornado.json` (rows copied from the sensitivity output):

```json
{
  "type": "tornado",
  "title": "<вывод: какое допущение решает>",
  "subtitle": "SAM, руб./год · низкое / высокое значение входа",
  "calc_id": "K0010",
  "data": {
    "base_value": 15300000000,
    "output_unit": "RUB/year",
    "rows": [
      {"label": "Доля с потребностью p", "low": 0.08, "high": 0.25, "out_low": 8160000000, "out_high": 25500000000},
      {"label": "Частота f", "low": 0.5, "high": 1.5, "out_low": 7650000000, "out_high": 22950000000}
    ]
  }
}
```

Embed each in the report with a fenced block whose info string is `chart` and content `data: data/tam.json` (or `data/tornado.json`).
