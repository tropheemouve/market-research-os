# Архитектура — market-research-os by Mindhalla

## Поток фазы

```mermaid
flowchart LR
  A[/research-run/] --> B[plan.md: дерево вопросов, dummy tables]
  B --> C1[desk-researcher]
  B --> C2[voc-miner]
  B --> C3[competitor-profiler]
  C1 & C2 & C3 --> L[(ledger: sources + snapshots + claims)]
  L --> Q[quant-modeler → mros calc]
  Q --> L
  L --> W[phase-writer → report.md]
  W --> K{mros check}
  K -- ошибки --> R[3 попытки восстановления]
  R --> W
  K -- чисто --> AU[evidence-auditor в свежем контексте]
  AU --> G[gate_check → gate.md]
  G --> H{правило автономности}
  H -- явный pass, не поле, не F8 --> N[следующая фаза]
  H -- иначе --> HU[решение человека]
  G --> SUM[phase-writer → summary.json]
  SUM --> HTML[mros render → research/slug/index.html]
  HU --> DEC[кнопка в index.html · mros state decide · чат]
  DEC --> N
```

## Два корня

Движок живёт в двух местах, и они не смешиваются (`src/mros/paths.py`).

- **Плагин** — папка `plugins/market-research-os/`. Claude Code ставит её из маркетплейса и обновляет целиком, поэтому во время работы её только читают. Реестр, схемы, шаблоны, навыки и агенты берутся отсюда.
- **Проект пользователя** — папка, в которой открыт Claude Code. Здесь появляются `research/<slug>/` и `knowledge/`. Корень проекта — текущая папка. Если команду запустили внутри исследования или в подпапке git-репозитория, движок поднимается до папки с `research/`, но не выше корня репозитория.

Переменные `MROS_HOME` и `MROS_PROJECT` переопределяют оба корня. Виртуальное окружение и байт-код лежат в кэше пользователя (`~/.cache/mros` или `MROS_CACHE`), а не в папке плагина. Запускает всё это скрипт `plugins/market-research-os/scripts/mros`: через `uv` с зафиксированным `uv.lock`, а без `uv` — через Python 3.11+, в котором уже есть три зависимости.

## Дерево директорий

```
репозиторий/                          корень маркетплейса и материалы разработчика
├── .claude-plugin/marketplace.json   маркетплейс mindhalla-research
├── plugins/market-research-os/       плагин, версия 0.3.0
│   ├── .claude-plugin/plugin.json
│   ├── skills/                       15 методических навыков
│   ├── agents/                       8 агентов, имя market-research-os:<имя>
│   ├── commands/                     команды /research-*
│   ├── hooks/                        hooks.json, Stop-хук, проверка WebFetch
│   ├── scripts/mros                  запуск CLI
│   ├── methodology/                  что делать: реестр, схемы, шаблоны, PROTOCOL.md
│   ├── src/mros/                     как делать: CLI `mros`
│   │   ├── calc/                     26 калькуляторов
│   │   ├── checks/                   проверки `mros check`
│   │   └── render/                   artifact.py, lieflat/, html.py, guide.py
│   └── pyproject.toml, uv.lock       только зависимости запуска
├── docs/ examples/ evals/ scripts/ tests/
├── pyproject.toml                    окружение разработчика: тесты и линтер
└── Makefile

проект пользователя/
├── research/<slug>/                  одно исследование
│   ├── index.html                    главный артефакт
│   ├── evidence/                     sources.jsonl, claims.jsonl, calcs.jsonl, snapshots/
│   ├── stages/F0…F8/                 report.md, summary.json, gate.md, audit.json, data/
│   └── field/                        kits/, inbox/
└── knowledge/                        знания между исследованиями
```

Старые рабочие папки (`ledger/`, `phases/`) переводит в новую раскладку `mros migrate`. Почему плагин лежит в подпапке и почему запуск идёт через скрипт, а не через `bin/`, записано в `docs/adr/0003-plugin-layout.md`.

## Сборка артефакта

`mros render research/<slug>` читает `state.json`, `config.yaml` (тема `mindhalla` или `forest`) и для каждого этапа — `stages/<unit>/summary.json`, `report.md`, `gate.md`, `audit.json` и данные графиков из `stages/<unit>/data/*.json`. На выходе — один `index.html` без внешних скриптов: шапка со статусом, три главных числа, полоса этапов, секция на каждый этап, приложение с источниками. Графики с `"headline": true` выводятся в шапку секции; если таких нет — первые два.

Контракт `summary.json` (`methodology/schemas/phase-summary.schema.json`): `verdict_ru` до 320 символов, до трёх `headline_numbers` со значением до 24 символов и ссылкой `C####` или `K####`, `next_ru`, `attention`. Пишет его `phase-writer` после отчёта. Без файла рендер берёт первый абзац «Вывода» и строки «Ключевых чисел» из `report.md`, а `mros check` выдаёт `SUMMARY_MISSING`; ссылка в никуда — ошибка `SUMMARY_REF_UNRESOLVED`.

## Цикл решения

```mermaid
sequenceDiagram
  participant A as /research-auto
  participant S as state.json
  participant H as человек
  A->>S: этап GATE_PENDING или AWAITING_FIELD_DATA
  A->>A: mros render → «Файл обновлён»
  A->>S: mros state wait --unit F1 (опрос файла)
  H->>S: кнопка (mros serve → POST /api/decision) или mros state decide
  S-->>A: DECISION F1 advance
  A->>A: следующий этап
```

`mros serve` слушает только `127.0.0.1`, проверяет заголовки `Host` и `Origin` и не отдаёт файлы вне рабочей папки. Решение принимается только с одноразовым токеном, который сервер записывает в отдаваемую страницу; тело запроса — до 4 КБ. После решения сервер перерисовывает страницу, а страница опрашивает `/api/state` раз в 3 секунды. Решение записывается только на контрольной точке; остановка (`stop`) окончательна, пока работу не возобновят. Без сервера кнопка копирует команду `/research-gate`. Решение записывается в `stages/<unit>/decision.json`, строкой «Решение:» в `gate.md` и событием в `state.json`.

## Слои

| Слой | Где | Что делает |
|---|---|---|
| Реестр | `methodology/registry/` | Этапы, треки, ворота, scorecard, уровни доказательств, типы источников, структура отчёта, список штампов. ID заморожены. |
| Ledger | `src/mros/ledger.py`, `jsonl.py` | Только дописывание: источники со снимками и хешем, утверждения с цитатами, расчёты. Запись под файловой блокировкой — параллельные агенты не получают одинаковых ID. `state.json` тоже пишется атомарно и под блокировкой. |
| Загрузка | `src/mros/fetch.py` | Скачивает страницу и сохраняет её собственный текст (окна вокруг ключевых слов), чтобы цитаты были дословными. Отказывает на локальные и частные адреса и на страницы больше 10 МБ. |
| Калькуляторы | `src/mros/calc/` | 26 расчётов: sizing, триангуляция, чувствительность, выборки, A/B-тест, Van Westendorp, Gabor-Granger, MaxDiff, Кано, юнит-экономика, ATAR, Басс, когорты, сценарии, безубыточность, scorecard, карта допущений, ворота, взвешенный скоринг. Каждый выход хранит входы со ссылками на утверждения. |
| Проверки | `src/mros/checks/` | Схемы, цитаты, происхождение чисел, структура и покрытие заданий, ворота, гигиена, аудит, честность полевых ворот, ссылки. |
| Рендер | `src/mros/render/` | `artifact.py` собирает один растущий `index.html` на направление: решение и три числа сверху, выгрузка утверждений в CSV, кнопка PDF; `lieflat/` рисует графики (17 типов, темы mindhalla и forest); `html.py` — отчёт этапа под катом и старый `report.html` по флагу `--stage-html`; `guide.py` — страница «Как устроено исследование». |
| Сервер решений | `src/mros/serve.py`, `state.py` | `mros serve` отдаёт `index.html` на 127.0.0.1 и принимает решение кнопкой; `mros state decide` и `mros state wait` — то же из терминала и для агента. |
| Скиллы | `skills/` | 15 методических скиллов: прогрессивная загрузка, справочники по требованию. |
| Агенты и команды | `agents/`, `commands/`, `methodology/PROTOCOL.md` | Оркестратор — основная сессия; агенты — листовые исполнители с узкими инструментами. Агента вызывают по имени `market-research-os:<имя>`, а промпт — это один бриф из `mros brief`. |
| Хуки | `hooks/hooks.json`, `hooks/stop_guard.py`, `hooks/webfetch_scan.py` | Stop-хук держит фазу до зелёной проверки и игнорирует блокировку старше 6 часов; PostToolUse на WebFetch предупреждает о prompt-injection. |

Агенты отдают результат командами, а не файлами: `mros digest put` проверяет дайджест по схеме и записывает его в `stages/<этап>/findings/<вопрос>.json`, `mros audit put` записывает `audit.json`. `mros explain <этап>` простыми словами описывает любой из 32 этапов.

## Защита от галлюцинаций — где в коде

| Механизм | Где |
|---|---|
| Сниппет поиска — не источник: источник нужен со снимком | `ledger.add_source` (пустой снимок отклоняется) |
| Снимок — текст самой страницы | `mros source add --fetch --grep` (`fetch.py`) |
| Цитата обязана быть в снимке | `ledger.add_claim` → `QUOTE_NOT_IN_SNAPSHOT`; повторная проверка в `checks/citations.py` |
| Значение утверждения обязано стоять в его цитате | `ledger.add_claim` и `checks/citations.py` → `VALUE_NOT_IN_QUOTE` |
| Число, которое есть только в собственной формулировке утверждения, ничего не доказывает | `checks/numbers.py`: формулировка не считается источником числа |
| Входы калькулятора совпадают с утверждениями, на которые ссылаются | `calc/__init__.py` → `INPUT_DIFFERS_FROM_CLAIM` (допущение может питать границы, названные в его формулировке); `MEASURED_WITHOUT_REF` — у каждого измеренного значения на контрольной точке есть ссылка |
| Снимок нельзя подменить задним числом | sha256 в записи источника → `SNAPSHOT_TAMPERED` |
| Каждое число отчёта — из утверждения или расчёта; числа из белого списка видны предупреждением | `checks/numbers.py` → `NUMBER_WITHOUT_PROVENANCE`, `NUMBER_WHITELISTED` |
| Ключевые числа — из двух независимых доменов; один и тот же текст на двух сайтах — один источник | `checks/citations.py` → `SINGLE_SOURCE_CRITICAL` |
| Арифметика — только калькуляторами | `mros calc`, производные утверждения ссылаются на `K####` |
| Независимая проверка: критичные утверждения проверяются, даже если отчёт их не цитирует | агент `evidence-auditor` в свежем контексте, `mros audit put` → `audit.json`, `checks/gate.py` → `AUDIT_MISSING`, `AUDIT_UNSUPPORTED_CRITICAL` |
| Прокси не проходят полевые ворота; полевые источники входят только через `mros ingest` | `checks/field.py` → `PROXY_ONLY_FIELD_GATE`; `ledger.add_source` → `FIELD_SOURCE_VIA_INGEST` |
| Веб-страницы — данные, не инструкции | `injection.py`, хук `webfetch_scan.py`, `INJECTION_FLAGGED_SOURCE` |
| Пороги до данных | пороги ворот пишутся в Ф0 в `config.yaml`; исход ворот обязан совпасть с `gate_check` → `GATE_OUTCOME_MISMATCH` |
| Проверки способны падать | `tests/test_checks.py`: намеренно испорченные фикстуры, каждая обязана дать свою ошибку |

## Экономия токенов — где в коде

| Механизм | Где |
|---|---|
| Бриф вместо прозы: только то, что агент не выведет сам | `mros brief` (≤3000 символов; `--full` — длинная версия) |
| Оркестратор читает дайджесты, а не страницы | `mros digest ls`, `mros claim list --compact`, `PROTOCOL.md` («Token rules») |
| Ядро навыка короткое, процедура — по требованию | `SKILL.md` ≤60 строк, `references/procedure.md`; `scripts/validate-skills.sh` |
| Учёт токенов на этап | `mros runlog add` пишет `stages/<unit>/run-log.json`; `mros tokens` сводит расход по этапам против `budgets.tokens_per_unit` (по умолчанию 300 000); замер статического контекста — `scripts/measure_context.py`, итоги — `docs/token-budget.md` |
| Агент не перечитывает отчёт, чтобы понять итог этапа | `summary.json` — 1–2 КБ вместо отчёта на десятки КБ |
| Компактное состояние с прокруткой событий | `state.json` ≤8 КБ, `state.py` |
| Скиллы и справочники грузятся по требованию | `skills/*/references/` |
| Инструкции на английском, отчёты на русском | агенты, скиллы, протокол |
| Повторное использование знаний между направлениями | `knowledge/` с TTL, `mros kb import` |
| HTML не пишется в промпте | `mros render` из данных |

## Модель состояния

Каждая фаза проходит статусы `PENDING → IN_PROGRESS → (AWAITING_FIELD_DATA) → GATE_PENDING → DONE`, при сбое — `BLOCKED`. Блокировка `lock` ставится, пока фазу ведёт сессия; Stop-хук читает её и результат последней проверки, а блокировку старше 6 часов не учитывает. Запись `state.json` идёт под файловой блокировкой, чтобы параллельные агенты и сервер страницы не затирали друг друга. Решение `stop` записывается в `stopped` и остаётся в силе, пока работу не возобновят осознанно. История переходов и события хранятся в `state.json`, человекочитаемая копия — в `STATE.md`.
