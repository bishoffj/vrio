# Requirements: offers and billing

**Status:** draft 1, 2026-12-05. Written from the parity matrix (`docs/parity/offers-and-billing.md`, 90 scenarios traced from `sublytics` `0a3a5a6db`) and doc 14 (Proposal v1). Not agreed: every "proposed" answer below waits for JB (decisions table).
**Scope:** what a merchant configures to sell and bill a plan: phases, schedules, prices and discounts, customer and staff actions, fulfilment and returns, notices and events, rewards and gifting, eligibility, offer versions, and the migration rules for this domain. Payments, routing and dunning profiles are a separate domain; they appear here only where an offer links to them.
**For:** Vrio's AI framework (decisions 2026-12-05). These are business and functional requirements; they do not choose a design or technology.
**Cross-cutting rules:** `foundations.md` (FR-FND-001 to 015: actions, rules, automations, the delivery-to-payment chain, money, small functions, events, one public API, tenancy, principles 3, 4, 6, 8 and 9) applies here and is not repeated.

## How to read an entry

- **Business need:** why a merchant needs it.
- **The system must:** numbered, testable statements.
- **Today:** what the old system does, read from its code, with references. "To confirm" marks a path traced but not proven on a running copy. Full traces are in the parity row named in **Covers**.
- **Acceptance:** given / when / then criteria. Each one is a scenario that must also run on the old system before migration (FR-OFF-059); where the outcome differs on purpose, the entry says so.
- **Covers:** capabilities (C, doc 14 §1), parity rows (PAR-OFF), defects fixed (DEF, `docs/defect-findings.md`).
- Money in examples is shown as currency for reading; the system holds integers in minor units with an ISO 4217 code (repository rule 3).
- **Proposed** marks an answer that waits for a JB decision; the decision number links to the table below.

## Decisions for JB

Each row is settled once; the entries that depend on it follow the answer. **Held (JB, 2026-12-05):** none is answered until the whole review is done, because a later domain may change a row (`docs/decisions.md`). Measured corrections to "Today" go in as found.

| # | Question | Today | Proposed | What the choice changes | Entries |
|---|---|---|---|---|---|
| D1 | A $0 first charge on a new card | per gateway account setting "Bypass $0 transaction authorizations" (`merchant_bypass_zero_auth`, on 42 of 64 gateway libraries, default off): off, the gateway checks the card ($0 authorisation, or $1 authorisation voided at once, by gateway); on, success with no gateway call. No gateway assigned: the "Zero" gateway (corrected 2026-12-05) | **Decided 2026-12-07 (Claude, delegated by JB; principle 2):** $0 renewals never attempt a payment; a $0 first charge on a new payment method runs a card verification (merchant setting, default on) | whether free trials still validate the card | FR-OFF-006 |
| D2 | What "trial" means | a flag with no billing effect; changes return handling and unlocks "Auth First Renewal" on screen | **Decided 2026-12-07 (JB):** a setup preset creating an introductory phase labelled "trial" (notices, reporting); funds holds are a collection-policy option on any phase; returns refund what was paid for the returned items through the delivery-to-payment chain | whether "trial" is a phase type or a return rule | FR-OFF-008, 042, 061 |
| D3 | A schedule waiting on an event that never comes | billing stops for good, no alert | **Decided 2026-12-07 (Claude, delegated by JB; principles 2 and 3):** every event-started schedule times out (default 14 days after the expected event date, an estimate to check against delivery data); then staff are alerted (default) or the charge is scheduled from the expected date (merchant setting) | whether lost parcels stop revenue silently | FR-OFF-013 |
| D4 | A next date that is already past | charged at the next run; catch-up possible | **Decided 2026-12-07 (Claude, delegated by JB; principle 2):** never schedule in the past; missed periods: charge once and continue (default) or skip them | how late or changed subscriptions catch up | FR-OFF-016 |
| D5 | How long a customer's frequency change lasts | for every later step, including steps with their own timing | **Decided 2026-12-07 (Claude, delegated by JB; principles 2 and 8):** each phase states whether customers may change its frequency (default: the last phase only, as the help text says today); a change applies to the current phase and every later changeable phase; a phase with fixed timing keeps its own; no separate "persist" setting | whether later phases keep their designed timing | FR-OFF-019 |
| D6 | Scope of a customer-specific price | charge 1 only; switches off quantity and promotional discounts for good | **Decided 2026-12-07 (Claude, delegated by JB; principle 4):** caller states the scope (this charge, this phase, until changed); each discount rule states whether it applies under an override; migrated subscriptions: this charge only | whether special prices carry into renewals | FR-OFF-021 |
| D7 | How long a recovery (dunning) discount lasts | "sticky" appears to carry on for every later charge (to confirm) | **Decided 2026-12-07 (Claude, delegated by JB; principles 2 and 4):** the dunning profile states 1, N or all later charges; The duration is a required field; migration fills it from today's behaviour once the "sticky" run confirms it | revenue after a recovered decline | FR-OFF-027 |
| D8 | Does a skipped charge use up a phase charge (doc 14 §6 Q6) | yes | **Decided 2026-12-07 (JB, with D15; principle 1):** each phase states whether its length counts cycles or paid cycles; default cycles, so a skip uses one up (today) | whether skips lengthen plans | FR-OFF-031 |
| D9 | Swap to an offer without the same phase number (doc 14 §6 Q7) | refused | **Decided 2026-12-07 (JB, principle 1):** merchant setting: refuse (default, today), last phase, or first phase | whether customers can swap to shorter plans | FR-OFF-033 |
| D10 | Cancel at the end of the paid period | not offered; cancel is immediate | **Decided 2026-12-07 (JB accepted Claude's recommendation):** end the plan now (optionally refunding unused time) or by an automation when the paid period runs out; both offered; the merchant chooses which customers get in self-service; staff can do either | customer self-service options | FR-OFF-037 |
| D11 | A "days before charge" notice whose day was missed | never sent | **Decided 2026-12-07 (JB accepted Claude's recommendation):** a missed notice automation fires late, on the first chance after its time, until its charge runs | renewal-notice reliability | FR-OFF-044 |
| D12 | One per card | compares vault tokens; wallets not checked | **Decided 2026-12-07 (Claude, delegated by JB; principle 6):** compare the payment provider's card fingerprint, wallets included (needs the Vrio Vault team); Until Vrio Vault supplies fingerprints, tokens are compared (today) | whether the limit can be bypassed | FR-OFF-052 |
| D13 | Grandfathering when an offer changes (doc 14 §6 Q2) | every edit reaches every subscriber at their next charge | **Decided 2026-12-07 (JB, principle 1, today is wrong; principle 4 agrees):** existing subscriptions stay on their version (default); merchant may move them at next phase or now, with the notice the law requires | whether price changes reach existing customers | FR-OFF-054 |
| D14 | What retiring an offer blocks | blocks reactivation, swaps both ways, staff retries, codes; renewals continue | **Decided 2026-12-07 (Claude, delegated by JB; principle 4):** blocks new signups and swaps to it; never blocks servicing existing subscriptions | whether retiring strands existing customers | FR-OFF-055 |
| D15 | Names on screen (doc 14 §6 Q1) | "offer" and "cycle" | **Decided 2026-12-07 (JB):** keep "cycle" in its industry meaning: one billing cycle, numbered from signup, which every attempt, payment, shipment and notice belongs to ("transaction 3 means billing cycle 3"); the offer's stages are "phases"; each programme states whether what ships and what it costs follow the cycle (edition) or the customer's progress (sequence), default the cycle (today); reporting reads values stamped on each event and never redefines the engine's concepts | merchant familiarity | FR-OFF-002, 062; FR-REP-012 |
| D16 | Discount order (doc 14 §6 Q3) | fixed: promotional, order, dunning, quantity, code | **Decided 2026-12-07 (JB, principle 1):** today's order is the default (promotional, order, dunning, quantity, code); merchant may reorder | whether merchants can change stacking | FR-OFF-023 |
| D17 | Phase shipping and a campaign shipping profile both charged (doc 14 §6 Q4) | both added on renewals when a campaign flag is on | **Decided 2026-12-07 (JB, principle 1):** one shipping-rate table; migration builds rules that reproduce today's totals | whether shipping totals change at migration | FR-OFF-030 |
| D18 | Store-front content on the offer (doc 14 §6 Q5) | on the offer | **Decided 2026-12-07 (Claude, delegated by JB; principle 5, one place per concept):** the offer holds its customer-facing name, terms and code; description, images, URL and categories live on the catalogue product it sells (as Stripe and Chargebee hold them), served by the same API; storefront layout and landing copy belong to Webdra | where content is edited | FR-OFF-057 |

## 1. Plans and phases

### FR-OFF-001 One-time and recurring plans are phases
**Business need:** merchants sell one-off purchases and subscriptions from the same catalogue; a plan's label must always match how it bills.
**The system must:**
1. Represent every offer as an ordered list of phases; a one-time sale is one phase of one charge that then ends.
2. Derive "one-time" or "recurring" from the phases; never store it separately.
3. Refuse reactivation of a completed one-time plan unless the merchant picks a phase to resume from (FR-OFF-036).
**Today:** the add form turns "One Time Sale" into one final step (`controllers/Offer.php` 502 to 516); the scheduler never reads the type, so a one-time offer whose step is not final renews (to confirm whether the edit form allows it). Reactivation requires the "recurring" marker derived from step 1 (`Sublyticsbilling.php` 2600, 9054).
**Acceptance:**
- Given a one-time offer, when charge 1 succeeds, then no further charge is created and the subscription is complete.
- Given a one-time offer, when anyone tries to make it renew without adding phases, then the change is refused.
- Given a completed one-time subscription, when staff reactivate it without choosing a phase, then it is refused.
**Covers:** C1; PAR-OFF-001, 002, 012, 089; DEF-005.

### FR-OFF-002 Phases in order, with every phase's length stated
**Business need:** ramp pricing and fixed programmes need several phases with their own product, price and timing, and merchants must see what happens after the last one.
**The system must:**
1. Let a phase set its products, prices, schedule, fulfilment plan and length: a number of charges, or "until changed".
2. Show the last phase's length on screen; "repeat the last phase" is never implied.
3. Show phases to merchants under the names in D15.
**Today:** the next step is the highest step number at or below the next charge number, so the last step repeats unless one is final (`schedule_transaction` 5649; `Offer_m::offer_cycle_load_last` 697).
**Acceptance:**
- Given phases 1, 2, 3 with phase 3 "until changed", when every charge succeeds, then charges run phases 1, 2, 3, 3, 3.
- Given an offer being saved, when its last phase has no length, then the save is refused.
**Covers:** C2, C3; PAR-OFF-003.

### FR-OFF-003 A plan can loop back to phase k
**Business need:** rotating boxes and alternating programmes repeat a set of phases.
**The system must:**
1. Let the last phase say "then go to phase k".
2. Refuse to save a version whose "go to" target does not exist.
3. Offer this to every merchant.
**Today:** loop by modulo past the last step (`schedule_transaction` 5652 to 5661); the setting is shown on five hosts only (`Fields.php` 17711); checked only when the offer is saved, so removing steps later can leave a target that divides by zero (5657, to confirm).
**Acceptance:**
- Given phases 1 to 4 with "then go to phase 2", when every charge succeeds, then charges run 1, 2, 3, 4, 2, 3, 4, 2.
- Given a version with "then go to phase 5" and four phases, when it is saved, then it is refused.
**Covers:** C4; PAR-OFF-006, 007, 008; DEF-004.

### FR-OFF-004 A plan can end after a set phase
**Business need:** fixed-length programmes (a 6-month course, a 3-box bundle) must stop billing on their own and show as complete, so nobody is charged by mistake.
**The system must:**
1. Let any phase say "then end the plan with status X" after its charges.
2. End the plan only after that phase's charge succeeds, or is skipped where the skip uses up the charge (FR-OFF-031). A declined final charge goes to retries: recovered, the plan ends; retries exhausted, it cancels.
3. Give an ending phase priority over "go to phase k".
4. Let a phase set the subscription's status when its charge succeeds, for every merchant.
5. Warn when a version has phases after an ending phase that can never run.
6. Emit a "plan completed" event usable by notices and webhooks (FR-OFF-046).
**Today:** final completes after a successful charge, checked before the loop (`schedule_transaction` 5414, 5652); retries carry the final flag (4033); completion status per step exists on five hosts (5103 to 5110; `Fields.php` 19349); no completion event or notice exists (`Order_m` 2458 to 2470).
**Built as (FR-FND-003):** trigger: the ending phase's charge succeeded (or was skipped where the skip uses it up); action: end the plan with the phase's status; retries exhausted end it by cancellation (FR-PAY-011).
**Acceptance:**
- Given six phases with phase 6 ending, when charge 6 succeeds, then the subscription is complete and nothing is scheduled.
- Given phase 3 ending and phases 4 to 6 defined, when the version is saved, then a warning names phases 4 to 6.
- Given phases 1 to 4, "go to phase 2", phase 4 ending, when charge 4 succeeds, then the plan ends.
- Given phase 6 ending, when charge 6 declines and a retry succeeds, then the plan ends; when retries run out, then it cancels.
- Given a plan that ends, when it ends, then one "plan completed" event is emitted (today: none).
**Covers:** C5, C6; PAR-OFF-004, 005, 006, 009, 049, 073, 080; DEF-008.

### FR-OFF-005 Staff can end one subscription after its next charge
**Business need:** customer service agrees to stop a customer's plan early without changing the offer.
**The system must:**
1. Let staff set "end after the next successful charge" on one subscription, shown on it until it takes effect or is removed.
2. Apply it to whichever attempt succeeds, including a recovered retry.
3. Let reactivation clear a staff end (FR-OFF-036).
**Today:** staff mark one charge final (`Transaction::doMarkFinal` 2255); a retry after a decline is built from the step's flag, so the staff end is lost and billing continues (`_transaction_id` 4032 to 4033).
**Built as (FR-FND-003):** trigger: the subscription's next successful attempt, a recovered retry included; condition: the staff end is still set; action: end.
**Acceptance:**
- Given a staff end on a subscription at phase 3 of 6, when the next charge succeeds, then the plan ends.
- Given the same, when the next charge declines and a retry recovers it, then the plan ends (today: it continues to phase 4).
**Covers:** C5; PAR-OFF-010, 011; DEF-001.

### FR-OFF-006 $0 charges
**Business need:** free phases (trial months, free boxes) must not create payment attempts that can fail, while free trials still check the card.
**The system must:**
1. Record a $0 renewal as paid with no payment attempt, for every payment provider, and apply the phase rules (D1).
2. On a $0 first charge with a new payment method, run a card verification through the payment provider when the merchant setting is on (default on; D1).
**Today:** $0 renewals skip the gateway only on the 43 of 64 gateway libraries that read the bypass flag (`process` 4418 to 4421); a $0 first charge is checked by the gateway unless the gateway account's "Bypass $0 transaction authorizations" is on (42 of 64 libraries offer it, default off; the check is a $0 authorisation or a $1 authorisation voided at once, by gateway; to confirm per gateway).
**Acceptance:**
- Given a $0 renewal phase, when the charge is due, then it is recorded as paid, no payment attempt is made, and the next charge is scheduled.
- Given a $0 final phase, when its charge is due, then the plan ends with no payment attempt.
- Given a $0 first phase and a new card, when the customer signs up, then a card verification runs (setting on) and a failed verification stops the signup.
**Covers:** C8; PAR-OFF-013, 081; DEF-003.

### FR-OFF-007 Authorise the next phase's first charge at the start
**Business need:** merchants with a low first price reserve the full renewal amount early to cut renewal declines.
**The system must:**
1. Let any phase authorise the next phase's first charge when the phase starts, and capture it on schedule.
2. Capture with the settings of the phase it was authorised for.
**Today:** works only from step 1, always for step 2's price (`_check_offer_cycle_auth_next_charge` 3444 to 3466); the capture is built from the step at or below charge 3, so a three-step offer's capture carries step 3's settings (5206 to 5218; to confirm).
**Built as (FR-FND-003):** trigger: the phase starts; action: authorise the next phase's first charge; a capture automation follows with trigger: the charge date, deadline: before the authorisation expires, missed-deadline action: the phase's collection policy (re-authorise, or void and charge on the date).
**Acceptance:**
- Given phase 2 set to authorise phase 3's first charge, when phase 2 starts, then an authorisation for phase 3's price is made and captured on phase 3's date.
- Given a two-phase plan with phase 2 ending and phase 1 authorising phase 2, when the capture succeeds, then the plan ends.
**Covers:** C9; PAR-OFF-016; DEF-007.

### FR-OFF-008 A trial is an ordinary phase
**Business need:** merchants run trials at a low or zero price before the main plan.
**The system must:**
1. Offer "Add trial period" as a setup preset that creates an introductory phase with its own price, length and collection policy, labelled "trial" (D2, decided).
2. Use the label to require the disclosure at signup and a reminder before the first full-price charge, and for trial reporting; nothing in billing reads it.
3. Offer "secure funds ahead of the charge" as a collection-policy option on any phase: capture the hold if the charge date is inside its validity window; otherwise void it after the funds check and charge on the date, optionally re-authorising a stated number of days before.
**Today:** the trial flag has no billing effect; it changes return handling (`Ship::process_return` 825 to 855) and, on screen only, unlocks "Auth First Renewal" on step 1 (`Fields.php` 19779).
**Built as (FR-FND-003):** the trial reminder is a notice automation: trigger: N days before the first full-price charge; deadline: that charge; action: send (late, until the charge runs, if its time was missed).
**Acceptance:**
- Given a 14-day phase at $4.95 followed by monthly $59.95, when the plan runs, then the dates and amounts follow the two phases' own settings.
**Covers:** C7; PAR-OFF-014, 066; DEF-006.

### FR-OFF-009 A live version's phases cannot change
**Business need:** a merchant must never change what existing customers pay by toggling a phase.
**The system must:**
1. Allow phase changes (add, remove, deactivate) only in a draft version; a live version is fixed (FR-OFF-054).
2. Validate a version as a whole before it goes live (lengths, "go to" targets, unreachable phases).
**Today:** a step set inactive still bills on renewal, because the renewal lookup ignores the active flag (`offer_cycle_load_last` 697; signup filters it, 2781; to confirm).
**Acceptance:**
- Given a live version, when a merchant tries to deactivate its phase 3, then the change is refused and a new draft version is offered instead.
**Covers:** C2, C40; PAR-OFF-005, 008, 015; DEF-002.

## 2. Schedules and dates

### FR-OFF-010 Charges run on an interval or a date rule, anchored to the signup day
**Business need:** "every 30 days" and "on the 1st of each month" are both common; customers expect to be billed on their own day.
**The system must:**
1. Let a schedule be an interval (days, weeks, months) or a date rule (FR-OFF-011).
2. Count each next date from the scheduled date of the charge before it, not from when it ran.
3. Store the subscription's anchor day at signup; in a short month use the month's last day without moving the anchor.
**Today:** counts from the scheduled date (`set_from_date` 5834); the billing day is not stored at signup, so a subscription started on the 29th to 31st moves to the 28th from March on (`timeframe_helper.php` 127 to 131); "day 31" rules overflow into the next month (169).
**Built as (FR-FND-003):** the renewal is an automation per subscription: trigger: the next charge time from the anchor; condition: the agreement is active and not paused, its state and version re-checked in the charge's transaction; action: charge at the price of the subscription's version, then set the next trigger.
**Acceptance:**
- Given no subscription due in the next hour, when the hour passes, then no subscription is read.
- Given 30-day charges, when a charge scheduled for 1 March runs on 3 March, then the next is 31 March.
- Given monthly charges from 31 January, when they run, then dates are 28 February, 31 March, 30 April, 31 May (today: 28 February, 28 March, 28 April).
**Covers:** C10, C11; PAR-OFF-017, 019; DEF-014.

### FR-OFF-011 One date-rule component, worked from the date it is given
**Business need:** "first of next quarter", "next Monday", "the 15th" are used for charges, shipments, cutoffs, delays, expiry and notices; they must give the same answer wherever they are used.
**The system must:**
1. Provide one date-rule component used by every feature that needs a date rule.
2. Work every rule from the date it is given, never from today.
3. Mark rules usable as customer frequencies; only marked rules appear in frequency lists.
4. Preview the next dates of any rule.
**Today:** date rules are data (`timeframes`, `set_timeframe`); quarter, year and next or previous weekday rules use today instead of the given date (`timeframe_helper.php` 16 to 17, 151 to 152, 175); frequency rules are marked and created from inline step forms (`Fields.php` 15845 to 16009).
**Acceptance:**
- Given "first day of next quarter", when worked from 20 March and from 20 May on the same day, then the answers are 1 April and 1 July.
- Given a merchant creating a custom frequency, when it is saved as a frequency, then it appears in the allowed-frequency list.
**Covers:** C10, C11, C16; PAR-OFF-020, 082; DEF-015.

### FR-OFF-012 What starts the clock
**Business need:** some merchants bill from the schedule, some from when the charge actually ran, some from delivery or another outside event.
**The system must:**
1. Let a schedule start from: the scheduled charge time, the day the charge ran, a shipment's delivery, or a named outside event.
2. Label the second option "the day the charge ran".
3. State quick-setup defaults on screen (FR-OFF-056).
**Today:** three triggers; "completed charge time" counts from the day the code runs (`set_from_date` 5834); quick setup defaults to it (`controllers/Offer.php` 544 to 545); delivery hidden on screens.
**Built as (FR-FND-003):** the renewal automation's trigger is one of: the scheduled time, the time the previous charge ran, a delivery event, or a named outside event.
**Acceptance:**
- Given "the day the charge ran", when the charge scheduled for 1 March runs on 3 March, then the next date counts from 3 March.
**Covers:** C12; PAR-OFF-017, 018, 089.

### FR-OFF-013 Event-started schedules have a timeout
**Business need:** delivery-started billing must not stop for good when a parcel is lost or a carrier sends no tracking.
**The system must:**
1. Give every event-started schedule a timeout in days.
2. When it passes, alert staff (default) or charge from the expected date (merchant setting; D3). Default timeout: 14 days after the expected event date (an estimate, to check against delivery data).
3. Let staff grant extra days, which are added to the phase length, up to the phase's maximum.
**Today:** the next charge has no date until delivery and the billing job skips undated charges (`schedule_transaction` 5590; `Transaction_m::get_scheduled` 577); the staff extension replaces the length (`Ship.php` 1169; to confirm).
**Built as (FR-FND-003):** an event-started renewal carries the timeout as its deadline; missed-deadline action: alert staff (default) or charge from the expected date.
**Acceptance:**
- Given 30 days after delivery, when delivery is recorded on 10 March, then the next charge is 9 April.
- Given the same with 5 extra days granted, then it is 14 April.
- Given no delivery within the timeout, then staff are alerted (or the charge is scheduled from the expected date).
**Covers:** C12, C13; PAR-OFF-027; DEF-020.

### FR-OFF-014 Hour of the charge
**Business need:** merchants time charges to customers' paydays or to match the original order time.
**The system must:**
1. Offer: the hour of the original order, the hour of the last successful charge, N hours after the last charge, a fixed hour, or midnight, each stated in plain hours.
**Today:** the same options, with "hours after" stored as codes −3 to −7 turned into hours by a subtraction (`schedule_transaction` 5556 to 5596; to confirm what each yields).
**Acceptance:**
- Given "2 hours after the last successful charge" at 14:20, when the next charge is scheduled, then its hour is 16.
**Covers:** C14; PAR-OFF-021.

### FR-OFF-015 Signup cutoff for a box
**Business need:** monthly boxes ship on a fixed day; signups after the cutoff start next period.
**The system must:**
1. Let a schedule have a cutoff rule, stated as the last day signups are accepted for this period, inclusive, in the merchant's time zone; a signup after it starts the next period, for both the first charge and the first shipment.
2. At migration, move each stored cutoff back one day, so every merchant's outcomes stay the same (today the cutoff day itself counts as passed, PAR-OFF-028).
3. Let staff with the permission include signups made after the cutoff in the current period, singly or in bulk (FR-ORD-018): charged now, shipped with this period, recorded.
**Today:** the next date moves one period when the count date is on or after the cutoff (`set_timeframe` 5776 to 5781); the first shipment moves too (`schedule` 8094 to 8105); to confirm end to end.
**Acceptance:**
- Given a cutoff on the 20th of a monthly box, when a customer signs up on the 20th, then this period's box ships; on the 21st, then next period's.
- Given a stored cutoff of the 21st at migration, when it is carried, then it reads the 20th and a signup on the 20th still gets this period's box.
**Covers:** C15; PAR-OFF-028, 062.

### FR-OFF-016 A next date is never in the past
**Business need:** customers must not be charged unexpectedly early or several times in a row.
**The system must:**
1. Never schedule a charge on or before the charge it follows, nor in the past.
2. Handle missed periods by the merchant's catch-up rule: charge once and continue (default), or skip missed periods (D4).
3. Require a phase length of at least one day.
**Today:** a past or same-day date is logged and kept, then charged at the next run (`schedule_transaction` 5600 to 5606; `Transaction_m::get_scheduled` 574 to 580); a 0-day step is accepted (`Fields.php` 18820; to confirm).
**Acceptance:**
- Given a monthly subscription last charged 25 days ago, when it changes to weekly, then the next charge is tomorrow at the earliest (today: charged at the next run).
- Given a charge that ran 3 months late, when the next is scheduled, then it follows the catch-up rule, never a chain of back-to-back charges.
- Given a phase of 0 days, when saved, then it is refused.
**Covers:** C10, C11, C12; PAR-OFF-026; DEF-018, DEF-019.

### FR-OFF-017 Dates after a recovered decline
**Business need:** merchants choose whether a late recovery shifts the customer's billing day.
**The system must:**
1. Let the dunning profile say whether the next date counts from the original attempt or from the recovery, respecting a later reactivation or resume.
2. Let it say whether a recovery moves the billing day.
3. Show both in the preview.
**Today:** counts from the original attempt when the dunning setting is on (read from the first dunning step found, to confirm); otherwise from the retry, and on monthly plans the billing day moves permanently (`set_from_date` 5852 to 5863).
**Acceptance:**
- Given charge 3 scheduled 1 March recovered on 5 March with "original attempt date", then the next counts from 1 March; without it, from 5 March and, if "move billing day" is on, the anchor becomes the 5th.
**Covers:** C34; PAR-OFF-022, 023.

### FR-OFF-018 Staff move a charge or the billing day
**Business need:** customer service reschedules one charge, or moves a customer's billing day for good.
**The system must:**
1. Let staff choose "move this charge" or "move the billing day", for every merchant.
**Today:** "schedule from today" rewrites the billing day on monthly plans (5865 to 5868); editing a scheduled date moves the billing day only on host `hemper` (`controllers/Transaction.php` 2131 to 2134).
**Acceptance:**
- Given a monthly subscription on the 10th, when staff move one charge to the 15th, then later charges stay on the 10th; when staff move the billing day, then later charges are on the 15th.
**Covers:** C10, C11; PAR-OFF-024; DEF-016.

### FR-OFF-019 Customer frequency changes
**Business need:** customers adjust delivery frequency instead of cancelling.
**The system must:**
1. Let each phase state whether customers may change its frequency (default: the last phase only) and the allowed frequencies.
2. Apply a customer's change to the current phase and every later changeable phase; a phase with fixed timing keeps its own (D5).
3. Reschedule the waiting charge under FR-OFF-016.
**Today:** allowed at any step because the last-step check is commented out (`MY_Form_validation` 3855 to 3862) although the help says last step only; once set it replaces every later step's timing (5581 to 5583); the moved date can be past (`change_order_offer_frequency` 9904 to 9935).
**Acceptance:**
- Given frequency changes allowed only in phase 3, when a customer in phase 1 tries, then it is refused (today: allowed).
- Given a change to every 2 months in phase 3 of 4, when phase 4 starts, then the 2-month frequency continues if phase 4 is changeable, and phase 4's own schedule applies if its timing is fixed.
**Covers:** C20; PAR-OFF-025; DEF-017, DEF-018.

## 3. Prices and discounts

### FR-OFF-020 The price is worked out when the charge is made, and shown step by step
**Business need:** a charge must reflect today's price, discounts and tax, and merchants and customers must see how it was reached.
**The system must:**
1. Price each charge when it is made: the phase price for the customer's market and currency (or the subscription's price override, FR-OFF-021) times quantity, then discounts in order (FR-OFF-023), then customer balance and gift cards, then tax for the address at charge time, then shipping (FR-OFF-030).
2. Record the result as a quote on the charge, with every step and its source; the recorded lines add up to the total (every discount line is recorded, including the order discount).
3. Use the same calculation for the 12-month preview (FR-OFF-058), and for every action that changes a waiting charge (staff price or item change, swaps, quantity change): no action prices a charge another way.
**Today:** price and discounts are fixed when the next charge is created; tax is recalculated and customer balance applied when it runs (`_transaction_id` 3939 to 3959; `process`: `recalculate_transaction_tax`, `auto_apply_transaction_reward`).
**Acceptance:**
- Given quantity 2 on a 30.00 phase, when a renewal is priced, then the line is 60.00 before discounts.
- Given a renewal scheduled on 1 March, when the price and a discount change on 10 March and it runs on 1 April, then it uses the 1 April price and discount under the merchant's grandfathering choice (FR-OFF-054) (today: the 1 March price with the 1 April tax).
- Given quantity 3 on a waiting charge of 6.00 (3 × 2.00), when staff change its item to one priced 4.00, then the charge is 12.00 (today: 4.00, DEF-078).
- Given a charge with an order discount, a dunning discount and a code, when it is recorded, then its discount lines add up to its total discount (today: the order-discount part is not recorded, DEF-079).
**Covers:** C2, C28; PAR-OFF-029, 044; DEF-078, DEF-079.

### FR-OFF-021 Customer-specific prices have a stated scope
**Business need:** sales and service teams give individual prices; everyone must know how long they last and which discounts still apply.
**The system must:**
1. Record a customer price as an explicit override with who set it, when, and its scope: this charge, this phase, or until changed (D6).
2. Let each discount rule state whether it applies under an override.
3. Treat a staff edit of one charge's price as an override on that charge, keeping every discount that still applies, within the price floor (FR-OFF-024).
**Today:** a signup price that differs from step 1 sets charge 1 only; renewals return to the step price; a permanent flag switches off quantity and promotional discounts (`_order_offers` 2532; `calculate_discount` 7283, 7288). A staff edit recomputes discounts as a success, dropping a retry's dunning discount (`controllers/Transaction.php` 2038).
**Acceptance:**
- Given a 39.95 signup price on a 59.95 phase with scope "this charge", when charge 2 runs, then it is 59.95 with all applicable discounts.
- Given a staff price edit on a retry carrying a 20% recovery discount, when saved, then the discount is kept unless the staff member removes it.
**Covers:** C28; PAR-OFF-030, 045; DEF-026.

### FR-OFF-022 Variant and dynamic item prices; zero is a price
**Business need:** sizes and flavours can cost different amounts; free phases must stay free.
**The system must:**
1. Price by product variant, offer and market, recording which price was used.
2. Treat a price of zero as a set price; "not set" is never zero.
**Today:** a step price is replaced by the step's variation price; with none, a step price that is empty **or zero** falls back to the variation's or item's price, so a $0 step bills the item price (`Offer_m::update_offer_cycle_price` 376 to 398). Dynamic items take the first of four price sources (376 to 391).
**Acceptance:**
- Given a $0 phase on an item with variations and no variant price on the phase, when charged, then it is $0 (today: the variation's or item's price).
- Given a variant price on the phase, when that variant is chosen, then the variant price is used and recorded.
**Covers:** C27, C32; PAR-OFF-031, 032; DEF-021.

### FR-OFF-023 Discounts apply in an order the merchant can see
**Business need:** stacked discounts must give a predictable total.
**The system must:**
1. Apply discounts in the merchant's order; default promotional, subscription, recovery, quantity, code (D16).
2. Take percentages from the running total, or from the original total when the phase says so.
3. Round each discount to the currency's minor unit as it is taken, by a stated rule.
4. Support a discount set on one subscription for every charge.
**Today:** fixed order and the same basis switch (`format_discounts` 7485 to 7600); a subscription discount applies to every charge (`calculate_discount` 7259 to 7263).
**Acceptance:**
- Given 10% subscription, 5% quantity and 20% code on 100.00, when the running basis applies, then the discounts are 10.00, 4.50, 17.10; when the original basis applies, then 10.00, 5.00, 20.00.
**Covers:** C29; PAR-OFF-033, 040.

### FR-OFF-024 One price floor for every discount and price
**Business need:** merchants protect margin with a minimum price.
**The system must:**
1. Apply the floor (per unit times quantity) to the total of all discounts, including promotional ones.
2. Apply the same floor to staff price overrides.
**Today:** promotional discounts ignore the floor and the percentage base (7485 to 7493); a staff edit compares its total with the per-unit floor without quantity (`controllers/Transaction.php` 2032).
**Acceptance:**
- Given a 20.00 floor, quantity 3, when discounts would take the line below 60.00, then they stop at 60.00, whatever their source.
- Given the same, when staff set 30.00 for three units, then it is refused.
**Covers:** C28, C29; PAR-OFF-034, 035; DEF-022, DEF-023.

### FR-OFF-025 Discount codes are scoped to charges
**Business need:** "50% off the first box, 10% off the second" and "10% off forever" are both common.
**The system must:**
1. Let a code state the charges it applies to and its amount on each, with "until changed" stated, not implied.
2. Let a code apply to shipping only.
**Today:** the code's step at or below the charge number applies when it matches the charge, or when the code is recurring and the step is not final (`calculate_discount` 7266 to 7269); shipping-only codes never touch the product price (`format_discount_shipping` 7637 onward).
**Acceptance:**
- Given 50% on charge 1 and 10% on charge 2 with "charge 2 onward", when charges 1 to 4 run, then 50%, 10%, 10%, 10%; with "charges 1 to 2", then 50%, 10%, none, none.
**Covers:** C29; PAR-OFF-036, 043.

### FR-OFF-026 Quantity discounts are scoped to phases
**Business need:** buy-more-save-more must apply in every phase the merchant chooses.
**The system must:**
1. Let a quantity discount be set per phase and apply on every charge in that phase.
2. Let the merchant choose whether quantity counts the line or the whole cart.
**Today:** quantity discounts apply only to charges on step 1 (`check_offer_quantity_discount` 5914); cart counting depends on a company setting (7281).
**Acceptance:**
- Given a quantity discount on phase 2, when a phase 2 charge has quantity 3, then the discount applies (today: it does not).
**Covers:** C30; PAR-OFF-038; DEF-024.

### FR-OFF-027 Recovery discounts last a stated number of charges
**Business need:** a discount offered to rescue a declined renewal must not silently become permanent.
**The system must:**
1. Let the dunning profile set the recovery discount and how many charges it lasts: one, N, or all later charges (D7).
2. Show its source and remaining charges on each quote.
**Today:** recovery discounts are percentages on renewal retries only; "sticky" carries the discount to the next charge, which then carries it again on success, apparently for good (`schedule_transaction` 5671; `calculate_discount` 7249, 7300; to confirm).
**Acceptance:**
- Given a 20% recovery discount lasting 1 charge, when the retry succeeds, then the next charge has it and the one after does not.
**Covers:** C34; PAR-OFF-039.

### FR-OFF-028 An offer can be excluded from discounts
**Business need:** some offers (already reduced, regulated) must never be discounted.
**The system must:**
1. Let an exclusion name the discount sources it covers (default: all) and enforce it for each.
**Today:** "no discount can be applied on this offer" only blocks discount codes; other discounts still apply (`valid_discount_code` 5952 to 5956).
**Acceptance:**
- Given an excluded offer with a subscription discount and a quantity discount, when charged, then neither applies (today: both apply).
**Covers:** C29; PAR-OFF-047; DEF-027.

### FR-OFF-029 One rule for spreading an amount across lines
**Business need:** cart-level discounts, gift cards and balances must add up exactly, the same way for every merchant.
**The system must:**
1. Spread any amount across lines by line value, with the remainder by largest remainder, for discounts, gift cards, balances and refunds.
**Today:** a cart-level flat code is split evenly with no remainder rule (a cent can be lost), except on four hosts where it is weighted (`format_discounts` 7569 to 7572); gift cards are proportional with the remainder on the last line (`apply_gift_cards` 6912 to 6995).
**Acceptance:**
- Given a 10.00 cart discount over three equal lines, when applied, then 3.34, 3.33, 3.33.
**Covers:** C29, C31; PAR-OFF-037, 046; DEF-011.

### FR-OFF-030 Shipping rates in one place
**Business need:** merchants must read what shipping a charge will carry, without two settings adding up by surprise.
**The system must:**
1. Price shipping from one rate table: conditions on contents, destination, charge or phase, subtotal and sales channel, with a stated way to combine lines (D17).
2. Work thresholds out on the charge's own quote.
3. Apply quantity the same way on every charge.
4. At migration, build rules that reproduce each merchant's current totals.
5. Apply a shipping discount to the shipping charged, whatever its source (phase or rate table), on every charge it covers.
**Today (confirmed on a running copy 2026-12-07):** renewals charge step shipping times quantity plus the campaign profile when a campaign flag is on; with the flag off, renewal shipping is not multiplied by quantity (DEF-025); profile thresholds use charge-1 discounts on every charge, including step 1's quantity discount, and leave out sticky dunning (DEF-010); an order below the lowest tier ships free (DEF-065); an offer-level shipping code reduces only the step's own shipping, so it takes nothing off profile shipping, and nothing off any renewal when the campaign flag is off (DEF-080).
**Acceptance:**
- Given free shipping over 50.00, when a renewal's own quote is 49.00 after discounts, then shipping is charged.
- Given quantity 2 and a per-item rate of 5.00, when any charge is priced, then shipping is 10.00.
- Given profile shipping of 10.00 and an offer-level "10.00 off shipping" code, when the charge is priced, then shipping is 0.00 (today: 10.00, DEF-080).
**Covers:** C2; PAR-OFF-041, 042, 043; DEF-010, DEF-025, DEF-065, DEF-080.

## 4. Customer and staff actions

### FR-OFF-031 Skip a charge
**Business need:** customers skip a month instead of cancelling.
**The system must:**
1. Allow a skip only where the phase allows it, on a dated charge.
2. Let each phase state whether its length counts cycles or paid cycles; default cycles, so a skip uses one up, as today (D8, settled with D15).
3. Count the next date from the skipped charge's date.
4. End the plan when the skipped charge is the last of an ending phase and the skip uses it up (FR-OFF-004).
**Today:** skips are allowed on skippable, dated steps (`MY_Form_validation::transaction_can_skip` 4445 to 4467) and count as completed charges, so they use up a step; skipping a final charge completes the plan (`skip` 4899 to 4949; `schedule_transaction` 5414).
**Acceptance:**
- Given a six-charge plan and "uses one up", when charge 3 is skipped, then the plan ends after charge 6 with five paid.
- Given "does not use one up", when charge 3 is skipped, then seven charges are scheduled in all.
**Covers:** C18; PAR-OFF-048, 049.

### FR-OFF-032 Pause and resume
**Business need:** customers pause for travel or budget and come back.
**The system must:**
1. Let a paused subscription carry an optional resume date.
2. Not advance phases or use up charges while paused, unless the merchant's skip rule says paused periods count.
3. Keep an unpaid charge owed through a pause; a pause never forgives a decline.
4. Let a paused subscription resume even if the offer no longer allows new pauses.
5. Reschedule the next charge on resume from the resume date or keep the original schedule (merchant setting; default the original schedule, as today: unpausing reschedules nothing).
**Today:** pause skips every renewal that comes due, including retries, without checking "skippable"; the plan moves through steps and can complete while paused (`controllers/Batch.php` 278 to 343; `get_scheduled_pause` 721 to 735). Unpause reschedules nothing and requires the offer to still allow pause (`MY_Form_validation` 4011).
**Built as (FR-FND-003):** trigger: the resume date; condition: the subscription is still paused; action: resume and set the next charge's trigger.
**Acceptance:**
- Given a subscription paused at phase 2 with a declined renewal waiting a retry, when the retry date passes, then the amount stays owed (today: forgiven).
- Given a pause across where phase 6 would end the plan, when the customer resumes, then they are still on phase 2.
- Given the merchant turned pause off, when a paused customer resumes, then it is allowed (today: refused).
**Covers:** C19; PAR-OFF-050, 051; DEF-028, DEF-029.

### FR-OFF-033 Swap offer
**Business need:** customers move to another plan without cancelling.
**The system must:**
1. Allow swaps only to offers on the offer's swap list.
2. Place the customer on the same phase number in the new offer; where it has none, apply the merchant's fallback: refuse (default, today), last phase, or first phase (D9).
3. Rebuild the waiting charge on the same date through the quote, keeping discounts that still apply.
**Today:** the same step number is required, otherwise "Unable to swap offer" (`swap_order_offer` 9533, 9592); swap lists are enforced (`MY_Form_validation` 4406); a retry's recovery discount is dropped.
**Acceptance:**
- Given a customer on phase 3 swapping to a two-phase offer with fallback "refuse", then it is refused; with "last phase", then they start on phase 2.
- Given a waiting retry with a recovery discount, when the customer swaps, then the discount is kept (today: dropped).
**Covers:** C21; PAR-OFF-052; DEF-030.

### FR-OFF-034 Swap item and change quantity
**Business need:** customers change flavour or quantity between charges.
**The system must:**
1. Rebuild the waiting charge through the quote, keeping discounts that still apply.
2. Follow the merchant's capture setting for every rebuilt charge.
**Today:** both cancel and recreate the waiting charge, dropping a retry's recovery discount; a quantity change always creates a sale while swaps keep an authorisation under delayed capture (`swap_order_offer_item` 9601 to 9670; `change_order_offer_quantity` 9850 to 9900, 9882; to confirm).
**Acceptance:**
- Given delayed capture, when a customer changes quantity, then the rebuilt charge is an authorisation.
**Covers:** C21; PAR-OFF-053; DEF-030, DEF-031.

### FR-OFF-035 Expiry
**Business need:** memberships and fixed-term subscriptions end on a date.
**The system must:**
1. Set an expiry date from a date rule, counted from the first successful charge; renewals do not move it (stated as today).
2. Expire on that date in the merchant's time zone, not before.
3. Apply expiry only to the states the merchant's policy names; a completed plan stays complete.
4. Send the reminder as a notice rule (FR-OFF-043).
**Today:** fixed term from first activation (`process` 5081 to 5089); the job expires anything due before the day after tomorrow, so up to two days early, and switches complete and paused subscriptions to expired (`Order_offer_m::get_scheduled_expired` 550 to 553); reminder 14 days before, active only.
**Built as (FR-FND-003):** trigger: the expiry date in the merchant's time zone; condition: the subscription is in a state the policy names; action: end with status expired. The reminder is a notice automation (FR-OFF-043).
**Acceptance:**
- Given an expiry date of 10 June, when the job runs on 8 June, then nothing expires (today: it does).
- Given a completed plan with an expiry date, when the date passes, then it stays complete.
**Covers:** C22; PAR-OFF-054; DEF-032, DEF-033.

### FR-OFF-036 Reactivation
**Business need:** customers come back after cancelling, expiring or finishing.
**The system must:**
1. Reactivate a cancelled or expired subscription from where it stopped, resetting expiry when it has passed or staff ask.
2. Undo a staff end (FR-OFF-005).
3. Refuse to reopen a plan whose phases were all billed, unless the merchant picks a phase to resume from.
4. Allow reactivation on a retired offer version (FR-OFF-055).
**Today:** refuses a plan completed by its final step; clears a staff end; resets expiry only if passed or asked (`reactivate_order_offer` 9208 to 9249); refused when the offer is inactive (`MY_Form_validation` 3687).
**Acceptance:**
- Given a plan ended by a staff end at phase 3, when reactivated, then the next charge is phase 4.
- Given a fully billed plan, when reactivated with "resume from phase 2", then phase 2's next charge is scheduled.
**Covers:** C5, C22; PAR-OFF-011, 012, 054.

### FR-OFF-037 Cancel
**Business need:** customers and staff end subscriptions, with the reason recorded.
**The system must:**
1. Cancel immediately with a reason and who did it, cancelling waiting charges, every shipment not yet released (including those of charges already paid, which keep their money unless refunded), and any open outside dunning attempts.
2. Record whether the cancellation followed a decline ("passive") or a request ("active").
3. Emit a cancellation event and the cancel notice.
4. Offer cancel at the end of the paid period beside immediate cancel (D10, decided 2026-12-07); the merchant chooses which customers get it in self-service; staff can do either.
5. Keep cancel as one direct action in the self-service API (FR-CUS-013) that no policy or client flow can switch off or make depend on another step; a cancel flow may offer alternatives first, and the customer can still cancel directly (compliance basis, `docs/decisions.md` 2026-12-08).
6. Record the reason and the outcome of each cancel attempt: saved, with the action that saved it (pause, skip, swap, discount, frequency change), or cancelled; available to retention reporting.
**To check before Webdra designs the cancel flow:** state auto-renewal limits on save attempts (California's current rule).
**Today:** immediate; reason, user and date recorded; notice, postback and event sent; outside dunning attempts cancelled (`cancel_order_offer` 8947 to 9024); one gateway gets an extra step (8999 to 9004; to confirm). Not in doc 14's catalogue.
**Built as (FR-FND-003):** cancel at the end of the paid period is an automation: trigger: the end of the paid period; condition: the cancellation is still requested; action: end. Immediate cancel is an action.
**Resolution policy (FR-FND-016):** trigger: a cancel request; Billing supplies the actions a save flow may offer (pause, skip, swap, discount, frequency change) and the save flow itself is Webdra's; default: cancel; the direct cancel is part of the floor and no policy can hide it.
**Acceptance:**
- Given an active subscription, when the customer cancels, then waiting charges and shipments are cancelled, the reason is stored and one cancellation event is emitted.
- Given a plan with a cancel flow in Webdra, when the customer calls cancel directly through the API, then the subscription is cancelled with no other step required.
- Given a customer who starts a cancel and accepts a pause, when the pause is applied, then the attempt is recorded as saved by pause, with its reason.
**Covers:** C41 (new); PAR-OFF-059; doc 18 §3.2 (new).

### FR-OFF-038 Add a free shipment
**Business need:** service teams send a replacement or bonus box without a charge.
**The system must:**
1. Let staff or the customer add a free shipment where the offer allows, with an option to move later dates.
**Today:** adds a free shipment to the latest successful charge; a "reschedule" option moves later dates (to confirm which) (`controllers/Order_offer.php` 1921; `RewardUtil::add_order_offer_shipments`).
**Acceptance:**
- Given an offer allowing it, when staff add a shipment without rescheduling, then one free shipment is created and the next charge date is unchanged.
**Covers:** C23; PAR-OFF-055.

## 5. Fulfilment and returns

### FR-OFF-039 When goods are released, and what ships
**Business need:** merchants must know when goods leave relative to payment, and what goes in each box.
**The system must:**
1. Release shipments on a successful charge, or on an authorisation where the merchant chooses to ship before capture, stated per merchant.
2. Decide shipping per item: non-shippable items are left out without stopping the rest.
3. Ship the signup's override item or the item's substitute on the first charge, and the swapped item on a recovered retry.
4. Ship only product types that ship (products, items, dynamic items); gift card phases issue gift cards (FR-OFF-048).
5. Not ship a gift subscription until it is due to the recipient (FR-OFF-049).
**Today:** ships on success, and on authorisation under automatic capture (`set_shipment_types` 7930 to 7938); on Vrio one non-shippable item drops its whole warehouse group (`get_cycle_connection_items` 8018 to 8026); item substitutions as above (7984 to 8001).
**Built as (FR-FND-003):** as FR-FUL-002: trigger: the charge succeeded, or was authorised where the merchant ships before capture; action: release.
**Acceptance:**
- Given a bundle of a shippable item and a digital item, when charged, then the shippable item ships (today on Vrio: nothing from that group ships).
**Covers:** C32; PAR-OFF-060, 064, 068; DEF-034.

### FR-OFF-040 Prepaid: several shipments per charge
**Business need:** customers prepay three months and receive three boxes.
**The system must:**
1. Let a phase ship N shipments per charge on an interval or a shipping date rule using the subscription's anchor day.
2. Work each shipment's date independently of how items are split across warehouses.
3. Let customers skip a prepaid shipment where the phase allows: later shipments and the next charge move one slot, and all N are still delivered.
**Today:** N shipments per charge (`schedule` 8050 to 8213); dates drift when items go to two warehouses (8134 to 8160; to confirm); a prepaid shipment skip moves later shipments and the next charge (`reschedule_prepaid_shipment` 8214 to 8329).
**Acceptance:**
- Given three shipments 30 days apart, when the second is skipped, then three shipments are still delivered and the next charge moves 30 days.
**Covers:** C16, C18; PAR-OFF-061, 065; DEF-035.

### FR-OFF-041 Fulfilment delay and quantity rules
**Business need:** merchants batch shipments on set days and send a larger first box.
**The system must:**
1. Delay shipments by a date rule or a number of hours; optionally not on the first shipment of the first charge, which then ships when the charge is made. No shipment is dated before its order.
2. Schedule a recovered retry's shipments from the original attempt's date when a delay rule exists.
3. Let a fulfilment quantity replace each item's quantity (still times the subscription's quantity), optionally on the first shipment of each charge only, stated as such.
**Today (confirmed on a running copy 2026-12-07):** as above (`schedule` 8109, 8155 to 8166; `get_cycle_connection_items` 8008 to 8014); a delay in hours is added to each shipment's date when it is stored (`_shipment_id` 7869); "not on the first shipment" takes the delay rule's date in the current month instead of now, so the first shipment is delayed or dated before the order (DEF-081).
**Built as (FR-FND-003):** a delayed shipment is a release automation: trigger: the delay rule's time; condition: the invoice lines it fulfils are still paid (not refunded, voided, reversed or disputed; FR-FND-005 item 5); action: release.
**Acceptance:**
- Given a fulfilment quantity of 3 "first shipment of each charge", quantity 2, three shipments per charge, when charges 1 and 2 ship, then each charge's first shipment has 6 units and the others the normal quantity.
- Given a delay rule "15th of next month" with "not on the first shipment", when a customer signs up on the 7th, then the first shipment is dated the 7th (today: the 15th; with "1st of next month", the 1st, before the order; DEF-081).
**Covers:** C15, C17; PAR-OFF-062, 063; DEF-081.

### FR-OFF-042 Return policy
**Business need:** returned goods lead to a refund, a cancellation or both, by the merchant's policy.
**The system must:**
1. Let a return policy set, for authorised returns inside their window, after it, and without authorisation: refund a percentage and cancel, or cancel only.
2. Limit refunds to what is left on the charge and on the subscription.
3. State the rule for partial returns, and record what actually happened.
4. Refund what was paid for the returned items, found through the delivery-to-payment chain (FR-OFF-061); never by step number, charge number or a trial flag. A return before the customer has paid for the items refunds nothing.
5. Let the policy end the plan when the first shipment is returned (today's "cancel on trial return", stated without trials).
**Today:** as 1 and 2 (`Ship::process_return` 862 onward; `calculate_refund` 1220 onward); a partial return refunds nothing and cancels with the note "already refunded" (875, 888 to 893); the trial rule as 4 (825 to 855).
**Acceptance:**
- Given a policy "refund 80% and cancel" inside the window, when the whole shipment comes back, then 80% of the charge is refunded and the subscription cancelled.
- Given a partial return, when processed, then the stated partial-return rule applies and the note says what was done.
**Covers:** C7, C35; PAR-OFF-066, 067; DEF-036.

## 6. Notices, webhooks and events

### FR-OFF-043 Notices are rules on events
**Business need:** customers get the emails and messages the merchant configured, from one place.
**The system must:**
1. Send notices from rules on events (charge succeeded, first charge, gift claimed, refund, void, cancel, reactivate, pause, resume, expired, expiry reminder, shipped, delivered, fulfilment, RMA, return, decline, gift), scoped to an account, channel, offer or phase.
2. State which rules fire together for one event and the precedence between scopes.
3. Let a phase's charge notice skip the first charge.
4. Not send charge notices for authorisations until capture.
**Today:** 16 notice fields on the offer and 5 on the step, plus campaign notices; on a successful charge the step notices and, on charge 1, the offer's initial-charge or gift-claim notices fire, so a signup can send three (`_process_result` 5313 to 5355); shipped uses step, then offer, with the campaign's possibly as well (`Ship.php` 686 to 708); a campaign order notice is commented out (5367 to 5370); precedence for other events to confirm.
**Built as (FR-FND-003):** each notice rule is an automation on an event, scoped to an account, channel, offer or phase; action: send (FR-NOT-002).
**Acceptance:**
- Given a phase charge notice set to skip charge 1 and an offer first-charge notice, when charge 1 succeeds, then only the first-charge notice is sent; when charge 2 succeeds, then the phase charge notice is sent.
**Covers:** C36; PAR-OFF-069, 071.

### FR-OFF-044 "Before charge" notices catch up
**Business need:** customers expect, and some rules may require, a reminder before a renewal.
**The system must:**
1. Send a "N days before charge" notice on the first run on or after N days before the charge, until the charge runs (D11).
2. Send it once per charge, or once per phase when set.
3. State whether paused subscriptions receive it.
**Today:** sent only when the charge is exactly N days away on the day the job runs; first attempts on active subscriptions only (`Responder_m::get_scheduled` 453 onward).
**Built as (FR-FND-003):** trigger: N days before the charge; deadline: the charge runs; a trigger whose time has passed fires at the first chance before the deadline.
**Acceptance:**
- Given a 5-day notice, when the job does not run on the 5th day before and runs on the 4th, then the notice is sent on the 4th (today: never).
- Given a charge moved to 3 days away, when the job runs, then the notice is sent.
**Covers:** C36; PAR-OFF-070; DEF-037.

### FR-OFF-045 Webhooks are versioned, signed and retried
**Business need:** merchants' systems must receive every event reliably and safely.
**The system must:**
1. Publish events as versioned webhooks with a published schema, signed, retried with backoff, and logged without personal data; delivered by rETL (FR-FND-008 item 3).
2. Carry data in the body, never personal data in the URL.
3. Offer a compatibility adapter that reproduces the old postback URL formats during migration, for merchants who need it.
**Today:** postback URLs on the step (charge succeeded) and the offer (cancel, reactivate, expire) carry name, addresses, phone, email and card last four in the query string; sent with a 1-second timeout, no retry, full URL logged (`postback_request` 13475 to 13494; `transaction_postback` 13553; `order_offer_postback` 13606); dates labelled "EST".
**Acceptance:**
- Given a merchant endpoint down for 10 minutes, when a charge succeeds, then the webhook is delivered after it recovers.
- Given any webhook, when logged, then no customer personal data appears in the log.
**Covers:** C37; PAR-OFF-072; DEF-038.

### FR-OFF-046 One event per change, for every merchant and entry point
**Business need:** integrations must see every subscription change the same way, whether it came from a screen, the API or a scheduled job.
**The system must:**
1. Emit one versioned event per change (activated, paused, resumed, swapped, quantity changed, frequency changed, cancelled, expired, reactivated, plan completed, charge succeeded, charge skipped), the same for every merchant.
2. Emit events from scheduled jobs exactly as from screens and the API.
**Today:** an older "order offer updated" event with a type for most actions; newer per-change events only on 15 named hosts and never from batch jobs (`config/constants.php` 124; `Order_m` 2458 to 2480); no event for completion.
**Acceptance:**
- Given a subscription expiring through the scheduled job, when it expires, then one "expired" event is emitted.
- Given a plan reaching its end, then one "plan completed" event is emitted.
**Covers:** C5, C37; PAR-OFF-073, 074; DEF-039.

## 7. Rewards, gift cards, gifting and upsells

### FR-OFF-047 Rewards to customer balance
**Business need:** merchants reward loyalty with store credit.
**The system must:**
1. Let a phase award a flat amount, a percentage of the order's other lines, or both, to the customer's balance when its charge succeeds, with an expiry in days.
2. State what a refund of that charge does to the reward.
**Today:** flat reward on success (5256 to 5270); percentage of the order's other lines for the same charge number, excluding shipping (`calculate_rewards` 6203; `Order_m::get_reward_total` 2761 to 2769); no reversal on refund found (to confirm).
**Acceptance:**
- Given a 5.00 flat reward with 90-day expiry, when the charge succeeds, then the balance rises by 5.00 expiring in 90 days; when that charge is refunded, then the stated refund rule applies.
**Covers:** C31; PAR-OFF-075; DEF-040.

### FR-OFF-048 Gift card products
**Business need:** merchants sell gift cards like any product.
**The system must:**
1. Issue one gift card per unit when a gift card charge succeeds, with the product's amount and expiry.
2. Generate codes with a cryptographically secure generator, long enough to make guessing impractical, and limit redemption attempts.
**Today:** one card per unit (5279 to 5307); code is three random digits, the Unix time and three random digits (5301).
**Acceptance:**
- Given quantity 2 of a 25.00 gift card, when charged, then two cards of 25.00 are issued with unguessable codes.
**Covers:** C31, C32; PAR-OFF-068, 076; DEF-041.

### FR-OFF-049 Gift subscriptions
**Business need:** customers buy a subscription for someone else.
**The system must:**
1. Accept gift details (recipient, message, date) only on offers that allow gifting.
2. Hold shipments until the gift is claimed or its date comes, as the merchant sets.
3. Let a recipient claim a one-time gift into their own subscription, and a recurring gift through checkout, sending the claim notices to recipient and giver.
4. Show the gift's claim status.
**Today:** the API accepts gifts on any offer; "giftable" only controls the storefront (`_order_offers` 2611 to 2621; `CartUtil.php` 361); no shipment while a gift date is set (8067); claims as in 3 (`RewardUtil::claim_gift_card` 722 onward; to confirm the checkout claim); status "Claimed" or "Unclaimed".
**Acceptance:**
- Given an offer that does not allow gifting, when an API call sends gift details, then it is refused (today: accepted).
**Covers:** C24; PAR-OFF-077, 085; DEF-043.

### FR-OFF-050 Upsells
**Business need:** merchants offer add-ons before checkout, after purchase and on renewals.
**The system must:**
1. Let an offer list upsells for each moment, and state whether the API enforces the lists (proposed: enforced).
2. Let an upsell take its parent's per-unit price for the first charge when the items match, with discounts still applying, and its own phase price on renewals.
3. Show prices in the charge's currency.
**Today:** lists are served to the storefront; the API check is commented out (3301 to 3316); renewal upsells are a list only; parent price as in 2, with a hard-coded "$" label (`controllers/Util.php` 400 to 416; `_order_offers` 2532).
**Acceptance:**
- Given an upsell not on the parent's lists, when added through the API, then it is refused.
- Given a parent-priced upsell, when it renews, then it uses its own phase price.
**Covers:** C33; PAR-OFF-078, 079; DEF-042.

## 8. Eligibility and where an offer is sold

### FR-OFF-051 One per customer, within a period
**Business need:** introductory offers are limited to one per customer.
**The system must:**
1. Refuse a second subscription to the offer for the same customer, optionally within N hours of the previous one.
2. State what identifies the same customer (customer record today; email and payment fingerprint as options).
3. Let test payment methods bypass, as today.
**Today:** by customer record, the period counted from the previous subscription's order date, which is rewritten at activation (`Sublyticsbilling.php` 3319; `Order_m::one_per_customer_order_offer` 682).
**Acceptance:**
- Given a 72-hour limit, when the same customer orders again 24 hours later, then it is refused; 100 hours later, then it is accepted.
**Covers:** C25; PAR-OFF-056.

### FR-OFF-052 One per card
**Business need:** stop the same card claiming an introductory offer repeatedly.
**The system must:**
1. Compare the payment provider's card fingerprint, including wallet payments (D12; needs the Vrio Vault team).
**Today:** compares vault tokens, so a card saved again under a new token passes; wallets are not checked (`valid_one_per_card` 6153 to 6165).
**Acceptance:**
- Given a card used once, when it is entered again as a new token or through a wallet, then the order is refused.
**Covers:** C25; PAR-OFF-057.

### FR-OFF-053 Where an offer is sold
**Business need:** merchants sell offers on chosen channels, or everywhere.
**The system must:**
1. Let sales channels list offers, with "all channels" as a channel setting; upsells allowed through their parent.
**Today:** offers listed on campaigns or marked usable on every campaign (`MY_Form_validation` 1227 to 1235; `Campaign_m` 324, 354).
**Acceptance:**
- Given an offer not listed on a channel, when ordered there, then it is refused unless the channel sells all offers.
**Covers:** C26; PAR-OFF-058.

## 9. Offer versions and records

### FR-OFF-054 Offers are versioned
**Business need:** a merchant changes an offer without silently changing what existing customers pay.
**The system must:**
1. Create a new version whenever a live offer changes.
2. Keep existing subscriptions on their version by default; let the merchant move them at their next phase or now (D13).
3. Keep full history of every version and who changed what.
**Today:** every edit reaches every existing subscription at its next charge creation; revisions are history only (`Offer_m::revision` 233 to 238, `revision_cycle` 791 to 796; `offer_cycle_load_last` 697).
**Resolution policy (FR-FND-016):** trigger: a price or offer change reaching existing subscribers; options: keep their version, move at the next phase with notice, ask for consent before moving; default: keep (D13).
**Acceptance:**
- Given 500 subscriptions on version 1, when the merchant raises phase 2's price as version 2 with "keep", then their charges stay at the old price and new signups get the new one.
**Covers:** C40; PAR-OFF-088.

### FR-OFF-055 Retiring a version
**Business need:** merchants stop selling an offer while still serving its customers.
**The system must:**
1. Block new signups and swaps to a retired version (D14).
2. Never block renewals, reactivation, swaps away, staff retries or discounts on existing subscriptions.
**Today:** renewals continue, but reactivation, swaps both ways, staff retries of declined charges and discount codes are refused (`MY_Form_validation` 3687, 3720, 3757, 4406, 5302; `valid_discount_code` 5947); new signups through the API are accepted and charged (DEF-077, confirmed on a running copy 2026-12-07).
**Acceptance:**
- Given a retired version, when staff retry a customer's declined charge, then it runs (today: refused).
- Given a retired version, when an integration posts a new order on it, then the order is refused with the reason (today: accepted and charged, DEF-077).
**Covers:** C40; PAR-OFF-083; DEF-045, DEF-077.

### FR-OFF-056 Quick setup
**Business need:** merchants create simple offers in one step.
**The system must:**
1. Offer a quick setup that creates phases and prices, with its defaults shown before saving.
**Today:** creates steps and stores nothing else; recurring quick setup starts the clock from the day the charge ran at hour 0 (`controllers/Offer.php` 502 to 548).
**Acceptance:**
- Given a quick setup for "$29 monthly", when saved, then one phase is created and its schedule's start rule is shown.
**Covers:** C1; PAR-OFF-089.

### FR-OFF-057 Store-front content on the offer
**Business need:** any store or channel can present the offer the same way.
**The system must:**
1. Hold the customer-facing name, terms and code on the offer, and the description, images, URL and categories on the catalogue product the offer sells; serve both through the API so any store can show them (D18).
2. At migration, move each offer's description, images, URL and categories to its product; where offers of one product differ, list the differences for the merchant.
**Today:** stored on the offer and served to screens and storefronts; no billing code reads them.
**Acceptance:**
- Given an offer's title and terms, when a store asks for the offer, then they are returned with its product's description and images.
- Given two offers of one product, when a store asks for either, then the same description and images are returned.
**Covers:** C38; PAR-OFF-086.

### FR-OFF-058 What a subscription shows
**Business need:** staff and customers must see correct upcoming charges and the subscription's state.
**The system must:**
1. Show upcoming dates and amounts from the same calculation as the charge (the 12-month preview), including quantity, discounts, variant prices, phase changes and tax.
2. Show the subscription's prepaid shipments, gift status, upsell parent, cancellation type and audit details through the API.
**Today:** the next charge comes from the waiting charge; later figures use the current step alone (length in days, price plus shipping), so they are wrong for date rules, quantity, discounts and phase changes; frequency shows "Every 0 days" for date-rule steps (field definitions, `Fields.php`, function `order_offer`).
**Acceptance:**
- Given a monthly date-rule phase with quantity 2 and a 10% discount, when the subscription is shown, then the next three dates and amounts match the preview.
**Covers:** C16, C17, C24, C33; PAR-OFF-084, 085, 090; DEF-044.

## 10. Migration

### FR-OFF-059 Proof of parity before any merchant moves
**Business need:** merchants must get the same outcomes after migration, except where a change is stated.
**The system must:**
1. Run every acceptance scenario in this document on the old system and the new one before any merchant moves.
2. Pass only when results match, or each difference is listed as an intended change or a fix in this document.
3. Report coverage: every capability, interaction and old field mapped to a requirement and a scenario.
**Today:** no comparison exists; Vrio's framework tests new code against its own specification (decisions 2026-12-05); how parity is proven and who builds it is for the session with Drew.
**Acceptance:**
- Given the scenario set, when run on both systems, then every difference is either listed here or fails the migration gate.
**Covers:** all rows of the parity matrix; `docs/parity/offers-and-billing-coverage.csv`.

### FR-OFF-060 Settings whose meaning changes at migration
**Business need:** a merchant's subscriptions must behave as before on the first day after migration, even where the new default differs.
**The system must:**
1. Migrate each setting to the new option that gives today's outcome: skip uses up a charge (D8), swap fallback refuse (D9), customer prices for this charge only (D6), customer frequency persists (D5, today's outcome), today's discount order (D16), shipping rules reproducing current totals (D17), existing subscriptions moved onto one version per offer as it stands.
2. List, per merchant, every offer whose stored label and behaviour disagree (for example a "one-time" offer that renews) and require a decision before migrating it.
3. List settings that were hidden on most hosts (loop, completion status, delivery trigger) and are now visible.
**Today:** not applicable.
**Acceptance:**
- Given a migrated subscription that skips a charge, when it reaches its last phase, then it ends after the same number of charges as it would have on the old system.
**Covers:** PAR-OFF-002, 007, 025, 030, 048, 052, 080.

### FR-OFF-061 Every delivery traces to what paid for it
**Business need:** staff and the system can always say which payment paid for a shipment, so returns, refunds and reports are right for every offer shape.
**The system must:**
1. Record on every shipment line what it fulfils (product, quantity, period of the plan).
2. Record every amount owed as an invoice line that names the deliveries it pays for, including deliveries paid later (a trial box payable at conversion) and one line covering several shipments (prepaid).
3. Allocate every payment to invoice lines, including payments that recover a decline on a later attempt.
4. Write these links when the charge is created and the shipment released; refuse, in the database, a shipment line or goods invoice line without them, and a refund larger than what was paid for the lines refunded.
5. Show on a shipment what paid for it and what is refundable, and on a charge what it paid for.
6. Never find money by step number, charge number or flag (principle 8).
**Today:** a shipment points only to the charge that created it; returns of trial shipments are redirected to charge number 2 (`Order_m::eot_order_offer_transaction`).
**Acceptance:**
- Given a free trial box shipped on day 0 and a $59 charge on day 14 that recovered on its third attempt, when the box is returned on day 20 under "refund 100% within 30 days", then $59 is refunded from that charge.
- Given a prepaid 3-pack paid once, when shipment 2 is returned, then one third of the charge is refundable.
- Given a reship of a lost box, when the reship is returned, then the refund comes from the original charge, at most once.
**Covers:** PAR-OFF-066, 067; PAR-FUL-014; DEF-036 (partial returns follow the returned items' share).

### FR-OFF-062 Billing cycles, and what each programme follows
**Business need:** every charge, shipment and notice can be explained by the billing cycle that caused it, and merchants run both edition programmes (box of the month) and sequence programmes (a series in order) without confusion.
**The system must:**
1. Number each subscription's billing cycles from signup (cycle 1, 2, 3 …), one per due date, whatever happens in it; every attempt, payment, shipment and notice records the cycle it belongs to.
2. Keep each cycle's outcome: charged, declined, skipped, paused.
3. Call the offer's stages "phases"; a phase states whether its length counts cycles or paid cycles (D8; default: cycles, as today).
4. Let each programme state whether what ships and what it costs follow the cycle number (edition: skip cycle 2's box, receive cycle 3's) or the customer's progress (sequence: skip, and the next box is still phase 2); default: the cycle, as today.
5. Show "cycle" with its outcome on every screen, never a bare "charge N".
**Today:** "cycle" names the offer's steps (`offer_cycle`) and a charge counter that includes skips (`transaction_cycle`). A skip counts as a completed charge and moves to the next step (FR-OFF-031), so skipping behaves as an edition programme; postponing the charge date instead keeps the step and behaves as a sequence, but the programme cannot state which it is, and a postponement is not recorded as a missed cycle.
**Acceptance:**
- Given a sequence programme (phase 1 almonds, phase 2 peanuts, phase 3 chocolate), when a customer is charged in cycle 1, skips cycle 2 and is charged in cycle 3, then cycle 3 ships peanuts; given the same as an edition programme, cycle 3 ships chocolate.
**Covers:** PAR-OFF-064; C25 (renaming), D8, D9, D15.

### FR-OFF-063 Box selection per shipment
**Business need:** customers choose what goes in each box before it ships, merchants decide what happens when they do not, and every chosen item is charged, shipped, taxed and refunded as itself (doc 19).
**The system must:**
1. Hold one selection per box per shipment (several per cycle on prepaid plans), checked against the box rules of the subscription's version (FR-CAT-016) and priced with a quote; refuse an invalid selection with the reason.
2. Open the next selection when the previous one locks, pre-filled with the customer's standing selection if they saved one, otherwise by the box's policy; take the selection made at checkout as the first shipment's, never replaced by a policy.
3. Lock at the selection cut-off, a date rule from the shared engine (FR-OFF-011): a fixed day in the period, inclusive, in the merchant's time zone; or a set time before each subscriber's charge (default 48 hours, an estimate). A change after the lock applies to the next shipment, and the customer is told so.
4. At the lock, use in order: this shipment's own selection, the standing selection, then the merchant's policy: repeat the last selection (default), send the default selection, or hold for staff. A held box charges nothing and has a deadline (default 48 hours after the lock), whose missed-deadline action sends the default selection or skips the shipment with a notice. Never charge an empty box.
5. At the lock, run each chosen item's out-of-stock policy (FR-CAT-015), then check the box against its rules again; a box that no longer meets them is held. Before the lock, tell the customer an item ran out only inside the selection window (from the reminder to the cut-off).
6. Charge a box priced by its contents after the lock. Write one invoice line per chosen item, linked to its shipment line (FR-FND-005): a fixed price split across the items in proportion to their own prices by largest remainder (equally when every item is priced 0), surcharges added to their item's line; a box priced by its contents at each item's price less the tier discount.
7. On prepaid plans, write one invoice line per shipment at the charge (the price split across shipments by largest remainder) and split each into item lines that add up to it at that shipment's lock, moving no money.
8. Keep the locked selection tied to its invoice while the retry policy runs; a retry never rebuilds it. Reserve stock only where Billing's basic counter is the item's stock source (K1), and release it when the invoice closes unpaid.
9. Send notices as automations on the shipment: selection reminder (opens the selection window), box confirmed at the lock, choose again, held, substituted (with the price charged), item changed by the merchant.
**Today:** no build-a-box (doc 18 §3.6); fixed-day boxes use the signup cutoff (FR-OFF-015) and the fulfilment delay rule (FR-OFF-041).
**Built as (FR-FND-003):** the lock is an automation on the shipment: trigger: the cut-off; action: lock and price. A held box is an automation with a deadline whose missed-deadline action is the box's fallback.
**Resolution policy (FR-FND-016):** trigger: no selection at the cutoff; options: use the last selection, use the box's default selection, hold and ask the customer; default: the box's default selection.
**Acceptance:**
- Given a 6000 box with chosen items priced 2500, 2000 and 2000, when it is invoiced, then the lines are 2308, 1846 and 1846, and returning the second refunds 1846.
- Given policy "repeat the last selection" and a customer who did nothing, when the cut-off passes, then the previous selection is re-checked and used.
- Given policy "hold for staff" and no selection, when the cut-off passes, then nothing is charged, and 48 hours later the fallback runs if staff did nothing.
- Given a customer who checked out on the 19th with a selection, when the box locks on the 20th, then their checkout selection is used.
- Given a box charge declined after the lock, when the retry policy retries it, then the same selection and invoice lines are charged.
- Given a stock dip on day 2 of a 30-day cycle that has recovered by the reminder, then no "choose again" notice is sent.
- Given a 3-shipment prepaid fixed-price box of 9000, when charged, then three lines of 3000 are written, and each is split into item lines summing to 3000 at its own lock.
**Covers:** doc 18 §3.6 (new); doc 19 §5 to §8, §11, §13.

## 11. Agreement states

### FR-OFF-064 Agreement states, cycle states and the moves between them
**Business need:** every screen, report, partner and automation reads one meaning for where a subscription or order stands, every change happens only by a named action, and new behaviour (resolution policies, cancel at period end, pending approval, back-order) adds conditions rather than new states (doc 17 §5.2, a pre-Phase 1 requirement).
**The system must:**
1. Hold one **agreement state** per agreement, from this set only:

| State | Meaning | Market equivalent |
|---|---|---|
| **pending** | Signed up, not yet in force: the first payment is not settled (pending approval, FR-PAY-010; authentication outstanding), or the start date is in the future. Carries which | Stripe `incomplete`; Chargebee and Recurly `future` |
| **active** | In force: cycles are scheduled and charged. A trial is a phase label inside active, not a state (decided) | Stripe `active` and `trialing`; Chargebee `active`, `in_trial`; Recurly `active` |
| **paused** | In force, no new cycles (FR-OFF-032); a cycle already owed stays owed | Stripe and Chargebee `paused` |
| **ending** | In force until a set end date, then ends: cancel at the end of the paid period (FR-OFF-037 item 4), or a final phase with no renewal | Chargebee `non_renewing`; Recurly `canceled` |
| **ended** | No longer in force. Always carries a reason: **cancelled** (active or passive, by whom, why), **completed** (the last phase finished), **expired** (expiry date, FR-OFF-035), **did not start** (the first payment never succeeded) | Stripe `canceled`, `incomplete_expired`; Recurly `expired` |

2. Hold one **cycle state** per billing cycle (FR-OFF-062): **scheduled**; **held** with its reason (out of stock under its resolution policy, FR-CAT-015; no merchant account can take it, FR-PAY-006; waiting for the customer's choice, FR-FND-016); **charging**; **in collection** (declined, with retries or fallback still to run, FR-PAY-011, 035); **paid**; **failed** (collection ended unpaid); these four read the cycle's Sale (FR-FND-017): charging while its first attempt runs, in collection while it is open and collecting, paid when it is paid, failed when collection ended and its balance was voided, written off or kept owed; **skipped** (FR-OFF-031); **cancelled** (the agreement ended before it was charged). Shipments keep their own states (FR-FUL-001), back-ordered included (FR-CAT-015).
3. Derive, never store as states: **past due** (the agreement has an open Sale past its due date), with two values, **collecting** (retries, fallback or the customer's link running) and **not collecting** (collection ended, the balance kept owed), shown on the agreement and offered as a filter, across active, paused and ending alike; **collection stopped** (an open dispute, FR-PAY-034, or a held charge); **in trial** (the current phase is labelled trial).
4. Allow only these agreement moves, each by the named action (FR-FND-001), each raising one event:

| From | To | Action, and who may take it | Checks | What it starts or stops |
|---|---|---|---|---|
| (new) | pending | signup with a pending first payment or a future start: checkout, API, partner | the quote (FR-ORD-001) | the pending window or the start-date automation |
| (new) | active | signup with the first payment approved, or no payment due in the first phase | the quote | the first cycles; the welcome notice |
| pending | active | first payment approved; start date reached and charged: automation, customer link, staff | the first payment settled | the first cycles |
| pending | ended (did not start) | the pending window's deadline; a decline that may not be retried (FR-PAY-010): automation | none | the declined notice with a link to pay another way |
| active | paused | pause: customer (by self-service policy), staff, partner | the phase allows pausing | stops scheduling cycles; a cycle in collection keeps collecting |
| paused | active | resume: customer, staff, partner, or the resume date (automation) | none (a paused agreement may always resume, FR-OFF-032 item 4) | schedules the next cycle (from the resume date or the original schedule, FR-OFF-032 item 5) |
| active | ending | cancel at period end: customer (by self-service policy), staff, partner; or entering a final phase that does not renew | the agreement has a paid period running | the end-date automation; no further renewals; the confirmation notice |
| ending | active | keep my subscription (undo the scheduled cancel): customer, staff, partner | before the end date | removes the end-date automation; renewals resume as scheduled |
| ending | ended (cancelled or completed) | the end date (automation) | none | cancels unreleased shipments of unpaid cycles; the cancellation event |
| active, paused, ending | ended (cancelled) | cancel now: customer, staff, partner (active); retries and fallback exhausted (passive, FR-PAY-011, 035); the customer stopped the payment with their bank (passive, FR-PAY-011 item 5); a dispute or alert (FR-PAY-034) | the direct cancel is never refused (FR-OFF-037 item 5) | cancels waiting cycles and every unreleased shipment (FR-OFF-037 item 1); the cancel notice |
| active, ending | ended (completed) | the last cycle of a final phase is paid or skipped and nothing follows (FR-OFF-004): automation | none | the completion event |
| active, paused | ended (expired) | the expiry date (FR-OFF-035): automation | only states the merchant's expiry policy names | cancels waiting cycles; the expiry notice |
| ended (cancelled or expired) | active | reactivate: customer (by self-service policy), staff, partner, bulk | FR-OFF-036, the same checks on every path including bulk (DEF-088): a passed expiry is reset or the move is refused | reopens waiting cycles from where it stopped |
| ended (completed) | active | reactivate from a phase the merchant picks: staff | FR-OFF-036 item 3 | as above |

5. Refuse every move not in the table, naming the state and the action (for example: paused to ending is refused, because no paid period is running; cancel now is the move offered instead). "Did not start" is final: a new signup is needed.
6. Allow only these cycle moves: scheduled to held, charging or skipped; held to scheduled (reason cleared), charging or skipped (the resolution policy's default); charging to paid or in collection; in collection to paid or failed; scheduled, held or in collection to cancelled when the agreement ends. A cycle is charged only while its agreement is active or ending, or, for a cycle already in collection, paused (FR-OFF-032 item 3); the state and version are re-checked in the charge's transaction (FR-FND-003 item 4).
7. Record with every move who or what made it (customer, staff user, partner key, automation, AI operator for a user), when, the reason, and the agreement version.
8. Map the old system's ten subscription statuses at migration: Active to active, or pending where the order was never placed; Cancelled to ended (cancelled); Complete to ended (completed); Expired to ended (expired); Paused to paused; Partial to pending; Declined to ended (did not start); Archive to ended (cancelled, reason "archived in the old system", because archived subscriptions do not renew today, DEF-062; the merchant confirms at migration); Rejected and Removed are checkout lines that never became agreements and are not migrated as agreements (kept as order history).
9. While a cycle's Sale is open, hold the next cycle (held, reason "previous Sale owed") by default; the plan may choose "keep billing on schedule" instead, so each cycle bills while earlier ones are owed. On recovery, FR-OFF-017 decides the billing day.
10. When collection ends unpaid (retries and fallback exhausted, a stop rule, or the customer stopped the payment with their bank), apply the decline resolution policy's end-of-collection option (FR-FND-016): **cancel** (default, as today); **skip and continue**, cancelling after a set number of failed cycles in a row; **pause until the payment method is updated**, then charge the owed Sale and resume; or **stay active and keep it owed**. Settle the unpaid balance: voided when the agreement is cancelled, kept owed when it is paused or stays active; the merchant may choose written off instead of voided. Record the option and the disposition on the Sale and the agreement. A stop by the customer's bank always ends billing (FR-PAY-011 item 5), whatever the option.
11. When a payment method is updated (by the customer, staff or Vault's account updater), retry every open Sale of the agreements it pays at once (FR-PAY-011), and resume a paused-until-updated agreement when its owed Sale is paid.
**Today:** ten statuses in one field mixing agreement states (Active, Paused, Cancelled, Expired, Complete), checkout line states (Partial, Declined, Rejected, Removed) and a filing flag (Archive), which stops renewals (DEF-062); no pending, no cancel at period end, no past due; the renewal run reads only Active (PAR-ORD-023 and the status rows of the orders matrix).
**Built as (FR-FND-003):** each automated move (resume date, end date, expiry, the pending window, completion) is an automation on the agreement, cancelled when the agreement leaves the state it was set for.
**Reporting:** agreements by state, and ended agreements by reason (active and passive cancels apart); time spent pending and how many start; scheduled cancels and how many are undone before the end date; past-due agreements, how long they stay past due and how many recover; held cycles by reason and how each was resolved; past due by collecting and not collecting, with age; end-of-collection outcomes by option (cancelled, skipped and continued, paused until updated, kept owed) and how many later recovered; unpaid balances voided, written off and kept owed; a daily movement table (started, paused, resumed, scheduled to end, ended by reason, reactivated) for churn and retention.
**Acceptance:**
- Given an active agreement, when the customer schedules cancel at period end, then it is ending with the end date shown, no renewal is created, and on the end date it is ended (cancelled) and its unreleased unpaid shipments are cancelled.
- Given an ending agreement, when the customer chooses to keep it before the end date, then it is active, the end-date automation is gone and the next renewal is scheduled as before.
- Given a paused agreement, when cancel at period end is requested, then it is refused naming "paused" and cancel now is offered.
- Given an active agreement whose renewal is in collection, when its state is read, then it is active and past due; when a retry succeeds, past due clears and the cycle is paid.
- Given a renewal retry due at 10:00 and a cancel now at 09:59, when the retry fires, then no charge is made and the cycle is cancelled.
- Given a checkout in pending approval whose window ends without approval, then the agreement is ended (did not start) and the customer is emailed a link to pay another way.
- Given an expired agreement whose expiry date has passed, when it is reactivated in bulk without resetting expiry, then the move is refused with the same reason as a single reactivation.
- Given an out-of-stock hold on cycle 6, when the agreement's state is read, then it is active and cycle 6 is held with reason "out of stock".
- Given a renewal Sale open and collecting and the default hold, when the next cycle's date comes, then that cycle is held with reason "previous Sale owed" and no new Sale is created.
- Given the end-of-collection option "skip and continue, cancel after 3", when three cycles in a row end unpaid, then the agreement is cancelled with reason "3 failed cycles in a row" and each unpaid balance is voided.
- Given the option "pause until the payment method is updated", when collection ends, then the agreement is paused and the Sale stays open, not collecting; when the customer updates the card, the Sale is charged at once and, when paid, the agreement resumes.
- Given an option of "stay active and keep it owed" and a decline with Mastercard advice code 21, when it arrives, then billing ends anyway, as the bank stop requires.
- Given an old subscription with status Archive, when migrated, then it becomes ended (cancelled, "archived in the old system") unless the merchant confirms otherwise.
- Given any move not in the table, when requested through any client, then it is refused naming the current state and the action.
**Covers:** PAR-ORD-023; DEF-062; DEF-088; doc 17 §5.2 (agreement states); decisions 2026-12-11 (past due, end of collection, choices 2 to 5 confirmed).

## 12. Usage billing (built in Phase 5; its foundation from Phase 1)

### FR-OFF-065 Usage on plans, and closing a period
**Added:** 2026-12-11 (JB: decisions of 2026-12-11; gaps drafted for review).
**Business need:** merchants sell metered services (API calls, messages, seats used) alone or on top of a fixed fee, and customers see what they will owe before the bill.
**The system must:**
1. Let a plan phase carry usage prices (FR-CAT-017) alongside its fixed price: fixed fees bill in advance, usage in arrears for the period just ended (FR-FND-017 item 2).
2. Take usage events through the API and rETL adapters: the customer or agreement, the meter, the quantity, the time and an idempotency key. A repeated key is ignored. An event for a closed period is accepted until its grace window (tenant setting, default 24 hours); a later one goes to the current period, marked late.
3. Close each period by automation at its end plus the grace window: total each meter, price it by the plan version's usage prices, write Sale lines in arrears with the totals and a link to the events behind them, then charge as any Sale.
4. Notify the customer and the merchant at set shares of an allowance or a spend (for example 80% and 100%), and optionally bill early, mid-period, when unbilled usage passes a set amount.
5. Show the current period's usage and estimated charge through the API, for the portal and for agents.
6. Allow pay-per-use without an agreement (agents paying per call, for example through x402 or Stripe's machine payments) as one Sale with one usage line per paid call, through Vault or the provider: not built until a merchant needs it; the model allows it.
**Today:** no usage billing (doc 05 §1.4).
**Reporting:** usage by meter, plan and customer per period; usage revenue and its share of the bill; overage; late events; threshold notices and early bills; usage trend ahead of the bill.
**Acceptance:**
- Given the same usage event sent twice with one idempotency key, when March closes, then it is counted once.
- Given an event for March arriving on April 2 at 02:00 with a 24-hour grace window, when it arrives, then it is in April's total, marked late.
- Given a customer at 80% of an included allowance, when the event that crosses it is recorded, then the customer and the merchant are notified once.
**Covers:** doc 05 §3.3 (consumables and metered service); doc 17 §12 Phase 5.

### FR-OFF-066 Prepaid credits
**Added:** 2026-12-11 (JB: decisions of 2026-12-11; gaps drafted for review).
**Business need:** customers prepay for usage and draw it down, and merchants hold the money as owed service until it is used.
**The system must:**
1. Sell credits (an amount or units) as a Sale; hold them as a balance in the ledger (as customer balance, FR-ORD-016) with expiry rules.
2. Draw usage down from credits at period close or as events arrive (a plan setting); bill what credits do not cover as overage, or refuse the usage, by the plan.
3. Top up automatically when the balance falls below a set amount, by the saved method, with a cap per period.
4. Report credits as owed service until used or expired, never as revenue when bought.
**Today:** customer balance exists for rewards and credits (PAR-ORD-057); no prepaid usage.
**Reporting:** credits sold, used, expired and outstanding; top-ups; overage billed after credits.
**Acceptance:**
- Given a top-up rule "add $50 below $10" and a balance falling to $5, when the event is recorded, then one $50 top-up is charged; at the period cap, none is charged and the customer is notified.
**Covers:** doc 05 §3.3 (prepaid credits and top-ups).

## Not in this document

- **Mapping to outside billing platforms** (C39, PAR-OFF-087): integrations domain (doc 08).
- **Routing at checkout, on renewals and per offer** (doc 14 §2.6; DEF-009, corrected 2026-12-05: the offer's route choice is dead but its hidden route still drives a child merchant retry): `docs/requirements/payments-and-routing.md`.
- **Dunning profile design** (beyond the links in FR-OFF-017 and FR-OFF-027): payments and routing domain.
- **Exports and screens** (DEF-012 admin-only columns in exports; DEF-013 screens failing on load): permissions and Workspace screens, not this domain.
- **Competitor additions** (proration, test clocks, end-of-period cancel): listed separately after this domain is agreed; usage and tiered prices are section 12. Build-a-box is FR-OFF-063 and FR-CAT-016 (doc 19).
