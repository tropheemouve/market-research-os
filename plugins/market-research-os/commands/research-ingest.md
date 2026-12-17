---
description: Ingest human field data (interview transcripts, survey CSV + codebook, experiment learning cards), synthesize it and re-run the phase's verify and gate steps.
argument-hint: "<slug> <phase> [files…]"
---
Arguments: $ARGUMENTS

`mros` = `${CLAUDE_PLUGIN_ROOT}/scripts/mros`, run from the user's project folder, where `research/` and `knowledge/` live. Write this full path in every command, one `mros` call per Bash call: a shell variable or a chain (`&&`, `;`, `| head`) breaks the user's permission rule. Files named `methodology/…` and `skills/…` belong to the plugin: read them with `mros doc <path>`.

1. For each file (or every file in `research/<slug>/field/inbox/` when none are given): `mros ingest research/<slug> interview <file> --segment … --date … --respondent …`, `… survey <csv> --codebook <yaml>` or `… experiment <card.json>`. Ask the user for missing metadata (segment, date, respondent code) with AskUserQuestion.
2. Spawn the `market-research-os:field-synthesizer` agent with the output of `mros brief research/<slug> <phase> --agent field-synthesizer`.
3. Continue the protocol (`mros doc methodology/PROTOCOL.md`) from section 5 (model) through 10 for this phase: the gate now uses field evidence (retrieved_via=human).
