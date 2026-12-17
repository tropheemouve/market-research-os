# Графики

Все графики отчёта `index.html` рисует модуль `plugins/market-research-os/src/mros/render/lieflat/` — порт шаблонов Lieflat Charts. Движок кладёт рядом с пустым `<svg data-chart="…">` данные графика в JSON, а `lieflat.js` рисует его в браузере, когда график попадает на экран. Нажатие на график проигрывает его заново. Данные графика проверяются схемой из `plugins/market-research-os/methodology/schemas/charts/<тип>.schema.json`.

Пример всех типов в обеих темах — `examples/lieflat-gallery.html` (`uv run python scripts/build_gallery.py`).

## Какой тип для чего

| Тип в данных | Шаблон Lieflat | Когда использовать |
|---|---|---|
| `tam` | L13 hourglass stream | расчёт размера рынка сверху вниз: от всего рынка к сегменту |
| `funnel` | L13 hourglass stream | воронка: сколько проходит с шага на шаг |
| `tornado` | F12 dumbbell queue | чувствительность: какое допущение сильнее всего двигает результат |
| `price_ladder` | F6 paired rungs | цены альтернатив «от» и «до» |
| `strategy_canvas` | L20 parallel coordinates | канва стратегии: игроки по факторам ценности |
| `perceptual_map` | F8 plumb scatter | карта восприятия по двум осям |
| `five_forces` | F5 tick rows | пять сил Портера: сила давления и число фактов за ней |
| `scorecard` | F5 tick rows | итоговая оценка направления по критериям с весами |
| `evidence_ladder` | F1 rung bars | сколько утверждений на каждом уровне доказательств |
| `bar` | F1 rung bars (до 8 коротких подписей) или F5 tick rows | сравнение нескольких величин |
| `line` | F2 hairline line | динамика одного или нескольких рядов |
| `van_westendorp` | F2 hairline line | четыре кривые цены и диапазон приемлемых цен |
| `scenarios` | F3 hairline area | прогноз в трёх сценариях с полосой между пессимизмом и оптимизмом |
| `pestel` | L16 matrix heat | факторы PESTEL: сила и знак каждого |
| `table_heat` | L16 matrix heat | таблица «строка × столбец» с оттенком по значению |
| `share` | F4 tick donut | доли целого, до 6 частей, в сумме 100 % |
| `hundred` | L14 hundred field | «из 100 человек»: группы, в сумме 100 |

## Правила честности

- Длина, ширина и число штрихов пропорциональны значению; оси не разрываются; у каждого графика подписано, сколько стоит один штрих или ступень.
- Нулевое значение рисуется пунктиром и нулём, а не одним штрихом.
- Заголовок графика — вывод, а не название типа; под графиком — источник: утверждения `C…` и расчёт `K…`.
- График с флагом `"headline": true` выводится в шапке этапа в `index.html`.

## Темы

Тема задаётся в `config.yaml` исследования: `theme: mindhalla` (по умолчанию) или `theme: forest`. Цвета лежат в `plugins/market-research-os/src/mros/render/lieflat/themes.json`. Шрифт обеих тем — Onest.

| Роль | mindhalla | forest |
|---|---|---|
| Фон | `#F7F5F0` | `#FFFFFF` |
| Текст | `#15171A` | `#0F1412` |
| Главные данные | `#8F2F17` | `#1D4A3E` |
| Данные | `#C8553D` | `#3B7A67` |
| Вторичные данные | `#E39A80` | `#86C4AD` |
| Фоновые данные | `#F1D3C7` | `#BCDCCF` |
| Подписи | `#2E3136` | `#2B3330` |
| Приглушённый текст | `#5F6166` | `#56605C` |

Контраст текста, подписей и приглушённого текста к фону — не ниже 4,5 : 1 в обеих темах; это проверяет `tests/test_lieflat.py`.

Модуль распространяется по лицензии PolyForm Noncommercial 1.0.0 (`plugins/market-research-os/src/mros/render/lieflat/LICENSE`).
