---
description: Start a new research direction — interview the user for the charter, create the workspace and run phase F0 (decision, hypotheses, assumption map, gate thresholds, kill criteria).
argument-hint: "<direction in words> [--track e2e|marketing|discovery|quick4w] [--from-context <file>]"
---
Direction: $ARGUMENTS

`mros` = `${CLAUDE_PLUGIN_ROOT}/scripts/mros`, run from the user's project folder, where `research/` and `knowledge/` live. Write this full path in every command, one `mros` call per Bash call: a shell variable or a chain (`&&`, `;`, `| head`) breaks the user's permission rule. Files named `methodology/…` and `skills/…` belong to the plugin: read them with `mros doc <path>`.

Follow the protocol (`mros doc methodology/PROTOCOL.md`, sections 0–2, 7 and 9–10) for the first unit, using the skills market-definition-and-macro and decision-and-reporting.

The steps below are for the e2e and quick4w tracks, whose first unit is F0. On the marketing track the first unit is M-A1, on discovery D1: do steps 1–5, then write `stages/<first unit>/report.md`, gate and check for that unit instead of F0 (`mros explain <unit>` describes it).

1. Pick a slug (latin, kebab-case) and track (default e2e). Create the workspace: `mros new <slug> --track <track> --title "<title in Russian>" --geo <geo> --currency <cur> --year <year>`.
2. Charter interview. If `--from-context <file>` is given, copy it to `research/<slug>/inputs/context.md` and pre-fill answers from it; every answer not confirmed by the user goes to «Требует подтверждения заказчиком». Otherwise ask the user with AskUserQuestion in batches of up to 4: the decision sentence («Решаем, запускать ли [продукт] для [клиенты] в [гео] до [дата] с бюджетом [N]»), geography/currency/year, Ansoff entry type, research budget and timebox, roles, known constraints, and fieldwork: «Будете проводить интервью, опрос и тесты сами?» — Да, буду (`field_mode: ask`) / Смоделировать на допущениях (`assume`) / Пропускать полевые этапы (`skip`); write the answer to `config.yaml` `field_mode`.
3. Fill `charter.md` (template fields of methodology/templates/kits/research-charter.md) including the market definition line «Определение рынка: …».
4. Hypotheses: 10–20 statements across the six groups in `hypotheses.yaml` (importance 1–5, evidence 1–5); run `mros calc assumption_map --in research/<slug>/hypotheses.yaml --ws research/<slug> --phase F0`.
5. Gate thresholds: G0 is qualitative, leave it as it is. Write numeric thresholds for the other checkpoints into `config.yaml` `gates.thresholds` (keep registry defaults where the doc gives numbers; add direction-specific ones such as a SAM floor, labelled with a `note`). Write kill criteria into `config.yaml` `kill_criteria`, each as `{id: KC1, metric: ltv_to_cac, op: "<", value: 1, action: stop|pivot|repeat, text_ru: "…"}`.
6. Write `stages/F0/report.md` (charter summary, hypothesis map, thresholds table, risks) with claims for every stated fact and assumptions marked; then the F0 gate per PROTOCOL section 9 and `mros check research/<slug> --phase F0`.
7. Print RESEARCH_PHASE_DONE F0 and the next step for the user, e.g. «Этап «Ставим вопрос (F0)» готов. Дальше — Изучаем рынок по открытым источникам (F1): `/research-run <slug> F1`». Mention `mros explain all` for the whole map of stages.
