Статические проверки текстов агентов, команд и навыков плагина: в файле должны быть нужные правила и не должно быть запрещённых формулировок.

- `agents.json`, `commands.json`, `skills-a.json`, `skills-b.json`, `skills-c.json` — наборы кейсов `{target, expected_patterns, anti_patterns}`. Путь `target` ведёт в `plugins/market-research-os/`.
- Запуск: `plugins/market-research-os/scripts/mros evals --static` (в разработке — `make check`). Паттерн длиннее четырёх слов без кода считается смысловым и помечается `needs-judge`, а не засчитывается молча.
- Живые эвалы через `claude plugin eval` в планах: `docs/roadmap.md`, пункт 10.

Меняете агента или навык — обновите или добавьте кейс здесь.
