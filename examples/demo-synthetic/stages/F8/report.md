# F8. Решение и переход в Delivery — SYNTHETIC

> **SYNTHETIC — вымышленные данные для проверки конвейера.** Рынок, компании и цифры придуманы.

## Вывод

Заходить на рынок: 78 баллов из 100 [C0070], ни одно стоп-правило не сработало. Условие: до масштабной рекламы подтвердить опросом долю клиник с проблемой, потому что этап «Считаем, сколько таких» сделан на допущениях.

## Ответы на вопросы фазы

| № | Задание | Статус | Ссылки |
|---|---|---|---|
| 1 | Fill the scorecard and compare with the criteria. | answered | [C0070] |
| 2 | Team pre-mortem: 'a year later the direction failed — | answered | [C0070] |
| 3 | Decision: go, go with conditions, pivot (what exactly changes | answered | [C0070] |
| 4 | On go: PRD, story map and Now/Next/Later roadmap GTM | answered | [C0070] |
| 5 | One-page report by the pyramid principle and a backlog | answered | [C0070] |
| 6 | Metrics that in days will confirm the decision or | answered | [C0070] |

## Ключевые числа

- Итоговая оценка по 10 критериям — 78 баллов [C0070].

```chart
data: data/scorecard.json
```

## Доказательства

Спрос подтверждён предоплатами [C0058], экономика — [C0067].

## Решение

Запускать с условием: через 90 дней удержание не ниже допущения F7 [C0067]; иначе — возврат к F7. Pre-mortem: главный риск — отток после первого месяца.

<!-- mros:allow-number 90 -->

## Пробелы и допущения

- Удержание измеряется в первые 90 дней после запуска.

## Ворота

Исход G8 — pass [K0030].
