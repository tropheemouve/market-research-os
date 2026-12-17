---
description: Run a research end to end on its own — stage after stage, updating research/<slug>/index.html each time, continuing automatically when no human is needed and waiting for the human's decision (artifact button, CLI or chat) when one is.
argument-hint: "<slug>"
---
Arguments: $ARGUMENTS (workspace slug). Follow the protocol (`mros doc methodology/PROTOCOL.md`); this command only adds the loop.

`mros` = `${CLAUDE_PLUGIN_ROOT}/scripts/mros`, run from the user's project folder, where `research/` and `knowledge/` live. Write this full path in every command, one `mros` call per Bash call: a shell variable or a chain (`&&`, `;`, `| head`) breaks the user's permission rule. Files named `methodology/…` and `skills/…` belong to the plugin: read them with `mros doc <path>`.

Loop until a stop condition:

1. Read the current unit: `mros status research/<slug> --plain` (first unit not DONE/SKIPPED) and its name: `mros explain <unit>`.
2. If the unit is AWAITING_FIELD_DATA and `field_ready` is true in state.json, run the `/research-ingest <slug> <unit>` flow; if it is PENDING or IN_PROGRESS, run the stage exactly as `/research-run <slug> <unit>` does (PROTOCOL sections 1–10; with `basis: assumptions` in state.json, section 9a).
   Field stage reached and `field_mode` in config.yaml is `assume` or `skip`: apply it without asking — `mros state decide research/<slug> --unit <unit> --decision assume|skip --via auto --note "field_mode"` — and continue.
3. After RESEARCH_PHASE_DONE: `mros render research/<slug>` and tell the user in Russian, one line each:
   - `Файл обновлён: research/<slug>/index.html — <public stage name>`
   - the attention line: «внимание не требуется», «нужно решение на контрольной точке N» or «нужны полевые данные → field/inbox/ (или смоделировать на допущениях / пропустить)».
4. Auto-continue rule: if the checkpoint auto-advanced (PROTOCOL section 9 autonomy rule) and the next unit is not field work, go straight to step 1 for the next unit without asking.
5. Otherwise the human is needed. Start the page server yourself once, as background Bash: `mros serve research/<slug>` (if it answers PORT_BUSY, it is already running or add `--port 8766`). Say in Russian: «Откройте http://127.0.0.1:8765/ и нажмите кнопку, либо ответьте здесь: дальше / повторить / сменить курс / стоп». Then wait:
   - with the Monitor tool when it is available: watch `mros state wait research/<slug> --unit <unit> --timeout 7200` until it exits;
   - otherwise run the same command as background Bash (`run_in_background: true`) and resume when it exits.
   A chat answer is equivalent to the button: apply it with `mros state decide research/<slug> --unit <unit> --decision <advance|repeat|pivot|stop|skip|assume> --via chat --note "<the user's words>"`, then stop the wait.
6. When `state wait` prints `DECISION …`, re-render, print «Файл обновлён» again and continue with step 1.

Stop conditions (say why, in Russian, then stop): the last unit is DONE (F8, M-D15 or D8, by track); the status says STOPPED; a unit is BLOCKED; `state wait` exited 3 (timeout — the work is saved, run `/research-auto <slug>` again later); the user sent a new message; the decision was `stop`.

Never contact people, register anywhere or submit forms; field work is the human's.
