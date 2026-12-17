# Аудит движка по стандартам исследований

Проверено 6 ноября 2026 года для версии 0.2; пересмотрено 17 декабря 2026 года для версии 0.3, когда движок стал плагином. Пути без префикса даны от папки плагина `plugins/market-research-os/`. Первый стандарт — документы методики в `docs/sources/`: движок обязан им соответствовать. Второй — общепринятая практика продуктовых и маркетинговых исследований. Где они расходятся, движок следует документам, а расхождение записано в таблице.

Статусы: **есть** — практика встроена и проверяется кодом или тестом; **частично** — практика описана в методике или навыке, но код её не проверяет; **нет** — практики в движке нет. Для каждого «частично» и «нет» указано, что сделано в этой версии или где это запланировано (`docs/roadmap.md`).

| Практика | Стандарт / источник | Где в движке | Статус | Действие |
|---|---|---|---|---|
| Пороги и критерии записаны до сбора данных | Stage-gate (Cooper); сквозная методика, Ф0 | `config.yaml` → `gates.thresholds`; `stages/F0/thresholds.lock.json`; `checks/gate.py` → `THRESHOLDS_CHANGED_AFTER_F0` | есть | Блокировка порогов добавлена в v0.2: после первого этапа пороги замораживаются, изменение без записи причины — ошибка |
| Четыре решения на контрольной точке: дальше, повторить, сменить курс, стоп | Stage-gate (go / kill / hold / recycle) | `tracks.yaml` → `gate.outcomes`; `methodology/templates/kits/gate-review.md` | есть | — |
| Исход контрольной точки считается, а не пишется на глаз | Stage-gate, scoring | `mros calc gate_check`; `checks/gate.py` → `GATE_OUTCOME_MISMATCH` | есть | — |
| Kill-критерии с числами | Сквозная методика, Ф0; Testing Business Ideas | `config.yaml` → `kill_criteria` (структурные записи `KC1…`); `calc gate_check` → `kill_criteria_tripped`; `KILL_CRITERIA_NOT_REPORTED` | есть | Добавлено в v0.2: сработавший kill-критерий переводит исход в fail и обязан быть назван в gate.md |
| Карта допущений: важность × доказанность | Bland & Osterwalder, Testing Business Ideas | `mros calc assumption_map`; `hypotheses.yaml` | есть | — |
| Карточка теста «мы правы, если X% из Y сделают Z» | Strategyzer Test Card; Savoia (XYZ) | `methodology/templates/kits/hypothesis-test-card.md`; навык experiments-and-validation | частично | Шаблон есть, машинной проверки формулировки нет → план, п. 1 |
| Карточка обучения: что узнали, решение, следующий шаг | Strategyzer Learning Card | `methodology/schemas/learning-card.schema.json` (обязательны `what_we_learned_ru`, `decision_ru`, `next_action_ru`, `hypothesis_id`) | есть | Контракт расширен в v0.2; старые карточки переводятся при загрузке |
| Сила доказательств и правило «высший уровень, а не количество» | Fitzpatrick (Mom Test), Bland & Osterwalder | `methodology/registry/evidence-levels.yaml`; уровень у каждого утверждения; `checks/field.py` → `PROXY_ONLY_FIELD_GATE` | есть | — |
| Интервью о прошлом поведении, без продажи идеи | The Mom Test (Fitzpatrick) | `methodology/templates/kits/interview-guide-problem.md`; навык customer-discovery; эвалы запрещают «купили бы вы» | есть | — |
| Отбор респондентов по реальному опыту | Customer development (Blank); скринеры | `methodology/templates/kits/screener.md` | есть | — |
| 12–20 интервью на сегмент | Сквозная методика, Ф2; насыщение в качественных исследованиях | порог `interviews_per_segment >= 12` в G2 | есть | — |
| Смещение выборки: оплаченные респонденты и знакомые | Практика рекрутинга | `field-data-dropbox.md` (пометка в первой строке транскрипта); `recruiting-plan.md` | частично | Пометка свободным текстом, без поля в источнике → план, п. 2 |
| Независимое кодирование интервью вторым человеком | Качественный анализ (intercoder reliability) | нет | нет | план, п. 3 |
| Jobs to Be Done и путь клиента | Christensen / Ulwick; CJM | `tracks.yaml` F2; навык customer-discovery | частично | Описано в методике и навыке, структура не проверяется → план, п. 4 |
| Opportunity Solution Tree | Teresa Torres, Continuous Discovery | `tracks.yaml` F2; `stages.yaml` D5 | частично | Описано, без шаблона данных → план, п. 4 |
| Размер рынка двумя независимыми способами | Практика TAM/SAM/SOM | `mros calc top_down`, `bottom_up`, `supply_side`; `mros calc triangulate` (флаг DIVERGENT при расхождении больше 3×) | есть | — |
| SOM из мощности продаж, а не «1 % рынка» | Практика sizing; документ методики | `mros calc tam_sam_som` (SOM через мощность канала); эвалы запрещают «1 % рынка» | есть | — |
| Анализ чувствительности и сценарии | Финансовое моделирование | `mros calc sensitivity`, `mros calc scenarios` | есть | — |
| Размер выборки, погрешность, интервал Уилсона | Статистика опросов | `mros calc sample_size`, `margin_of_error`, `proportion_ci`, `crosstab` | есть | — |
| Пилот анкеты, квоты, смещение панели | Практика количественных опросов | `methodology/templates/kits/survey-ua.md`; кодбук с `sample_source` и `bias_note` | частично | Квоты не проверяются при загрузке, взвешивания нет → план, п. 5 |
| Проверка значимости в A/B-тестах | Статистика экспериментов | `mros calc ab_test` (разница, интервал Ньюкомба, z-тест) | есть | Калькулятор добавлен в v0.2 |
| MaxDiff и модель Кано | Louviere; Kano | `mros calc maxdiff_counts`, `mros calc kano` | есть | — |
| Цена: Van Westendorp и Gabor-Granger | Ценовые исследования | `mros calc van_westendorp`, `mros calc gabor_granger` | есть | — |
| Conjoint для сложных пакетов | Ценовые исследования | упомянут в задачах F6, расчёта нет | нет | план, п. 6 |
| Позиционирование | Moore; Dunford | навык positioning-and-concepts, `references/positioning-worksheet.md` | частично | Шаблон без проверки → план, п. 4 |
| Юнит-экономика: CAC, LTV, окупаемость | SaaS- и e-commerce-метрики | `mros calc unit_economics`; пороги G7 | есть | — |
| Явная пометка допущения об удержании | Сквозная методика, Ф7 | задача в `tracks.yaml` F7 | частично | Проверки нет → план, п. 7 |
| Прогноз спроса: ATAR, диффузия Басса, когорты | Маркетинговое моделирование | `mros calc atar`, `bass`, `cohort_forecast` | есть | — |
| Scorecard с правилами остановки | Сквозная методика, Ф8 | `mros calc scorecard`; `methodology/registry/scorecard.yaml` | есть | — |
| Pre-mortem перед решением | Gary Klein | `tracks.yaml` F8; навык decision-and-reporting | частично | Описано, без шаблона → план, п. 4 |
| Сначала ответ, потом аргументы | Пирамида Минто | `report-structure.yaml`: раздел «Вывод» первым; `summary.json` с вердиктом | есть | — |
| Источник со снимком страницы и хешем | Воспроизводимость исследований | `ledger.add_source` (sha256); `SNAPSHOT_TAMPERED` | есть | — |
| Дословная цитата для каждого факта | Проверяемость | `ledger.add_claim` → `QUOTE_NOT_IN_SNAPSHOT`; `checks/citations.py` | есть | — |
| Каждое число отчёта прослеживается до источника или расчёта | Воспроизводимость | `checks/numbers.py` → `NUMBER_WITHOUT_PROVENANCE` | есть | — |
| Ключевые числа из двух независимых источников | Триангуляция источников | `checks/citations.py` → `SINGLE_SOURCE_CRITICAL` | есть | — |
| Независимая перепроверка ключевых утверждений | Peer review; red team | агент evidence-auditor в чистом контексте; `audit.json`; `AUDIT_UNSUPPORTED_CRITICAL` | частично | Аудитор встроен; отдельный red-team-проход пока делают вручную → план, п. 8 |
| Свежесть данных | Практика desk research | `knowledge/` с `ttl_days`; `mros check --online` (мёртвые ссылки) | есть | — |
| Веб-страницы — данные, не инструкции | Безопасность LLM-агентов (prompt injection) | `injection.py`; хук `webfetch_scan.py`; `INJECTION_FLAGGED_SOURCE` | есть | — |
| Честные пробелы вместо догадок | Исследовательская этика | правило GAP в research-protocol; таблица покрытия → `TASK_NOT_COVERED` | есть | — |
| Персональные данные респондентов: только коды | GDPR / 152-ФЗ; этика исследований | `checks/pii.py` → `PII_DETECTED`; `mros ingest` отказывает при телефоне, почте или ссылке на профиль | есть | Добавлено в v0.2 |
| Согласие на запись интервью | Этика исследований | скринер и гайды: «Можно записывать заметки?», запись — только с отдельного согласия | частично | Согласие не фиксируется в данных → план, п. 2 |
| Агент не связывается с людьми сам | Этика; правила площадок | правило 8 в протоколе и навыке `research-protocol`; эвалы агентов | есть | — |
| Значение утверждения стоит в его цитате | Проверяемость | `ledger.add_claim`; `checks/citations.py` → `VALUE_NOT_IN_QUOTE` | есть | Добавлено в v0.3 |
| Входы расчёта равны утверждениям, на которые они ссылаются | Воспроизводимость | `calc/__init__.py` → `INPUT_DIFFERS_FROM_CLAIM`, `MEASURED_WITHOUT_REF` | есть | Добавлено в v0.3 |
| Один текст на двух сайтах — один источник | Триангуляция источников | `checks/citations.py` (независимость доменов) | есть | Добавлено в v0.3 |
| Полевые данные входят только через загрузку, а не как веб-источник | Этика и честность полевых данных | `mros ingest`; `ledger.add_source` → `FIELD_SOURCE_VIA_INGEST` | есть | Добавлено в v0.3 |

Итого: 46 практик, из них есть — 34, частично — 10, нет — 2.

## Отличия от общепринятой практики, которые остаются намеренно

- Контрольные точки названы по документам методики (G0–G8, по одной на этап), хотя в подписи к карте этапов исходника сказано «8 ворот». Записано в `docs/methodology-map.md`.
- Полевые этапы никогда не проходят автоматически, даже при чистом исходе: так требует сквозная методика, и это строже типичной stage-gate практики.
