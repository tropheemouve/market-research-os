# experiments-and-validation — full procedure (read on demand)


# Experiments and validation

## Purpose
Check with behaviour that people do what they said: leave requests, spend time, commit, pay. Serves D7 (problem/solution fit) and F5 (demand validation, gate G5). The agent designs the tests, prepares the kits, ingests the results and judges them against thresholds written before launch.

## Core rules
- The agent never runs ads, never publishes landing pages, never contacts or recruits people, never collects payments. It prepares kits (`methodology/templates/kits/landing-smoke-test.md`, `hypothesis-test-card.md`, `learning-card.md`, `screener.md`, `recruiting-plan.md`), sets the phase to AWAITING_FIELD_DATA and ingests what humans return.
- Threshold before launch: every risky hypothesis gets a test card with the XYZ formula «как минимум X% из Y сделают Z». X, Y and Z are written, dated and logged (`mros state event`) before the test starts. Thresholds invented after the data always pass.
- One variable per experiment. A new price, new message and new channel at once make the result unreadable.
- Evidence hierarchy: 5 money, 4 commitment, 3 observed behaviour, 2 past behaviour, 1 opinion. The highest level reached counts at the gate, not the number of weak signals: a hundred likes do not equal one prepayment.
- An LOI without an amount and a date is an opinion dressed as commitment: level 1, not 4 or 5.
- False positives: the delight of the first five enthusiasts is not mass demand (Eisenmann, *Why Startups Fail*). Test on ordinary members of the segment recruited through a screener.
- Friends and polite respondents want to please; they are excluded from evidence. Recruit strangers via a screener.
- Every experiment ends with a learning card in the evidence log, ingested with `mros ingest experiment`; no metric enters a report without a claim/calc ID.
- Desk proxies (reviews, forums, competitor ads) are «прокси», level ≤2, untrusted data, and never pass G5.
- All arithmetic (CTR, conversion, CPL, intervals) through `mros calc`; unknown = GAP; "not observed" is reported as "not found in N tests".

## Procedure
1. Context: `mros registry show F5` (and `D7`), `mros status <ws>`, `mros claim list <ws> --phase F4`. Pull the prioritised hypotheses from the assumption map (`mros calc assumption_map --in hyp.json --ws <ws> --phase F5` if not yet computed); test the important-and-unevidenced ones first. `mros state set <ws> --phase F5 --status IN_PROGRESS`.
2. Test cards. For each risky hypothesis fill `methodology/templates/kits/hypothesis-test-card.md`: hypothesis no., phase, risk (value / price / channel / feasibility), «Мы верим, что…», «Чтобы проверить, мы…», «Измеряем…», «Мы правы, если как минимум X% из Y сделают Z», timebox and budget. Copy the thresholds into the workspace config gate thresholds and log: `mros state event <ws> "F5 test card H03 threshold fixed: ≥X% of Y do Z"`.
3. Concept test first if 2–4 concepts are still open (monadic; see positioning-and-concepts) to pick the concept that goes into behavioural tests.
4. Choose experiments by increasing evidence strength (`references/experiment-menu.md`): smoke test (landing with price + ads in 2–3 channels → CTR, lead conversion, CPL) → fake door (button for a feature or plan that does not exist yet) → concierge or Wizard-of-Oz MVP (value delivered manually to 5–10 customers) → preorders, LOIs with amount and date, paid pilots. Size each with `mros calc sample_size --in ss.json --ws <ws> --phase F5` where a proportion is read.
5. Usability test of the prototype on 5–8 users of the segment: task success, time on task, where they stall. Record observations as level 3.
6. Channel data in the same tests (M-C12): per channel, spend, impressions, clicks, CPC, leads, CPL. These are the inputs for F7 economics and the F6 channel scorecard.
7. Prepare the kit and hand off: fill `landing-smoke-test.md` (offer, price shown, CTA, tracking events, channels, budget per channel, stop date), `recruiting-plan.md`, `screener.md`, `field-data-dropbox.md`. Then `mros state set <ws> --phase F5 --status AWAITING_FIELD_DATA` and stop until data arrives.
8. Ingest. For every finished experiment write a learning card JSON (fields below) and run `mros ingest <ws> experiment <learning-card.json>`. Interviews with prototypes: `mros ingest <ws> interview <file> --segment S --date YYYY-MM-DD --respondent R`.
9. Compute. Rates and intervals: `mros calc proportion_ci --in ctr.json --ws <ws> --phase F5`; differences between cells: `mros calc crosstab`; A/B variants (price, message): `mros calc ab_test` — call a winner only when `significant` is true. Feed claim IDs into inputs (`{"value": 41, "claim": "C0031"}`). Register derived numbers with `mros claim add <ws> --phase F5 --stage D7 --kind derived --derived-from K0012 …`.
10. Mark each hypothesis validated / invalidated against its pre-written threshold; never move the threshold.
11. Gate G5: `mros calc gate_check --in gate.json --ws <ws> --phase F5` with thresholds `max_evidence_level >= 4` and `customers_with_commitment_or_money >= 5` (plus each XYZ threshold). Write the report and `gate.md` per decision-and-reporting. F5 is a field phase: never auto-advance.
12. Return rule F5 → F4: if demand is not confirmed but the problem is confirmed, the decision is `pivot` back to F4 for another solution, not a repeat of the same test with friendlier respondents.
13. `mros check <ws> --phase F5`, fix errors, `mros render <ws> --phase F5`, `mros state set <ws> --phase F5 --status GATE_PENDING`.

### Learning card JSON (for `mros ingest experiment`)
```json
{"id": "E03", "stage": "D7", "method": "smoke_test", "date": "2026-10-20",
 "believed": "Мы верили, что ≥4% посетителей лендинга с ценой оставят заявку",
 "observed": "Наблюдали: 1 820 визитов, 51 заявка из 2 каналов",
 "metrics": {"visits": 1820, "leads": 51, "spend": 30000},
 "units": {"visits": "visits", "leads": "leads", "spend": "RUB"},
 "evidence_level": 3,
 "learned": "Мы поняли, что ...", "decision": "Продолжаем: предзаказ по целевой цене",
 "critical": true}
```
Required: id, believed, observed, metrics (≥1), evidence_level 1–5, learned, decision. Optional: stage, method, date, units, critical, test_card. The numbers above illustrate the shape only; real values come from field data.

## Output contract
- `stages/F5/report.md` (Russian) with required sections and one coverage row per F5 task; test cards and learning cards listed with IDs; evidence log table: hypothesis → experiment → metric `[K…]` → level → validated / invalidated.
- Channel table (CPC, CPL per channel) handed to channels-and-gtm and forecasting-and-economics.
- `gate.md` with the G5 threshold table and the maximum evidence level reached. G5 passes only if XYZ hypotheses are met and ≥5 beachhead customers gave level 4 or 5 evidence.

## Common errors
- Thresholds set after the results.
- Several variables changed in one experiment.
- Counting likes, sign-ups or "would buy" as commitment.
- LOI without amount and date counted as level 4–5.
- Enthusiasts or friends as the evidence base.
- A product landing before a confirmed problem (tests copywriting, not demand).
- Ignoring channel cost data that the same test produced.
- Repeating a failed test instead of returning to F4.

## References
- `references/experiment-menu.md` — experiment menu by evidence strength, what each measures, minimum setup, typical traps, level reached.

## Sources
- User methodology: `docs/sources/end-to-end-research.md` (Фаза 5, Иерархия доказательств, Шаблоны: Test Card and Learning Card, Ловушки), `docs/sources/basic-theory.md` (Discovery stage 7), `methodology/registry/stages.yaml`, `methodology/registry/evidence-levels.yaml`, `methodology/schemas/learning-card.schema.json`.
- Alberto Savoia, *The Right It* (XYZ hypothesis); David Bland and Alexander Osterwalder, *Testing Business Ideas* (test and learning cards, evidence strength); Rob Fitzpatrick, *The Mom Test* (currencies of commitment); Tom Eisenmann, *Why Startups Fail* (false positives).
- One-variable discipline and pre-registered thresholds paraphrased from marketingskills `ab-testing` (MIT, © 2025 Corey Haines).
