# Codebook example for `mros ingest survey`

Schema: `methodology/schemas/survey-codebook.schema.json`. Required: `name`, `population`, `sample_source`, `bias_note`, `columns`. Each column: `name`, `type` (categorical | numeric | text), optional `required`, `values`, `question_ru`. Column names must match the CSV headers; categorical values outside `values` are rejected on ingest.

```yaml
name: ua_wave1
population: "Владельцы и бухгалтеры малых розничных магазинов в РФ, которые сами закрывают месяц"
sample_source: "Онлайн-панель + рассылка по двум отраслевым сообществам"
bias_note: "Панель смещена к активным интернет-пользователям; сообщества — к более вовлечённым владельцам"
fielded: "2026-11-01"
columns:
  - name: resp_id
    type: text
    required: true
  - name: segment
    type: categorical
    required: true
    values: [retail_1_5, retail_6_20, online_shop]
    question_ru: "Какой у вас тип бизнеса и сколько сотрудников?"
  - name: role
    type: categorical
    required: true
    values: [decides, influences, uses]
    question_ru: "Какова ваша роль в выборе решения для учёта?"
  - name: problem_reconciliation
    type: categorical
    required: true
    values: ["yes", "no", "hard_to_say"]
    question_ru: "За последние 3 месяца вы сверяли банковские выписки вручную?"
  - name: freq_3m
    type: numeric
    question_ru: "Сколько раз за последние 3 месяца вы это делали?"
  - name: spend_last_month_rub
    type: numeric
    question_ru: "Сколько вы потратили на эту задачу за последний месяц, руб.?"
  - name: current_solution
    type: categorical
    values: [excel, accounting_software, outsourced_accountant, manual_paper, other, hard_to_say]
    question_ru: "Чем вы пользовались в последний раз?"
  - name: attention_check
    type: categorical
    values: [rarely, often, never, always]
    question_ru: "Чтобы показать, что вы внимательно читаете, выберите «редко»"
  - name: duration_sec
    type: numeric
    required: true
  - name: other_text
    type: text
    required: false
```

Quote "yes"/"no" in YAML so they stay strings. `required` defaults to true on ingest: set `required: false` only for columns that may be absent from the CSV. After ingest the CSV and codebook are stored under `field/surveys/<name>.*` in the workspace.

## Calc inputs

Sample size per group:

```json
{"margins": [0.10, 0.07, 0.05], "p": 0.5}
```

Cross-tab of problem incidence by segment (from the ingested CSV path or inline rows):

```json
{"csv": "field/surveys/ua_wave1.csv", "row": "problem_reconciliation", "col": "segment"}
```

Single share with a Wilson interval:

```json
{"successes": 64, "n": 118}
```

Run each with `mros calc <name> --in <file>.json --ws <ws> --phase F3`, then cite the calc as `[K…]` and create derived claims with `--derived-from`.
