# Parity matrix: payments and routing (on paper)

**Status:** batches 1 to 8 drafted 2026-12-05; coverage complete (computed). 60 scenarios: 29 match, 16 intended change, 15 design gaps; 13 marked "to confirm" (PAR-PAY-060 added from the cross-checks). Verdicts not yet walked; decisions they raise are held with D1 to D18 until the whole review is done (`docs/decisions.md`).
**Old system read at:** `sublytics` `0a3a5a6db`. Every old result below was re-read from code, not taken from doc 02 or doc 14.
**New design compared:** `docs/plan/02-payment-orchestration.md` §4 (target design: `route`, `classify`, `next`, counters and health), doc 14 §2.6 "In the new model", doc 11.
**Machine-readable copy:** `payments-and-routing.csv` from `tools/parity_matrix_csv.py payments-and-routing`, then `payments-and-routing-coverage.csv` from `tools/parity_coverage_payments.py`. Both run from the repository root after each batch.

## How to read a row

As `offers-and-billing.md`: **Old result** is what the code does, with *read from code* or *to confirm*; **New result** is what the compared design does, with its section; **Verdict** is *match*, *intended change* or *design gap*; **Covers** names the interaction rows, capabilities and fields.

## Coverage

**Denominator (decided by Claude 2026-12-05, a review-method choice; `docs/decisions.md`).** Counted from `inventory/generated/fields.csv` (live form fields, not commented out) and doc 02:
- **Form fields, 209 after batch 6 (215 at first, corrected from 212, an addition error; the ruleset form's 6 moved to reporting in batch 6; the tool counts them):** merchant (gateway account) 78, route 32, route merchant 26, dunning step 17, dunning profile 12, merchant group 10, BIN profile entry 9, BIN profile 8, ruleset 6, gateway response code 4, gateway 3, order 3DS record 10 (the 3DS result a routing rule reads).
- **Gateway library settings (corrected 2026-12-05):** not "15 unique names". Of the 15 field names, 14 are numbered slots (`gateway_variable_1` to `14`, 290 live fields across the libraries) whose meaning differs per gateway: 139 labels as written (125 ignoring case). Each label is classed as connector configuration (credentials, endpoints, account IDs: Vrio Vault's connector, out) or business behaviour (counted, one row per behaviour across gateways). Classified in batch 4: 22 business behaviour labels (3DS attempt, exemptions and fallback, no security code, duplicate signup, MOTO, installments, billing agreements, "disable automatic payments", card verification, decline status). The classification is done in the batch on the execute stage and listed there. `merchant_bypass_zero_auth` is counted (PAR-OFF-013).
- **Route pipeline:** the 5 override paths and 12 steps (doc 02 §2.2). **Outcome stages:** eligibility, route, execute, classify, decide, side effects (doc 02 §1, §2). **Retry mechanisms:** each listed in doc 02 §2.5, plus the two found in batch 1 (checkout reattempt, child merchant).
- **Out, with where they go:** connection fields (integrations domain), permission groups (Workspace), fulfilment routers (fulfilment domain), route log and route test screens (screen only; covered by the "every decision recorded" rule), card storage (Vrio Vault).
- Computed by `tools/parity_coverage_payments.py`: a field counts only when a row's Covers line names it after its form's label; a name that is not a live field stops the tool (mutant: a misspelt field); a pipeline item, stage or mechanism mapped to a row that does not exist stops it (mutant: a renamed row).

**At batch 2 (2026-12-05):** fields 27 of 215; override paths 5 of 5; route steps 0 of 12; stages 2 of 6; retry mechanisms 6 of 8. Gateway library settings not yet in the denominator (classified in batch 4). Rough size of what is left: batches 3 to 8, about as long again as batches 1 and 2 three times over; a bad estimate, revised each batch.

**At batch 3 (2026-12-05):** fields 74 of 215; override paths 5 of 5; route steps 12 of 12; stages 2 of 6; retry mechanisms 6 of 8.
**At batch 4 (2026-12-05):** fields 86 of 215; gateway settings 22 of 22 (business labels; 117 configuration labels out); stages 4 of 6; retry mechanisms 6 of 8. Guards proved by mutants: an unclassified label stops the tool; a misspelt label in a Covers line stops it.
**At batch 5 (2026-12-05):** fields 152 of 215 (the merchant form's 78 all covered but its 4 audit fields, which wait for the sweep); gateway settings 22 of 22; retry mechanisms 7 of 8; stages 4 of 6.
**At batch 6 (2026-12-05):** payment form fields 161 of 209 (ruleset form moved to reporting); stages 5 of 6; retry mechanisms 7 of 8; the 48 left are identity and notes fields (batch 8 sweep, plus the few batch 2 and 3 leftovers) and audit fields.
**At batch 8 (2026-12-05), complete:** payment form fields 209 of 209; gateway settings 22 of 22; override paths 5 of 5; route steps 12 of 12; stages 6 of 6; retry mechanisms 8 of 8. "Covered" means traced in a row, not proven: 13 rows are "to confirm".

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
| PAR-PAY-008 | Renewal decline with a child merchant | design gap | confirmed on a running copy (2026-12-08) |
| PAR-PAY-009 | Renewal decline on the offer's dunning profile | match | read from code |
| PAR-PAY-010 | Amount of a retry | intended change | confirmed on a running copy |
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
- **Run 2026-12-08** (`par_pay_008.py`): retry attempt 2 on the child merchant at the next full hour, ahead of dunning: confirmed. After it was approved, the next cycle returned to the first merchant. Step-1 skip and loop not proven on the first run (the child's gateway library approved the decline test card). Re-run with both merchants on one gateway: the child's decline cancelled the subscription with dunning step 1 never run; with each merchant naming the other, attempts alternated 1, 2, 3, 4 hourly with dunning never reached. DEF-050 confirmed.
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
- **Run 2026-12-07 on a running copy** (`par_pay_010.py`): a staff price of 12.00 on the renewal was replaced by the step's 15.00 on the retry; an offer raised to 18.00 after scheduling made the retry 18.00 while the declined charge was 15.00 (DEF-052).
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

## Batch 3: the route pipeline

All in `libraries/Routing.php` unless stated; `route_merchants` starts at 266. The steps run in this order for every route decision (checkout, and each pass of the checkout cascade); renewals do not run them (PAR-PAY-003).

| ID | Scenario | Verdict | Confidence |
|---|---|---|---|
| PAR-PAY-013 | Which merchants a route starts from | match | read from code |
| PAR-PAY-014 | Maximum attempts per order on a route | match | read from code |
| PAR-PAY-015 | Merchant groups ("gateway pairing") and their fallback | design gap | confirmed on a running copy (2026-12-08) |
| PAR-PAY-016 | Reattempt restriction: steer a customer away from processors already used | match | read from code |
| PAR-PAY-017 | BIN block and BIN priority per route merchant | match | read from code |
| PAR-PAY-018 | Item routing | match | read from code |
| PAR-PAY-019 | Order caps per route merchant | intended change | read from code |
| PAR-PAY-020 | 3DS routing | match | read from code |
| PAR-PAY-021 | Priority merchants | match | read from code |
| PAR-PAY-022 | Outside routing service (LTVx, Card Insight) | match | read from code |
| PAR-PAY-023 | Picking one merchant: round robin, volume, weight, timeframe goal | intended change | read from code; volume with no limit confirmed on a running copy (2026-12-08) |

### PAR-PAY-013 Which merchants a route starts from
- **Given** a route. **When** a charge is routed. **Then** ?
- **Old:** candidates are the route's active merchants (route merchant active and merchant active) that accept the payment method and, for cards, the card type, and that are either not enforcing a processing limit or are under it (`Route_m::get_route_merchants` 573 to 620). Ordered priority-enabled first, then by priority weight. The candidate list before any filter is kept for the decision record (`rules['available']`, 270).
- **New:** `route(obligation, candidates, counters, health, policy)` (doc 02 §4.2).
- **Verdict:** match. The requirement carries the base filters and the stated order.
- **Covers:** doc 02 §2.2 (candidate set); route merchant `route_merchant_active`, `merchant_id`, `merchant_cards`; route `route_merchants`, `route_active`.

### PAR-PAY-014 Maximum attempts per order on a route
- **Given** a route with a maximum number of attempts. **When** an order's first charge has already been attempted that many times. **Then** ?
- **Old:** routing refuses with "Max attempts reached" when the order's last first-charge attempt number is at or above the maximum (`check_route_max_attempts` 1324 to 1347, called at 275). Counts sale and authorisation attempts of charge 1 only.
- **New:** an eligibility or `next` rule (doc 02 §4.2).
- **Verdict:** match.
- **Covers:** pipeline step 1; route `route_max_attempts`.

### PAR-PAY-015 Merchant groups ("gateway pairing") and their fallback
- **Given** a merchant group with pairing on, and a customer who has a sale transaction (declined or not) on one of its merchants. **When** the customer's next charge is routed. **Then** ?
- **Old:** the customer belongs to every enabled group holding a merchant they have a sale on (`Merchant_group_m::customer_merchant_group`). For each group, merchants on which the customer has no non-declined transaction are forced in; the others are excluded (280 to 330). If every group merchant already has one, or none of the forced merchants also satisfies item routing, the group's fallback applies: "decline" ends routing with "No merchant found for customer merchant group"; "router settings" re-reads the whole route without the group (454 to 472). Only the first group's fallback setting is read when the customer is in several (`$merchant_groups[0]`). *To confirm:* intended behaviour for a customer in two groups.
- **New:** not in doc 02 §4. Doc 02 §2.2 lists it as step 2.
- **Verdict:** design gap: the new routing policy has no notion of a customer's merchant history. **Fix:** routing rules may read the customer's previous merchants (approved and declined) as an input, so "send a returning customer to a merchant they have not been charged on" and its fallback are expressible; a customer in several groups gets a stated rule, not the first group's.
- **Run 2026-12-08** (`par_pay_015.py`, one customer, groups A then B each holding merchants 1 and 2): order 1 on merchant 1; order 2 forced to merchant 2; order 3, both used, A "router settings" and B "decline": routed to merchant 1; order 4, A "decline" and B "router settings": refused "No merchant found for customer merchant group". Only the first group's fallback is read. Also read (not run): after a group fallback, the cap is re-checked only on hosts nefertiti, local, demo and crm (`Routing.php` around 466).
- **Covers:** pipeline steps 2 and 7; merchant group `merchant_group_enabled`, `merchant_group_fallback_type_id`, `merchant_id`, `merchant_group_name`.

### PAR-PAY-016 Reattempt restriction: steer a customer away from processors already used
- **Given** a route with the reattempt restriction on a merchant field (for example the processor). **When** a returning customer is routed. **Then** ?
- **Old:** every merchant sharing that field's value with a merchant the customer already has transactions on is excluded (333 to 368), on this route only if "route only" is set; with "allow previous merchant", the merchants actually used stay allowed.
- **New:** a routing rule reading the customer's previous merchants (as PAR-PAY-015).
- **Verdict:** match, once PAR-PAY-015's fix gives rules the customer's merchant history and merchant attributes.
- **Covers:** pipeline step 3; route `route_reattempt_restriction`, `route_reattempt_restriction_type_id`, `route_reattempt_restriction_route_only`, `route_reattempt_restriction_used`.

### PAR-PAY-017 BIN block and BIN priority per route merchant
- **Given** route merchants with a BIN block profile or a BIN priority profile. **When** a card is routed. **Then** ?
- **Old:** merchants whose route BIN block profile matches the card's BIN are excluded (370 to 382). After the 3DS step, merchants whose BIN priority profile matches are kept and the rest dropped (`_check_bin_priority` 1154 to 1188); no match keeps everyone. Separate from the merchant-level initial and rebill BIN profiles checked before processing (PAR-PAY-004).
- **New:** routing rules reading the BIN (doc 02 §4.4).
- **Verdict:** match. Requirement: one BIN rule model (block, prefer) whether set on the merchant or on its place in a route, with the order stated.
- **Covers:** pipeline steps 4 and 9; merchant `bin_profile_id`, `priority_bin_profile_id`, `rebill_bin_profile_id`.

### PAR-PAY-018 Item routing
- **Given** route merchants limited to certain items, with or without "force items". **When** a cart is routed. **Then** ?
- **Old:** a merchant with item routing is excluded unless the cart holds routed items and it carries all of them (384 to 402). With "force items", those merchants are forced in; if none qualifies the sale is refused "No available merchants for items" (404 to 414). Forced item merchants and forced group merchants must overlap, or the group fallback applies (421 to 435).
- **New:** a routing rule reading the cart's items.
- **Verdict:** match.
- **Covers:** pipeline step 5; route `route_force_items`; route merchant `route_merchants_items`.

### PAR-PAY-019 Order caps per route merchant
- **Given** a route merchant with an order cap for a timeframe. **When** it has reached the cap. **Then** ?
- **Old:** the cap counts the merchant's approved first charges (cycle 1, sale or capture) completed in the timeframe, on every route or on this route only (`_check_cap` 939 to 1001), and drops the merchant once the count reaches the cap. A COUNT query runs per capped merchant per decision. Renewals never count and are never capped here. On hosts `abs`, `local` and `demo` a stored count can replace the real count (953 to 960); after a merchant group fallback, caps are checked again only on hosts `nefertiti`, `local`, `demo` and `crm` (467 to 470), so elsewhere fallback merchants are not capped (DEF-053).
- **New:** atomic counters with a reservation (doc 02 §4.6).
- **Verdict:** intended change (counters, same outcome). Requirement: what a cap counts (first charges only, or all) is stated per cap; caps apply on every path, every host.
- **Covers:** pipeline step 6; route merchant `merchant_limit_enable`, `merchant_limit`, `limit_timeframe_id`, `merchant_limit_restrict`, `current_intital`, `current_count`, `current_volume`, `monthly_cap`, `available`; DEF-053.

### PAR-PAY-020 3DS routing
- **Given** a route with 3DS priority. **When** an order is routed (a) with 3DS data on its current card, (b) without. **Then** ?
- **Old:** (a) only merchants on gateways flagged for 3DS stay; (b) with "de-prioritise" on, only merchants not flagged stay, otherwise all stay. If none is left, the fallback setting either keeps the whole list or refuses the sale (`_check_3ds` 1053 to 1125). The 3DS record counts only if it belongs to the card now on the order (`_has_3ds` 1127 to 1152).
- **New:** a routing rule reading the 3DS result (doc 02 §1 context).
- **Verdict:** match.
- **Covers:** pipeline step 8; route `route_3ds_priority`, `route_3ds_deprioritize`, `route_3ds_fallback_type_id`; order 3DS record `order_cardholder_auth`, `order_eci`, `order_cavv`, `order_xid`.

### PAR-PAY-021 Priority merchants
- **Given** route merchants with priority on, a priority amount and timeframe. **When** routed. **Then** ?
- **Old:** in priority order, the first priority merchant whose approved first charges in the timeframe are below its priority amount takes the charge outright (`_check_priority` 1003 to 1051); counted on all routes or this route only.
- **New:** routing preference with a counter (doc 02 §4.6).
- **Verdict:** match.
- **Covers:** pipeline step 10; route merchant `merchant_priority_enable`, `merchant_priority`, `merchant_priority_limit`, `priority_timeframe_id`, `merchant_priority_limit_restrict`.

### PAR-PAY-022 Outside routing service (LTVx, Card Insight)
- **Given** a route with an active routing connection and a card payment. **When** routed. **Then** ?
- **Old:** the service gets the BIN, order, customer, campaign and the remaining merchants, and returns an ordered list, an error or a block (`_check_connection_priority` 1190 to 1322). A block refuses the order with the service's message, no fallback. An error or empty answer falls back to the route ("fails open"). Otherwise the first listed merchant still available is used, with the service's descriptor; for Card Insight, merchants already tried on the order are skipped; for LTVx the list also drives the checkout cascade (PAR-PAY-005).
- **New:** outside services plug in as optional steps returning the same shapes (doc 02 §4.2).
- **Verdict:** match. Requirement: fail open or closed is a stated setting per service; its answer and descriptor are recorded.
- **Covers:** pipeline step 11; route `routing_connection_id`.

### PAR-PAY-023 Picking one merchant: round robin, volume, weight, timeframe goal
- **Given** more than one merchant left. **When** the route type picks one. **Then** ?
- **Old:** one left: used (537 to 549). Otherwise by the route type (551 to 577):
  - **Round robin:** the merchant after the last one used on this route among those left (`round_robin` 579 to 631); "include declines" counts declined attempts, "exclude reattempts" ignores retries.
  - **Volume:** random, weighted by each merchant's remaining processing limit this month (limit minus month-to-date revenue) (`volume` 633 to 690). A merchant with no limit set has a negative remainder. *To confirm:* the result then (DEF-054).
  - **Weight:** random by the stated percentages, rescaled to 100 when they do not add up (`weight` 692 to 717, `adjust_weights` 719 to 773).
  - **Timeframe goal** (`zamcrm1`): the merchant furthest below its goal of approved first charges in the route's timeframe; ties split by goal size (775 to 889). A goal of 0 divides by zero once the merchant has any charge (DEF-055).
  Random picks use `rand` (891).
- **New:** the pick is part of `route`'s ordered plan, with counters (doc 02 §4.2, §4.6).
- **Verdict:** intended change (counters instead of last-transaction lookups and COUNT queries). Requirement: the four pick rules, each with stated behaviour when a weight, limit or goal is missing or zero.
- **Run 2026-12-08** (`par_pay_023.py`): merchant with no limit never picked in 10 orders; with no limits on the route, all 10 orders refused "No volume remaining". DEF-054 confirmed.
- **Covers:** pipeline step 12; route `route_type_id`, `route_include_decline`, `route_exclude_reattempt`, `timeframe_id`; route merchant `merchant_weight`, `route_timeframe_cap`; merchant `merchant_processing_limit`; DEF-054, DEF-055.

## Batch 4: execute and classify

**Gateway library settings classified (2026-12-05).** The 290 live `gateway_variable_N` fields carry 139 labels as written (125 ignoring letter case; the tool works on the labels as written). 22 are business behaviour and are covered by the rows below; the other 117 are connector configuration (credentials, keys, account, site, terminal and product IDs, endpoints, sandbox and API version switches) and belong to the payment provider (Vrio Vault). The classification is kept in `tools/parity_coverage_payments.py`, which stops when a live label is not classified.

| ID | Scenario | Verdict | Confidence |
|---|---|---|---|
| PAR-PAY-024 | Classifying a gateway response | match | read from code |
| PAR-PAY-025 | A gateway error or timeout | design gap | read from code; to confirm (per library) |
| PAR-PAY-026 | 3DS at the gateway | design gap | read from code |
| PAR-PAY-027 | The descriptor on the customer's statement | match | read from code |
| PAR-PAY-028 | Stored credentials, merchant-initiated renewals and gateway vaults | design gap | read from code; to confirm (per library) |
| PAR-PAY-029 | Card checks set per gateway: no security code, duplicate signups, funds check | intended change | read from the field definitions |
| PAR-PAY-030 | Sending first charges as MOTO | intended change | read from the field definitions |
| PAR-PAY-031 | Emails a provider requires (Paysafe free trials) | intended change | read from the field definitions; to confirm (sending path) |

### PAR-PAY-024 Classifying a gateway response
- **Given** a gateway library returns a result. **When** it is saved. **Then** ?
- **Old:** each library maps its gateway's answer to `response_code` 100 (approved), 101 or 102 (pending, `date_complete` left empty) or 200 (declined), plus the raw code and text (`_process_result` 5020 to 5045). Stripe returns "requires action" as pending, or as a decline when "Decline Status Requires Action" is set. What a decline means beyond that is read from tables: hard declines per gateway (`gateway_response_code.gateway_hard_decline`, PAR-PAY-005, 009), stop codes per dunning profile (PAR-PAY-009), kill codes per merchant (PAR-PAY-011). How a pending result is settled later is batch 7.
- **New:** `classify(gateway_response, policy) → approved | pending | soft | hard | error` (doc 02 §4.2).
- **Verdict:** match. Requirement: one classification table per provider, versioned, with soft, hard and error kept apart (PAR-PAY-025).
- **Covers:** doc 02 stage "Classify"; gateway response code `gateway_code`, `gateway_description`, `gateway_hard_decline`, `gateway_response_code_id`; gateway `gateway_code_verified`, `gateway_id`, `gateway_name`; gateway setting "Decline Status Requires Action".

### PAR-PAY-025 A gateway error or timeout
- **Given** the gateway cannot be reached, times out or answers with an error. **When** the result is saved. **Then** ?
- **Old:** only 4 libraries return the code `GATEWAY ERROR`, and `process` only logs it (4486 to 4489); the attempt is saved like any decline (`transaction_declined` = 1, 5031). So an outage uses up checkout cascade passes and dunning attempts, can feed kill codes and route auto-deactivation, and a renewal may be cancelled when its schedule runs out. No idempotency key is sent by most libraries: Finix sends the transaction ID; Flexfactor and Gr4vy send a fresh random key per call, which does not protect a retry; ConvesioPay's code notes it is not idempotent. A timeout on a charge that did go through can therefore be charged again by the next retry (DEF-056).
- **New:** "error" is its own classification; every call carries an idempotency key of the obligation plus attempt number (doc 02 §2.3, §4.2).
- **Verdict:** design gap: doc 02 names the idempotency key but not what an error does next. **Fix:** an error is never a decline: it does not count toward retries, cascades, kill codes or health windows; the charge's real state is checked with the provider (by idempotency key or reference) before any new attempt.
- **Covers:** doc 02 stage "Execute"; DEF-056.

### PAR-PAY-026 3DS at the gateway
- **Given** a merchant on a gateway that offers 3DS settings. **When** a charge runs. **Then** ?
- **Old:** five settings, each on some gateways only: "Attempt 3D Secure" (10 libraries; on Agp it means three-step redirect for first charges), "Allow Non-3DS Fallback" (Checkout.com), "Force 3DS for EEA cards" (Stripe Payments), "Pass 3DS Exempt Flag" (Agp, Axcess), "Request 3DS Exemptions" (Paybyrd). Renewals with a 3DS connection authenticate in `process` (4474 to 4477). Routing reads the gateway's 3DS flag, not these settings (PAR-PAY-020).
- **New:** the 3DS result is context for routing (doc 02 §1); 3DS execution is the vault's.
- **Verdict:** design gap: whether a charge attempts 3DS, may fall back without it, or asks for an exemption is a merchant policy today scattered over per-gateway settings. **Fix:** one 3DS policy (attempt, exemptions, fallback, region rules) set by the merchant in Vrio Billing and passed to the payment provider with each attempt; providers that cannot honour part of it say so.
- **Covers:** gateway settings "Attempt 3D Secure", "Allow Non-3DS Fallback", "Force 3DS for EEA cards", "Pass 3DS Exempt Flag", "Request 3DS Exemptions"; order 3DS record `3ds_transaction_cycle`, `order_3ds_enrollment_status`, `order_3ds_version`, `order_3ds_ds_transaction_id`, `order_3ds_id`.

### PAR-PAY-027 The descriptor on the customer's statement
- **Given** a charge. **When** its descriptor is set. **Then** ?
- **Old:** in order (`_transaction_id` 4044 to 4056): a descriptor posted in the request (from the API caller, or from an outside routing service, PAR-PAY-022); for a renewal on the same merchant, the earlier charge's descriptor; otherwise the merchant's descriptor. Whether it is sent depends on "Pass Merchant Descriptor" (26 libraries); "Pass Additional Descriptor Data" (Fluidpay) and "Pass Additional Merchant Data" (5 libraries) add more.
- **New:** not stated in doc 02.
- **Verdict:** match, provided the requirement states the order of precedence and that a renewal keeps its first descriptor while on the same merchant; whether a provider can carry it is the provider's.
- **Covers:** gateway settings "Pass Merchant Descriptor", "Pass Additional Descriptor Data", "Pass Additional Merchant Data"; merchant `merchant_descriptor`.

### PAR-PAY-028 Stored credentials, merchant-initiated renewals and gateway vaults
- **Given** a renewal on a stored card. **When** it is sent to the gateway. **Then** ?
- **Old:** marking the charge as merchant-initiated with the first charge's reference ("stored credential" indicators, `initial_transaction_id`, billing method recurring or installment) happens only on the 5 libraries that offer "Pass Stored Credentials (CIT/MIT) Data and Billing Method", and only when it is ticked (for example `Nmi.php` 600 to 648); "Use installment as billing method" changes the label. "Customer Vault Enabled" (4), "Use vault" (PayPal), "Store cards in the ECRYPT vault" and "Setup billing agreement" (PayPal) keep the card or agreement at the gateway, which ties renewals to that merchant (PAR-PAY-003). *To confirm:* what each other library sends on a renewal.
- **New:** the migration decision carries network transaction IDs (decisions 2026-12-03); the vault owns tokens.
- **Verdict:** design gap: whether a renewal is sent as merchant-initiated with its original reference is a card network rule, not a per-gateway tick box, and the new design does not state it. **Fix:** every renewal and retry is sent as merchant-initiated with the original reference; recurring or installment is a property of the agreement; a payment method held at one provider limits routing to it.
- **Covers:** gateway settings "Pass Stored Credentials (CIT/MIT) Data and Billing Method", "Use installment as billing method", "Customer Vault Enabled", "Use vault", "Store cards in the ECRYPT vault", "Setup billing agreement".

### PAR-PAY-029 Card checks set per gateway: no security code, duplicate signups, funds check
- **Given** a merchant on Bill1st or Seamless. **When** a charge runs. **Then** ?
- **Old:** "Pass AllowNoCVV" (Bill1st: accept a charge without a security code), "Pass AllowDuplicateSignup" (Bill1st: allow several signups to the same site), "Run Verificatiosn" (Seamless: check available funds). The $0 card check setting is in PAR-OFF-013.
- **New:** eligibility policy (doc 02 §4.2).
- **Verdict:** intended change: card-check choices become merchant eligibility settings in Vrio Billing, passed to the provider, not gateway tick boxes.
- **Covers:** gateway settings "Pass AllowNoCVV", "Pass AllowDuplicateSignup", "Run Verificatiosn".

### PAR-PAY-030 Sending first charges as MOTO
- **Given** a merchant on Checkout.com, Paysafe Payments or Worldnet v2. **When** a first charge runs. **Then** it is flagged as a mail or telephone order when "Pass MOTO Payment Type" or "Pass MOTO Channel" is set.
- **New:** not stated.
- **Verdict:** intended change: the channel (online, phone, agent) is a property of the sale channel or the staff action, sent with every attempt.
- **Covers:** gateway settings "Pass MOTO Payment Type", "Pass MOTO Channel".

### PAR-PAY-031 Emails a provider requires (Paysafe free trials)
- **Given** a merchant on Paysafe. **When** a free trial is sold. **Then** an email the provider requires is sent from the name and address in "Responder From" and "Responder From Email" (gateway 18 emails are among the side effects in doc 02 §2.6). *To confirm:* the sending path (batch 7).
- **New:** notices are rules on events (FR-OFF-043).
- **Verdict:** intended change: a provider's notice requirement becomes a notice rule the merchant cannot switch off while that provider is used.
- **Covers:** gateway settings "Responder From", "Responder From Email".

## Batch 5: merchant account settings

The "merchant" in the old system is a merchant account at a gateway (a MID), not the business selling. Its form has 78 live fields (`Fields.php`, function `merchant`).

| ID | Scenario | Verdict | Confidence |
|---|---|---|---|
| PAR-PAY-032 | Merchant account identity and reference data | match | read from code |
| PAR-PAY-033 | The connection to the gateway | intended change | read from code |
| PAR-PAY-034 | Payment methods, card types and currencies a merchant account accepts | match | confirmed on a running copy (2026-12-08); production: what a gateway does with a currency its account does not take |
| PAR-PAY-035 | Processing limit, month-to-date figures and daily rebill limit | intended change | read from code |
| PAR-PAY-036 | BIN profiles on the merchant account | match | read from code |
| PAR-PAY-037 | Fallback merchant when a subscription is reactivated | match | read from code |
| PAR-PAY-038 | A tax rate set on the merchant account | design gap | confirmed on a running copy |
| PAR-PAY-039 | Fees, reserves, batch and deposit dates | intended change | read from code |
| PAR-PAY-040 | The processor portal login kept on the merchant account | intended change | read from code |

### PAR-PAY-032 Merchant account identity and reference data
- **Given** a merchant account's name, MID, processor, MCC, address, phone, URL, categories and notes. **When** charges run. **Then** ?
- **Old:** reference data, with three live uses: the processor (or another merchant field) is what the reattempt restriction compares (PAR-PAY-016); the MCC is sent as the descriptor MCC by 4 libraries (Groupiso, Routesense, Solvpath, Tokentech); the state is used for tax (PAR-PAY-038). `original_merchant_id` links revisions.
- **New:** merchant account record held by Vrio Billing, with the provider connection referenced (PAR-PAY-033).
- **Verdict:** match.
- **Covers:** merchant `merchant_id`, `original_merchant_id`, `merchant_name`, `merchant_mid_id`, `merchant_processor`, `merchant_mcc_code`, `merchant_phone`, `merchant_url`, `merchant_address`, `merchant_city`, `merchant_country`, `merchant_state`, `merchant_postal_code`, `primary_merchant_category_id`, `secondary_merchant_category_id`, `merchant_notes`, `merchant_active`.

### PAR-PAY-033 The connection to the gateway
- **Given** a merchant account. **When** it is set up. **Then** ?
- **Old:** the gateway is chosen (`gateway_id`) and its library's settings fill the numbered slots `gateway_variable_1` to `15` plus `merchant_bypass_zero_auth` on the merchant row; the libraries read them directly, unencrypted (batch 4; security finding 5).
- **New:** the payment provider (Vrio Vault) holds connector credentials; Vrio Billing holds a reference and the business settings (batch 4 rows).
- **Verdict:** intended change: no gateway credential is stored in Vrio Billing. Migration moves each credential to the provider and maps the 22 business labels to their policies.
- **Covers:** merchant `gateway_id`, `gateway_variable_1`, `gateway_variable_2`, `gateway_variable_3`, `gateway_variable_4`, `gateway_variable_5`, `gateway_variable_6`, `gateway_variable_7`, `gateway_variable_8`, `gateway_variable_9`, `gateway_variable_10`, `gateway_variable_11`, `gateway_variable_12`, `gateway_variable_13`, `gateway_variable_14`, `gateway_variable_15`, `merchant_bypass_zero_auth`.

### PAR-PAY-034 Payment methods, card types and currencies a merchant account accepts
- **Given** a merchant account's payment methods, card types, default currency and allowed currencies. **When** a charge is routed. **Then** ?
- **Old:** payment method and card type are candidate filters on every route path (PAR-PAY-013) and checked on the fixed and passed-merchant paths (PAR-PAY-001). The charge's currency: the one passed with the order, else the route's, else the merchant's default (`_merchant` 4138 to 4150). A posted currency is checked against the merchant's allowed currencies only when a merchant is posted or the campaign has a fixed merchant (`valid_order_currency`, `MY_Form_validation` 2449 to 2474); on a route, nothing checks that the chosen merchant takes that currency. *To confirm:* what the gateway does with a currency its account does not take.
- **New:** candidate filter (doc 02 §4.2); currency rules from the money contract (decisions 2026-12-04).
- **Verdict:** match, with the requirement that currency is a candidate filter on every path.
- **Run 2026-12-08** (`par_pay_034.py`): USD on the route approved (control); EUR with merchant 1 posted refused "Invalid currency for merchant 1" (as read); route currency USD with EUR posted: charged in USD, the posted currency silently replaced (new: the order's currency is not what the caller sent). EUR on the route failed with HTTP 500 from the exchange-rate timeout (DEF-085), so the unchecked-currency case waited for a re-run. Re-run with a stored EUR rate: EUR on the route was charged and approved on merchant 1, which does not take EUR: nothing checks the currency on a routed charge.
- **Covers:** merchant `payment_method`, `merchant_card_type`, `currency_id`, `currency_value`, `merchants_currency`.

### PAR-PAY-035 Processing limit, month-to-date figures and daily rebill limit
- **Given** a processing limit (in US dollars) with "enforce" on, and a daily rebill limit. **When** charges run. **Then** ?
- **Old:** month-to-date revenue, charges and first charges are recomputed by the `cache_merchants` job from approved sales and captures since the first of the month, in US dollars, before refunds (`Transaction_m` 780 to 820; `Batch::cache_merchants` 3308 to 3380). Checkout excludes merchants over the limit (`Route_m::get_route_merchants`, `check_merchant_limit`); renewals are held (PAR-PAY-004); the charge's own amount is not counted (DEF-049). The daily rebill limit holds renewals once the day's count is met (DEF-048).
- **New:** atomic counters with a reservation (doc 02 §4.6).
- **Verdict:** intended change. Requirement: each limit states what it counts (gross or net of refunds, which currency) and is checked with the charge's amount reserved.
- **Covers:** merchant `merchant_processing_limit`, `merchant_processing_inforce`, `merchant_mtd_revenue`, `merchant_mtd_transactions`, `merchant_mtd_initial`, `merchant_daily_rebills_limit`; DEF-048, DEF-049.

### PAR-PAY-036 BIN profiles on the merchant account
- **Given** a merchant account with an initial, a rebill or a priority BIN profile. **When** charges run. **Then** ?
- **Old:** the initial profile refuses a first charge on a matching BIN on the passed and fixed merchant paths (`check_bin_block` 92 to 100) and at processing (`transaction_can_process`); the rebill profile holds renewals (PAR-PAY-004); the priority profile is used by the route's BIN priority (PAR-PAY-017).
- **New:** BIN rules (PAR-PAY-017).
- **Verdict:** match.
- **Covers:** merchant `bin_profile_id`, `rebill_bin_profile_id`, `priority_bin_profile_id`.

### PAR-PAY-037 Fallback merchant when a subscription is reactivated
- **Given** a card subscription whose waiting charge is on an inactive merchant account with a fallback set. **When** it is reactivated. **Then** ?
- **Old:** the waiting charge is moved to the fallback merchant if it is active and takes the card type; otherwise it stays and a note is written (`check_merchant_fallback` 9284 to 9355). Only on reactivation; ordinary renewals on an inactive merchant are never moved (DEF-047).
- **New:** renewals re-run routing at charge time (doc 02 §4.2).
- **Verdict:** match on intent: the fallback becomes a routing rule ("if this merchant cannot take it, use that one") applied to every charge, not only reactivations.
- **Covers:** merchant `fallback_merchant_id`.

### PAR-PAY-038 A tax rate set on the merchant account
- **Given** a merchant account with a tax rate and a state. **When** a charge ships to that state. **Then** ?
- **Old:** tax is worked out in this order (`Sublyticsbilling.php` 12345 to 12395): an outside tax connection on the campaign; else the merchant account's rate, when the shipping state is the merchant's state; else the campaign's tax profile. So the tax on the same order changes with the merchant account routing picks, and a checkout cascade or a renewal on another merchant can change it (DEF-057). A company setting adds shipping to the taxable amount.
- **New:** tax belongs to the price calculation (doc 14, FR-OFF-020), not to routing.
- **Verdict:** design gap: Proposal v1 does not say merchant account tax must go. **Fix:** tax depends on what is sold, to whom and where (and the seller's registrations), never on the merchant account; migration turns each merchant rate into a tax rule only if the merchant confirms it reflects a real registration.
- **Run 2026-12-07 on a running copy** (`par_pricing_g7.py`): the account's 6% replaced the campaign profile's 10% on charge 1 and on the renewal (DEF-057).
- **Covers:** merchant `merchant_tax`; DEF-057.

### PAR-PAY-039 Fees, reserves, batch and deposit dates
- **Given** a merchant account's processing rate, per-transaction fees, reserve, batch time and deposit delay. **When** a charge completes. **Then** ?
- **Old:** an estimated fee is stored on each transaction (`calculate_fee` 7337 onward: rate times amount plus the fixed fee for its type; decline fees on declines; floating point, the rate part not rounded), and a batch date and deposit date are worked out from the gateway batch hour (Eastern time) and the deposit delay in days or business days (`Connect::set_bank_date` 3550 to 3575). Reserves, fee schedule and chargeback deposit settings are stored for reports. *To confirm:* which reports read them (reporting domain).
- **New:** reporting domain (doc 06); money as integer minor units (repository rule 3).
- **Verdict:** intended change: fee and deposit estimates are reporting outputs computed from the ledger in integer money, not values written at charge time.
- **Covers:** merchant `merchant_processing_perc`, `merchant_cb_fee`, `merchant_alert_fee`, `gateway_sale_fee`, `gateway_refund_fee`, `gateway_void_fee`, `gateway_decline_fee`, `gateway_batch_time`, `reserve_type_id`, `merchant_reserve_cap`, `merchant_reserve_perc`, `merchant_reserve_release_days`, `merchant_deposit_delay`, `merchant_deposit_delay_bis_day`, `fee_type_id`, `merchant_deposit_cb`, `merchant_deposit_cb_fee`.

### PAR-PAY-040 The processor portal login kept on the merchant account
- **Given** a merchant account with its processor portal type, username and password filled in. **When** staff view or export merchants. **Then** ?
- **Old:** the password is a plain text field, shown on the form, offered as an index column and included in exports (`Fields.php` 35459 to 35475; field list `inventory/generated/fields.csv` line 1855). Nothing in billing reads it. Security finding 6.
- **New:** not in scope.
- **Verdict:** intended change: Vrio Billing does not store third-party portal logins; migration does not carry them.
- **Covers:** merchant `portal_type_id`, `portal_username`, `portal_password`.

## Batch 6: eligibility before a charge

**Correction to the denominator (2026-12-05):** the ruleset form (6 fields) is not a payment rule. Rulesets are customer segments used by reports, alerts, counters and exports (`libraries/Rep.php` 728 to 830; `controllers/Alert.php`, `Counter.php`; `Batch::_get_data` 2365); doc 01 placed the table in payments by its name. Moved to the reporting domain; `tools/parity_coverage_payments.py` no longer counts it.

Checkout checks run in `process_order` (`Sublyticsbilling.php` 1069 onward) before routing; renewal checks run in `transaction_can_process` (`MY_Form_validation.php` 4683 to 4800) before each charge.

| ID | Scenario | Verdict | Confidence |
|---|---|---|---|
| PAR-PAY-041 | Prepaid cards refused on a campaign | match | read from code |
| PAR-PAY-042 | BIN block on a campaign, and BIN profiles themselves | match | read from code |
| PAR-PAY-043 | An order with no payment method | match | read from code |
| PAR-PAY-044 | Fraud pre-check before routing | intended change | read from code; to confirm (each fraud service) |
| PAR-PAY-045 | Buy now, pay later refused on recurring offers | design gap | read from code |
| PAR-PAY-046 | Rules hard-coded for named tenants: item sales by state, renewals not before the last shipment | design gap | read from code |
| PAR-PAY-047 | The other renewal checks: connection level, account past due, consent, one charge at a time | match | read from code |

### PAR-PAY-041 Prepaid cards refused on a campaign
- **Given** a campaign that does not allow prepaid cards. **When** a checkout uses a card marked prepaid. **Then** it is refused before routing, with a note on the order (1081 to 1086). Renewals are not checked.
- **New:** an eligibility rule reading card attributes (doc 02 §4.2).
- **Verdict:** match. Requirement: whether the rule also applies to renewals is stated per rule.
- **Covers:** doc 02 stage "Eligibility".

### PAR-PAY-042 BIN block on a campaign, and BIN profiles themselves
- **Given** a campaign BIN profile. **When** a checkout card's BIN is in it. **Then** refused before routing (1088 to 1095). A BIN profile is a named, active or inactive list of BINs, each with issuer and card type; it is used by campaigns, merchant accounts (initial, rebill, priority, PAR-PAY-036) and route merchants (PAR-PAY-017). Only exact BIN matches count.
- **New:** BIN rules (PAR-PAY-017).
- **Verdict:** match. Requirement: one BIN list model usable at every level.
- **Covers:** BIN profile `bin_profile_id`, `bin_profile_name`, `bin_profile_active`, `bin_profile_notes`; BIN profile entry `bin_profile_bin_id`, `bin_profile_id`, `card_bin`, `cc_bin_issuer`, `cc_bin_card_type`.

### PAR-PAY-043 An order with no payment method
- **Given** a checkout with no payment method. **When** processed. **Then** it is allowed only when the campaign does not require one, the total is 0 and nothing recurs (`campaign_payment_method_required` 2987 to 2993, `_validate_payment_method_id` 2999 onward); otherwise refused with the reason.
- **New:** eligibility (doc 02 §4.2).
- **Verdict:** match.
- **Covers:** doc 02 stage "Eligibility".

### PAR-PAY-044 Fraud pre-check before routing
- **Given** a campaign with a fraud connection (Kount and others). **When** a checkout runs. **Then** the service is asked first and a refusal stops the order before 3DS and routing (`check_fraud_connection`, called at 1102 to 1103). *To confirm:* each service's rules (ScriptGate's domain).
- **New:** a risk verdict is an input to billing (doc 10 §2); ScriptGate supplies it.
- **Verdict:** intended change: Vrio Billing reads a verdict, it does not run fraud services itself.
- **Covers:** doc 02 stage "Eligibility".

### PAR-PAY-045 Buy now, pay later refused on recurring offers
- **Given** Afterpay, Klarna or Sezzle (payment methods 11, 12, 14, hard-coded). **When** any line's step is not marked final. **Then** the order is refused "not allowed for recurring offers" (1114 to 1124). A "one time sale" offer whose step is not marked final is treated as recurring here too (DEF-005).
- **New:** not stated.
- **Verdict:** design gap. **Fix:** a payment method states whether it can be used for agreements that renew; the check reads whether the plan renews (FR-OFF-001), not a step flag; no hard-coded IDs.
- **Covers:** doc 02 stage "Eligibility".

### PAR-PAY-046 Rules hard-coded for named tenants: item sales by state, renewals not before the last shipment
- **Given** (a) the hosts `hemper` and `demo`; (b) the hosts `local`, `shakerspoon`, `demo` and `staging`. **When** (a) a checkout ships to a state; (b) a renewal is due. **Then** ?
- **Old:** (a) 12 lists of US states and about 120 item IDs are written into the code (`check_invalid_state` 1016 to 1066); an item in a group may not ship to that group's states (1073 to 1078). (b) a renewal may not run before the previous charge's (or its shipment's) scheduled date plus an offset (`transaction_can_process` 4776 to 4787, "test rule"). Other tenants get neither (DEF-058).
- **New:** rules as data per tenant (doc 02 §4.4).
- **Verdict:** design gap: the outcomes are real merchant needs with no home in the design. **Fix:** (a) items carry where they may be sold (country and region), checked at checkout and renewal for every tenant; (b) a renewal-timing rule relative to the last shipment is a stated plan or fulfilment setting, if kept.
- **Covers:** doc 02 stage "Eligibility"; DEF-058.

### PAR-PAY-047 The other renewal checks: connection level, account past due, consent, one charge at a time
- **Given** a renewal due. **When** the batch considers it. **Then** it is skipped while: the customer belongs to an outside platform's connection below process level 3; the tenant's own Vrio account is past due (`COMPANY_STATUS` above 3, every renewal of the tenant stops); consent is required and not given; or it is not the earliest open charge on its subscription (`transaction_can_process` 4683 to 4800). Merchant account checks are in PAR-PAY-004.
- **New:** eligibility (doc 02 §4.2).
- **Verdict:** match. Requirement: each skip is recorded on the subscription with its reason (as PAR-PAY-004); tenant past-due holds are a platform policy with notice to the tenant.
- **Covers:** doc 02 stage "Eligibility".

## Batch 7: staff payment actions, pending results and side effects

The library methods are in `Sublyticsbilling.php`; the screens and API methods in `controllers/Transaction.php`, `Sale.php` and `Bulk_update.php`. Chargebacks, alerts and refunds done elsewhere are settled by the 2026-12-03 decision (one dispute record, money moved only by Vrio Payments) and are not re-traced here.

| ID | Scenario | Verdict | Confidence |
|---|---|---|---|
| PAR-PAY-048 | Refund, full or partial, with approval by permission level | match | read from code |
| PAR-PAY-049 | Void | match | read from code |
| PAR-PAY-050 | Capture of an authorisation: by staff, on a set date, on shipment | design gap | read from code |
| PAR-PAY-051 | Staff retry of a declined charge | design gap | confirmed on a running copy (2026-12-08), API and screen |
| PAR-PAY-052 | Staff move waiting charges to another merchant account | match | read from code |
| PAR-PAY-053 | Cash and check payments recorded by staff | match | read from code |
| PAR-PAY-054 | A pending result settled later | design gap | confirmed on a running copy (2026-12-08) |
| PAR-PAY-055 | What happens after a charge's result is saved | intended change | read from code |
| PAR-PAY-056 | Chargebacks, alerts and refunds done elsewhere | intended change | read from code (decisions 2026-12-03) |

### PAR-PAY-048 Refund, full or partial, with approval by permission level
- **Given** an approved charge. **When** staff (or the API) refund all or part of it. **Then** ?
- **Old:** refused when: the customer's connection is below refund level 3; the charge has no gateway; another refund on the order is still pending (one at a time); the campaign's refund limit in days has passed; or the amount is above what is left to refund (`transaction_can_refund`, `MY_Form_validation` 4985 to 5045). A refund row is created with the amount split across price, discount, shipping and tax in proportion, each rounded separately, so the parts can differ from the refund by a cent (DEF-060). A user below full refund permission (level 4) only creates a refund request, approved by processing it later (`refund` 10054 to 10215, permission check after the row is added). Optionally cancels the subscriptions; a check or "external" refund is recorded without a gateway call; the offer's (else the campaign's) refund notice is sent on success.
- **New:** money moves only through Vrio Payments; refunds are requests from Vrio Billing (decisions 2026-12-03).
- **Verdict:** match. Requirement: approval by permission with a request state; one pending refund per charge; time limit per channel; the cap is what is left; parts allocated by one rule that sums exactly (largest remainder, data rules M1 to M7).
- **Covers:** doc 02 stage "Side effects"; DEF-060.

### PAR-PAY-049 Void
- **Given** a charge not yet settled. **When** staff void it. **Then** a void row for the full amount is created and sent to the gateway (`void` 10256 onward; a $0 void skips the gateway, `process` 4449); optionally cancels the subscriptions; `transaction_can_void` (`MY_Form_validation` 5086 onward) refuses a void after a refund or on an unsupported connection. Whether the gateway has already settled is left to the gateway's answer.
- **New:** as refunds (Vrio Payments).
- **Verdict:** match.
- **Covers:** doc 02 stage "Side effects".

### PAR-PAY-050 Capture of an authorisation: by staff, on a set date, on shipment
- **Given** an order taken as an authorisation. **When** it is captured. **Then** ?
- **Old:** three ways. Staff capture (`doCapture`, `capture_transaction` 10219). A capture date on the order: the `capture` job calls the capture API for orders whose date has come; on failure it clears the date with a note, so the authorisation is never captured unless staff act (`Batch::capture` 577 to 650). Capture when the shipment has tracking (campaign "Auto Capture Trigger", with options for renewals and "schedule on capture"): the `auto_capture` job stops at once unless the host is `fp`, `everything420`, `ryanstore`, `crm` or `local` (`Batch.php` 657 to 662), and the campaign fields are shown only on those hosts (DEF-058). Nothing tracks the authorisation's expiry at the gateway.
- **New:** not stated in doc 02 beyond "capture of an earlier authorization" as a reason for an obligation.
- **Verdict:** design gap. **Fix:** capture policy per channel (immediately, on a date, on a fulfilment event), for first charges and renewals, available to every tenant; a failed capture is retried and alerted, never silently dropped; authorisation expiry is tracked and acted on before it lapses.
- **Covers:** doc 02 stage "Side effects"; DEF-058.

### PAR-PAY-051 Staff retry of a declined charge
- **Given** a declined charge. **When** staff retry it, optionally naming another merchant account. **Then** ?
- **Old:** allowed for a failed sale on card, ACH-like methods 3 and 4, and not if a later charge exists (`sale_can_reprocess`, `MY_Form_validation` 5326 to 5375). A first charge is routed again through `_merchant` with the named or previous merchant (PAR-PAY-001 path 1 checks). A subscription charge is re-created by `schedule_transaction`, the named merchant written straight onto it, and charged at once with `process` (`reprocess` 4242 to 4360): the pre-charge checks of `transaction_can_process` are not run, so an inactive or capped merchant, a rebill BIN block and a missing consent do not stop it, and the named merchant is not checked (DEF-059). A success on a cancelled subscription reactivates it.
- **New:** a staff retry is an attempt on the same obligation through the same `eligibility` and `route` functions.
- **Verdict:** design gap. **Fix:** a staff retry runs the same checks as any attempt; a named merchant is a routing preference that must pass them; overriding a check is a separate, permissioned and recorded choice.
- **Run 2026-12-08** (`par_pay_051.py`): `sale/doReprocess` naming a switched-off merchant charged and approved on it; a successful retry reactivated the cancelled subscription. DEF-059 confirmed through the API. Screen, same day (built-in browser, `sale/reprocess/2936`): the merchant list offered all 96 active merchant accounts and left out the one switched-off account (62, "QA Inactive Merchant"), as `Fields::sale_reprocess` builds it (`merchant_active` = 1); it included accounts on non-card gateways (check, PayPal, Sezzle) for a card sale and took no account of processing limits. So the screen hides switched-off accounts that the API accepts, and offers ones that cannot take the payment.
- **Covers:** retry mechanism "Staff retry of a declined charge"; DEF-059.

### PAR-PAY-052 Staff move waiting charges to another merchant account
- **Given** waiting card charges. **When** staff use bulk "Change merchant". **Then** each waiting card charge moves to the chosen active merchant account; others are skipped and counted; the screen warns the security code is not available (`Bulk_update::change_merchant` 1265, `doChangeMerchant` 1341, permission level 4).
- **New:** a recorded staff action changing a routing preference.
- **Verdict:** match. Requirement: the move passes eligibility for the new merchant (card type, currency, BIN) and is recorded per charge.
- **Covers:** doc 02 stage "Side effects".

### PAR-PAY-053 Cash and check payments recorded by staff
- **Given** a charge on cash or check. **When** staff record the amount received. **Then** it is completed with that amount and no gateway call (`process_cash` 10676 onward; checks also have edit and return actions, `Transaction.php` 1148 to 1260, 1945). Renewals on cash and check are never sent by the batch (PAR-PAY-004 selection excludes methods 2 and 5).
- **New:** an invoice paid by a recorded payment (doc 05).
- **Verdict:** match.
- **Covers:** doc 02 stage "Side effects".

### PAR-PAY-054 A pending result settled later
- **Given** a gateway returns pending (101 or 102), or Stripe "requires action". **When** the outcome becomes known. **Then** ? *To confirm:* no general job or callback that settles pending charges was found in the batch jobs or the webhook controllers; each gateway library may handle its own (for example Stripe's API answer leaves the customer to complete 3DS). Until settled, the charge has no completion date: it is not counted as approved or declined and the subscription waits.
- **New:** pending is a terminal state of the attempt loop (doc 02 §1); not stated how it ends.
- **Verdict:** design gap. **Fix:** every pending attempt has a time limit after which its real state is fetched from the provider; the provider's callback settles it; the subscription shows it is waiting.
- **Run 2026-12-08** (`par_pay_054.py`): a checkout with a redirect URL (3-D Secure started, never completed) left its charge with response code 101, no completion date and no decline; the order unplaced (no order date, status 0) and the subscription at status 4. The process, capture and auto-capture jobs changed nothing. Nothing settles or expires it.
- **Covers:** doc 02 terminal state "pending".

### PAR-PAY-055 What happens after a charge's result is saved
- **Given** a charge result. **When** it is saved. **Then** everything else happens in the same request (doc 02 §2.6, re-read at `_process_result` 5020 to 5400): order and subscription status, shipments, quantities, gift cards, rewards and balance, notices, pixels and postbacks, tax commit, push events, card tokens, fees and bank dates, US dollar amounts, the next charge's scheduling, and the kill-code check.
- **New:** side effects subscribe to attempt events with their own retries (doc 02 §4.3).
- **Verdict:** intended change. Each side effect is a requirement in its own domain (offers and billing rows for shipments, notices, rewards; reporting for fees and dates).
- **Covers:** doc 02 stage "Side effects".

### PAR-PAY-056 Chargebacks, alerts and refunds done elsewhere
- **Given** a chargeback, a dispute alert, or a refund made outside Vrio. **When** it is reported. **Then** today each is a transaction action (`chargeback` 10346, `alert` 10514, reverse) with an optional "cancel all" flag set by the caller.
- **New:** one dispute record per transaction; side effects are merchant policy (decisions 2026-12-03).
- **Verdict:** intended change, decided 2026-12-03.
- **Covers:** doc 02 stage "Side effects".

## Batch 8: sweep

| ID | Scenario | Verdict | Confidence |
|---|---|---|---|
| PAR-PAY-057 | Dunning profile settings also traced in offers and billing | match | read from code |
| PAR-PAY-058 | Route currency | match | read from code |
| PAR-PAY-059 | Names, notes, identifiers and audit fields on payment records | match | read from the field definitions |
| PAR-PAY-060 | Testing a route | match | read from code |

### PAR-PAY-057 Dunning profile settings also traced in offers and billing
- **Given** a dunning profile's name, "sticky" recovery discount and "original attempt date" setting. **When** a declined renewal recovers. **Then** the next date and the discount follow PAR-OFF-022 and PAR-OFF-039 (re-read there; decision D7 held). The profile and step identifiers link steps to profiles and profiles to offers (`dunning_id` on the offer).
- **New:** collection policy (PAR-PAY-007, 009).
- **Verdict:** match; the open choice is D7.
- **Covers:** dunning profile `dunning_id`, `dunning_name`, `dunning_notes`, `dunning_discount_sticky`, `dunning_original_attempt_date`; dunning step `dunning_cycle_id`, `dunning_id`.

### PAR-PAY-058 Route currency
- **Given** a route with a currency. **When** it picks a merchant account. **Then** the charge takes the route's currency unless the order passed one (`_merchant` 4144 to 4150); `getMerchant` reports it (`Route.php` 771 to 773). Not checked against the merchant account's currencies (PAR-PAY-034).
- **New:** currency is a candidate filter (PAR-PAY-034).
- **Verdict:** match, with PAR-PAY-034's requirement.
- **Covers:** route `currency_id`, `route_id`, `route_name`, `route_notes`.

### PAR-PAY-059 Names, notes, identifiers and audit fields on payment records
- **Given** any payment record (merchant account, route, route merchant, merchant group, dunning profile and step, BIN profile and entry, 3DS record). **When** it is created or edited. **Then** it carries its identifier, name and notes, and who created and last changed it and when; edits write a revision row (revision tables, doc 01).
- **New:** every record carries its tenant and audit trail; history is only added to (repository rules 5 and 10; decisions 2026-12-03).
- **Verdict:** match.
- **Covers:** merchant `created_by`, `modified_by`, `date_created`, `date_modified`; route `created_by`, `modified_by`, `date_created`, `date_modified`; route merchant `route_id`, `route_merchant_id`, `created_by`, `modified_by`, `date_created`, `date_modified`; merchant group `merchant_group_id`, `merchant_group_notes`, `created_by`, `modified_by`, `date_created`, `date_modified`; dunning profile `created_by`, `modified_by`, `date_created`, `date_modified`; dunning step `created_by`, `modified_by`, `date_created`, `date_modified`; BIN profile `created_by`, `modified_by`, `date_created`, `date_modified`; BIN profile entry `created_by`, `modified_by`, `date_created`, `date_modified`; order 3DS record `date_created`.

### PAR-PAY-060 Testing a route
- **Given** a route. **When** staff test it with a payment method, card type, BIN, customer, items and a count (`Route::doTest` 891; added from the cross-checks). **Then** the route pipeline is run in test mode (`Routing::route_merchants` with the test flag) and the merchants it would choose are shown, without charging.
- **New:** a routing simulator on the same rules, showing each rule's effect (doc 02).
- **Verdict:** match.
- **Covers:** routing simulator (cross-checks ledger: `route_test`).
