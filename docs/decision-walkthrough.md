# Decision walkthrough (started 2026-12-07)

**Purpose:** settle the 59 held decisions (`docs/review-sorting.md` §1; sheet https://claude.ai/artifact/DsdA3jXzp6q5e5rED9o6Dc, Decisions tab) without walking all 59. Most follow from seven principles; ten are product calls no principle settles. JB walks the ten one at a time; the principles follow. Each answer is recorded in `docs/decisions.md` (with rejected options) and in the requirements decision table it belongs to. Nothing here is decided until JB answers.

## The ten product calls (JB, one at a time, in this order)

| # | Decision | Claude's recommendation | Consequence | JB |
|---|---|---|---|---|
| 1 | D2 What "trial" means | A trial is an ordinary phase (its own price and timing); the trial-return rule moves to the return policy | One model instead of a flag; outcomes unchanged; screens say "phase" with a trial label | **decided 2026-12-07**: as a preset, with the delivery-to-payment chain and principle 8 (`docs/decisions.md`) |
| 2 | D10 Cancel at the end of the paid period | Add it beside immediate cancel | Market standard, fewer chargebacks; one more subscription state | **decided 2026-12-07** (recommendation accepted) |
| 3 | D11 A missed "days before charge" notice | Send it late, until the charge runs | Meets negative-option reminder rules; occasionally a day late, never missing | **decided 2026-12-07** (recommendation accepted) |
| 4 | K1 Stock on renewals | Reserve at confirmation; each item says hold or back-order when out | No overselling; needs accurate stock or renewals hold | **decided 2026-12-07**: Billing reads stock from the source of record; renewal applies the out-of-stock policy; default hold, retry, skip at 30 days (`docs/decisions.md`) |
| 5 | O3 Adding to an authorised order | Open until a stated time; one capture, or a new authorisation for the difference | Keeps post-purchase upsells; a little more payment logic | **decided 2026-12-07** (recommendation accepted) |
| 6 | P6 Merchant-initiated flags on renewals | Always, with the original network reference | Better approvals and network compliance; needs Vault to carry the reference | **decided 2026-12-07** (recommendation accepted) |
| 7 | P11 Routing on the customer's merchant history | Allow as a rule input | Keeps a routing tool used today; one more input to test | **decided 2026-12-07**: payment routing conditions over merchant attributes and customer history; outside router with fallback (`docs/decisions.md`) |
| 8 | P13 Buy now, pay later on renewing plans | Each payment method states whether it supports renewing plans | Stops renewals failing on methods that cannot recur | **decided 2026-12-07** (recommendation accepted) |
| 9 | O5 Consent before a renewal | A consent policy per plan, with records | Covers Paysafe and auto-renewal laws; one more plan setting | **decided 2026-12-07** (recommendation accepted) |
| 10 | D15 Names on screen | Keep "offer"; separate names for step, charge number, prepaid shipment and frequency in the API; "phase" on screen with "cycle" as help text during migration | The ambiguity that caused D8, D9 and some defects goes; merchants relearn one word | **decided 2026-12-07**: cycle = billing cycle; phases are stages; edition or sequence per programme; reporting stamps values (`docs/decisions.md`) |

## The seven principles (after the ten)

Principle 8 was decided with D2 (2026-12-07): no setting's meaning depends on another setting; links between answers are facts the engine derives; no feature finds money by step number, charge number or flag.

Principle 9 was decided 2026-12-07 (`docs/decisions.md`): work follows change; every process does work in proportion to what changed, and its requirements test that nothing runs when nothing changed. Applied to all batch jobs in `docs/plan/16-work-follows-change.md`.

| # | Principle | Recommendation | Settles |
|---|---|---|---|
| 1 | Defaults copy today; change only where today is wrong (wrong money, billing stops or continues by accident, legal or compliance risk, or behaviour contradicting its own label) | yes | **decided 2026-12-07** (`docs/decisions.md`): D9, D16, D17, P2, P12 keep today's default; D13 and O1 change it because today is wrong; D8 already settled by D15; R1 moved to principle 7 |
| 2 | Merchants configure business choices, never correctness | yes | **decided 2026-12-07** (Claude, delegated by JB; `docs/decisions.md`): D1, D3, D4, D5, D7, F1, H1, K4, P3, P7, R2; P8, T2 |
| 3 | Nothing silent: hold or refuse with a reason; bypassing a check is a recorded permission | yes | **decided 2026-12-07** (Claude, delegated by JB; `docs/decisions.md`): P1, P3, P10, O2, T1, H1, D3, N2, K4, F2, F4 |
| 4 | The past is fixed; changes apply forward | yes | **decided 2026-12-07** (Claude, delegated by JB; `docs/decisions.md`): O4, O6, D13, D14, F2, H3, C1, O5, D6, D7 |
| 5 | Billing owns money and obligations; channels belong to Webdra and rETL | yes | **decided 2026-12-07** (Claude, delegated by JB; `docs/decisions.md`): K3, N1, I1, I2, I3, D18, P4, F3 |
| 6 | "Same customer" or "same card" means a verified key | yes | **decided 2026-12-07** (Claude, delegated by JB; `docs/decisions.md`): D12, K2, O1, H2 |
| 7 | Carry only what is in use (measured, or confirmed by the merchant) | yes | **decided 2026-12-07** (Claude, delegated by JB; `docs/decisions.md`): P5, P9, K5, R1, T2, I2 |

**Where strict principles change earlier proposals:** H1 (hold renewals of a blocked customer: kept as a deliberate exception to principle 1, compliance); F1 (keep today's 6-hour grouping window as the default, merchants may narrow it); F3 (shipping notices transactional: compliance); D17 already consistent.

**After Drew's session:** P5, P9 (what is in use), D12, K2 (card fingerprints from Vault).
