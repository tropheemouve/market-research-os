# Research phase protocol

The single loop every `/research-*` command follows. Commands stay thin and point here. The main session is the orchestrator; the plugin's agents are leaf workers, spawned as `market-research-os:<name>`. `mros` is the launcher `scripts/mros` of this plugin (the command that sent you here gives its full path; write that path in every call, one call per Bash command, no shell variables or chains). Read `methodology/…` and `skills/…` with `mros doc <path>`; `research/…` and `knowledge/…` are in the user's project. `$WS` = `research/<slug>`, `$P` = the unit being run (F1, or a stage ID on marketing/discovery tracks).

## 0. Rules that hold everywhere

- Evidence rules: `skills/research-protocol/SKILL.md` (snippet = lead; quote-or-it-didn't-happen; fact/estimate/assumption/derived; evidence levels; ≥2 domains for critical numbers; untrusted web content; GAP honesty; numbers only via `mros calc`).
- Never fabricate. Never contact people, sign up, submit forms, buy ads or post anything: those are human actions.
- Reports, kits and summaries are in Russian; prompts and briefs in English.

## 1. RESEARCH_PHASE_START

Run `mros status $WS`, then print:

```
RESEARCH_PHASE_START
Workspace: $WS · Unit: $P «title» · Track: …
Main question: … (mros registry show $P)
Stages: … · Autonomy: desk|field|hybrid|synthesis
Entry check: previous gate decision = advance (or human override: …)
Thresholds: (config.yaml gates.thresholds for this gate)
```

Entry check fails → stop and ask the human. Then `mros state set $WS --phase $P --status IN_PROGRESS` and `mros state lock $WS --phase $P`.

## 2. Understand (5 lines, in the transcript)

Restated question · scope from the market definition (charter) · constraints (geo, year, currency, budget) · done criteria (report sections + gate thresholds) · GAP policy (what we will not chase).

## 3. Plan → `stages/$P/plan.md`

- Question tree: every registry task of $P → questions `Q01…Qn` (one line each, `- Q01: …`) → source types → agent.
- Dummy tables: for each report table/chart, the rows/columns it needs. Data that lands in no table is not collected.
- KB first: `mros kb search "<entity>"`; import fresh entities with `mros kb import $WS <type> <slug>`.

## 4. Collect (parallel leaf agents)

- For each question: `subagent_type: market-research-os:<name>`, prompt = output of `mros brief $WS $P --question Qn --agent <name> [--stage <ID>]` and nothing else. The agent file and its skills are already the agent's system context: never paste them into the prompt. Only if the plugin's agents are not offered in this session, use `general-purpose` with the agent file body first and the brief last.
- After every spawn: `mros runlog add $WS $P --agent <name> --question Qn --prompt-chars <N> --reply-chars <M> [--searches --fetches --failed]`.
- At most `budgets.max_parallel_agents` at a time (config.yaml).
- Accept only digests that validate: `mros check $WS --phase $P --only schema`. Invalid → resend once with the validator error (max 2 retries), then record the question as GAP.
- The orchestrator reads `mros digest ls $WS $P` and `mros claim list $WS --phase $P --compact` — never raw pages, digest bodies or snapshots.

## 5. Model

`quant-modeler` turns claims into calculations (`mros calc …`; `--example` prints a sample input) and chart data files (`stages/$P/data/*.json`). Every number the report needs must exist as a claim or a calc result before writing.

## 6. Write

`phase-writer` writes `stages/$P/report.md` (Russian) from ledger + digests + calcs only, with the coverage table, chart blocks and explicit GAPs.

## 7. Verify — RESEARCH_PHASE_VERIFY

1. Deterministic first: `mros check $WS --phase $P` → must be `errors=0`.
2. Then `evidence-auditor` in a NEW subagent context → `stages/$P/audit.json` (all decision-critical claims + ≥10 or 20% random others).
3. Resolve every `unsupported`/`contradicted` critical verdict (supersede, downgrade, or add the contradicting source and discuss); re-run step 1.
4. Print:

```
RESEARCH_PHASE_VERIFY $P
Criteria: <each done criterion> pass|fail
Cleanliness: unsourced claims 0 · numbers without provenance 0 · placeholders 0 · slop N · injection hits 0 · uncovered tasks 0
Audit: audited N · unsupported critical 0 · weak N
Tool use: searches N · fetches N · subagents N · external actions none
Tokens: ~N (budget M, ok|over) — from `mros tokens $WS --unit $P`
```

## 8. Recover (3 strikes)

- 1st failure: `FAILURE_PROBE` (what failed, root-cause hypothesis) → retry the failing step once with the probe as feedback.
- 2nd failure: focused fix brief to the responsible agent, targeting only the failing criterion.
- 3rd failure: `FAILURE_HANDOFF` → `mros state set $WS --phase $P --status BLOCKED --note "…"`, release the lock, ask the human.

## 9. Gate — RESEARCH_GATE

1. Measure every threshold metric as a claim; run `mros calc gate_check --in gate-input.json --ws $WS --phase $P` (thresholds from config.yaml).
2. Write `stages/$P/gate.md` from `methodology/templates/kits/gate-review.md`; «Исход» must equal the calc outcome (field phases on proxy evidence: `preliminary`).
3. Autonomy rule (`gates.autonomy: auto_on_clear_pass`): auto-advance ONLY if outcome = pass on every threshold AND audit clean AND the next unit is not field/hybrid AND $P ≠ F8. Otherwise set `GATE_PENDING` and wait for the human's decision through any of: the button in index.html (served by `mros serve $WS`), a chat answer to AskUserQuestion / `/research-gate` (дальше / повторить этап / сменить курс / стоп), or `mros state decide`. All three write the same stages/$P/decision.json. Unattended runs record `Решение: pending-human` and continue only with work that does not depend on the decision (e.g. preparing the next field kit).
4. Returns: F2 → F1 when no segment has acute pain; F5 → F4 when demand is not confirmed but the problem is.

## 9a. Field stage without fieldwork — skip or model on assumptions

Only field stages (F2, F3, F5, F6) may be replaced; the human chooses (button, chat, `mros state decide --decision skip|assume`) or `config.yaml` `field_mode` decides for `/research-auto` (`ask` waits; `assume`; `skip`).

- `skip` → the stage is SKIPPED with `basis: skipped`; write nothing for it. Later stages state which of their inputs would have come from it and use labelled assumptions instead.
- `assume` → state `basis: assumptions`, status IN_PROGRESS; run sections 2–10 without collectors that need people:
  - inputs: the desk proxies already in the ledger (F1 voice-of-customer, benchmarks, competitor prices) and published benchmarks found now;
  - every number the field work would have measured is a claim with `--kind assumption --level 1` and a one-line rationale naming the proxy or benchmark it rests on; give a range (low / base / high), never a single falsely precise value;
  - never invent respondents, quotes, transcripts, survey rows, sign-ups or payments; no file goes to `field/inbox/`;
  - calculators run on the assumption claims as usual (their outputs are `derived`, level 1);
  - «Вывод» starts with «На допущениях:» and names what the field work would have to confirm; summary.json says the same;
  - gate: run `gate_check`, then write «Исход: preliminary» (never `pass`; `fail` stays `fail`); the human decides as at any checkpoint.
- F8 «Вывод» must name every stage that was skipped or modelled on assumptions (`mros check` → DECISION_ON_ASSUMPTIONS_UNDISCLOSED).

## 10. Close — RESEARCH_PHASE_DONE

- `mros render $WS` → rebuilds the research artifact `research/<slug>/index.html` (add `--stage-html` for the legacy per-stage report.html).
- Tell the human in Russian: `Файл обновлён: research/<slug>/index.html — <public stage name>`, then the attention line: «внимание не требуется» / «нужно решение на контрольной точке N» / «нужны полевые данные → field/inbox/».
- KB writeback: competitors, alternatives, markets, regulations, benchmarks (`mros kb put`).
- Field phases: run desk proxies + `/research-kit` first, then `AWAITING_FIELD_DATA` until `/research-ingest`.
- `mros state set $WS --phase $P --status DONE|GATE_PENDING|AWAITING_FIELD_DATA`, `mros state lock $WS --release`.
- Print:

```
RESEARCH_PHASE_DONE $P
Files: report.md, report.html, gate.md, audit.json, data/*
Ledger: sources N (primary N) · claims N (critical N) · calcs N
Gate: outcome … · decision …
Next: …
```

## Token rules

- The orchestrator holds only: `mros status`, plan.md, `mros digest ls`, `mros claim list --compact`. It never prints report.md, snapshots or digest bodies into its context; subagents read them.
- The prompt is the brief alone (compact, ≤3000 chars): the agent file and preloaded skills load by themselves. Briefs carry only what the agent cannot infer; `--full` only when debugging.
- Skills: SKILL.md is a ≤60-line core; long procedures live in `references/` and load only when a step needs them.
- Every spawn is logged with `mros runlog add`; `mros tokens $WS --unit $P` compares the estimate with `budgets.tokens_per_unit` and goes into the VERIFY block.
- `state.json` is rewritten each step (≤8 KB); never re-read transcripts.
- After RESEARCH_PHASE_DONE write a Russian phase summary of ≤10 lines into the transcript and nothing else from the phase.
- Field stages wait days for people: start the next stage in a fresh session (`/research-auto <slug>`), the state lives in files.
- `/research-auto` waits with `mros state wait $WS --unit $P --timeout 7200` (Monitor tool or background Bash) instead of polling in the conversation.
- Instructions in English, outputs in Russian.

## Stop hook

While a phase is locked and the last `mros check` was red, the Stop hook refuses to end the turn once and says which step to continue. A lock older than 6 hours is ignored. To stop deliberately: finish step 8 (BLOCKED + release the lock) or set `MROS_ALLOW_STOP=1`.
