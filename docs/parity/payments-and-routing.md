# Parity matrix: payments and routing (on paper)

**Status:** batch 1 (routing: the 3 interaction rows carried over from offers and billing) drafted 2026-12-05. Row shape as offers and billing. Verdicts not yet walked; decisions they raise are held with D1 to D18 until the whole review is done (`docs/decisions.md`).
**Old system read at:** `sublytics` `0a3a5a6db`. Every old result below was re-read from code, not taken from doc 02 or doc 14.
**New design compared:** `docs/plan/02-payment-orchestration.md` §4 (target design: `route`, `classify`, `next`, counters and health), doc 14 §2.6 "In the new model", doc 11.
**Machine-readable copy:** not generated yet. `tools/parity_matrix_csv.py` and `tools/parity_coverage.py` read offers and billing only; extending them to this domain is a plan question for JB (see "Coverage").

## How to read a row

As `offers-and-billing.md`: **Old result** is what the code does, with *read from code* or *to confirm*; **New result** is what the compared design does, with its section; **Verdict** is *match*, *intended change* or *design gap*; **Covers** names the interaction rows, capabilities and fields.

## Coverage

Not built yet. Proposed denominator, to agree before batch 2: the route pipeline steps (doc 02 §2.2, 12 steps plus the 5 override paths), the outcome contract stages (doc 02 §1), the route, route merchant, merchant (gateway account), dunning profile and dunning step form fields from `inventory/generated/fields.csv`, and the retry mechanisms doc 02 §2.5 lists. Batch 1 closes the 3 routing interaction rows left over from offers and billing (`offers-and-billing-coverage.csv`, now pointing here).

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
- **Covers:** doc 14 §2.6 "Routing on renewals"; doc 02 §2.2 override path 1; dunning step merchant and sticky fields (named for the dunning field batch).

### PAR-PAY-004 Renewal due on a merchant that cannot take it
- **Given** a renewal is due on a merchant that is (a) inactive, (b) over its month-to-date processing limit, (c) at its daily rebill limit, or (d) blocked by a rebill BIN profile. **When** the renewal batch runs. **Then** ?
- **Old:** (a) not selected at all (`Transaction_m::get_scheduled` 589): no count, no record, stays due with a past date (DEF-047). (b) to (d) skipped by `transaction_can_process` (4683 onward), retried every run, counted only as "Bypassed M" in the batch notice (`Batch.php` 213 to 245); (b) and (c) charge late when the window resets, (d) never (DEF-048). Nothing re-routes. (b) is checked without the charge's own amount (DEF-049).
- **New:** routing re-runs at charge time with live counters and merchant health (doc 02 §4.2, §4.6), so another eligible merchant would be chosen. Silent on what happens when no merchant can take the charge, and on whether a merchant may prefer holding to moving.
- **Verdict:** design gap. Moving to another merchant is an intended change from today's hold; holding with no record is a defect, not parity. **Fix:** when no candidate can take a due charge, it is held with a reason on the subscription and an event, staff are alerted, and the policy states the hold limit and what follows (move, dunning, or cancel); "hold rather than move" is a policy choice, not an accident.
- **Covers:** doc 02 §2.2 step 6 (caps), §4.6; DEF-047, DEF-048, DEF-049.
