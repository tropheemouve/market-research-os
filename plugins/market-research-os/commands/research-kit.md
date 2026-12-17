---
description: Prepare the field kit for a field phase (screeners, interview guides, survey + codebook, concept cards, smoke test, test cards, recruiting plan) without contacting anyone.
argument-hint: "<slug> <phase: F2|F3|F5|F6>"
---
Arguments: $ARGUMENTS

`mros` = `${CLAUDE_PLUGIN_ROOT}/scripts/mros`, run from the user's project folder, where `research/` and `knowledge/` live. Write this full path in every command, one `mros` call per Bash call: a shell variable or a chain (`&&`, `;`, `| head`) breaks the user's permission rule. Files named `methodology/…` and `skills/…` belong to the plugin: read them with `mros doc <path>`.

1. Spawn the `market-research-os:field-kit-designer` agent with the output of `mros brief research/<slug> <phase> --agent field-kit-designer`.
2. Check the result: every kit file is in Russian, every number cites a claim, interview guides ask about past behaviour only, test cards carry «Мы правы, если …».
3. `mros state set research/<slug> --phase <phase> --status AWAITING_FIELD_DATA --note "кит готов: field/kits/"`.
4. Tell the user exactly what the human does next (recruit, run, record) and how to hand data back (methodology/templates/kits/field-data-dropbox.md). Do not send any messages yourself.
