# Parity matrix: offers and billing (on paper)

**Status:** batches 1 to 7 drafted 2026-12-05; review of this section complete pending JB's lock. Row shape accepted by JB; verdicts not yet walked.
**Old system read at:** `sublytics` `0a3a5a6db`. Every old result below was re-read from code for this batch, not taken from doc 14.
**New design compared:** `docs/plan/14-offer-model-proposal-v1.md` (Proposal v1).
**Machine-readable copy:** `offers-and-billing.csv` and JB's sortable sheet, generated from this file (columns: id, batch, scenario, verdict, confidence, old result, new result, verdict detail, covers, defects). Sortable sheet: https://claude.ai/artifact/B7yeogfL2bW4xNV9meUPuX (copied from the CSV; the repo is the source).

## How to read a row

- **Old result** is what the code does. **Confidence:** *read from code* means the path was traced end to end; *to confirm* means traced but a branch, a data condition or a runtime detail is not proven. Neither is a measurement of production behaviour.
- **New result** is what Proposal v1 does, with the section.
- **Verdict:** *match* (same outcome for the merchant), *intended change* (different on purpose; why given), or *design gap* (Proposal v1 is wrong or silent; the design must change).
- **Covers:** capabilities (C), interaction rows (doc 14 section), fields.

## Coverage

`offers-and-billing-coverage.csv`, built by `tools/parity_coverage.py` (run from the repository root after each batch), lists everything the matrix must cover and which rows cover it: the 40 capabilities (doc 14 §1), the 39 interaction rows (§2.5 to §2.7) and 127 form fields (67 on the offer forms and 60 on the cycle form, from `inventory/generated/fields.csv`; 121 unique names, because 6 names appear on both forms as separate settings). A capability counts as covered only when a row names it and every field mapped to it is covered. The sheet's Progress tab computes the totals.

**At batch 2 (2026-12-05):** capabilities 13 covered, 6 partly, 21 not yet; interaction rows 12 of 39; fields 18 of 127.
**At batch 3 (2026-12-05):** capabilities 18 covered, 7 partly, 15 not yet; interaction rows 21 of 39; fields 24 of 127.
**At batch 4 (2026-12-05):** capabilities 24 covered, 7 partly, 9 not yet; interaction rows 28 of 39; fields 51 of 199 (the subscription record's 72 form fields joined the denominator in this batch, mapped in `SUBSCRIPTION_FIELD_CAPABILITY`; a subscription field counts as covered only when a row's Covers line names it as "(subscription record)").
**At batch 5 (2026-12-05):** capabilities 27 covered, 6 partly, 7 not yet; interaction rows 29 of 39; fields 65 of 199.
**At batch 6 (2026-12-05):** capabilities 32 covered, 6 partly, 2 not yet; interaction rows 35 of 39 (the 3 routing rows move to the payments domain); fields 116 of 199.
**At batch 7 (2026-12-05):** capabilities 40 of 40; interaction rows 36 of 39 (the 3 routing rows are in the payments domain); fields 199 of 199. "Covered" means traced in a matrix row, not proven: rows marked "to confirm" still need a run on the old system.
**Re-run 2026-12-05 (after doc 14 gained C41 in 9803d44):** the tool had stopped at its "expected 40 capabilities" check, so the coverage file was last built at be09ba7. Now: capabilities 41 of 41 (C41 cancel covered by PAR-OFF-059); interaction rows 39 of 39 (the 3 routing rows covered by PAR-PAY-001 to 004 in `payments-and-routing.md`); fields 199 of 199. The tool now refuses an interaction row mapped to a parity row that does not exist (mutants: a renamed PAR-PAY row stops it; C41 dropped from PAR-OFF-059 shows C41 "not yet").

**Not in this denominator yet, and where it goes:** dunning profiles, the `timeframes` table's own fields, campaign shipping profiles, quantity discount and discount code records. Each is added to the denominator when its batch starts (discount records when batch 3 is revisited, dunning with the payments domain); the subscription record joined at batch 4, so the totals will grow before they shrink.

## Batch 1: the cycle journey

| ID | Scenario | Verdict | Confidence |
|---|---|---|---|
| PAR-OFF-001 | One-time sale charges once and completes | match | read from code |
| PAR-OFF-002 | "One time sale" offer whose single step is not final | intended change | not reachable from the screens; imports only |
| PAR-OFF-003 | Recurring, no step final: last step repeats | match | read from code |
| PAR-OFF-004 | Final on the last step | match | read from code |
| PAR-OFF-005 | Final on a middle step | match (plus a warning) | read from code |
| PAR-OFF-006 | Final and loop on the same offer | match | read from code |
| PAR-OFF-007 | Loop from step k | match; intended change in availability | read from code |
| PAR-OFF-008 | Loop start no longer a valid step | intended change | confirmed on a running copy |
| PAR-OFF-009 | Final step declines: dunning, recovery, exhaustion | match | read from code |
| PAR-OFF-010 | Staff marks one charge final, and that charge declines | intended change | confirmed on a running copy |
| PAR-OFF-011 | Reactivate after a staff final, and after a final step | match (new exceeds) | read from code |
| PAR-OFF-012 | Reactivate a one-time sale | match | read from code |
| PAR-OFF-013 | $0 charge: renewal versus signup | **design gap** | to confirm (per gateway) |
| PAR-OFF-014 | Step flagged trial | **design gap** | read from code (returns traced in 066) |
| PAR-OFF-015 | Step marked inactive on a live offer | intended change | confirmed on a running copy; signup reading corrected |
| PAR-OFF-016 | Authorise the first renewal, with and without a final step 2 | intended change | confirmed on a running copy (expired hold not testable locally) |

### PAR-OFF-001 One-time sale charges once and completes
- **Given** an offer created as "One Time Sale" with a price. **When** the first charge succeeds. **Then** no further charge; subscription status complete.
- **Old:** the add form turns "One Time Sale" into a single step 1 with final set (`controllers/Offer.php` 502 to 516). The scheduler never reads the offer type; it completes because the charge carries the step's final flag (`Sublyticsbilling::schedule_transaction` 5414 to 5422; flag copied at `_transaction_id` 4033). The subscription's "recurring" marker is derived from step 1's final flag (2600).
- **New:** one phase, one charge, then end with status complete (§2.1; `offer_type_id` row in §3.1).
- **Verdict:** match.
- **Carried to the payments batch:** Afterpay, Klarna and Sezzle are refused when any line's first step is not final (1105 to 1121).
- **Covers:** C1, C5; `offer_type_id`, `offer_cycle_final`; `is_recurring` (subscription record).

### PAR-OFF-002 "One time sale" offer whose single step is not final
- **Given** an offer of type One Time Sale whose step 1 is not final (cleared on edit, or built through advanced setup). **When** the first charge succeeds. **Then** ?
- **Old:** nothing in the scheduler checks the type, so it renews every step length, on step 1's price, while screens and reports call it a one-time sale. *To confirm:* whether the edit form lets final be cleared on a one-time offer (`Fields.php` 14319 hides fields for one-time offers; not traced field by field).
- **New:** the type is not stored; it is read from the phases, so label and behaviour cannot disagree.
- **Verdict:** intended change (removes a contradiction). If production has any such offers, migration must decide which is true, the label or the behaviour.
- **Checked 2026-12-07:** the screens cannot create it: add sets final (`Offer.php` 513), edit posts final as a hidden true (`Fields.php` 19329-19331; JB confirmed no Final option on a one-time offer), the type is fixed after creation (`Offer.php` 633). Only imports or direct data changes can; a production count at migration decides whether any exist.
- **Covers:** C1, C3; `offer_type_id`, `offer_cycle_final`.

### PAR-OFF-003 Recurring, no step final: last step repeats
- **Given** steps 1, 2, 3, none final, no loop. **When** charges succeed. **Then** steps 1, 2, 3, 3, 3...
- **Old:** the next step is the highest-numbered step at or below the next charge number (`schedule_transaction` 5649; `Offer_m::offer_cycle_load_last` 697).
- **New:** the last phase lasts "until changed", stated on screen (§2.1).
- **Verdict:** match on outcome; the mechanism becomes visible.
- **Covers:** C2, C3; §2.5 "final vs repeat"; `offer_cycle_weight`.

### PAR-OFF-004 Final on the last step
- **Given** six steps, step 6 final. **When** charge 6 succeeds. **Then** complete, nothing scheduled.
- **Old:** as 001 (5414).
- **New:** last phase lasts one charge, then ends with status complete (§2.1).
- **Verdict:** match.
- **Covers:** C5; `offer_cycle_final`.

### PAR-OFF-005 Final on a middle step
- **Given** six steps, step 3 final. **When** charge 3 succeeds. **Then** complete; steps 4 to 6 never run.
- **Old:** final is read from the charge's own step, so billing stops at step 3 (5414). Nothing warns the merchant that steps 4 to 6 are unreachable.
- **New:** phase 3 "then end" (§2.1, §2.5 order step 2).
- **Verdict:** match. **Add to requirements:** saving an offer version with unreachable phases gives a warning.
- **Covers:** C5; §2.5 "final on a middle step".

### PAR-OFF-006 Final and loop on the same offer
- **Given** steps 1 to 4, loop from 2, step 4 final. **When** charge 4 succeeds. **Then** complete; no loop.
- **Old:** final is checked and returns before the next step or loop is worked out (5414 versus 5652).
- **New:** §2.5 order: phase end (2) before next phase (3).
- **Verdict:** match.
- **Covers:** C4, C5; §2.5 "final vs loop".

### PAR-OFF-007 Loop from step k
- **Given** steps 1 to 4, loop from 2. **When** every charge succeeds. **Then** 1, 2, 3, 4, 2, 3, 4, 2...
- **Old:** past the last step, the step is k + ((next charge number − k) mod (last − k + 1)) (5652 to 5661); traced for charge 5 → step 2, charge 8 → step 2. The field is shown only on five hosts (`everlife`, `crm`, `local`, `ryanstore`, `preview`; `Fields.php` 17711) and hidden for everyone else; checked to be between 1 and the last step when saved (`MY_Form_validation::valid_offer_loop_cycles` 1763).
- **New:** last phase "then go to phase k" (§2.1).
- **Verdict:** match on outcome; intended change in that every merchant gets it.
- **Covers:** C4; §2.5 "loop"; `offer_loop_cycles`.

### PAR-OFF-008 Loop start no longer a valid step
- **Given** loop from 3, then steps reduced to 2 (step removed or made inactive). **When** charge 3 is scheduled. **Then** ?
- **Old:** loop length becomes 0 and the scheduler takes a remainder by zero (5657). On PHP 8 that throws and the next charge is not created; on PHP 7 it warns and the step lookup gets an invalid number. *To confirm:* the PHP version in production, and whether removing a step re-runs the loop check (only the offer save is known to).
- **New:** an offer version is validated as a whole and never edited after it is live (§2 Offer; versions).
- **Verdict:** intended change (failure mode removed). **Add to requirements:** an offer version cannot be saved with a "go to phase" target that does not exist.
- **Run 2026-12-07 on a running copy** (`par_off_008.py`, PHP 8.3): "Modulo by zero" at 5657 after the charge succeeded; no next charge; the whole renewal run stopped (HTTP 500), so a second customer on another offer due in the same run was not billed; the run's lock stayed set, which blocks later runs (DEF-004, DEF-074). Reachable from the screens: set Loop From Cycle, then delete steps.
- **Covers:** C4, C40.

### PAR-OFF-009 Final step declines: dunning, recovery, exhaustion
- **Given** step 6 final, dunning profile on the offer. **When** charge 6 declines. **Then** (a) recovered by a retry → complete; (b) retries run out or a stop or hard-decline code → cancelled; (c) no dunning profile on the offer → cancelled at once, decline notice sent.
- **Old:** completion needs a success (5414). On decline the step does not advance (5663 to 5665), so the retry is built from the same step and carries its final flag again (4033); a recovered retry completes. Exhaustion and stop codes cancel (5520 to 5545); no profile cancels and sends the offer's decline notice (5497 to 5511).
- **New:** §2.5 order step 1 (decline → dunning, stop) then step 2 on the recovered charge.
- **Verdict:** match.
- **Covers:** C5, C34; `dunning_id`; §2.5 "final and a decline".

### PAR-OFF-010 Staff marks one charge final, and that charge declines
- **Given** step 3 of 6 (not final); staff mark the waiting charge 3 final. **When** (a) it succeeds; (b) it declines and a retry recovers it. **Then** complete in both.
- **Old:** (a) complete: staff final edits the charge's flag (`Transaction::doMarkFinal` 2255) and the scheduler reads the charge's flag. (b) the retry is created with the step's final flag, not the declined charge's (4033; the line that carried the charge's flag forward is commented out at 4032), so the staff final is lost and billing continues to step 4.
- **New:** "end after this charge" is a rule on the subscription (§2.5 order step 2), so it survives retries.
- **Verdict:** intended change (fixes a defect). Confirmed on a running copy 2026-12-07 (`tools/oldsys/par_off_010.py`): (a) complete; (b) the retry had final 0, recovered, and charge 3 was scheduled; the subscription stayed active. Also seen: a renewal pays with the order's card (`Transaction_m::transaction_for_process` 1982), not the card stored on the charge.
- **Covers:** C5; `transaction_final`.

### PAR-OFF-011 Reactivate after a staff final, and after a final step
- **Given** a subscription completed (a) by a staff final on a non-final step; (b) by its final step. **When** staff reactivate. **Then** (a) next charge scheduled from the next step; (b) refused.
- **Old:** reactivation of a completed subscription looks at the last charge's step: final step → refused, "Cannot reactivate completed order offer because all cycles were billed" (9208 to 9224); otherwise the charge's flag is cleared and the next charge scheduled (9226 to 9232; `_transaction_id` 3912).
- **New:** §2.5 rule 6: reactivation undoes a staff end; a fully billed plan reopens only if the merchant chooses a phase to resume from.
- **Verdict:** match; new exceeds (resume-from-phase).
- **Covers:** C5, C22; §2.5 "final set by staff vs reactivation".

### PAR-OFF-012 Reactivate a one-time sale
- **Given** a completed one-time sale. **When** staff reactivate. **Then** refused.
- **Old:** reactivation requires the subscription's recurring marker (9054), which is false when step 1 is final (2600).
- **New:** §2.5 rule 6 (fully billed; nothing to resume unless the merchant picks a phase).
- **Verdict:** match.
- **Covers:** C1, C22.

### PAR-OFF-013 $0 charge: renewal versus signup
- **Given** (a) a $0 renewal step; (b) a $0 first step (free trial) on a card. **When** each charge runs.
- **Old:** (a) renewals at 0.00 set a bypass flag (4418 to 4421); a gateway library then returns success without calling the gateway, but only 43 of the 64 gateway libraries read that flag. The 21 that do not include Inovio, Maverick, Paysafenew, Qualpay, Unipay, Worldnet and Worldpay (plus non-card ones: Cash, Check, Test, Zero). (b) the first charge does not get the flag from the engine; it takes the gateway account's own "Bypass $0 transaction authorizations" setting (`merchant_bypass_zero_auth`, a form field on 42 of the 64 gateway libraries, default off; field help texts in `inventory/generated/fields.csv`). Off: the gateway checks the card, by a $0 authorisation or by a $1 authorisation voided at once, depending on the gateway (Axcess, Authorize.net, Bill1st, ConnectX and others use $1). On: success with no gateway call. With no gateway assigned, the $0 "Zero" gateway is used (4413). *Corrected 2026-12-05:* the first draft of this row missed the setting. *To confirm:* what each of the 21 libraries does with a $0 renewal.
- **New:** "any $0 charge is recorded and advances without a payment attempt" (§2.1).
- **Verdict:** design gap. Proposal v1 drops the card check at signup that a $0 trial relies on today. **Fix:** $0 renewals never attempt a payment; a $0 first charge on a new payment method runs a card verification through the payment provider (merchant setting, default on). Consistent across providers instead of per library: intended change for (a).
- **Covers:** C7, C8; `offer_cycle_price`.

### PAR-OFF-014 Step flagged trial
- **Given** step 1 flagged trial. **When** it bills. **Then** ?
- **Old:** the flag has no billing effect: nothing in pricing, scheduling or completion reads it. Its only effect is on returns (`Ship.php` 825 to 855; `Options.php` 3780): traced in PAR-OFF-066.
- **New:** "phase flagged trial: free or priced, with its own schedule" (§2.1) gives the flag a billing meaning it does not have.
- **Verdict:** design gap. Doc 14 C7 and §2.1 overstate it. **Fix:** a trial is just a phase (price and schedule are ordinary phase settings); the flag's real job (shipment and return rules at the end of a trial) is stated where shipping and returns are designed.
- **Covers:** C7, C35; `offer_cycle_trial`.

### PAR-OFF-015 Step marked inactive on a live offer
- **Given** steps 1 to 4, step 3 set inactive. **When** charge 3 is scheduled. **Then** ?
- **Old:** the renewal step lookup filters only by offer and step number (`offer_cycle_load_last` 697), so the inactive step still bills. Only the signup item list filters inactive steps (2781). *To confirm:* which step signup bills when step 1 is inactive.
- **New:** phase status exists only inside a draft version (§3.2); a live version's phases are fixed.
- **Verdict:** intended change (the setting means what it says).
- **Run 2026-12-07 on a running copy:** (a) confirmed: with step 2 inactive the renewal billed step 2's $15.00 (`tools/oldsys/par_off_015.py`). Reading corrected: with step 1 inactive, signup still billed step 1 ($20.00), then scheduled step 2; signup does not skip an inactive step.
- **Covers:** C2, C40; `offer_cycle_active`.

### PAR-OFF-016 Authorise the first renewal, with and without a final step 2
- **Given** the flag set on (a) step 1; (b) any other step; (c) step 1, with step 2 final, on a two-step and on a three-step offer.
- **Old:** the flag is read only at signup and only on the signup step (1141, 3444 to 3466; `_process_transaction` 4208); it always authorises step 2's price, so (b) does nothing. The authorisation is built from step 2 with its final flag cleared (3455). The capture is created by the scheduler from the highest step at or below charge 3, keeping charge number 2 (5206 to 5218, 5649; `_transaction_id` captures take their parent's number). So in (c) a two-step offer's capture carries step 2's final flag and should complete; a three-step offer's capture carries step 3's settings under charge number 2. *To confirm;* refines doc 14 §9 item 1.
- **New:** phase option "authorise the next phase's first charge at the start; capture on schedule" (§2.1).
- **Verdict:** intended change: the option works on any phase, and the capture uses the phase it was authorised for.
- **Run 2026-12-07 on a running copy:** signup authorised step 2's $15.00 (type 6) and created a capture (type 7) of $10.00, step 3's price, for charge 2; after it, charge 3 at $10.00. With step 2 final the records were identical and the subscription stayed active: the final is dropped (`par_off_016.py`). What a capture does once a real hold has expired cannot be tested with test cards.
- **Covers:** C9; §2.5 "final and authorise first renewal"; `offer_cycle_auth_next_charge`.

## Batch 2: schedule and dates

| ID | Scenario | Verdict | Confidence |
|---|---|---|---|
| PAR-OFF-017 | Next charge by days, counted from the scheduled time | match | read from code |
| PAR-OFF-018 | "Completed charge" trigger | match (label corrected) | read from code |
| PAR-OFF-019 | Monthly plan started on the 29th to 31st | intended change | confirmed (old date function called directly) |
| PAR-OFF-020 | Quarter, year and some weekday rules count from today | intended change | confirmed (old date function called directly) |
| PAR-OFF-021 | Hour of day for the charge | match | confirmed on a running copy; reading corrected |
| PAR-OFF-022 | Recovered decline, dunning set to "original attempt date" | match | resolved from code (setting is per profile) |
| PAR-OFF-023 | Recovered decline on a monthly plan, without that setting | match (made explicit) | read from code |
| PAR-OFF-024 | Staff "schedule from today", and staff editing a scheduled date | intended change | read from code |
| PAR-OFF-025 | Customer changes frequency | **design gap** | read from code |
| PAR-OFF-026 | Next date lands on or before today | **design gap** | read from code; job frequency to confirm |
| PAR-OFF-027 | Delivery-started billing, with staff extension, and a shipment never delivered | **design gap** | confirmed on a running copy |
| PAR-OFF-028 | Signup cutoff for a box | match on intent | confirmed on a running copy |

### PAR-OFF-017 Next charge by days, counted from the scheduled time
- **Given** step length 30 days, trigger "scheduled charge time". **When** a charge scheduled for 1 March runs late on 3 March and succeeds. **Then** the next charge is 31 March.
- **Old:** the count starts from the charge's scheduled date, not when it ran (`set_from_date` 5834; `schedule_transaction` 5590). A late run does not push later dates.
- **New:** the schedule is anchored on the subscription (§2 Schedule).
- **Verdict:** match.
- **Covers:** C10, C12; `offer_cycle_length`, `offer_cycle_trigger_type_id`.

### PAR-OFF-018 "Completed charge" trigger
- **Given** trigger "completed charge time". **When** the charge scheduled for 1 March runs on 3 March. **Then** the next charge is 30 days after 3 March.
- **Old:** this trigger counts from the day the code runs (`date('Y-m-d')`, 5834), not from the time the charge completed; normally the same day.
- **New:** the "charge completed" event (§2.4).
- **Verdict:** match on outcome. The label in requirements is "the day the charge ran".
- **Covers:** C12.

### PAR-OFF-019 Monthly plan started on the 29th to 31st
- **Given** a monthly date rule (a) of the "+1 month" kind; (b) of the "day 31 of next month" kind. Signup 31 January.
- **Old:** (a) +1 month from 31 January overshoots into March, and the code pulls it back to the last day of February (`timeframe_helper.php` 127 to 131). The next charge then counts from 28 February with day of month 28, because the subscription's billing day is only stored after a recovered decline, "schedule from today" or a staff date edit on one host (5862, 5867; `controllers/Transaction.php` 2133), never at signup. So billing moves to the 28th from March on. (b) "day 31" of a month with fewer days overflows into the next month (`mktime`, 169): 31 February becomes 3 March. Day 99 is the "last day of the month" option.
- **New:** the schedule's anchor day lives on the subscription from signup (§2 Schedule), and short months use the last day without moving the anchor. Needs stating in requirements.
- **Verdict:** intended change (fixes DEF-014).
- **Run 2026-12-07 on a running copy:** the old `set_timeframe` called unchanged with chosen dates (`par_off_019.py`): "+1 month" from 31 Jan gives 28 Feb; from 28 Feb with the day of month taken from that date (28) gives 28 Mar; with the billing day 31 stored it gives 31 Mar. "Day 31 of next month" from 15 Jan gives 3 Mar; "last day" (99) gives 28 Feb.
- **Covers:** C10, C11; `charge_timeframe_id`, `timeframes`.

### PAR-OFF-020 Quarter, year and some weekday rules count from today
- **Given** a rule "first day of next quarter", "day N of next year", or "next Monday" (the next or previous weekday kind). **When** the next date is worked out at any time other than the scheduled day (late run, recovered retry, frequency change, preview).
- **Old:** these rules ignore the date passed in and use today (`quarter_date` 16 to 17; 151 to 152; 175). The "this, previous or next week" weekday kind does use the date, but compares a piece of text with a day number to decide whether to step back a week (145), so in practice only Sunday steps back. *To confirm* that reading.
- **New:** one date-rule component that always works from the date it is given, with a preview (§2.3).
- **Verdict:** intended change (fixes DEF-015).
- **Run 2026-12-07 on a running copy:** "next quarter, day 1" from 15 May 2027 gave 1 Jan 2027 and "next year, day 1" from 1 Jun 2028 gave 1 Jan 2027 (both from today, 7 Dec 2026); "this week" Wednesday and Saturday from Wednesday 13 Jan stayed in that week, Sunday stepped back to 10 Jan (`par_off_019.py`).
- **Covers:** C11.

### PAR-OFF-021 Hour of day for the charge
- **Given** each hour option. **Then** the charge time is: the hour of the original order; the hour of the last successful charge; a number of hours after the last charge; a fixed hour; or midnight if none.
- **Old:** `schedule_transaction` 5556 to 5596. The "hours after" options are stored as codes −3 to −7 and turned into hours with a subtraction that depends on whether the last charge was charge 1 (5563 to 5571). *To confirm* what each code yields.
- **New:** schedule hour (§2 Schedule).
- **Verdict:** match; requirements state each option in plain hours.
- **Run 2026-12-07 on a running copy:** the hour option is read from the step just charged, not the step being scheduled: with the option only on step 1, charge 2 was at 10:00 for "10" and at 19:00 for "-4" (signup 16:20 plus 3). The "hours after" codes −3 to −7 added 2 to 6 hours to the hour of the charge before the one just billed; "-1" and "-2" gave the signup hour; 0 gave midnight (`par_off_021.py`).
- **Covers:** C14; `offer_cycle_trigger_hour`.

### PAR-OFF-022 Recovered decline, dunning set to "original attempt date"
- **Given** charge 3 scheduled 1 March declines; a retry recovers it on 5 March; the offer's dunning has "original attempt date" set. **Then** the next charge counts from 1 March. If the subscription was reactivated or unpaused after that first attempt, it counts from the attempt after that.
- **Old:** `set_from_date` 5852 to 5859. The setting is read from the first dunning step found for the offer; the filter on the step that recovered is commented out (5853). *To confirm* whether merchants set it per step.
- **New:** a dunning-profile setting, shown in the preview (§2.6).
- **Verdict:** match.
- **Checked 2026-12-07:** "Schedule Success Off Original Attempt" is a field of the dunning profile (`dunnings.dunning_original_attempt_date`, migration `20201018000000_vrio_1120`; `Fields.php` 24117), not of each step, so reading it through the first step returns the same value for every step. Nothing to confirm; match.
- **Covers:** C34; §2.6 "next date after a recovered decline".

### PAR-OFF-023 Recovered decline on a monthly plan, without that setting
- **Given** the same, without "original attempt date", on a monthly date rule. **Then** the next charge counts from 5 March and the billing day moves permanently to the 5th, with a note on the subscription.
- **Old:** 5860 to 5863. Counted from the retry's scheduled date.
- **New:** whether a recovery moves the billing day is a dunning-profile setting (§2.6).
- **Verdict:** match; made explicit.
- **Covers:** C34; §2.6 "recovered decline on a day-of-month plan".

### PAR-OFF-024 Staff "schedule from today", and staff editing a scheduled date
- **Given** (a) staff process a charge with "schedule from today"; (b) staff change a waiting charge's date.
- **Old:** (a) the next date counts from today, and on a monthly rule the billing day is rewritten to today's day (5834, 5865 to 5868). (b) moves that charge only, except on host `hemper`, where the billing day is also rewritten (`controllers/Transaction.php` 2131 to 2134, "only set this for hemper").
- **New:** staff choose "move this charge" or "move the billing day", for every merchant.
- **Verdict:** intended change (fixes DEF-016).
- **Covers:** C10, C11.

### PAR-OFF-025 Customer changes frequency
- **Given** an offer that allows frequency changes, with an allowed list. **When** the customer changes frequency (a) on step 1 of 3; (b) on the last step.
- **Old:** allowed in both. The "only in the last step" check is commented out (`MY_Form_validation` 3855 to 3862); the field help still says last step only (`Fields.php` 16505, 17658). Required: active, recurring, offer allows it, timeframe in the offer's list (3865; 1695 to 1718). Once set, the subscription's frequency replaces every later step's timing, including steps timed in days (5581 to 5583). The waiting charge is moved to the last successful charge's date plus the new frequency (`change_order_offer_frequency` 9904 to 9935), which can already be past, so it is charged at the next run (026). The hour is taken from the hour field without translating the special codes −1 to −7 (9929); *to confirm* what date that stores.
- **New:** "frequency changes allowed in phases the merchant chooses (default: the last)" (§2.1). Silent on two things the old system answers: whether the customer's frequency carries into later phases that have their own schedule, and what happens when the moved date is in the past.
- **Verdict:** design gap. **Fix:** a customer frequency applies until the end of the current phase unless the merchant sets it to persist; a moved charge is never earlier than tomorrow. Doc 14 C20 and §2.5 "frequency change vs steps" repeat the help text and must be corrected. Relates to DEF-017, DEF-018.
- **Covers:** C20; `offer_frequency_editable`, `offers_timeframes`; `charge_timeframe_id`, `charge_timeframe_name` (subscription record).

### PAR-OFF-026 Next date lands on or before today
- **Given** any path that produces a next date on or before today: a run that was days late, a frequency change (025), a "current month" date rule after the day has passed, a step length of 0 days.
- **Old:** the scheduler logs an error to Rollbar and schedules it anyway (5600 to 5606). The billing job takes every charge due at or before now (`Transaction_m::get_scheduled` 574 to 580), so it is charged at the next run. A late chain can catch up one period per run; a 0-day step reschedules for the same day after every charge. No rule on the step length field prevents 0 (`Fields.php` 18820). *To confirm:* how often the billing job runs.
- **New:** silent.
- **Verdict:** design gap. **Fix:** a next date is always after the charge it follows and never in the past; missed periods follow a merchant catch-up rule (charge once and continue, or skip missed periods), default charge once. Phase length is at least one day. Relates to DEF-018, DEF-019.
- **Covers:** C10, C11, C12.

### PAR-OFF-027 Delivery-started billing, with staff extension, and a shipment never delivered
- **Given** trigger "delivery", length 30 days. **When** (a) the shipment is delivered 10 March; (b) staff grant extra days; (c) no delivery is ever recorded.
- **Old:** the next charge is created with no date (5590) and the billing job skips undated charges (`Transaction_m::get_scheduled` 577). (a) On delivery the date becomes delivery + length, at the fixed hour only (`Ship.php` 1166 to 1175). (b) The staff extension value replaces the length rather than adding to it (1169); the date form limits it to delivery up to delivery + the step's maximum (`controllers/Transaction.php` 886 to 892). *To confirm* what the extension form stores. (c) The subscription never bills again and nothing alerts anyone.
- **New:** "events start the clock" (§2.4); §8 test 6 says "plus up to 5 extra days". Silent on (c).
- **Verdict:** design gap. **Fix:** a schedule waiting on an event has a timeout with a stated fallback (charge from the expected date, or alert staff), merchant setting; the extension is stated as "adds days". Relates to DEF-020.
- **Run 2026-12-07 on a running copy:** the next charge was undated until delivery; delivered today with length 10 it was dated today + 10; a staff extension of 5 gave today + 5 (it replaces the length); never delivered, it stayed undated and unbilled. A charge date rule on the step takes priority over the delivery trigger (`par_off_027.py`).
- **Covers:** C12, C13; `offer_cycle_deliver_extend`, `offer_cycle_deliver_extend_value`.

### PAR-OFF-028 Signup cutoff for a box
- **Given** a cutoff rule (for example the 20th) on a monthly box. **When** a customer signs up before and after the cutoff.
- **Old:** if the date being counted from is on or after the cutoff date, the next charge is worked out from the next charge-rule date instead, pushing it one period (`set_timeframe` 5776 to 5781). *To confirm* end to end with real cutoff rules, including `shipping_cutoff_timeframe_next`.
- **New:** schedule cutoff rule (§2 Schedule).
- **Verdict:** match on intent.
- **Run 2026-12-07 on a running copy** (`par_off_028.py`; app date 2026-12-07 Eastern, taken from PHP's own signup date): charge rule "1st of next month" on both steps. No cutoff: charge 2 on 2027-01-01 (control). Cutoff tomorrow: 2027-01-01. Cutoff today: 2027-02-01. Cutoff yesterday: 2027-02-01. Cutoff yesterday with `shipping_cutoff_timeframe_next` on: 2027-02-01, so the flag does not change charge dates (it only reaches a log line in the timeframe helper; its effect is on the first shipment, PAR-OFF-062). The cutoff day itself counts as passed; a merchant who means "orders up to and including the 20th" must set the 21st.
- **Covers:** C15; `charge_ship_cutoff`, `shipping_cutoff_timeframe_next`.

## Batch 3: prices and discounts

| ID | Scenario | Verdict | Confidence |
|---|---|---|---|
| PAR-OFF-029 | Renewal price: step price times quantity | match | read from code |
| PAR-OFF-030 | Signup price different from step 1 (price override) | **design gap** | confirmed on a running copy |
| PAR-OFF-031 | Item variation chosen, and a $0 step | intended change | confirmed on a running copy |
| PAR-OFF-032 | Dynamic item price lookup | intended change | read from code |
| PAR-OFF-033 | Discount order and the percentage basis switch | match | confirmed on a running copy |
| PAR-OFF-034 | Promotional discount against the price floor | intended change | confirmed on a running copy |
| PAR-OFF-035 | Price floor with quantity, and a staff price edit | intended change | confirmed on a running copy |
| PAR-OFF-036 | Discount code across charges: one charge, recurring, final | match | read from code |
| PAR-OFF-037 | Cart-level flat discount code across offers | intended change | read from code |
| PAR-OFF-038 | Quantity discount on a multi-step offer | intended change | confirmed on a running copy |
| PAR-OFF-039 | Dunning discount, and "sticky" | **design gap** | confirmed on a running copy |
| PAR-OFF-040 | Order discount (every subscription on the order) | **design gap** | confirmed on a running copy |
| PAR-OFF-041 | Renewal shipping: step shipping, profile, quantity | intended change | confirmed on a running copy |
| PAR-OFF-042 | Shipping profile thresholds on renewals | intended change | confirmed on a running copy |
| PAR-OFF-043 | Shipping-only discount code | intended change | confirmed on a running copy |
| PAR-OFF-044 | When price, tax and customer balance are worked out | intended change | read from code |
| PAR-OFF-045 | Staff edit a scheduled charge's price | intended change | read from code |
| PAR-OFF-046 | Gift card spread across a charge's lines | intended change | read from code |
| PAR-OFF-047 | Offer set to "no discounts" | intended change | confirmed on a running copy |

### PAR-OFF-029 Renewal price: step price times quantity
- **Given** a subscription with quantity 2 on a step priced 30.00. **When** a renewal is created. **Then** the line is 60.00 before discounts.
- **Old:** the renewal takes the step's price (or the variation's, 031) and multiplies by the subscription's quantity (`Sublyticsbilling::_transaction_id` 3939 to 3950). For renewals only this subscription's line counts for cart-wide discounts (3955 to 3959).
- **New:** price worked out at charge time from the subscription's phase price (§2.2).
- **Verdict:** match.
- **Covers:** C2, C28; `offer_cycle_price`; §2.5 "signup price vs renewals".

### PAR-OFF-030 Signup price different from step 1 (price override)
- **Given** step 1 priced 59.95; the signup sends 39.95 for this customer. **When** charge 1 and the renewals run.
- **Old:** a signup price that differs from step 1's (compared to two decimals, and ignored for offers priced from an upsell parent) marks the subscription as overridden (`_order_offers` 2532). Charge 1 uses 39.95; renewals use the step price again (029). The override flag stays on the subscription for good and switches off quantity discounts on every charge and the promotional discount on charge 1 (`calculate_discount` 7283, 7288). A signup shipping price overrides shipping for charge 1 only and is not multiplied by quantity (2544).
- **New:** "start from the subscription's price for the phase (an override if there is one)" (§2.2). That implies the override lasts beyond charge 1, which the old system never does, and says nothing about which discounts it switches off.
- **Verdict:** design gap. **Fix:** a customer price is an explicit record with a scope the caller states (this charge, this phase, or until changed); the discounts that still apply under it are stated per discount rule, not switched off silently. Default for migrated subscriptions: this charge only (today's outcome).
- **Run 2026-12-07 on a running copy** (`par_pricing_g2.py`): override 30.00 against step 40.00 at quantity 3: charge 1 = 90.00 with no quantity or promotional discount and the subscription flagged; renewal at the step 2 price (45.00); override equal to the step price (40.00) not flagged; an upsell-parent-priced offer never flagged. Override shipping not run.
- **Covers:** C28; §2.5 "signup price vs renewals"; `order_offer_price`, `order_offer_shipping` (subscription record).

### PAR-OFF-031 Item variation chosen, and a $0 step
- **Given** an offer whose item has variations (size, flavour), the customer chose one. (a) Step priced 40.00 with a price set for that variation on the step. (b) Step priced 40.00, no price for that variation on the step. (c) Step priced 0.00 (a free step), no price for that variation on the step.
- **Old:** the step's price is replaced by the step's price for that variation when one is set (`Offer_m::update_offer_cycle_price` 376 onward). Otherwise, **only when the step price is empty or zero**, it falls back to the variation's own price, then the item's price (398). So (a) bills the step-variation price, (b) bills 40.00, and (c) bills the variation's or item's price instead of 0.00, because a zero price is treated as "no price set". Applies on renewals, because the renewal step lookup passes the subscription (`schedule_transaction` 5649).
- **New:** prices per product or variant, per currency and market (§2 Price), and "not set" is never zero (repository rule 3).
- **Verdict:** intended change (fixes DEF-021). Still for Vrio: whether any live offer has a $0 step on an item with variations (production data).
- **Run 2026-12-07 on a running copy** (`par_off_031.py`): offer 20, both steps on item 6 (item 15.00), the customer chose Red / Small (variation 2.00). (a) step 40.00 with a step-variation price 30.00: 30.00 at signup and renewal (control); (b) step 40.00, none: 40.00 and 40.00; (c) step 0.00, none: **2.00 at signup and 2.00 on renewal**; (d) step 0.00 with a step-variation price of 0.00 typed in: 0.00 and 0.00. The step price column is `float` (a zero comes back as "0", which PHP treats as unset); the step-variation price column is `decimal(10,2)` (a zero comes back as "0.00", which PHP treats as set), so the workaround in (d) works only because of that type difference.
- **Covers:** C27; `offers_cycle_variations_price`; §2.5 "variation prices".

### PAR-OFF-032 Dynamic item price lookup
- **Given** a step of product type "dynamic item". **When** the item is chosen. **Then** the price is the first that exists of: offer price for that item variation, the variation's price, the offer price for that item, the item's price; otherwise the step price.
- **Old:** `update_offer_cycle_price` 376 to 391.
- **New:** a price lookup by product, variant, offer and market, with the price used recorded on the quote (§2.2 step 4).
- **Verdict:** intended change: the same outcome, with the price's source shown.
- **Covers:** C27, C32.

### PAR-OFF-033 Discount order and the percentage basis switch
- **Given** an order discount 10%, a quantity discount 5%, a discount code 20%, on a 100.00 line. **When** the charge is priced (a) with the step's "percentages on the original total" switch off; (b) on.
- **Old:** fixed order: promotional, order, dunning, quantity, discount code (`format_discounts` 7485 to 7600). (a) each percentage is taken from what is left after the ones before it: 10.00, 4.50, 17.10. (b) each from the original 100.00: 10.00, 5.00, 20.00. Each amount is rounded to cents as it is taken.
- **New:** the merchant's order, default the old one; the basis switch kept (§2.2 step 2).
- **Verdict:** match.
- **Run 2026-12-07 on a running copy** (`par_pricing_g45a.py`, compared with a model of `format_discounts`): line 120.00 (3 × 40.00), promotional 5.00 per unit, quantity 10%, code 10%: basis off 15.00 + 12.00 + 10.80 = 37.80; basis on 15.00 + 12.00 + 12.00 = 39.00. The promotional amount did not lower the base in either.
- **Covers:** C29; `discount_calculation_total`.

### PAR-OFF-034 Promotional discount against the price floor
- **Given** a step with price floor 20.00, a promotional profile taking 15.00 off charge 1, a 100.00 line, and a 70% discount code. **When** charge 1 is priced.
- **Old:** the promotional amount is taken whole, without checking the floor (7485 to 7493); later discounts are then limited by what room is left. A promotional amount larger than the room pushes the price under the floor, and the final check only stops the discount exceeding the whole line (7612). The promotional amount also never lowers the base that later percentages are taken from.
- **New:** the floor applies to the total of all discounts (§2.2).
- **Verdict:** intended change (fixes DEF-022).
- **Run 2026-12-07 on a running copy** (`par_pricing_g45a.py`, compared with a model of `format_discounts`): floor 38.00 per unit (114.00 for 3): the promotional 15.00 was taken whole and the charge was 105.00, below the floor (DEF-022); floor 20.00 per unit: quantity discount cut from 60.00 to 45.00 and the code skipped, ending exactly on the floor (60.00).
- **Covers:** C29; `offer_cycle_price_minimum`.

### PAR-OFF-035 Price floor with quantity, and a staff price edit
- **Given** a floor of 20.00 per unit, quantity 3. **When** (a) discounts are applied; (b) staff edit the charge's price to 30.00.
- **Old:** (a) the floor is the per-unit floor times quantity, 60.00 (7470), and each discount is cut to fit. (b) the edited price is compared with the per-unit floor without quantity (`controllers/Transaction.php` 2032), so 30.00 is accepted for three units against a 60.00 floor.
- **New:** one floor rule applied to every price, including staff overrides.
- **Verdict:** intended change (fixes DEF-023).
- **Run 2026-12-07 on a running copy** (`par_pricing_g45a.py`, `par_pricing_h1.py`): (a) floor 20.00 per unit × 3 cut the discounts to end exactly on 60.00; (b) a staff edit to 30.00 against a floor of 12.00 per unit × 3 (36.00) was accepted; an edit to 10.00 was refused quoting the per-unit 12.00 (DEF-023).
- **Covers:** C28, C29; `offer_cycle_price_minimum`.

### PAR-OFF-036 Discount code across charges: one charge, recurring, final
- **Given** a discount code with steps: 50% on charge 1, 10% on charge 2. **When** charges 1 to 4 run (a) on a one-time code; (b) on a recurring code; (c) on a recurring code whose last step is final.
- **Old:** the code's step is the highest at or below the charge number (7266 to 7269). It applies when its step number equals the charge number, or when the code is recurring and that step is not final. So (a) 50%, 10%, then nothing; (b) 50%, 10%, 10%, 10%; (c) as (a). The same "last step repeats unless final" pattern as offer steps.
- **New:** discount rules with a scope of charges (§2.8 "Discounts").
- **Verdict:** match; requirements state the scope instead of the repeat rule.
- **Covers:** C29; `discount_id` (subscription record).

### PAR-OFF-037 Cart-level flat discount code across offers
- **Given** a 10.00 cart-level flat code on an order with three offers. **When** charge 1 is priced.
- **Old:** split evenly, 3.333 each, by the count of offers with a price (`count_discount_offers`; offers priced 0.00 are left out, 7457 to 7461), except on four named hosts where it is weighted by line value (`format_discounts` 7569 to 7572). The even split has no remainder rule: each line rounds to 3.33, so 0.01 of the discount is lost. On renewals only the renewing line counts (3955).
- **New:** one allocation rule for any amount spread across lines (largest remainder) (§2.7).
- **Verdict:** intended change (fixes DEF-011, which now includes the lost cent).
- **Covers:** C29; §2.7 "cart-level flat discount across offers".

### PAR-OFF-038 Quantity discount on a multi-step offer
- **Given** a quantity discount set on step 1 and on step 2, quantity 3. **When** charges on step 1 and step 2 run.
- **Old:** the quantity discount is looked up for the charge's step **and** step number 1 (`check_offer_quantity_discount`, 5914), so it applies only to charges on step 1; a quantity discount on step 2 or later never applies. The quantity counted is the line's, or the cart's for that offer unless a company setting says otherwise (7281). Switched off by a signup price override (030).
- **New:** discount rules scoped to a phase (§2.8).
- **Verdict:** intended change (fixes DEF-024). *To confirm:* the live schema has no step number on the quantity discount table (the migration that creates it has none).
- **Run 2026-12-07 on a running copy** (`par_off_038.py`): the seeded quantity discount attached to steps 1 and 2, quantity 3: signup (step 1) discounted, renewal (step 2) $45.00 with no discount. Quantity discount profiles have no recurring setting; the lookup requires step 1 (`check_offer_quantity_discount` 5912-5918). Also seen: the signup discount was $60.00 on $60.00 for a profile named "Buy 2 Get 1 Free" (flat 20.00). Explained from code 2026-12-07: a flat quantity discount is multiplied by the quantity (`format_discounts` 7537), so $20 × 3 units; whether merchants mean per unit or per line is open (`docs/parity/pricing-inputs.md` N1).
- **Covers:** C30; `quantity_discount_id`.

### PAR-OFF-039 Dunning discount, and "sticky"
- **Given** a dunning profile with 20% off retry 2, "sticky" on. **When** (a) a renewal declines and retry 2 succeeds; (b) the following renewals; (c) a declined signup is retried.
- **Old:** (a) the retry gets 20% off; dunning discounts are always percentages and only apply to renewals (7300). (b) with sticky on, the next charge carries the same discount (`schedule_transaction` 5671; `calculate_discount` 7249). That charge then records the dunning discount itself, so when it succeeds the condition holds again and the discount carries on to every later charge, not just one. *To confirm.* (c) no dunning discount on charge 1.
- **New:** doc 14 §2.5 says the sticky discount "carries into the next step's charge"; Proposal v1 does not say for how long.
- **Verdict:** design gap. **Fix:** the dunning profile states how many charges a recovery discount lasts (one, N, or for good); the quote shows its source.
- **Run 2026-12-07 on a running copy:** with sticky on, 20% off was applied to the retry ($12.00) and to every later charge ($8.00, $4.00, $16.00); with sticky off, only the retry (`par_off_039.py`). Sticky lasts indefinitely.
- **Covers:** C34; §2.5 "dunning discount".

### PAR-OFF-040 Order discount (every subscription on the order)
- **Given** a 15% discount set on the order. **Then** every charge of every subscription on that order takes 15% off, second in the fixed order, within the floor.
- **Old:** stored on the order (`orders.order_discount`, set by the order update, `Sublyticsbilling.php` 482), read for each subscription's charges (`calculate_discount` 7259 to 7263; `format_discounts` 7495 to 7511). Corrected 2026-12-07: earlier rows called it subscription-level. The charge record does not store the order-discount part (DEF-079).
- **New:** a discount rule scoped to one subscription, audited (§2.8).
- **Verdict:** design gap: the old scope is the whole order. **Fix:** a discount rule states its scope (one subscription, every subscription on an order, or a customer); migrated order discounts keep the order scope.
- **Run 2026-12-07 on a running copy** (`par_pricing_g45b.py`): 10% on the order with a 20% dunning discount and a recurring 10% code, quantity 3: the retry of charge 2 (line 45.00) took 15.84 (4.50 + 8.10 + 3.24) with the basis off and 18.00 with it on; charge 3 (line 30.00) 5.70, and 10.56 with sticky dunning; with a floor of 12.00 per unit the retry took 9.00 (dunning cut to 4.50, code skipped). All totals match a model of `format_discounts`; `order_discount_total` was empty on every charge.
- **Covers:** C29.

### PAR-OFF-041 Renewal shipping: step shipping, profile, quantity
- **Given** step shipping 5.00, quantity 2, on a campaign with a shipping profile. **When** a renewal is created (a) with the campaign's "recurring" shipping flag on; (b) off; (c) for a reward, gift card or "other" product type.
- **Old:** (a) step shipping times quantity, 10.00, plus the profile's price (`_campaign_shipping` 3393 to 3437). (b) the function returns before multiplying (3405 to 3407), so the renewal carries 5.00 although the signup charged 10.00 (2544). (c) the function returns at once (3396), so the same applies. *To confirm* (b) and (c) on a running copy.
- **New:** shipping rates, one table of rules (§2.8); doc 14 §6 question 4.
- **Verdict:** intended change (fixes DEF-025).
- **Run 2026-12-07 on a running copy:** quantity 2, step shipping 5.00: flag on, renewal 10.00; flag off, signup 10.00 and renewal 5.00; flag on with product type 3, renewal 5.00 (`par_off_041.py`).
- **Covers:** C2; `offer_cycle_shipping_price`; §2.6 "shipping on renewals".

### PAR-OFF-042 Shipping profile thresholds on renewals
- **Given** a profile with free shipping over 50.00. **When** a renewal is priced.
- **Old:** the threshold is checked against the line after discounts worked out as for charge 1 (`calculate_discount(..., 1, ...)`, 3415), including the charge-1-only promotional discount, whatever the charge number.
- **New:** shipping rates evaluated on the charge's own quote (§2.8).
- **Verdict:** intended change (fixes DEF-010, now read from code).
- **Run 2026-12-07 on a running copy** (`par_pricing_g6.py`): free from 45.00, otherwise 10.00, steps 50.00: renewal after a charge-1 promotional 10.00 paid 10.00; after a 100% one-time code, 10.00; a retry discounted to 40.00 by dunning shipped free (DEF-010 both ways).
- **Covers:** §2.6 "shipping profile thresholds".

### PAR-OFF-043 Shipping-only discount code
- **Given** a shipping-only discount code. **When** a charge with shipping is priced.
- **Old:** it never touches the product price (7565). A percentage applies to the step's shipping, or, when cart-level, to the profile part; a flat amount is multiplied by quantity, or split across offers when cart-level; it never exceeds the shipping it applies to (`format_discount_shipping` 7637 onward).
- **New:** a discount rule scoped to shipping.
- **Verdict:** intended change (fixes DEF-080): the new rule applies to the shipping charged, whatever its source. Changed from "match" 2026-12-07 after the run.
- **Run 2026-12-07 on a running copy** (`par_pricing_g6.py`): with profile shipping 10.00 and no step shipping, an offer-level flat 10.00 shipping code took nothing off (charge 1 and renewal 10.00); the cart-level one took the whole 10.00.
- **Covers:** C29.

### PAR-OFF-044 When price, tax and customer balance are worked out
- **Given** a renewal scheduled on 1 March, run on 1 April; the price, a discount and the tax rate change in between. **Then** the old system charges the 1 March price and discounts with the 1 April tax, then applies customer balance.
- **Old:** price and discounts are fixed when the charge is created (`_transaction_id`); `process` recalculates tax and then applies flagged customer balance when the charge runs (`process`, first lines: `recalculate_transaction_tax`, `auto_apply_transaction_reward`).
- **New:** one timing for the whole quote, at charge time (§2.2).
- **Verdict:** intended change.
- **Covers:** §2.7 "tax timing", "customer balance timing".

### PAR-OFF-045 Staff edit a scheduled charge's price
- **Given** a waiting retry that carries a dunning discount. **When** staff edit its price.
- **Old:** discounts are worked out again (`controllers/Transaction.php` 2038 to 2060), but the call passes `transaction_attempt = 1` as an assignment, so it is treated as a success and the dunning discount is dropped. The floor check ignores quantity (035).
- **New:** a staff price is an audited override on that charge; the quote shows every discount kept or dropped.
- **Verdict:** intended change (fixes DEF-026).
- **Covers:** C28.

### PAR-OFF-046 Gift card spread across a charge's lines
- **Given** a 25.00 gift card on an order of three charges. **When** it is applied.
- **Old:** each charge takes a share in proportion to its total, rounded to cents, with the rounding difference put on the last charge (`apply_gift_cards` 6912 to 6995). Doc 14 §2.7 cites `gift_claim` for this; `gift_claim` only checks whether the card came from an order.
- **New:** one allocation rule (largest remainder) for every spread amount (§2.7).
- **Verdict:** intended change (the remainder goes by rule, not to the last line).
- **Covers:** C31; §2.7 "gift card balance across lines".

### PAR-OFF-047 Offer set to "no discounts"
- **Given** an offer with "no discount can be applied on this offer" set. **When** (a) a customer enters a discount code; (b) the subscription has an order discount, a quantity discount, a promotional profile or a dunning discount.
- **Old:** (a) refused, "No discounts allowed on offer id" (`valid_discount_code` 5952 to 5956). (b) all still apply: `offer_discount_exclude` is read nowhere else, and `calculate_discount` and `format_discounts` never check it. The field help says no discount can be applied (`Fields.php` 17607).
- **New:** "the price floor and offer exclusion apply" (§2.2 step 2), meaning every discount source.
- **Verdict:** intended change (fixes DEF-027). Requirements state which discount sources an exclusion covers.
- **Run 2026-12-07 on a running copy** (`par_pricing_g45a.py`, compared with a model of `format_discounts`): with "no discounts" on, the promotional 15.00 and quantity 60.00 discounts still applied (DEF-027); posting a code refused the whole order (`offer_discount_not_allowed`, "No discounts allowed on offer id 20") rather than ignoring the code; the refused order still left a new customer record.
- **Covers:** C29; `offer_discount_exclude`.

## Batch 4: customer actions

| ID | Scenario | Verdict | Confidence |
|---|---|---|---|
| PAR-OFF-048 | Customer skips a charge | intended change (default to settle) | read from code |
| PAR-OFF-049 | Skipping the final charge | match (to state) | read from code |
| PAR-OFF-050 | Pause: what happens to charges that come due | intended change | read from code |
| PAR-OFF-051 | Unpause, and an offer that no longer allows pause | intended change | read from code |
| PAR-OFF-052 | Swap offer, and a target without that step number | intended change (default to settle) | read from code |
| PAR-OFF-053 | Swap item and change quantity | intended change | confirmed on a running copy (delayed capture not tested) |
| PAR-OFF-054 | Expiry and its reminder | intended change | read from code |
| PAR-OFF-055 | Add a free shipment | match | confirmed on a running copy |
| PAR-OFF-056 | One per customer, within a period | match (identity to state) | read from code |
| PAR-OFF-057 | One per card | **design gap** | read from code |
| PAR-OFF-058 | Offer usable on every campaign | match | read from code |
| PAR-OFF-059 | Customer or staff cancels | **design gap** | confirmed on a running copy |

### PAR-OFF-048 Customer skips a charge
- **Given** a six-step plan; the customer skips charge 3. **When** the skip is made and charge 4 is created.
- **Old:** a skip is allowed only when the step is marked skippable, the charge has a date (not waiting for a delivery), it is for a product or item, and it is not already skipped or cancelled (`MY_Form_validation::transaction_can_skip` 4445 to 4467). The skip is passed to the scheduler as a success (`Sublyticsbilling::skip` 4899 to 4949), and skipped charges count with completed ones when the next charge number is worked out (`Transaction_m::transaction_load_last_complete_or_skip` 1410), so **a skip uses up a step**: the plan still ends after six charges, five of them paid. The next date counts from the skipped charge's date, or from today when that date has passed or the charge had no date. Answers doc 14 §9 item 3.
- **New:** doc 14 §6 question 6 proposes a merchant setting, default "does not use one up", which is the opposite of today.
- **Verdict:** intended change, with the default to settle: either the default becomes "uses one up" (today's outcome), or migrated offers are set to it explicitly.
- **Covers:** C18; `offer_cycle_skippable`; §2.5 "skip".

### PAR-OFF-049 Skipping the final charge
- **Given** step 6 is final; the customer skips charge 6. **Then** the subscription is marked complete with no payment.
- **Old:** the skip is passed to the scheduler as a success, and a successful final charge completes the subscription (`schedule_transaction` 5414).
- **New:** §2.5 order: skip, then phase end; the same outcome if the skip uses up the charge.
- **Verdict:** match; requirements state it, including the "plan completed" event (batch 6).
- **Covers:** C5, C18.

### PAR-OFF-050 Pause: what happens to charges that come due
- **Given** a paused subscription on step 2 of a six-step plan, with step 6 final. **When** (a) renewals come due during the pause; (b) a declined renewal's retry comes due; (c) the pause lasts past step 6.
- **Old:** pausing only sets the status and the pause date (`pause_order_offer` 9359 to 9400); there is no resume date. The `pause` batch job skips every renewal of a paused subscription that comes due (`controllers/Batch.php` 278 to 343; `Transaction_m::get_scheduled_pause` 721 to 735), calling skip directly, so the step's "skippable" setting is not checked. (a) each skip uses up a step (048), so the customer moves through the plan's prices while paused. (b) the query does not exclude retries, so a waiting retry is skipped as a success: the decline is forgiven and the step used up. (c) the final charge is skipped as a success and the subscription completes while paused (049). "Days before charge" notices are not sent while paused (doc 14 §2.7). Answers doc 14 §9 item 8.
- **New:** pause is a state with an optional resume date that does not consume phase charges unless the merchant's skip rule says so (§2.7).
- **Verdict:** intended change (fixes DEF-028).
- **Covers:** C19; `offer_pause`; §2.7 "pause"; `status_type_id`, `date_pause` (subscription record).

### PAR-OFF-051 Unpause, and an offer that no longer allows pause
- **Given** a paused subscription. **When** (a) it is unpaused; (b) the merchant has since turned "allow pause" off on the offer, and staff or the customer try to unpause.
- **Old:** (a) status back to active and the unpause date set; nothing is rescheduled, so the next waiting charge (already moved on by the skips) is the next charge (`unpause_order_offer` 9402 to 9443). (b) refused: unpause requires the offer to still allow pause (`MY_Form_validation` 4011), so the subscription stays paused.
- **New:** resume is a subscription action; the offer's policy decides who may pause, not whether a paused subscription may resume.
- **Verdict:** intended change (fixes DEF-029).
- **Covers:** C19; §2.7 "unpause"; `date_unpause` (subscription record).

### PAR-OFF-052 Swap offer, and a target without that step number
- **Given** the waiting charge is on step 3. **When** the customer swaps to (a) an offer with a step 3; (b) an offer with two steps; (c) while the waiting charge is a retry with a dunning discount.
- **Old:** the new offer's step with the **same step number** is looked up (`swap_order_offer` 9533). (a) the waiting charge is cancelled and a new one created from that step on the same date and charge number, and the subscription's price is set to the new step's price (9570). (b) refused, "Unable to swap offer" (9592); there is no fallback. Answers doc 14 §9 item 2. Also refused when one step is a dynamic item and the other is not. (c) discounts are worked out again as if the last charge succeeded, so the retry's dunning discount is dropped.
- **New:** doc 14 §6 question 7 proposes "start at its last phase"; today the swap is refused.
- **Verdict:** intended change, with the default to settle. Relates to DEF-030 for (c).
- **Covers:** C21; §2.5 "swap offer", "swap to an offer without that step number"; `offer_id`, `order_offer_price` (subscription record).

### PAR-OFF-053 Swap item and change quantity
- **Given** a waiting renewal. **When** the customer (a) swaps the item; (b) changes the quantity.
- **Old:** both cancel the waiting charge and create a new one on the same date, with discounts worked out again as a success (so a retry's dunning discount is dropped, as in 052) (`swap_order_offer_item` 9601 to 9670; `change_order_offer_quantity` 9850 to 9900). A quantity change always creates a sale (9882), while swaps keep an authorisation when the merchant captures renewals later (9557, 9644). *To confirm* the effect on merchants using delayed capture.
- **New:** subscription changes reprice the waiting charge through the same quote (§2.2).
- **Verdict:** intended change (fixes DEF-030 and DEF-031).
- **Run 2026-12-07 on a running copy:** quantity 1→2 cancelled the waiting charge and created a $30.00 sale on the same date; a swap from item 1 to item 3 did the same, priced from item 3. Swaps are refused unless the waiting charge's step has product type 5 (`MY_Form_validation::order_offer_can_swap_item` 3738) (`par_off_053.py`).
- **Covers:** C21; `order_offer_quantity`, `item_id` (subscription record).

### PAR-OFF-054 Expiry and its reminder
- **Given** an offer with a 12-month expiry rule. **When** (a) the first charge succeeds; (b) renewals succeed; (c) 14 days before the date; (d) the date arrives; (e) the subscription is complete or paused by then; (f) it is reactivated.
- **Old:** (a) the expiry date is set from today when the subscription first becomes active (`process` 5081 to 5089). (b) renewals do not move it: it is a fixed term. (c) the reminder goes 14 days before, to active subscriptions only (`Responder_m::get_scheduled_expire` 505 to 509). (d) the `expire` job expires every subscription whose date is before the day after tomorrow, so up to two days early (`Order_offer_m::get_scheduled_expired` 550); waiting charges are cancelled, the expiry notice and postback sent (`expire_order_offer` 9445 to 9490). (e) only cancelled and already expired ones are left out, so complete and paused subscriptions are switched to expired too. (f) the date is reset only if it has passed or staff ask (9242 to 9249).
- **New:** expiry policy with a date rule; reminder as a notice rule (§3.1).
- **Verdict:** intended change (fixes DEF-032 and DEF-033). Requirements state that expiry is a fixed term from the first successful charge.
- **Covers:** C22; `expired_timeframe_id`; §2.5 and §2.7 "expiry"; `date_expiration`, `date_reactivate` (subscription record).

### PAR-OFF-055 Add a free shipment
- **Given** an offer that allows adding a shipment. **When** staff or the customer add one.
- **Old:** staff or the customer add one free shipment to the latest successful charge; refused when the offer does not allow it (`MY_Form_validation` 4099; `controllers/Order_offer.php` 1921; `RewardUtil::add_order_offer_shipments`). A "reschedule" option moves later dates; *to confirm* exactly which.
- **New:** customer action policy (§2 Policies).
- **Verdict:** match.
- **Run 2026-12-07 on a running copy:** refused when the offer does not allow it; with "reschedule", the new free shipment is dated one cycle after the last shipment (the same day as the next charge) and no charge or other shipment moves; without it, the shipment is dated today (`par_off_055.py`).
- **Covers:** C23; `offer_add_shipment`.

### PAR-OFF-056 One per customer, within a period
- **Given** an offer limited to one per customer, optionally within N hours. **When** the same customer orders it again.
- **Old:** refused when the same customer record has an earlier subscription to that offer, and, with a period, only when that subscription's order date is within the last N hours (`Sublyticsbilling.php` 3319; `Order_m::one_per_customer_order_offer` 682). The order date is rewritten when a subscription becomes active (5089), so the window counts from activation. Test cards bypass the rule. A new customer record (another email) is a new customer.
- **New:** eligibility policy (§2 Policies); silent on what identifies "the same customer".
- **Verdict:** match; requirements state the identity used (customer record today).
- **Covers:** C25; `offer_one_per_customer`, `offer_one_per_customer_period`; `date_ordered` (subscription record).

### PAR-OFF-057 One per card
- **Given** an offer limited to one per card. **When** the same card is used again (a) as the same saved card; (b) entered again and saved under a new token; (c) through a wallet (Apple Pay, Google Pay).
- **Old:** compared by the saved card's vault token (`valid_one_per_card` 6153 to 6165). (a) refused. (b) allowed if the vault issued a new token. (c) not checked: wallet keys are skipped. Test cards bypass.
- **New:** eligibility policy (§2 Policies). One per card needs a card fingerprint that stays the same across tokens and wallets, which only the payment provider can give.
- **Verdict:** design gap. **Fix:** eligibility by card uses the payment provider's card fingerprint; raise with the Vrio Vault team (doc 03) whether Vault returns one, including for wallets.
- **Covers:** C25; `offer_one_per_card`.

### PAR-OFF-058 Offer usable on every campaign
- **Given** an offer marked usable on every campaign. **When** it is ordered on a campaign that does not list it.
- **Old:** it can be ordered on any campaign; other offers only on campaigns that list them, with upsells allowed through their parent (`MY_Form_validation` 1227 to 1235; `Campaign_m` 324, 354).
- **New:** sales channels list offers; "all channels" is a channel setting (§3.1).
- **Verdict:** match.
- **Covers:** C26; `offer_global`, `campaign_id`.

### PAR-OFF-059 Customer or staff cancels
- **Given** an active subscription. **When** the customer or staff cancel it.
- **Old:** immediate: waiting charges and their shipments are cancelled, status set to cancelled with the reason and who did it, the cancel notice, postback and event sent, and open attempts at an outside dunning service cancelled (`cancel_order_offer` 8947 to 9024). One gateway gets an extra step (9000 to 9004, gateway 18; *to confirm*). There is no "cancel at the end of the paid period".
- **New:** doc 14's capability catalogue has no cancel capability, though the subscription record holds the cancel reason, date and user; Proposal v1 is silent on it.
- **Verdict:** design gap. **Fix:** add C41 "Cancel (customer or staff), immediate, with reason" to the catalogue and requirements. Cancel at period end is a competitor addition, listed separately.
- **Run 2026-12-07 on a running copy:** cancel was immediate, the waiting charge was cancelled and nothing was billed; the control order was billed by the same run (`par_off_059.py`).
- **Covers:** C41; `cancel_type_id`, `cancel_type`, `cancel_by`, `date_cancel` (subscription record).

## Batch 5: fulfilment and returns

| ID | Scenario | Verdict | Confidence |
|---|---|---|---|
| PAR-OFF-060 | When shipments are created, and for which product types | intended change | read from code |
| PAR-OFF-061 | Prepaid: several shipments per charge | intended change | partly run (two fulfilment connections not tested) |
| PAR-OFF-062 | Fulfilment delay and the first-shipment cutoff | intended change | confirmed on a running copy |
| PAR-OFF-063 | Fulfilment quantity, and "initial shipment only" | match (wording to state) | read from code |
| PAR-OFF-064 | Which item ships: signup override, route item, retry | match | read from code |
| PAR-OFF-065 | Customer skips a shipment | match | read from code |
| PAR-OFF-066 | What the trial flag does: returns during and after a trial | intended change (moves to returns) | read from code |
| PAR-OFF-067 | Return profile: authorised returns, window, refund or cancel | intended change | read from code |
| PAR-OFF-068 | Product types | match | read from code |

### PAR-OFF-060 When shipments are created, and for which product types
- **Given** a charge for a shippable step. **When** it succeeds (a) as a sale; (b) as an authorisation on a merchant who captures later; (c) for a reward, gift card or "other" step; (d) on a gift subscription with a gift date; (e) on Vrio, for a product whose items include one marked not shippable.
- **Old:** shipments are scheduled after a successful sale or capture, and after an authorisation when the merchant captures automatically (`set_shipment_types` 7930 to 7938, used at 5222), so with automatic capture the goods are scheduled before the money is captured. On Vrio checkout, with no delay and post-purchase upsells, the first shipment waits 5 minutes for upsells to join it (8172). (c) no shipment: only product, item and dynamic item ship (`CartUtil.php` 270, 375; `_campaign_shipping` 3396). (d) no shipment while the gift date is set (8067). (e) items are grouped by fulfilment connection, and if any item in a group is not shippable the **whole group** is dropped (`get_cycle_connection_items` 8018 to 8026), so the shippable items in it do not ship either.
- **New:** fulfilment plan per phase (§2 Fulfilment plan); shipping is decided per product.
- **Verdict:** intended change (fixes DEF-034). Requirements state when goods are released relative to capture.
- **Covers:** C32; `offer_cycle_product_type_id`.

### PAR-OFF-061 Prepaid: several shipments per charge
- **Given** a step with three shipments per charge, 30 days apart (or by a shipping date rule), quantity 2. **When** the charge succeeds.
- **Old:** three shipments are created (`schedule` 8050 to 8213): the first on the charge date (or the cutoff date, 062), the others 30 days apart or by the shipping date rule using the subscription's billing day (`set_next_date_schedule` 8035 to 8045). Each shipment's quantity is the item's quantity times the subscription's quantity. The signup's override item ships on the first shipment only (8137). The next date is advanced inside the loop over fulfilment-connection groups (8151), so when one step's items go to two fulfilment connections, the second group's later shipments are pushed one extra interval each time. *To confirm.*
- **New:** fulfilment plan: shipments per charge and their schedule (§2).
- **Verdict:** intended change (fixes DEF-035).
- **Run 2026-12-07 on a running copy:** count 3, interval 30: three shipments dated 7 Dec, 6 Jan and 5 Feb, while the next charge stayed a month out (7 Jan) under the offer's monthly charge rule; the charge schedule does not follow the prepaid count (`par_off_061.py`).
- **Covers:** C16; `offer_cycle_multiple_shipments`, `offer_cycle_multiple_shipments_count`, `offer_cycle_multiple_shipments_interval`, `shipping_timeframe_id`.

### PAR-OFF-062 Fulfilment delay and the first-shipment cutoff
- **Given** a fulfilment delay date rule (for example "the 1st of next month"), optionally "not on the initial shipment", and a cutoff on a monthly box. **When** charge 1 and later charges succeed, and when a retry recovers.
- **Old:** each shipment's date is moved by the delay rule (8155 to 8166); with "not on the initial shipment", the first shipment of charge 1 is not delayed. On charge 1, a signup after the cutoff moves the first shipment to the next shipping date (8094 to 8106). A recovered retry schedules its shipments from the original attempt's date when a delay rule exists (8109). A delay in hours is stored on each shipment (8144); *to confirm* where it is applied.
- **New:** fulfilment plan delay; schedule cutoff (§2).
- **Verdict:** intended change (fixes DEF-081). Changed from "match" 2026-12-07 after the run.
- **Run 2026-12-07 on a running copy** (`par_off_062.py`, `par_off_062b.py`; app date 2026-12-07; charge rule "1st of next month"): first shipment with nothing set: today; delay 48 hours: today + 2 days (the hours are added when the shipment is stored, `_shipment_id` 7869, which settles the "to confirm"); delay rule "15th of next month": 2027-01-15; "not on the initial shipment" with rule "1st of next month": **2026-12-01**, before the order; with rule "15th of next month": **2026-12-15**, still delayed (DEF-081); cutoff passed with "next" on: 2027-01-01; with "next" off: today. Recovered retry: without a delay rule its shipment is dated from the retry (2026-12-08); with rule "15th of next month", from the original attempt's date (2027-01-15); the declined attempt keeps a shipment with status 7 "Declined". On hosts `local`, `shakerspoon`, `demo`, `staging` a "test rule" holds a renewal until the previous charge's last scheduled shipment (`MY_Form_validation::transaction_can_process` 4776-4789); production tenants other than `shakerspoon` do not have it.
- **Covers:** C15, C17; `fulfillment_delay`, `fulfillment_delay_timeframe_id`, `fulfillment_delay_timeframe_disable`.

### PAR-OFF-063 Fulfilment quantity, and "initial shipment only"
- **Given** a fulfilment quantity of 3 on a prepaid step of three shipments, quantity 2, with "initial shipment only" set. **When** charges 1 and 2 ship.
- **Old:** the fulfilment quantity replaces each item's quantity in the shipment, still multiplied by the subscription's quantity (`get_cycle_connection_items` 8008 to 8014; `Shipment_m::get_item` 1667 to 1669). "Initial shipment only" drops the override from the second shipment of a charge onward, so it applies again to the first shipment of every charge, not only to the first shipment of the subscription.
- **New:** fulfilment plan quantity rules (§2).
- **Verdict:** match; requirements state that "initial" means the first shipment of each charge.
- **Covers:** C17; `fulfillment_quantity`, `fulfillment_quantity_initial_only`.

### PAR-OFF-064 Which item ships: signup override, route item, retry
- **Given** an item step. **When** (a) the signup chose another first item; (b) the item has a route item; (c) a retry recovers after the customer swapped items.
- **Old:** on charge 1, (a) the signup's override item ships, or (b) the item's route item (`get_cycle_connection_items` 7984 to 7993). (c) a retry ships the item from the previous attempt's shipment (7996 to 8001). Products ship their bundle of items (7976 to 7977).
- **New:** phase products and fulfilment plan; the item shipped is recorded on the charge.
- **Verdict:** match.
- **Covers:** C32; `item_id`, `product_id`.

### PAR-OFF-065 Customer skips a shipment
- **Given** (a) a one-shipment step with its charge still waiting; (b) a prepaid step of three shipments, the second skipped.
- **Old:** refused once the shipment is posted, fetched, completed or already skipped (`shipment_skip` 8566 to 8570), and when the step does not allow shipment skips (`MY_Form_validation` 6066). (a) the charge is skipped (048). (b) the shipment is marked skipped and the later shipments of that charge are recreated one slot later, so the customer still receives three; the next charge's date and its shipments move later by the same amount (`reschedule_prepaid_shipment` 8214 to 8329, charge moved at 8309 to 8323).
- **New:** fulfilment plan: skippable shipment (§2; §8 test 5).
- **Verdict:** match.
- **Covers:** C18; `offer_cycle_shipment_skippable`; §2.5 "skip a shipment on a prepaid step".

### PAR-OFF-066 What the trial flag does: returns during and after a trial
- **Given** step 1 flagged trial, with a return profile. **When** the trial package is returned (a) before the first full-price charge, with the profile set to "cancel on trial return"; (b) after that charge.
- **Old:** (a) the subscription is cancelled, with no refund (`Ship::process_return` 825 to 852). (b) the return rules apply to the first full-price charge (the end-of-trial charge) instead of the trial charge (855). This is the flag's only effect; it closes the open part of PAR-OFF-014.
- **New:** doc 14 gives "trial" a billing meaning (§2.1); the real behaviour belongs to the return policy.
- **Verdict:** intended change: requirements state the trial-return rule on the return policy, and a trial is otherwise an ordinary phase.
- **Covers:** C7, C35; `offer_cycle_trial`.

### PAR-OFF-067 Return profile: authorised returns, window, refund or cancel
- **Given** a return profile on the step. **When** a package comes back (a) with an authorised return (RMA) inside its window; (b) after the window; (c) without an RMA; (d) partly.
- **Old:** each case has its own action: refund a percentage of the charge and cancel, or cancel only (`process_return` 862 onward; the refund call cancels the subscription, `refund` 10113). The refund is the percentage of the charge, limited by what is left on it and by what was already refunded on the subscription (`calculate_refund` 1220 onward). (d) a partial return refunds nothing and cancels the subscription, with the note "already refunded bypassing return profile refund policy" even when nothing was refunded (875, 888 to 893).
- **New:** return policy on the phase or product (§3.2).
- **Verdict:** intended change (fixes DEF-036). Requirements state the partial-return rule.
- **Covers:** C35; `return_profile_id`.

### PAR-OFF-068 Product types
- **Given** a step of each product type. **When** it is charged.
- **Old:** product (a bundle of items), item ("Custom" on Vrio screens), dynamic item ("Shared" on Vrio screens; `config/Options.php` 2212 to 2214), reward, gift card, other. Only product, item and dynamic item ship (060). A successful gift card step issues one gift card per unit of quantity (5279 onward); with a company setting on, gift card steps and overridden prices take store discounts only (`discount_store_only` 7713 to 7725).
- **New:** products in the catalog: item, variant, bundle, digital good, gift card, reward (§2 Product).
- **Verdict:** match.
- **Covers:** C31, C32; `offer_cycle_product_type_id`.

## Batch 6: around a charge

| ID | Scenario | Verdict | Confidence |
|---|---|---|---|
| PAR-OFF-069 | Notices when a charge succeeds | match | read from code |
| PAR-OFF-070 | "Days before charge" notices | **design gap** | read from code |
| PAR-OFF-071 | The other offer and step notices | match | partly run (shipped precedence not tested) |
| PAR-OFF-072 | Postbacks | intended change | read from code |
| PAR-OFF-073 | Plan completed: notice and event | intended change | read from code |
| PAR-OFF-074 | Subscription events: which fire, and where | intended change | read from code |
| PAR-OFF-075 | Rewards to customer balance | match | confirmed on a running copy |
| PAR-OFF-076 | Gift card product issued | match | read from code |
| PAR-OFF-077 | Gift subscriptions and the claim | match | confirmed on a running copy (checkout claim not tested) |
| PAR-OFF-078 | Upsell lists and profiles | intended change | read from code |
| PAR-OFF-079 | Upsell priced from its parent | match | read from code |
| PAR-OFF-080 | Step completion status | match | read from code |

### PAR-OFF-069 Notices when a charge succeeds
- **Given** a step with a notice set to "after charge", a step charge notice, and an offer initial-charge notice. **When** (a) charge 1 succeeds; (b) charge 2 succeeds; (c) charge 1 is an authorisation.
- **Old:** on a successful sale or capture (`_process_result` 5313 to 5355): the step notice with trigger "after charge" is sent; the step charge notice is sent unless it is charge 1 and "skip on first charge" is set; on charge 1 the offer's initial-charge notice is sent, or, when the order claimed a gift, the claimed-gift notice to the recipient and the claimed-giftor notice to the giver. (a) up to three emails. (b) the two step notices. (c) none until capture. A campaign-level order notice exists but its code is commented out (5367 to 5370).
- **New:** notice rules on events, scoped to offer, phase, channel or account (§2.8).
- **Verdict:** match; requirements state which rules fire together.
- **Covers:** C36; `responder_id`, `responder_trigger_type_id`, `charge_responder_id`, `charge_responder_id_bypass`, `initial_charge_responder_id`, `claimed_gift_responder_id`, `claimed_giftor_responder_id`.

### PAR-OFF-070 "Days before charge" notices
- **Given** a step notice set to 5 days before the charge. **When** (a) the job runs every day; (b) the job misses the day that is exactly 5 days before; (c) the charge is created or moved inside the 5 days (a weekly plan with a 10-day notice, a recovered decline, a frequency change); (d) the subscription is paused; (e) "once per step" is set.
- **Old:** the job selects waiting first attempts on active subscriptions whose date is **exactly** N days away today (`Responder_m::get_scheduled` 453 onward: `DATEDIFF(date_scheduled, NOW()) = responder_trigger_days`), not already sent. (a) sent. (b) and (c) never sent. (d) not sent (active only). (e) sent only for the first renewal on that step.
- **New:** notice rules on events (§2.8); silent on catching up.
- **Verdict:** design gap. **Fix:** a "before charge" notice is sent on the first run on or after N days before the charge, and not at all once the charge has run; the rule is stated, because merchants may rely on it for renewal-notice obligations. Relates to DEF-037.
- **Covers:** C36; `responder_trigger_days`, `responder_once_per_cycle`; §2.7 "days before charge notices".

### PAR-OFF-071 The other offer and step notices
- **Given** each remaining notice setting. **When** its action happens.
- **Old:** each is sent from the action it names: refund, void, cancel, reactivate, pause, unpause, expired (`Sublyticsbilling.php`), expiry reminder (`controllers/Batch.php`), shipped and return (`Ship.php`), RMA, decline (only when the offer has no dunning, 5507; later declines use the dunning step's own notice), gift (`Sublyticsbilling.php`, `CartUtil.php`). For "shipped", the step's notice is used, otherwise the offer's, and the campaign's can be sent as well (`Ship.php` 686 to 708).
- **New:** notice rules on events (§2.8).
- **Verdict:** match. *To confirm* each notice's exact trigger and the campaign-offer-step precedence for every event; listed here so every field is accounted for.
- **Run 2026-12-07 on a running copy:** on offer 31, pause, unpause and cancel each queued the offer's configured notice (10, 11, 8) (`par_off_071.py`).
- **Covers:** C36; `refund_responder_id`, `void_responder_id`, `cancel_responder_id`, `reactivate_responder_id`, `pause_responder_id`, `unpause_responder_id`, `expired_responder_id`, `expired_reminder_responder_id`, `shipped_responder_id`, `rma_responder_id`, `return_responder_id`, `decline_responder_id`, `gift_responder_id`, `fulfillment_responder_id`, `delivered_responder_id`.

### PAR-OFF-072 Postbacks
- **Given** a success postback URL on the step and cancel, reactivate and expire URLs on the offer. **When** each event happens, and the merchant's endpoint is slow or down.
- **Old:** the URL is built by replacing placeholders, including the customer's name, billing and shipping address, phone, email and card last four, all in the query string (`transaction_postback` 13553 onward; `order_offer_postback` 13606 onward). Sent as POST, or GET when the URL contains "[GET]", with a 1-second timeout and no retry (`postback_request` 13475 to 13494); the full URL is written to the application log (13476). Dates are labelled "EST" whatever the server's or merchant's time zone. The success postback is sent inside charge processing.
- **New:** versioned webhooks on events, with a compatibility adapter for the old URL formats during migration (§3.1).
- **Verdict:** intended change (fixes DEF-038). Requirements state retries, signing and that personal data goes in the body, not the URL.
- **Covers:** C37; `transaction_postback_url`, `offer_cancel_postback_url`, `offer_reactivate_postback_url`, `offer_expire_postback_url`.

### PAR-OFF-073 Plan completed: notice and event
- **Given** a subscription reaching its final step. **When** its final charge succeeds.
- **Old:** status is set to complete with a note (`schedule_transaction` 5414 to 5422). No notice setting exists for completion, and no event fires: the old path stores none, and the newer event detection does not map "complete" (`Order_m::detect_order_offer_events` 2458 to 2470). Answers doc 14 §9 item 5.
- **New:** completion is an event with its own notice and webhook (§2.6).
- **Verdict:** intended change.
- **Covers:** C5, C36; §2.6 "plan completed (final)".

### PAR-OFF-074 Subscription events: which fire, and where
- **Given** a subscription paused, swapped, changed in quantity or frequency, activated, cancelled or expired. **When** it happens (a) on a host in the newer-events list, from a screen or the API; (b) on that host, from a batch job (expiry, the pause job, dunning cancels); (c) on any other host.
- **Old:** the older code stores one "order offer updated" event with a type (pause, swap, expired and so on) for most actions. Newer per-change events (paused, expired, swapped, quantity changed, frequency changed, activated) are detected when the subscription record is saved (`Order_m` 2445, 2458 to 2480), but only when `NEW_EVENTS` is on: 15 named hosts, and only when the request has a host name (`config/constants.php` 124). (a) both kinds fire. (b) only the older kind, because batch jobs have no host name. (c) only the older kind. The webhook sender handles both (`Webhookv2.php` 865).
- **New:** one versioned event per change, the same for every merchant and every entry point (§2.8).
- **Verdict:** intended change (fixes DEF-039).
- **Covers:** C37.

### PAR-OFF-075 Rewards to customer balance
- **Given** a step with a flat reward, a percentage reward, or both, with an expiry in days. **When** (a) its charge succeeds; (b) that charge is later refunded.
- **Old:** (a) a flat reward is added to the customer's balance with its expiry (5256 to 5270). A percentage reward is added from the order's other lines for the same charge number, excluding shipping and the reward line (`calculate_rewards` 6203 onward; `Order_m::get_reward_total` 2761 to 2769). (b) no reversal found: the balance "decrease" entries are for spending balance (`apply_reward`, `release_transaction_reward`), not for refunds. *To confirm.*
- **New:** reward rule on "charge succeeded", scoped to the phase (§3.2).
- **Verdict:** match; requirements state what a refund does to an earned reward. Relates to DEF-040.
- **Run 2026-12-07 on a running copy:** a flat $5.00 reward was added when charge 2 succeeded and was still there after charge 2 was fully refunded (`par_off_075.py`).
- **Covers:** C31; `offer_cycle_reward_type_id`, `offer_cycle_reward_flat_rate`, `offer_cycle_reward_percentage`, `offer_cycle_reward_expiration`.

### PAR-OFF-076 Gift card product issued
- **Given** a gift card step, quantity 2. **When** the charge succeeds.
- **Old:** two gift cards are created with the step's amount and expiry in days (5279 to 5307). Each code is three random digits, the current Unix time and three more random digits (5301), so codes issued in the same second differ only in six digits.
- **New:** a gift card is a product (§3.2).
- **Verdict:** match. Requirements state the code's strength. Relates to DEF-041.
- **Covers:** C31; `offer_cycle_gift_card_total`, `offer_cycle_gift_card_expiration`.

### PAR-OFF-077 Gift subscriptions and the claim
- **Given** a buyer orders a gift with a recipient and a gift date. **When** (a) the gift subscription's charge succeeds; (b) the recipient claims a one-time gift; (c) the recipient claims a recurring gift.
- **Old:** the gift details and date are stored on the subscription (`_order_offers` 2611 to 2621); "giftable" on the offer only controls whether the storefront offers gift options (`CartUtil.php` 361; `controllers/Util.php` 469), so the API accepts a gift on any offer. (a) the gift subscription does not ship while it has a gift date (8067). (b) claiming the gift card code adds the gift's shipments, free, to the recipient's active subscription and sends the claimed notices (`RewardUtil::claim_gift_card` 722 onward). (c) refused there ("has not be claimed separately"); a recurring gift is claimed through checkout with the code, which sends the claimed notices on charge 1 (069). *To confirm* the checkout claim end to end and when the gift date is cleared.
- **New:** gifting policy (§2 Policies).
- **Verdict:** match; requirements state that the giftable setting is enforced by the API (DEF-043).
- **Run 2026-12-07 on a running copy:** with giftable off, the API accepted and charged a gift order; the gift subscription created no shipment while its gift date was in the future; the control order shipped (`par_off_077.py`).
- **Covers:** C24; `offer_giftable`; `is_gift`, `gift_date`, `gift_email`, `gift_name` (subscription record).

### PAR-OFF-078 Upsell lists and profiles
- **Given** an offer with upsell lists and profiles before checkout, after purchase and on renewals. **When** (a) the storefront asks which upsells to show; (b) a caller adds an offer as an upsell that is not on any list; (c) a renewal runs.
- **Old:** (a) the lists and profiles are served to the storefront (`Upsell.php` 72). (b) accepted when the parent offer is on the order: the check against the lists is commented out (3301 to 3316). (c) nothing in the engine acts on renewal upsells; the list is only served.
- **New:** upsell rules referencing offers and prices; checkout flow steps (§3.1).
- **Verdict:** intended change: requirements state whether the lists are enforced (DEF-042).
- **Covers:** C33; `offer_upsell`, `upsell_profile_id`, `post_upsell_profile_id`, `recurring_upsell_profile_id`, `offers_upsells`, `offers_post_upsells`, `offers_recurring_upsells`; `order_offer_upsell` (subscription record).

### PAR-OFF-079 Upsell priced from its parent
- **Given** an upsell offer set to use its parent's price, with the same item as the parent's step 1. **When** it is shown, bought and renewed.
- **Old:** the price shown is the parent's per-unit price after the parent's quantity discount for the parent's quantity, only when such a tier exists (`controllers/Util.php` 400 to 416; the label uses a hard-coded "$"). At signup that price is not treated as an override, so quantity discounts and codes still apply (`_order_offers` 2532; `CartUtilv2.php` 1280 to 1290). Renewals use the upsell's own step price (029). Answers doc 14 §9 items 6 and 10.
- **New:** upsell rules referencing prices (§3.1).
- **Verdict:** match; requirements state that the parent price applies to charge 1 only.
- **Covers:** C33; `offer_upsell_parent_price`; §2.6 "signup price override and upsells"; §2.7 "upsell priced from its parent".

### PAR-OFF-080 Step completion status
- **Given** a step set to change the subscription's status when its charge succeeds. **When** it succeeds, (a) on a non-final step; (b) on a final step.
- **Old:** the status is set to the chosen one (`_process_result` 5103 to 5110; also 4347). (b) the scheduler then sets complete (5414), so final wins. The setting is shown only on five hosts (`Fields.php` 19349).
- **New:** phase "then end with status" (§2.1).
- **Verdict:** match; available to every merchant.
- **Covers:** C6; `offer_cycle_completion_status_type_id`; §2.5 "completion status".

## Batch 7: follow-ups and field sweep

| ID | Scenario | Verdict | Confidence |
|---|---|---|---|
| PAR-OFF-081 | A $0 final renewal | match | read from code; to confirm (per gateway) |
| PAR-OFF-082 | Frequency date rules and the inline creator | match | read from code |
| PAR-OFF-083 | Offer set inactive (retired) | **design gap** | confirmed on a running copy |
| PAR-OFF-084 | Projections shown on a subscription | intended change | read from the field definitions |
| PAR-OFF-085 | Prepaid, gift and upsell views on a subscription | match | read from the field definitions |
| PAR-OFF-086 | Store-front content | match | read from code |
| PAR-OFF-087 | Mapping to an outside platform | moved to the integrations domain | to confirm |
| PAR-OFF-088 | Editing a live offer, revisions and copies | intended change | read from code |
| PAR-OFF-089 | Quick setup | match (default to state) | read from code |
| PAR-OFF-090 | Identity, audit, screen-only and customer display fields | match | read from the field definitions |

### PAR-OFF-081 A $0 final renewal
- **Given** step 6 is final and priced 0.00. **When** charge 6 runs.
- **Old:** a renewal at 0.00 sets the bypass flag (`process` 4418 to 4421). On the 43 gateway libraries that read it, the gateway returns success without a call, and the final charge completes the subscription (`schedule_transaction` 5414). On the other 21 the charge goes to the gateway at 0.00 and its answer decides (PAR-OFF-013).
- **New:** a $0 charge is recorded without a payment attempt and the phase rules apply (§2.1, §2.5).
- **Verdict:** match where the gateway honours the flag; intended change elsewhere (as 013).
- **Covers:** C5, C8; §2.5 "final and $0".

### PAR-OFF-082 Frequency date rules and the inline creator
- **Given** a merchant creating a custom charge or shipping frequency from the step form. **When** it is saved and later offered to customers.
- **Old:** the step form's "frequency" fields are inline sub-forms that create a date rule marked as a frequency (`Fields.php` 15845 to 15856, 15998 to 16009); they are not stored on the step. Only rules marked as frequencies appear in the charge frequency and allowed-frequency lists (15822, 16519, 17676), and a customer frequency change requires the mark (`MY_Form_validation::valid_frequency_timeframe` 1695 to 1718). Stock frequencies (daily to yearly) ship as customisations (`libraries/customization/timeframe/`).
- **New:** one date-rule component with a preview (§2.3).
- **Verdict:** match.
- **Covers:** C10, C16; `timeframe_frequency`, `shipping_timeframe_frequency`.

### PAR-OFF-083 Offer set inactive (retired)
- **Given** an offer set inactive while it has active subscriptions. **When** (a) their renewals come due; (b) staff reactivate one; (c) a customer swaps away from it, or to it; (d) staff retry a declined charge on it; (e) a discount code is used on it.
- **Old:** (a) renewals continue: the scheduler never checks the offer's status. (b) refused (`MY_Form_validation` 3687). (c) refused both ways, and item swaps too (3720, 3757, 4406). (d) refused (5302). (e) refused (`valid_discount_code` 5947). *To confirm* whether new signups are refused.
- **New:** offer version status draft, active, retired (§3.1); silent on what retiring blocks.
- **Verdict:** design gap. **Fix:** requirements list what a retired version blocks (new signups, swaps to it) and what it never blocks (renewals, reactivation, swaps away, staff retries). Relates to DEF-045.
- **Run 2026-12-07 on a running copy:** with the offer inactive, the existing subscription's renewal was billed, and a new signup through the API was accepted and charged (DEF-077) (`par_off_083.py`).
- **Covers:** C40; `offer_active`.

### PAR-OFF-084 Projections shown on a subscription
- **Given** a subscription whose step uses a date rule, with quantity 2 and a discount, and a next step at a different price. **When** its record is shown in the screens or the API.
- **Old:** the "next charge" figures come from the waiting charge itself. The figures after that are worked out from the current step alone: the date after next is the next date plus the step's length in days, the "recurring amount" and the amount after next are step price plus step shipping, ignoring quantity, discounts, variation prices, the next step and tax, and the frequency reads "Every N days", which shows "Every 0 days" for a step timed by a date rule (field definitions for `next_recurring_plus_date`, `next_recurring_plus_amount`, `recurring_amount`, `offer_cycle` in `Fields.php`). The cancel type reads "passive" when the last charge declined and "active" otherwise.
- **New:** the 12-month preview from the same calculation as the charge (§2.2 step 4, §5).
- **Verdict:** intended change (fixes DEF-044).
- **Covers:** `next_recurring_date`, `next_recurring_amount`, `next_recurring_price`, `next_recurring_final`, `next_recurring_plus_date`, `next_recurring_plus_amount`, `recurring_amount`, `offer_cycle`, `cancel_type` (subscription record).

### PAR-OFF-085 Prepaid, gift and upsell views on a subscription
- **Given** a prepaid subscription, a gift, and an upsell. **When** its record is shown.
- **Old:** read-only views: the current shipment and its number within the charge, the shipped and total counts for the next charge, the last charge's step shipment count and delay rule; the gift status reads "Claimed" once the gift card has been used, otherwise "Unclaimed"; an upsell shows its parent subscription (field definitions in `Fields.php`, function `order_offer`).
- **New:** the same facts from the subscription, its charges and shipments, through the API.
- **Verdict:** match.
- **Covers:** C16, C17, C24, C33; `current_shipment_id`, `current_shipment_prepaid_cycle`, `shipped_shipments_count`, `total_shipments_count`, `offer_cycle_multiple_shipments_count`, `fulfillment_delay_timeframe_id`, `gift_status`, `parent_order_offer_id` (subscription record).

### PAR-OFF-086 Store-front content
- **Given** an offer's name, title, description, image, URL, terms, categories, code and notes. **When** the offer is sold and billed.
- **Old:** no billing code reads them: they are shown in screens and served to storefronts and the API. A search of the billing, cart and offer code finds no use of the offer code beyond storage.
- **New:** store-front content on the offer, shown by Webdra or any store (§3.1); doc 14 §6 question 5.
- **Verdict:** match.
- **Covers:** C38; `offer_name`, `offer_title`, `offer_description`, `offer_image`, `offer_image_file`, `offer_image_img`, `offer_url`, `offer_terms`, `primary_offer_category_id`, `secondary_offer_category_id`, `offer_code`, `offer_notes`; `offer_name`, `offer_title`, `offer_description`, `offer_image`, `offer_upsell_image`, `item_name`, `item_image` (subscription record).

### PAR-OFF-087 Mapping to an outside platform
- **Given** an offer mapped to an outside billing platform's offer, and subscriptions linked to that platform. **When** staff or customers act on those subscriptions.
- **Old:** the mapping is stored on the offer and subscription, the outside status and a linked status are shown, and several actions check the customer's connection type before allowing it ("Customer belongs to an unsupported connection type": skip, unpause, add shipment; `MY_Form_validation` 4451, 4006, 4093).
- **New:** import mapping in the migration toolkit, not on the offer (§3.1); integrations through one defined process (decisions 2026-12-03).
- **Verdict:** moved to the integrations domain (doc 08), where the connection types and their action levels are traced.
- **Covers:** C39; `connection_id`, `connection_offer_id`; `connection_order_offer_id`, `connection_status_type_name`, `linked_status_type_id` (subscription record).

### PAR-OFF-088 Editing a live offer, revisions and copies
- **Given** an offer with active subscriptions. **When** staff change a step's price, length or flags, or copy the offer.
- **Old:** every save writes a full copy of the offer or step to its revision table (`Offer_m::revision` 233 to 238, `revision_cycle` 791 to 796); revisions are history only. Subscriptions always read the live step rows (`offer_cycle_load_last` 697), so an edit reaches every existing subscription at its next charge creation; a charge already waiting keeps the price it was created with (PAR-OFF-044). A copy records the offer it came from (`controllers/Offer.php` 463).
- **New:** offers are versioned; existing subscriptions stay on their version unless moved, under the merchant's grandfathering choice (§2, doc 14 §6 question 2).
- **Verdict:** intended change: today every edit is applied to every subscriber at once.
- **Covers:** C40; `original_offer_id`.

### PAR-OFF-089 Quick setup
- **Given** a merchant creating an offer with the quick setup (type, price, number of steps, first item). **When** it is saved.
- **Old:** the inputs create steps and are not stored: a one-time sale gets one final step; a recurring quick setup gets step 1 with trigger "completed charge time" at hour 0 (`controllers/Offer.php` 502 to 516, 540 to 548).
- **New:** quick-setup inputs on the screen that create phases and prices (§3.1).
- **Verdict:** match; requirements state the defaults, because a quick-setup recurring offer counts its next date from the day the charge ran (PAR-OFF-018), not from its scheduled date.
- **Covers:** C1; `offer_configuration`, `offer_price`, `offer_cycles`, `initial_item_id`.

### PAR-OFF-090 Identity, audit, screen-only and customer display fields
- **Given** the remaining fields: record IDs, created and modified by and when, screen helpers, and the customer and payment details shown on a subscription. **When** a subscription is billed.
- **Old:** none changes billing: IDs and audit fields are stored, screen helpers are not, and the customer and payment details are read from the customer, order and last or next charge (field definitions in `Fields.php`).
- **New:** audit on every version (§3.1); customer and payment details through the API.
- **Verdict:** match.
- **Covers:** `offer_id`, `offer_cycle_id`, `created_by`, `modified_by`, `date_created`, `date_modified`, `quick_search`, `(computed)`, `preview_offer_result`; `order_offer_id`, `order_id`, `customer_id`, `customer_name`, `first_name`, `last_name`, `email`, `created_by`, `modified_by`, `date_created`, `date_modified`, `order_offer_notes`, `extra_fields`, `is_test`, `last_recurring_amount`, `last_recurring_date`, `last_recurring_merchant`, `next_recurring_card`, `next_recurring_last_four`, `next_recurring_merchant`, `next_recurring_token`, `next_recurring_charge` (subscription record).

## Corrections to doc 14 (apply in the step 2 recast)

### From batch 1

1. C7, §2.1: the trial flag has no billing effect (014).
2. C8, §2.1: only renewals skip the gateway at $0, and only on 43 of 64 gateway libraries; the signup card check must stay (013).
3. C1, §3.1: one-time sale is "step 1 final", not a type the engine reads (001, 002).
4. §2.5 "final and authorise first renewal": refined trace (016).
5. New for §9: staff final lost when the charge declines and recovers (010); inactive step still bills (015); loop start invalid after steps change (008).

### From batch 2

6. C12: "completed charge" counts from the day the charge ran (018).
7. C20, §2.5 "frequency change vs steps": allowed at any step today (check commented out); the customer frequency replaces every later step's timing (025).
8. §2 Schedule: anchor day stored at signup; next date never in the past; catch-up rule; timeout on event-started schedules (019, 026, 027).
9. New for §9: day 29 to 31 drift (019); what the hour codes −3 to −7 and the extension value store (021, 027).

### From batch 3

10. §2.2 step 1 and C28: a signup price override applies to charge 1 only today; its scope must be stated (030).
11. §2.5 "dunning discount": sticky carries on to every later successful charge, not just the next one (039, to confirm).
12. C30: quantity discounts apply only to charges on step 1 (038).
13. §2.7 "gift card balance across lines": the function is `apply_gift_cards`, not `gift_claim` (046).
14. §2.6 "shipping profile thresholds": read from code, no longer "to test" (042).
15. C29 "offer_discount_exclude": blocks discount codes only today (047).

### From batch 4

16. §9 items 2, 3 and 8 answered from code: a swap to an offer without that step number is refused (052); a skip uses up a step (048); a paused subscription moves through steps and can complete while paused, and its declined retries are skipped (050).
17. §6 questions 6 and 7: both proposed defaults differ from today's outcome (048, 052).
18. §1: add C41 "Cancel (customer or staff), immediate, with reason" (059).
19. C22: expiry is a fixed term from the first successful charge, not renewed by charges (054).
20. C25: one per card needs the payment provider's card fingerprint (057).

### From batch 5

21. C7 and §2.1: the trial flag's only effect is on returns (cancel on a trial return; otherwise return rules apply to the first full-price charge) (066; closes 014).
22. C17: "initial shipment only" means the first shipment of each charge (063).
23. C32: on Vrio screens "item" is labelled Custom and "dynamic item" Shared (068).

### From batch 6

24. §9 items 5, 6 and 10 answered from code: completing a plan fires no event (073); the upsell parent price applies to charge 1 only, with discounts still applied (079).
25. C36: "days before charge" notices are sent only on the exact day (070).
26. C37: postbacks carry personal data in the URL, with a 1-second timeout and no retry (072).
27. C24, C33: "giftable" and the upsell lists are not enforced by the API (077, 078).

### From batch 7

28. §2 Offer and §6 question 2: today every edit to a live offer reaches every existing subscription at its next charge; revisions are history only (088).
29. §3.1 `offer_active`: retiring an offer blocks reactivation, swaps, staff retries and discount codes, but not renewals (083).
30. §3.1 quick setup: a recurring quick-setup offer counts from the day the charge ran (089).
31. §3.2 `timeframe_frequency`, `shipping_timeframe_frequency`: inline creators of frequency date rules, not step settings (082).
32. Subscription record: most of its 72 form fields are read-only views; the projected amounts and "Every N days" ignore date rules, quantity, discounts and the next step (084).

## After batch 7

All seven batches are drafted. What remains in this domain is listed under Coverage (open "to confirm" items and the denominator additions), then the doc 14 recast (status.md, next step 2).
