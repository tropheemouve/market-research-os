---
description: Show the compact status of a research workspace — phase table, current phase, gate decisions waiting for a human, last check.
argument-hint: "<slug>"
---
`mros` = `${CLAUDE_PLUGIN_ROOT}/scripts/mros`, run from the user's project folder, where `research/` and `knowledge/` live. Write this full path in every command, one `mros` call per Bash call: a shell variable or a chain (`&&`, `;`, `| head`) breaks the user's permission rule. Files named `methodology/…` and `skills/…` belong to the plugin: read them with `mros doc <path>`.

Run `mros status research/$ARGUMENTS` and print its output unchanged (it already shows public stage names and ⏳ for stages waiting on the human). Then, in one or two Russian sentences, say what the next action is and who owns it (agent or human): continue a stage with `/research-run`, decide at a checkpoint with `/research-gate`, or drop field data and run `/research-ingest`.

Name stages the way the user sees them, public name first and the code in brackets, e.g. «Следующий шаг — Говорим с людьми (F2): нужны записи интервью в field/inbox/». Point to the artifact: «Отчёт: research/<slug>/index.html».
