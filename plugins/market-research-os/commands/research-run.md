---
description: Run one research phase end to end (plan → parallel agents → model → write → verify → gate → render) following the research protocol.
argument-hint: "<slug> [phase, e.g. F1; default = next pending]"
---
Arguments: $ARGUMENTS (first = workspace slug, second = phase; default the current unit from `mros status research/<slug>`).

`mros` = `${CLAUDE_PLUGIN_ROOT}/scripts/mros`, run from the user's project folder, where `research/` and `knowledge/` live. Write this full path in every command, one `mros` call per Bash call: a shell variable or a chain (`&&`, `;`, `| head`) breaks the user's permission rule. Files named `methodology/…` and `skills/…` belong to the plugin: read them with `mros doc <path>`.

Announce the stage in Russian with its public name (`mros explain <phase>`), its first line, e.g. «Этап 2 из 9 · Изучаем рынок по открытым источникам (F1)» or «Этап 5 из 15 · Объём и динамика рынка (M-B5)», then execute the protocol (`mros doc methodology/PROTOCOL.md`) sections 1–10 exactly, in order, printing the RESEARCH_PHASE_START / RESEARCH_PHASE_VERIFY / RESEARCH_GATE / RESEARCH_PHASE_DONE blocks.

- Agents: desk-researcher, voc-miner, competitor-profiler (web); quant-modeler; phase-writer; evidence-auditor (fresh context, after deterministic checks). Spawn them as `market-research-os:<name>`; the prompt is the output of `mros brief research/<slug> <phase> --question Qn --agent <name>`.
- Field or hybrid phases: run desk proxies, then `/research-kit <slug> <phase>`, set AWAITING_FIELD_DATA and stop until `/research-ingest`.
- Never stop with a red `mros check` while the phase is locked; use the 3-strike recovery instead.
- Respect the gate autonomy rule; ask the human with AskUserQuestion whenever it does not allow auto-advance (the artifact buttons and `/research-gate` record the same decision).
- After the stage: `mros render research/<slug>` and print `Файл обновлён: research/<slug>/index.html — <public stage name>` plus the attention line. To run all stages in a row use `/research-auto <slug>`.
