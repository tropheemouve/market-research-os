# Gate review example (synthetic)

A synthetic, illustrative G5 review for an imagined workspace. Values and IDs are invented to show the format; they are not benchmarks and must never be reused as data.

## gate_check input (`gate-f5.json`)
```json
{"gate": "G5",
 "thresholds": [
   {"metric": "max_evidence_level", "op": ">=", "value": 4},
   {"metric": "customers_with_commitment_or_money", "op": ">=", "value": 5, "required_level": 4},
   {"metric": "smoke_lead_conversion", "op": ">=", "value": 0.04}],
 "measured": {
   "max_evidence_level": {"value": 5, "ref": "C0112", "evidence_level": 5},
   "customers_with_commitment_or_money": {"value": 7, "ref": "K0034", "evidence_level": 5},
   "smoke_lead_conversion": {"value": 0.028, "ref": "K0031", "evidence_level": 3}}}
```
Run: `mros calc gate_check --in gate-f5.json --ws <ws> --phase F5` → outcome `fail` (one threshold missed).

## gate.md

```markdown
# Ревью ворот Ф5

**Ворота:** G5 — XYZ-гипотезы выполнены; доказательства уровня «обязательство» или «деньги» от первых 5–10 клиентов плацдарма.

**Что проверяли:** H03 (заявка на лендинге с ценой), H05 (предзаказ по целевой цене), H07 (LOI с суммой и сроком у сегмента «малые склады»).

## Порог из Ф0 → факт

| Метрика | Порог | Факт | Уровень | Ссылка | Исход |
| --- | --- | --- | --- | --- | --- |
| max_evidence_level | ≥ 4 | 5 | 5 | [C0112] | pass |
| customers_with_commitment_or_money | ≥ 5 | 7 | 5 | [K0034] | pass |
| smoke_lead_conversion | ≥ 0.04 | 0.028 | 3 | [K0031] | fail |

**Максимальный уровень доказательств:** 5 — два предзаказа и пять LOI с суммой и сроком [C0112].

**Что опровергнуто:** H03 — конверсия лендинга в заявку ниже порога в обоих каналах [K0031]; проверяли также, не набраны ли LOI у знакомых команды — нет, все через скринер [C0109].

**Исход:** fail

**Рекомендация:** спрос с деньгами есть у узкой группы, но массовый канал не подтверждён. Не повторять тот же лендинг; проверить второе обещание из messaging house в одном канале при прочих равных.

**Решение:** pending-human

**Следующие гипотезы в работу:** H08 — обещание «экономия времени на инвентаризации» даст конверсию в заявку ≥ 4% в канале поиска; H09 — LOI конвертируются в оплату пилота.
```

Notes:
- `Исход` equals the calc outcome; F5 is a field phase, so `Решение` is never an automatic `advance`.
- `Что опровергнуто` names what was checked even when nothing is refuted.
- Every number in the table carries a claim or calc reference.
