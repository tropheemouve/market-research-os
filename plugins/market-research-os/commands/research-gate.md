---
description: Record the human decision at a gate (advance / repeat / pivot / stop) and move the workspace accordingly.
argument-hint: "<slug> <phase> [advance|repeat|pivot|stop] [note]"
---
Arguments: $ARGUMENTS

`mros` = `${CLAUDE_PLUGIN_ROOT}/scripts/mros`, run from the user's project folder, where `research/` and `knowledge/` live. Write this full path in every command, one `mros` call per Bash call: a shell variable or a chain (`&&`, `;`, `| head`) breaks the user's permission rule. Files named `methodology/…` and `skills/…` belong to the plugin: read them with `mros doc <path>`.

1. Show the gate: print `research/<slug>/stages/<phase>/gate.md` thresholds → facts → outcome → recommendation.
2. If no decision was given, ask with AskUserQuestion, naming the checkpoint and its plain question from `mros explain <phase>`, e.g. «Контрольная точка 1 (G1): Не закрыт ли рынок и есть ли с кем говорить?»; options: Дальше / Повторить этап / Сменить курс / Остановить (advance / repeat / pivot / stop); at a field stage (F2, F3, F5, F6) also Смоделировать на допущениях / Пропустить этап (assume / skip, PROTOCOL section 9a).
3. Apply it with one command — it writes stages/<phase>/decision.json, the «Решение: …» line and a dated note into gate.md, and moves the state:
   `mros state decide research/<slug> --unit <phase> --decision <advance|repeat|pivot|stop|assume|skip> --via chat --note "<the user's words>"`
   - pivot: say what changes (segment, problem or solution); the return stage defaults to tracks.yaml `returns` (F2→F1, F5→F4), override with `--return-to <phase>`.
   - stop: then offer `/research-report` for the final record.
4. `mros render research/<slug>` and print `Файл обновлён: research/<slug>/index.html — <public stage name>`.
5. Print the new status with `mros status research/<slug>`.
