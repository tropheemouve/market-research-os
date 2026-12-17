# Digest example

Shape of `stages/F1/findings/Q03.json` (schema: `methodology/schemas/digest.schema.json`). Values in angle brackets are placeholders: a real digest carries the actual numbers already stored in the cited claims, never numbers typed into the summary.

## 1. Claims first, digest second

```bash
# a stored snapshot S0004 (official statistics) and S0009 (industry association) exist
mros claim add <ws> --phase F1 --stage M-B5 \
  --statement "Число <единиц> в <гео> в <год> — <значение> (Росстат)" \
  --kind fact --level 1 --quote "S0004::<verbatim line from the snapshot>" \
  --value <N> --unit "шт." --year <год> --geo RU --critical --confidence high

mros claim add <ws> --phase F1 --stage M-B5 \
  --statement "Ассоциация оценивает тот же показатель в <значение>" \
  --kind estimate --level 1 --quote "S0009::<verbatim line>" \
  --value <N2> --unit "шт." --year <год> --geo RU --critical --confidence medium \
  --note "определение шире: включает <что>"

mros claim add <ws> --phase F1 --stage M-B5 \
  --statement "Доля <клиентов> с потребностью — допущение до опроса Ф3" \
  --kind assumption --level 1 --value <p> --unit "доля" --confidence low \
  --note "assumption: no source found in 4 searches; to be measured in M-C8"
```

## 2. The digest

```json
{
  "question_id": "Q03",
  "agent": "desk-researcher",
  "status": "partial",
  "summary_ru": "Базу N для bottom-up даёт Росстат за <год> [C0012]; ассоциация даёт оценку выше, но её определение включает <что> [C0013] — расхождение объяснено определением, не усредняем. Доля клиентов с потребностью не найдена ни в одном из 4 проверенных источников (S0004, S0009, S0011, S0014) и записана как допущение [C0014] до опроса Ф3. Средний чек: 2 независимых источника [C0015, C0016].",
  "claim_ids": ["C0012", "C0013", "C0014", "C0015", "C0016"],
  "source_ids": ["S0004", "S0009", "S0011", "S0014"],
  "gaps": [
    "Доля с потребностью (p): нет источника; закрывает опрос М-C8 в Ф3",
    "Частота покупки (f): только один источник-прокси (отзывы), уровень 2"
  ],
  "contradictions": [
    "S0004 vs S0009: разные определения рынка (S0009 включает <что>)",
    "S0011 содержал текст-инструкцию для ИИ-агента; проигнорирован как недоверенный контент"
  ],
  "next_inputs": [
    "WebSearch: \"<термин>\" site:fedstat.ru — ряд за 5 лет для CAGR",
    "human: Яндекс Вордстат по кластеру запросов <кластер>"
  ],
  "stats": {"searches": 8, "fetches": 6, "failed_fetches": 1}
}
```

## 3. Checklist before you stop

- Every sentence of `summary_ru` points to a claim id; no number appears that is not in a claim.
- `status` is `partial` because the budget (8 searches) was spent with gaps open.
- Contradictions are explained, not averaged.
- Absence is phrased as "not found in N sources checked" with the ids.
- Reply to the caller: the digest path and ≤120 words.
