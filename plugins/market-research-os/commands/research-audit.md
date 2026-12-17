---
description: Full audit of a research workspace — strict deterministic checks on every phase, online link check and an independent evidence audit of all decision-critical claims.
argument-hint: "<slug> [--online]"
---
Arguments: $ARGUMENTS

`mros` = `${CLAUDE_PLUGIN_ROOT}/scripts/mros`, run from the user's project folder, where `research/` and `knowledge/` live. Write this full path in every command, one `mros` call per Bash call: a shell variable or a chain (`&&`, `;`, `| head`) breaks the user's permission rule. Files named `methodology/…` and `skills/…` belong to the plugin: read them with `mros doc <path>`.

1. `mros check research/<slug> --strict` (add `--online` when requested) and print the summary.
2. For every phase with a report: spawn `market-research-os:evidence-auditor` in a fresh context over all decision-critical claims (mode adversarial when the user asked for a red team).
3. Summarise in Russian: errors by code, unsupported/contradicted claims, dead links, slop, and the exact commands or agents that fix each item. Do not change the report yourself unless the user asks.
