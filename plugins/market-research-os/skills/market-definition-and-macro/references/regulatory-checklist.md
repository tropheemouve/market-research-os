# Regulatory checklist: «что нужно для легального старта»

M-B3 task 2. Output is a checklist with time and cost per requirement. Every row cites the normative act (type `regulation`, tier primary, the act's text or the regulator's official explanation). Media or consultant blogs may point you to the act; they do not replace it.

## Areas to scan

| Area | Questions to answer |
|---|---|
| Licences and permits | Is the activity licensed? Who issues the licence, on what conditions, how long, what fee? Membership in a self-regulatory organization (СРО) required? |
| Certification and standards | Mandatory certification or declaration of conformity? Which technical regulations, ГОСТ, СП apply? Voluntary vs mandatory status of each standard |
| Taxes | Applicable tax regimes, VAT treatment, special regimes, import duties |
| Personal data | Collection, storage location, consent, notification of the regulator, cross-border transfer |
| Advertising | Restrictions on the category, mandatory labelling or registration of online ads, claims you may not make |
| Payments | Payment acceptance rules, cash registers / online receipts, restrictions on foreign payment providers |
| Sector-specific | Building codes, sanitary rules, consumer protection, warranty obligations, product safety |
| Upcoming changes | Draft acts, adopted acts with future effective dates |

## Checklist format

| № | Requirement | Applies to us? (yes / no / unclear) | Act and article | Time to obtain | Cost | Blocking? | Claims | Status |
|---|---|---|---|---|---|---|---|---|
| 1 | | | | | | | [C####] | answered / partial / GAP |

Rules:
- Time and cost come from the act, the regulator's fee schedule or a quoted official page. If not found: GAP and the human task that closes it (e.g. a consultation with a lawyer, a call to the certification body) in `next_inputs`.
- Record the act's status and edition date; a repealed or draft act is noted as such.
- "Applies to us" reasoning goes into the claim `--note`; uncertain applicability is `unclear`, not `no`.
- A requirement that cannot be met in the plan's timeline or budget is a **blocking factor** → the M-B3 gate fails or the decision is reframed. Regulatory risk = 1 on the F8 scorecard stops the direction regardless of the total.
- "Not found in N sources checked" is not "no requirement".

## Example row shape (placeholders)

| № | Requirement | Applies? | Act and article | Time | Cost | Blocking? | Claims | Status |
|---|---|---|---|---|---|---|---|---|
| 3 | Декларация соответствия на <продукт> | yes | <ТР / ГОСТ, пункт> | <срок из источника> | GAP | no | [C0044] | partial |
