# U&A questionnaire blocks

Order matters: screener → behaviour → problems → choice criteria → purchase path → brands → (features) → profile. Keep it ≤10–12 minutes.

## 0. Intro

Purpose, duration, anonymity. No mention of our product or idea.

## 1. Screener (cuts irrelevant respondents before the main questionnaire)

- Category involvement: "In the last 3 months, did you [job]?" (yes / no → terminate)
- Role: decides / influences / uses / not involved (→ terminate if not involved)
- Frequency band for the past period
- Quota variables: geo, company size or household type, age band
- Industry exclusion (market research, competitors)

## 2. Behaviour (specific past period)

- What they used last time (options from C7 vocabulary + Other + Hard to say)
- How many times in the last 3 months
- How much they spent in the last month / last purchase (numeric with currency and period stated)
- Workarounds (Excel, manual, outsourcing) — mirror the DIY layer from competitive-analysis

## 3. Problems and satisfaction

- Which of these problems did you face in the last 3 months? (multi-select; options from F2 problem backlog) → problem incidence
- For each selected: how often
- Satisfaction with the current solution (balanced 5-point scale, same direction as all other scales)
- Did you look for an alternative in the last 6 months? (behavioural switching signal)

## 4. Choice criteria — MaxDiff

- 12–20 attributes from C7 (20–40 collected; keep the ones that differ).
- Each task shows 4–5 attributes; respondent picks most and least important. Each attribute appears several times across tasks; randomize sets.
- Data format for `mros calc maxdiff_counts`: `{"tasks": [{"shown": ["a","b","c","d"], "best": "a", "worst": "d"}]}`; score = (best − worst) / appearances.

## 5. Purchase path

- Where they search (options from C7), who decides, who pays, how long from need to purchase, what nearly stopped them (barriers).

## 6. Brand awareness and funnel

- Unaided: "Which providers of [category] can you name?" (open text, coded later)
- Aided: list from competitive-analysis layers; randomized
- Funnel per brand: aware → considered → bought → repeat / still using

## 7. Kano (optional, for candidate features)

Pair per feature: functional ("If the product has X, how do you feel?") and dysfunctional ("If it does not have X …?"), answers: like / expect / neutral / live_with / dislike. Data for `mros calc kano`: rows `{"feature", "functional", "dysfunctional"}`. Categories: must-be, one-dimensional, attractive, indifferent, reverse, questionable.

## 8. Profile

Demographics or firmographics needed for segmentation (C9 bases: needs and behaviour already captured above; firmographics, operating characteristics, purchasing approach for B2B).

## Quality control items

- 1–2 attention checks ("Select 'rarely' for this row").
- Speeders: drop completions faster than an agreed cut (for example well below the pilot's median duration; record the cut before the field).
- Straight-liners: identical answers across a grid.
- Open-text gibberish and duplicates.
- Log every exclusion rule and count in the report.

## Survey good practices (user's document)

Interviews before questionnaire; dummy tables before the field; screener first; one question one idea; past behaviour for a specific period; balanced scales; randomization; MaxDiff instead of importance matrices; "Other" and "Hard to say"; pilot on 10–20; quality control; short and mobile-friendly; quotas ≥100 per compared group.

## Survey bad practices (user's document)

Leading questions; hypothetical questions as the basis of conclusions; sample of friends, followers and clients; long matrices; price without context; conclusions on subgroups of 20–30 (±18–22 pp); significance instead of meaning; editing the questionnaire mid-field.
