# Parity matrix: payments and routing (on paper)

**Status:** batches 1 (routing links carried over from offers and billing) and 2 (retry after a decline) drafted 2026-12-05. Row shape as offers and billing; coverage denominator decided (below). Verdicts not yet walked; decisions they raise are held with D1 to D18 until the whole review is done (`docs/decisions.md`).
**Old system read at:** `sublytics` `0a3a5a6db`. Every old result below was re-read from code, not taken from doc 02 or doc 14.
**New design compared:** `docs/plan/02-payment-orchestration.md` §4 (target design: `route`, `classify`, `next`, counters and health), doc 14 §2.6 "In the new model", doc 11.
**Machine-readable copy:** `payments-and-routing.csv` from `tools/parity_matrix_csv.py payments-and-routing`, then `payments-and-routing-coverage.csv` from `tools/parity_coverage_payments.py`. Both run from the repository root after each batch.

## How to read a row

As `offers-and-billing.md`: **Old result** is what the code does, with *read from code* or *to confirm*; **New result** is what the compared design does, with its section; **Verdict** is *match*, *intended change* or *design gap*; **Covers** names the interaction rows, capabilities and fields.

## Coverage

**Denominator (decided by Claude 2026-12-05, a review-method choice; `docs/decisions.md`).** Counted from `inventory/generated/fields.csv` (live form fields, not commented out) and doc 02:
- **Form fields, 215 (corrected from 212, an addition error; the tool counts them):** merchant (gateway account) 78, route 32, route merchant 26, dunning step 17, dunning profile 12, merchant group 10, BIN profile entry 9, BIN profile 8, ruleset 6, gateway response code 4, gateway 3, order 3DS record 10 (the 3DS result a routing rule reads).
- **Gateway library settings (corrected 2026-12-05):** not "15 unique names". Of the 15 field names, 14 are numbered slots (`gateway_variable_1` to `14`, 290 live fields across the libraries) whose meaning differs per gateway: 125 distinct labels. Each label is classed as connector configuration (credentials, endpoints, account IDs: Vrio Vault's connector, out) or business behaviour (counted, one row per behaviour across gateways). A rough first pass puts about 20 to 25 labels in business behaviour (3DS attempt, exemptions and fallback, no security code, duplicate signup, MOTO, installments, billing agreements, "disable automatic payments", card verification, decline status). The classification is done in the batch on the execute stage and listed there. `merchant_bypass_zero_auth` is counted (PAR-OFF-013).
- **Route pipeline:** the 5 override paths and 12 steps (doc 02 §2.2). **Outcome stages:** eligibility, route, execute, classify, decide, side effects (doc 02 §1, §2). **Retry mechanisms:** each listed in doc 02 §2.5, plus the two found in batch 1 (checkout reattempt, child merchant).
- **Out, with where they go:** connection fields (integrations domain), permission groups (Workspace), fulfilment routers (fulfilment domain), route log and route test screens (screen only; covered by the "every decision recorded" rule), card storage (Vrio Vault).
- Computed by `tools/parity_coverage_payments.py`: a field counts only when a row's Covers line names it after its form's label; a name that is not a live field stops the tool (mutant: a misspelt field); a pipeline item, stage or mechanism mapped to a row that does not exist stops it (mutant: a renamed row).

**At batch 2 (2026-12-05):** fields 27 of 215; override paths 5 of 5; route steps 0 of 12; stages 2 of 6; retry mechanisms 6 of 8. Gateway library settings not yet in the denominator (classified in batch 4). Rough size of what is left: batches 3 to 8, about as long again as batches 1 and 2 three times over; a bad estimate, revised each batch.

## Batch 1: routing links from offers and billing (doc 14 §2.6)

| ID | Scenario | Verdict | Confidence |
|---|---|---|---|
| PAR-PAY-001 | Checkout: which merchant a first charge goes to | design gap | read from code |
| PAR-PAY-002 | Routing set on the offer | intended change | to confirm |
| PAR-PAY-003 | Renewal: which merchant the next charge goes to | design gap | read from code |
| PAR-PAY-004 | Renewal due on a merchant that cannot take it | design gap | read from code |

### PAR-PAY-001 Checkout: which merchant a first charge goes to
- **Given** a checkout on a campaign. **When** the first charge is routed. **Then** ?
- **Old:** five paths, first match wins (`Routing::campaign_route_merchants` 119 to 260, called from `Sublyticsbilling::_merchant` 4135):
  1. Capture of an earlier approved authorisation on the order: that authorisation's merchant and currency (`attempt_charge` 715 to 725). Checks payment method, card type, BIN block, processing limit.
  2. A merchant posted in the request (`merchant_id`, 175 to 206). Checks card type only when a stored card is used, BIN block and processing limit; not payment method, not active (DEF-046).
  3. The campaign's fixed merchant (payment type 2, 209 to 242). Checks payment method, card type, BIN block, processing limit; not active (DEF-046).
  4. A route posted in the request (`route_id`, 248 to 256) replaces the campaign's route.
  5. The campaign's route: the pipeline in doc 02 §2.2 (merchant groups, reattempt restriction, BIN block, item routing, caps, group fallback, 3DS, BIN priority, priority, an outside routing connection, then round robin, volume, weight or `zamcrm1`).
  Paths 1 to 3 use the merchant's default currency; path 5 takes the route's currency when set (4144 to 4150). Only a route decision writes a `routes_log` row and stamps the order (4141 to 4170); paths 1 to 3 leave no record of why. The processing limit is compared without the charge's own amount (DEF-049). A decline at checkout can cascade through the route's reattempt settings (`checkout_route_reattempt` 12131): batch 2.
- **New:** `route(obligation, candidates, counters, health, policy) → ordered plan` from a versioned policy (doc 02 §4.2, §4.4); routing per offer or phase (doc 14 §2.6). Silent on a caller naming a merchant or route in the request, on capture following its authorisation, on a fixed merchant per channel, and on currency choice.
- **Verdict:** design gap. **Fix:** the routing policy states, per channel (campaign), either a route or a fixed merchant; a capture always goes to its authorisation's merchant; whether an API caller may name a merchant or route is a key permission, and a named merchant passes the same eligibility checks as any other (active included); every path records the decision and the policy version; currency is chosen by one stated rule. *To confirm:* whether any merchant posts `merchant_id` or `route_id` today (production read; the reason text "Merchant ID specified in post" is stored only when a route log is written, so the count needs the transactions, not `routes_log`).
- **Covers:** doc 14 §2.6 "Routing at checkout"; doc 02 §2.2; DEF-046, DEF-049.

### PAR-PAY-002 Routing set on the offer
- **Given** an offer with a payment type, route or merchant. **When** a subscription on it is charged. **Then** ?
- **Old:** no screen sets it: the offer form's Payment Type, Payment Route and Merchant Account fields are commented out (`Fields.php` from 14650). `Routing::offer_route_merchants` (62 to 86) has no live caller (`Sublyticsbilling.php` 4134; `Routing.php` 448, 464 commented). One live read remains: a declined renewal on card type 2 looks up the offer's `route_id`, that route's row for the charge's merchant and its `child_merchant_id` (`Route_m::child_merchant_id`), and if one is set schedules a retry on the child merchant one hour later, ahead of dunning (`schedule_transaction` 5478 to 5490). The Child Merchant field on the route merchant form is commented out too (`Fields.php` 36971). *To confirm:* production counts of offers with `route_id` and route merchants with `child_merchant_id`; which brand card type 2 is.
- **New:** routing per offer or per phase as a real option (doc 14 §2.6).
- **Verdict:** intended change (an addition: no merchant can set offer routing today). The child merchant retry is a hidden decline rule, carried to batch 2 (retry after decline). **Migration:** stored offer routes and merchants are not carried as routing, since they choose nothing today; a child merchant pair is carried only if the production read shows it in use, and then as a stated decline rule.
- **Covers:** doc 14 §2.6 "Routing set on the offer"; offer fields `payment_type_id`, `route_id`, `merchant_id` (commented out, outside the offers form denominator); DEF-009.

### PAR-PAY-003 Renewal: which merchant the next charge goes to
- **Given** a subscription whose charge has just run (approved or declined). **When** the next charge is created. **Then** ?
- **Old:** the merchant is fixed when the next charge is created, not when it runs; the route pipeline is not run for renewals, so caps per route, merchant groups, BIN priority and outside routing connections do not apply (`schedule_transaction` 5708 to 5765):
  1. Default: the merchant of the charge that just ran.
  2. Payment method other than card: always stays (the merchant holds the payment method).
  3. The dunning step being scheduled names a merchant: that merchant.
  4. Otherwise, after a retry: back to the merchant of the cycle's first attempt, unless the previous step was "sticky" and the charge was approved, in which case it stays.
  5. Never onto an inactive or deleted merchant: falls back to the merchant of the charge that just ran (5741).
  6. FlexFactor merchants (gateway 47): the merchant of the cycle's last declined attempt (5749 to 5762).
  A dunning connection (for example FlexPay) on the charge replaces the gateway call itself (`process` 4400 to 4416): batch 2. Staff can move pending card charges with bulk "Change merchant" (`Bulk_update::change_merchant` 1265; the screen warns the security code is not available).
- **New:** a renewal re-runs routing at charge time, with "sticky merchant" as a preference (doc 02 §4.2); "keep the last merchant" as a rule (doc 14 §2.6).
- **Verdict:** design gap. Re-running routing at charge time is an intended change, but the design does not state the rules merchants rely on: non-card methods and stored tokens tied to a merchant cannot move; a dunning step may name a merchant; after a retry the cycle returns to its first merchant unless sticky; FlexFactor's last-declined rule. **Fix:** the renewal routing policy lists these as rules with the old behaviour as the migrated default; a token that only one merchant (or one provider) can use limits the candidates; staff moves are a recorded action.
- **Covers:** doc 14 §2.6 "Routing on renewals"; doc 02 §2.2 override path 1; the dunning steps' merchant and sticky settings are traced in PAR-PAY-009.

### PAR-PAY-004 Renewal due on a merchant that cannot take it
- **Given** a renewal is due on a merchant that is (a) inactive, (b) over its month-to-date processing limit, (c) at its daily rebill limit, or (d) blocked by a rebill BIN profile. **When** the renewal batch runs. **Then** ?
- **Old:** (a) not selected at all (`Transaction_m::get_scheduled` 589): no count, no record, stays due with a past date (DEF-047). (b) to (d) skipped by `transaction_can_process` (4683 onward), retried every run, counted only as "Bypassed M" in the batch notice (`Batch.php` 213 to 245); (b) and (c) charge late when the window resets, (d) never (DEF-048). Nothing re-routes. (b) is checked without the charge's own amount (DEF-049).
- **New:** routing re-runs at charge time with live counters and merchant health (doc 02 §4.2, §4.6), so another eligible merchant would be chosen. Silent on what happens when no merchant can take the charge, and on whether a merchant may prefer holding to moving.
- **Verdict:** design gap. Moving to another merchant is an intended change from today's hold; holding with no record is a defect, not parity. **Fix:** when no candidate can take a due charge, it is held with a reason on the subscription and an event, staff are alerted, and the policy states the hold limit and what follows (move, dunning, or cancel); "hold rather than move" is a policy choice, not an accident.
- **Covers:** doc 02 §2.2 step 6 (caps), §4.6; DEF-047, DEF-048, DEF-049.

## Batch 2: retry after a decline

| ID | Scenario | Verdict | Confidence |
|---|---|---|---|
| PAR-PAY-005 | Checkout decline: cascade to another merchant in the same request | match | read from code |
| PAR-PAY-006 | Checkout decline: no deferred retry | match | read from code |
| PAR-PAY-007 | Renewal decline with an outside dunning service on the merchant | design gap | read from code; to confirm (engaged recovery states) |
| PAR-PAY-008 | Renewal decline with a child merchant | design gap | to confirm |
| PAR-PAY-009 | Renewal decline on the offer's dunning profile | match | read from code |
| PAR-PAY-010 | Amount of a retry | intended change | to confirm |
| PAR-PAY-011 | A response code that switches the merchant off | intended change | read from code |
| PAR-PAY-012 | Consecutive first-charge declines take a merchant out of a route | intended change | read from code |

### PAR-PAY-005 Checkout decline: cascade to another merchant in the same request
- **Given** a first charge chosen by a route declines. **When** the route has reattempts on. **Then** ?
- **Old:** `checkout_route_reattempt` (`Sublyticsbilling.php` 12131 to 12245), called only when the merchant came from a route (1152 to 1156), so a posted or campaign-fixed merchant, or a declined "authorise the next phase" check, never cascades. Up to `route_reattempt_max` more attempts (1 when unset, or when a single fallback merchant is set). Each pass either excludes the merchant that declined and re-runs the route (with all its filters), or goes to the one fallback merchant (`route_reattempt_merchant_id`), skipped entirely if that merchant is inactive (12152 to 12166). Stops on approval, when no merchant is left, or on a hard decline (the gateway's response code table, `gateway_hard_decline`). An outside routing connection (for example LTVx) replaces the settings with its own ordered list (12137 to 12147). Every attempt is a separate transaction; the responses are returned together (`reattempt_data`). The declined merchant is also checked for route auto-deactivation (PAR-PAY-012) and kill codes (PAR-PAY-011) on each decline.
- **New:** `route` returns an ordered plan and `next` returns retry now on the next candidate or terminal; hard declines are a classification (doc 02 §4.2).
- **Verdict:** match. The plan covers it; the requirement must state that a cascade applies however the first merchant was chosen (or say per channel that it does not), that a hard decline ends it, and that every attempt is recorded with why its merchant was chosen.
- **Covers:** doc 02 §2.5 "at checkout"; route `route_reattempt`, `route_reattempt_max`, `route_reattempt_single_merchant`, `route_reattempt_merchant_id`, `routing_connection_id`; gateway response code `gateway_hard_decline`.

### PAR-PAY-006 Checkout decline: no deferred retry
- **Given** a first charge declines, cascade (if any) exhausted. **When** the request ends. **Then** ?
- **Old:** checkout processes with `schedule_decline` off (`_process_transaction_new` 3619; `_process_result` 5189 to 5201), so a declined signup never enters dunning: the order is declined and the customer can try again. Dunning applies to renewals only.
- **New:** doc 02 §1 treats checkout and renewal as the same loop; silent on whether a checkout decline may be retried later.
- **Verdict:** match, provided the requirement says so: a declined first charge ends with no deferred retry; deferred retries are a renewal (and invoice) collection policy.
- **Covers:** doc 02 §1 terminal states.

### PAR-PAY-007 Renewal decline with an outside dunning service on the merchant
- **Given** a renewal declines on a merchant with a dunning connection (`dunning_connection_id`, FlexPay or FlexFactor). **When** it is scheduled. **Then** ?
- **Old:** this path runs first and replaces the offer's dunning profile entirely (`schedule_transaction` 5426 to 5474). On the first attempt (or if the connection was added mid-way) the service is asked for the next date (`check_dunning`); otherwise the gateway's `next_attempt_date` is used; no date means cancel with "all dunning attempts failed from connection". The retry stays on the same merchant; FlexFactor (connection type 89) keeps the declined charge's price and shipping. No stop code or hard decline check is made on this path; the service decides. FlexPay "engaged recovery" can also reschedule or cancel from inside `process` (4670 to 4695). *To confirm:* each engaged recovery state; what FlexFactor's gateway 47 merchant rule (PAR-PAY-003) adds.
- **New:** outside services (FlexPay-style dunning) plug in as optional steps returning the same `next` shape (doc 02 §4.2).
- **Verdict:** design gap. The plug-in shape matches, but today the service is chosen by the merchant account, so moving a renewal to another merchant silently changes the whole retry policy and drops the offer's dunning profile. **Fix:** the collection policy (per offer or channel) names the retry service or schedule; a service's answer is a `next` result; whether a hard decline still ends retries when a service is in charge is a stated policy setting.
- **Covers:** doc 02 §2.5 renewal step 1; merchant `dunning_connection_id`.

### PAR-PAY-008 Renewal decline with a child merchant
- **Given** a renewal on card type 2 declines; the offer's (hidden) route has a child merchant for the declined merchant (PAR-PAY-002). **When** it is scheduled. **Then** ?
- **Old:** a retry on the child merchant one hour later (`schedule_transaction` 5478 to 5490), ahead of the offer's dunning profile and without its stop code or hard decline checks. The retry counts as attempt 2 (`_transaction_id` 4031), so if the child declines and has no child of its own, dunning resumes at step 2: step 1 is skipped. If the child's route row names a child (for example the first merchant), the two retry each other hourly with no limit. *To confirm:* production use (PAR-PAY-002); the loop on a running copy.
- **New:** not in doc 02 §4 except as `route` preferences.
- **Verdict:** design gap: a hidden retry rule. **Fix:** if carried, it becomes a stated step in the collection policy ("first retry on merchant X after 1 hour"), subject to the same stop rules and counted like any step.
- **Covers:** doc 02 §2.5 renewal step 2; route merchant `child_merchant_id` (commented out); DEF-009, DEF-050.

### PAR-PAY-009 Renewal decline on the offer's dunning profile
- **Given** a renewal declines (no dunning connection, no child merchant). **When** it is scheduled. **Then** ?
- **Old:** (`schedule_transaction` 5494 to 5545, 5604 to 5642)
  1. The offer has no dunning profile: cancel, and send the offer's decline notice if set.
  2. The step for this attempt number (`dunning_cycle_weight` = attempt) is looked up among active steps of an active profile; none found: cancel ("all dunning attempts failed"), with no decline notice (step lookup 5520). An inactive profile therefore cancels at the first decline (DEF-051); an inactive step ends the schedule there.
  3. The response is a stop code of the profile (`dunnings_codes`) or a hard decline of the gateway: cancel.
  4. Otherwise the retry date: the step's length in days or a date rule (`timeframe_id`) from the declined attempt, at an hour: order hour (-1), last successful charge hour (-2), 1 to 5 hours after the decline (-3 to -7), a fixed hour, or midnight. The step may set a discount (PAR-OFF-039), a merchant (PAR-PAY-003) and "sticky merchant".
  5. When a retry declines, the notice set on the step that scheduled it is sent (5514 to 5517).
- **New:** `next(obligation, attempts, classification, policy)` with the retry schedule as policy data (doc 02 §4.2, §4.4).
- **Verdict:** match. The requirement must carry: cancel reasons recorded per path; stop codes per profile and hard declines per provider; the hour options; notices per step.
- **Covers:** doc 02 §2.5 renewal step 3; offer `dunning_id`; dunning profile `dunning_active`, `dunning_cycles`, `dunnings_codes`; dunning step `dunning_cycle_active`, `dunning_cycle_weight`, `dunning_cycle_length`, `dunning_cycle_trigger_type_id`, `timeframe_id`, `timeframe_frequency`, `dunning_cycle_trigger_hour`, `responder_id`, `dunning_cycle_merchant_sticky`, `merchant_id`; DEF-051.

### PAR-PAY-010 Amount of a retry
- **Given** a renewal declines and a dunning step schedules a retry. **When** the retry's amount is set. **Then** ?
- **Old:** on the host `admin` only, the retry keeps the declined charge's price (`check_subdomain(['admin'])`, 5639 to 5642); everywhere else the price is taken again from the offer step (`offer_cycle_price`), plus the step's dunning discount. A FlexFactor retry keeps the declined price and shipping (5442 to 5445). *To confirm:* when the step price and the declined charge's price differ (a customer-specific price, an offer edited since, quantity), which amount other hosts retry.
- **New:** a retry is another attempt on the same invoice (doc 02 §4 update, doc 05): it collects what is owed, less any discount the collection policy grants.
- **Verdict:** intended change: one rule for every tenant. Fixes DEF-052.
- **Covers:** dunning step `dunning_cycle_discount`; DEF-052.

### PAR-PAY-011 A response code that switches the merchant off
- **Given** a merchant with "deactivate on these response codes" set. **When** any charge on it (checkout or renewal) declines with one of them. **Then** ?
- **Old:** the merchant is set inactive at once with a note, and an email goes to the users listed on it, if any (`check_merchant_decline_code` 12246 to 12275, called from `_process_result` 5394 to 5399). Nothing turns it back on. Its pending renewals then stop with no record (DEF-047).
- **New:** merchant health as a circuit breaker: kill codes open it, a half-open probe allows recovery (doc 02 §4.6).
- **Verdict:** intended change. **Requirement:** what an open breaker does to charges already scheduled on that merchant is stated (hold or move, PAR-PAY-004), and staff are alerted every time.
- **Covers:** doc 02 §2.4, §2.5 "merchant health"; merchant `merchants_reponses_codes`, `merchants_reponses_codes_users`.

### PAR-PAY-012 Consecutive first-charge declines take a merchant out of a route
- **Given** a route with automatic deactivation after N declines. **When** a first charge chosen by that route declines. **Then** ?
- **Old:** the merchant's last N first attempts on that route (cycle 1, attempt 1, since it was last activated, at most 7 days back) are read; if there are N and all declined, the merchant is switched off in that route only, with a route note and an email or text to the route's alert users (`Routing::merchant_auto_active` 1350 to 1430, `get_transactions` 1464 to 1490; called at checkout only, 1150). Renewals and retries never count. Fewer than N attempts in the window never trigger it.
- **New:** merchant health window (doc 02 §4.6).
- **Verdict:** intended change: one health rule per merchant with stated inputs. **Requirement:** whether renewals count, the window, and per route or per merchant are policy settings; switching off is recorded and alerted.
- **Covers:** doc 02 §2.5 "merchant health"; route `merchant_auto_active`, `merchant_auto_active_count`, `route_alert_users`, `route_alert_methods`.
