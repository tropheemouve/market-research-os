---
description: Render all phase reports to HTML and, at F8, assemble the final executive summary with the decision scorecard.
argument-hint: "<slug> [--final]"
---
Arguments: $ARGUMENTS

`mros` = `${CLAUDE_PLUGIN_ROOT}/scripts/mros`, run from the user's project folder, where `research/` and `knowledge/` live. Write this full path in every command, one `mros` call per Bash call: a shell variable or a chain (`&&`, `;`, `| head`) breaks the user's permission rule. Files named `methodology/…` and `skills/…` belong to the plugin: read them with `mros doc <path>`.

1. `mros render research/<slug> --phase all` and list the HTML files.
2. With `--final` (or when F8 is reached): build `final/executive-summary.md` in Russian by the pyramid principle — decision, three arguments, data — using `skills/decision-and-reporting/SKILL.md`: scorecard via `mros calc scorecard --in … --ws research/<slug> --phase F8` (chart `scorecard`), evidence ladder, pre-mortem, go / go with conditions / pivot / kill, 90-day metrics, open-questions backlog. Every number cites a claim or calc.
3. `mros check research/<slug> --phase F8` then `mros render research/<slug> --phase F8 --final`.
