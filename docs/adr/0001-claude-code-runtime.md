# ADR 0001 — Claude Code runtime formats

Дата: 1 ноября 2026 · Статус: принято · Обновлено 17 декабря 2026: движок стал плагином, раскладка папок — в `0003-plugin-layout.md`

## Кратко (RU)

Конвейер работает внутри Claude Code. Перед тем как писать агентов, команды и хуки, форматы сверены с официальной документацией (ссылки ниже), а не взяты по памяти. Главные решения:

- Агенты-исполнители лежат в `plugins/market-research-os/agents/*.md`, у каждого свой узкий набор инструментов; веб-поиск есть только у трёх исследовательских агентов, у аудитора — только чтение страниц. Методический скилл `research-protocol` подгружается в агента полем `skills:`.
- Пользовательские команды — `plugins/market-research-os/commands/research-*.md`. Документация рекомендует для новых сценариев скиллы с `disable-model-invocation: true`, но файлы команд работают так же и проще читаются; поведение одинаковое (`/research-run`).
- Оркестратор — основная сессия (команда `/research-run` + `methodology/PROTOCOL.md`). Субагенты технически могут вызывать субагентов, но в конвейере они листовые: у них нет инструмента `Agent`.
- Stop-хук не даёт завершить ход посреди фазы, пока проверки красные; защита от зацикливания — флаг `stop_hook_active`, переменная `MROS_ALLOW_STOP=1` и встроенный лимит Claude Code на подряд идущие продолжения.
- PostToolUse-хук на `WebFetch` прогоняет ответ через сканер prompt-injection и добавляет предупреждение в контекст модели.

## Details (EN)

1. **Subagents** — frontmatter fields: `name`, `description` (required), `tools` (comma-separated string or YAML list), `disallowedTools`, `model` (`sonnet`, `opus`, `haiku`, `fable`, full ID or `inherit`), `permissionMode`, `maxTurns`, `skills`, `mcpServers`, `hooks`, `memory`, `background`, `effort`, `color`, … Unknown keys are ignored. Subagents may spawn subagents (3 levels by default) unless `Agent` is absent from `tools`. Source: https://code.claude.com/docs/en/sub-agents.md
2. **Skill preloading** — `skills:` list in the agent frontmatter injects full skill content at startup (≤32). Source: https://code.claude.com/docs/en/sub-agents.md
3. **Commands and skills are unified** — `commands/x.md` and `skills/x/SKILL.md` both create `/x`. Frontmatter: `description`, `argument-hint`, `allowed-tools`, `model`, `disable-model-invocation`, … `$ARGUMENTS` is the full argument string; positional `$0`/`$ARGUMENTS[0]` is the first argument (so `$1` is the *second*). Source: https://code.claude.com/docs/en/skills.md
4. **Project skills** — a plugin's skills are discovered from `skills/<name>/SKILL.md`; descriptions always in context, body loaded on invocation, references loaded only when linked; `metadata:` is an accepted informational field; keep SKILL.md under 500 lines (we cap at 300). Source: https://code.claude.com/docs/en/skills.md
5. **Hooks** — a plugin's `hooks/hooks.json` (or `.claude/settings.json` in a plain project) → `{"hooks": {"Stop": [{"hooks": [{"type": "command", "command": "…"}]}], "PostToolUse": [{"matcher": "WebFetch", "hooks": [...]}]}}`. Stop stdin: `session_id`, `transcript_path`, `cwd`, `permission_mode`, `hook_event_name`, `stop_hook_active`, `last_assistant_message`. Blocking a stop: stdout `{"decision": "block", "reason": "…"}` (or exit 2 with stderr). PostToolUse stdin: `tool_name`, `tool_input`, `tool_response`, `tool_use_id`; added context: `{"hookSpecificOutput": {"hookEventName": "PostToolUse", "additionalContext": "…"}}`. `${CLAUDE_PLUGIN_ROOT}` (the plugin folder) and `${CLAUDE_PROJECT_DIR}` are available in hook commands. Consecutive Stop-hook continuations are capped (8 by default). Source: https://code.claude.com/docs/en/hooks.md
6. **Permissions** — Bash rules in the space form `Bash(<command> *)` (`:*` is equivalent at the end), `WebSearch`, `WebFetch(domain:*)`. `Write(path)` allow rules never match; use `Edit(...)` for path-scoped write rules. Sources: https://code.claude.com/docs/en/permissions.md, https://code.claude.com/docs/en/settings-reference.md
7. **Pickup** — agents/skills directories are watched; creating a new agents directory mid-session needs a restart; `/agents`, `/hooks` inspect. Sources: sub-agents.md, skills.md, hooks.md above.
8. **Headless** — `claude -p "<prompt>"` loads project settings, hooks, commands, skills and agents (a plugin through `--plugin-dir`) (`--bare` skips them). Since v2.1.302 `-p` starts in manual permission mode: calls are denied unless an allow rule permits them; `--allowedTools` adds rules for the run. `claude agents` monitors sessions, it does not list agent definitions. Sources: https://code.claude.com/docs/en/headless.md, https://code.claude.com/docs/en/cli-reference.md

## Model choice

Researchers, VoC miner, competitor profiler, quant modeler, kit designer and field synthesizer run on `sonnet` (cheaper, high volume). Phase writer and evidence auditor run on `inherit` (the session's stronger model; a different context from the writer for the audit). Change the `model:` field to adjust.

## Execution mode

Before 0.3 the engine had two modes, one for a session opened in this repository and one for a session started elsewhere. The plugin has one: commands, agents (`market-research-os:<name>`) and hooks come from the installed plugin, and the spawn prompt is the `mros brief` output alone. If a session does not offer the plugin's agents, the orchestrator falls back to `general-purpose` with the agent file body first and the brief last (see `PROTOCOL.md`, section 4).
