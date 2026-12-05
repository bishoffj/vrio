# 14 — Offer model, Proposal v1

**Status:** proposal, version 1 (2026-12-04), corrected 2026-12-05 from the parity matrix (`docs/parity/offers-and-billing.md`). Design rationale only: the requirements that go to Vrio's framework are `docs/requirements/offers-and-billing.md`. Not decided.
**Basis:** what the old Vrio CRM *can* do, read from `sublytics` `0a3a5a6db` (form definitions in `libraries/config/Fields.php` via `docs/inventory/generated/fields.csv`, cycle logic in `Sublyticsbilling::schedule_transaction`, timeframes in `helpers/timeframe_helper.php`, subscription actions in `controllers/Order_offer.php`). How much each capability is used is deliberately not a factor here (JB, 2026-12-05); usage shapes the screens later, not the model.
**Builds on:** doc 05 §3 (five layers), Proposal v1 core loop (`docs/decisions.md`), the money contract (M1 to M7 plus proposed M8).

---

## 1. What the old system can do (capability catalogue)

Merchants configure billing in four places: the **campaign** (what is sold where, shipping, payment methods, connections), the **offer** (48 fields on edit, 51 on add), the **offer cycle** (61 fields, one row per billing step) and the customer's **subscription** (`orders_offer`, with overrides).

| # | Capability | Where it lives today |
|---|---|---|
| C1 | One-time sale or recurring plan | `offer_type_id` (1 One Time Sale, 2 Recurring); the scheduler never reads it: a one-time sale is step 1 marked final (PAR-OFF-001, 002) |
| C2 | Numbered billing steps, each with its own product, price and shipping price | `offers_cycle` rows by `offer_cycle_weight` |
| C3 | If no step is marked final, the last step repeats | Implicit: the next step is the highest step number at or below the next charge number (`schedule_transaction`); the field help says "if not [final], the last cycle will repeat" |
| C4 | Loop: after the last step, restart from step *k* | `offer_loop_cycles`, modulo arithmetic in `schedule_transaction` (the screen field is shown only on a few named hosts) |
| C5 | Final step: stop billing and mark the subscription complete; staff can also mark any single charge final | `offer_cycle_final`, copied onto each charge as `transaction_final` (`_transaction_id`, line 4033); `Transaction::doMarkFinal`; `status_type_id` 3 |
| C6 | Status set automatically when a step's charge succeeds | `offer_cycle_completion_status_type_id` (shown only on a few named hosts) |
| C7 | Trial step | `offer_cycle_trial`; no billing effect: only changes return handling (PAR-OFF-014, 066) |
| C8 | $0 renewal steps skip the gateway and advance | `offer_cycle_price` description and code; only on the 43 of 64 gateway libraries that read the bypass flag; a $0 first charge goes to the gateway (PAR-OFF-013) |
| C9 | Authorise the first renewal at signup, capture it on schedule | `offer_cycle_auth_next_charge`; works only from step 1, always for step 2 (PAR-OFF-016) |
| C10 | Next charge timing by number of days, or by a named date rule | `offer_cycle_length`, or `charge_timeframe_id` → `timeframes` |
| C11 | Date rules as data: +/- days, weekday, day of month, quarter, year, with start and end | `timeframes` table, `set_timeframe` |
| C12 | What starts the clock: scheduled charge time, the day the charge ran ("completed charge time"), or delivery | `offer_cycle_trigger_type_id` (delivery hidden in screens) (PAR-OFF-018) |
| C13 | Delivery-based billing: extra days after delivery allowed, up to a maximum | `offer_cycle_deliver_extend`, `_value` |
| C14 | Hour of day for the charge | `offer_cycle_trigger_hour` |
| C15 | Signup cutoff for a box (sign up by the cutoff and get this period's box) | `charge_ship_cutoff`, `shipping_cutoff_timeframe_next` |
| C16 | Prepaid: several shipments per charge, at a count and interval or date rule | `offer_cycle_multiple_shipments`, `_count`, `_interval`, `shipping_timeframe_id` |
| C17 | Fulfilment delay (hours or a date rule), quantity per shipment, quantity on the first shipment of each charge only | `fulfillment_delay`, `fulfillment_delay_timeframe_id`, `fulfillment_quantity`, `_initial_only` (PAR-OFF-063) |
| C18 | Customer may skip a charge, or a shipment | `offer_cycle_skippable`, `offer_cycle_shipment_skippable` |
| C19 | Customer may pause and unpause | `offer_pause`; `Order_offer::doPause`, `doUnpause` |
| C20 | Customer may change frequency, from an allowed list; the help says last step only, but the check is commented out, so any step (PAR-OFF-025) | `offer_frequency_editable`, `offers_timeframes`; `doChangeFrequency` |
| C21 | Swap offer or item; change quantity | `offers_swaps`, `items_swaps`; `doSwap`, `doSwapItem`, `doChangeQuantity` |
| C22 | Expiry: a fixed term from the first successful charge; reminder two weeks before; reactivate | `expired_timeframe_id`, `doExpire`, `doReactivate` (PAR-OFF-054) |
| C23 | Add a free shipment to the latest successful charge | `offer_add_shipment`, `doAddShipment` |
| C24 | Gift subscriptions with claim flow | `offer_giftable`, three gift notices, `doEditGift`, `doResendGift` |
| C25 | Eligibility: one per customer (optionally within N hours), one per card (by vault token; wallets not checked) | `offer_one_per_customer`, `_period`, `offer_one_per_card` (PAR-OFF-056, 057) |
| C26 | Offer usable on every campaign | `offer_global` |
| C27 | Price per item variation | `offers_cycle_variations_price` |
| C28 | Subscription price at signup; per-charge price edits by staff | `orders_offer.order_offer_price` sets the first charge; `order_offer_price_override` then only switches off quantity and promotional discounts (`calculate_discount`); renewals are priced from the cycle (see §2.5). Staff edit a scheduled charge's amounts (`Transaction::editTransaction`) |
| C29 | Discount stacking in a fixed order, with a price floor and a "percentages on the original total" switch | doc 05 §1.2; `offer_cycle_price_minimum`, `discount_calculation_total`; `offer_discount_exclude` |
| C30 | Quantity discounts per step; in practice only charges on step 1 get them (PAR-OFF-038) | `quantity_discount_id` |
| C31 | Rewards (flat or percentage to customer balance, with expiry); gift cards issued with limit and expiry | `offer_cycle_reward_*`, `offer_cycle_gift_card_*` |
| C32 | Product types: product, item ("Custom" on Vrio screens), reward, gift card, dynamic item ("Shared"), other (digital or charge only); item or bundle | `offer_cycle_product_type_id`, `item_id`, `product_id` (PAR-OFF-068) |
| C33 | Upsells before checkout, after purchase, and on renewals, with upsell parent price | `upsell_profile_id`, `post_upsell_profile_id`, `recurring_upsell_profile_id`, `offer_upsell`, `offer_upsell_parent_price` |
| C34 | Dunning schedule per offer | `dunning_id` |
| C35 | Return profile per step | `return_profile_id` |
| C36 | Notices: 16 on the offer, 5 on the step, with timing (before or after charge, once per step, skip on first charge) | `*_responder_id`, `responder_trigger_*` |
| C37 | Postbacks: cancel, reactivate, expire on the offer; successful charge on the step | `offer_*_postback_url`, `transaction_postback_url` |
| C38 | Store-front content: title, description, image, URL, terms, categories, code | `offer_title`, `offer_description`, `offer_image`, `offer_url`, `offer_terms`, categories, `offer_code` |
| C39 | Mapping to an outside billing platform's offer | `connection_id`, `connection_offer_id` |
| C40 | Revision history (history only: subscriptions read the live steps, so every edit reaches every subscriber, PAR-OFF-088) | `offers_revision`, `offers_cycle_revision` |
| C41 | Cancel by customer or staff, immediate, with reason (added 2026-12-05, PAR-OFF-059) | `cancel_order_offer`; `cancel_type_id`, `cancel_by`, `date_cancel` on the subscription |

## 2. The proposed model

One idea: **what is sold, what it costs, when it is charged, what happens around each charge, and the customer's own copy** are separate things that refer to each other. Every capability in §1 is a setting on one of them.

| Entity | What it is | Takes over from |
|---|---|---|
| **Product** | What is sold: item, variant, bundle, digital good, gift card, reward. Catalog only; no price. | Items, bundles, product type (C32) |
| **Price** | An amount in minor units and a currency, for a product (or variant), scoped by market and channel, typed or derived (money rules M1 to M3). Several per product. | Cycle price, variation prices, item price, campaign shipping (C2, C27) |
| **Offer** | The merchant's plan, versioned. Holds an ordered list of **phases** and the offer's **policies**. Changing it creates a new version; existing subscriptions stay on theirs unless moved. | Offer + offer cycles |
| **Phase** | One step of the plan: which products and prices, how many charges it lasts (1, N, or until changed), what comes after it (next phase, go back to phase *k*, or end with a status). | Cycle rows (C2 to C8) |
| **Schedule** | When charges happen: an interval or a date rule (C11), what starts the clock (an event: charge scheduled, charge completed, shipment delivered, or any outside event), anchor day, hour, cutoff rule. Reusable across offers. | `offer_cycle_length`, `charge_timeframe_id`, trigger, hour, cutoff (C10 to C15) |
| **Fulfilment plan** | What ships per charge: shipments per charge, their interval or date rule, delay, quantity rules, skippable. | C16, C17, C18 (shipment) |
| **Policies** | Eligibility (one per customer, card, period), what the customer may do (pause, skip, change frequency within an allowed list, swap, change quantity, add a shipment), expiry, gifting, discount eligibility and price floor. | C18 to C26, C29 (floor, exclusion) |
| **Subscription** | The customer's copy: offer version, current phase and charge count, schedule anchor, and overrides as explicit records (a customer price, a frequency, a quantity), each with who set it and when. | `orders_offer` (C28) |
| **Around a charge** (not on the offer) | Notices, webhooks, rewards, gift-card issuing and upsells are **rules on events** (charge succeeded, cancelled, expired, shipped, delivered…) that can be scoped to an offer or phase. Dunning stays a separate, reusable profile linked from the offer. | C31, C33, C34, C36, C37 |

### 2.1 Phases make the cycle behaviours explicit

| Old behaviour | Phase setting |
|---|---|
| No step marked final: the last cycle repeats (C3, implicit) | Last phase: lasts "until changed" or a set number of charges — always shown in the screen, never implied |
| Loop from step *k* (C4) | Last phase: "then go to phase *k*" |
| Final cycle, complete (C5, C6) | Phase: lasts N charges, "then end with status *complete*" (or any status) |
| Trial (C7) | An ordinary phase with its own price and schedule; the old flag only changed return handling, which moves to the return policy (corrected 2026-12-05) |
| $0 renewal advances without the gateway (C8) | A $0 renewal is recorded and advances without a payment attempt; a $0 first charge on a new card runs a card verification (decision D1 in the requirements) |
| Auth first renewal (C9) | Phase option: authorise the next phase's first charge at the start; capture on schedule |
| Editable frequency (C20; any step today, despite the help text) | Policy: frequency changes allowed in phases the merchant chooses (default: the last); lasts to the end of the phase unless set to persist (D5) |

### 2.2 Prices are worked out when the charge is made, in an order the merchant can see

1. Start from the subscription's price for the phase (an override if there is one, otherwise the offer version's price for the customer's market and currency).
2. Apply discounts in the merchant's chosen order (default: the old fixed order: promotional, order, dunning, quantity, code), each recorded with its source. Percentages compound or apply to the original amount (C29 switch). The price floor and offer exclusion apply.
3. Customer balance and gift cards, then tax for the address at charge time, then shipping.
4. The result is a **quote** recorded on the charge with every step shown. The customer preview (12 months ahead) uses the same calculation.

This replaces pricing the next charge when the previous one succeeds (doc 04, issue 2): price changes, tax changes and new discounts reach every charge that has not happened yet, under the merchant's grandfathering choice (keep, move at next phase, move now).

### 2.3 Date rules stay, as one shared component

The old `timeframes` (C11) are worth keeping: they already express "the 1st of next month", "next Monday", "end of quarter". They become one date-rule component used by schedules, cutoffs, fulfilment delay, expiry, dunning and notices, with a preview of the next dates.

### 2.4 Events start the clock, not just three hard-wired triggers

Today's three triggers (C12) become events a schedule waits on: charge scheduled, charge completed, shipment delivered, plus any outside event (a 3PL confirmation, a usage threshold). Delivery-based billing with extra days (C13) is the first case, no longer hidden in the shipping code.

### 2.5 How the settings interact (measured, sublytics `0a3a5a6db`)

The old system's behaviour comes from the order in which code checks things, not from stated rules. Each row is read from the code unless marked **to test** (traced but not proven; the scenario tests in §8 must confirm it).

| Interaction | What the old system does | Where |
|---|---|---|
| Final vs repeat | Repeat happens only when the charge's cycle is not final | `schedule_transaction` |
| Final vs loop | Final wins: it is checked and returns before the next cycle or loop is worked out | `schedule_transaction` lines 5414 and 5652 |
| Final on a middle step | Billing stops there; later steps never run | Final read from the charge's own cycle |
| Final and a decline | Final is acted on only after a successful charge; a declined final charge goes to dunning, completes if recovered, cancels if dunning runs out | `schedule_transaction` |
| Final and $0 | A $0 final renewal completes without a gateway call | Field help on `offer_cycle_price` |
| Final set by staff vs reactivation | Reactivation clears a staff-set final; it refuses when the cycle itself is final ("Cannot reactivate completed order offer because all cycles were billed") | `reactivate_order_offer` lines 9216 to 9227; `_transaction_id` line 3912 |
| Final and "authorise first renewal" | The authorisation is built from step 2 with its final flag cleared; the capture is built from the step at or below charge 3, so on a two-step offer it carries step 2's final flag, on three or more steps step 3's settings (to confirm; PAR-OFF-016) | `_check_offer_cycle_auth_next_charge` line 3455; `process` 5206 to 5218 |
| Loop | From the last step, the next step number maps back into steps *k* to last by modulo | `schedule_transaction` |
| Frequency change vs steps | Allowed at any step (the last-step check is commented out; the help still says last step); once set, the subscription's frequency overrides every later step's timing (PAR-OFF-025) | `MY_Form_validation` 3855 to 3862; `schedule_transaction` 5581 to 5583 |
| Signup price vs renewals | The subscription price sets the first charge only; renewals use the step price (or the variation's price) times quantity. The override flag switches off quantity and promotional discounts on renewals. This corrects doc 05 §1.2 step 1 | `_order_offers`, `_transaction_id`, `calculate_discount` |
| Variation prices | A step's price is replaced by the price of the customer's chosen variation | `Offer_m::update_offer_cycles_price` |
| Swap offer | The new offer continues at the same step number; the waiting charge is cancelled and a new one created from that step | `swap_order_offer` line 9533 |
| Swap to an offer without that step number | Refused, "Unable to swap offer"; no fallback (read from code, PAR-OFF-052) | `swap_order_offer` 9533, 9592 |
| Skip | A skip is passed to the scheduler as a success and counts as a completed charge, so it uses up a step; skipping a final charge completes the plan (read from code, PAR-OFF-048, 049) | `skip` 4899 to 4949; `transaction_load_last_complete_or_skip` |
| Skip a shipment on a prepaid step | Skips a cycle and reschedules the next charge | Field help on `offer_cycle_shipment_skippable` |
| Dunning discount | A "sticky" dunning discount carries into the next charge, which carries it again on success, apparently for every later charge (to confirm, PAR-OFF-039) | `schedule_transaction` 5671; `calculate_discount` 7249 |
| Expiry | A fixed term from the first successful charge; the job expires up to two days early and also switches complete and paused subscriptions to expired (PAR-OFF-054) | `Order_offer_m::get_scheduled_expired` 550 to 553 |
| Completion status | A step can set the subscription's status when its charge succeeds | `offer_cycle_completion_status_type_id` |

**In the new model these become stated rules, evaluated in a fixed, documented order** after every charge outcome:
1. Outcome: success, decline (go to dunning, stop here) or skip (record, then continue as the merchant's skip rule says: use up the charge or not).
2. Phase end: has this phase reached its length? If the phase ends with a status (final), apply it and stop. A staff action "end after this charge" is the same rule on one subscription.
3. Next phase: the phase's "then" setting (next, go to phase *k*, end).
4. Schedule: the subscription's own frequency if set, otherwise the phase's schedule.
5. Price: worked out at charge time (§2.2), so swaps, frequency changes and price changes always use current rules.
6. Reactivation can undo a staff "end"; it cannot reopen a plan whose phases have all been billed unless the merchant chooses a phase to resume from.

### 2.6 Links beyond the cycle-to-cycle journey (second pass, measured)

| Link | What the old system does | Where |
|---|---|---|
| Shipping on renewals | Cycle shipping price times quantity, **plus** the campaign's shipping profile price when the campaign's "recurring" shipping flag is on; only for product types product, item and dynamic item | `_campaign_shipping` |
| Shipping profile thresholds | The profile price is worked out on the discounted total, with discounts calculated as for charge 1 even on renewals (read from code, PAR-OFF-042) | `_campaign_shipping` calls `calculate_discount(..., 1, ...)` (3415) |
| Routing at checkout | Always by the campaign's route (`campaign_route_merchants`), narrowed by the items' allowed merchants, card type, payment method, BIN and caps | `_merchant`, `Routing.php` |
| Routing set on the offer | Code for an offer-level route or merchant exists (`Routing::offer_route_merchants`, "merchant ID specified in offer") but nothing calls it; its callers are commented out. Dead path | `Routing.php` lines 75 to 85, 448, 464 |
| Routing on renewals | The previous charge's merchant is reused ("Merchant ID passed from previous transaction") unless a dunning step or a routing connection chooses another | `Routing.php` line 154; `schedule_transaction` |
| Next date after a recovered decline | Counts from the original attempt's date when the dunning profile sets `dunning_original_attempt_date` (respecting a later reactivation or unpause); otherwise from the successful retry | `set_from_date` |
| Recovered decline on a day-of-month plan | The customer's billing day is permanently moved to the day it recovered (`charge_timeframe_day_of_month` rewritten) | `set_from_date` |
| Staff "schedule from today" | Counts the next date from today instead of the scheduled date; "completed charge" trigger always counts from today | `set_from_date` |
| Charge hour options | Hour of the original order, hour of the last successful charge, N hours after, or a fixed hour; dunning has its own set of the same options | `schedule_transaction` |
| Plan completed (final) | No notice slot and no event of any kind: the old path stores none, and the newer event detection does not map "complete" (read from code, PAR-OFF-073) | `schedule_transaction` line 5414; `Order_m::detect_order_offer_events` |
| Signup price override and upsells | The signup override is ignored for offers priced from their upsell parent; the parent price applies to charge 1 only, renewals use the upsell's own step price (read from code, PAR-OFF-079) | `_order_offers` line 2532 |

**In the new model:** shipping is one stated rule per phase (phase price, profile, or both, chosen by the merchant); routing can be set per offer or per phase as a real option, not dead code; the renewal merchant is a routing decision with "keep the last merchant" as a rule, not an accident; the next-date basis after a recovered decline and whether it moves the billing day are dunning-profile settings shown in the preview; completion is an event with its own notice and webhook.

### 2.7 Third pass: timing of tax, pause, expiry, notices, gifts and discounts (measured)

| Link | What the old system does | Where |
|---|---|---|
| Tax timing | Tax is worked out again when the charge runs (`process` calls `recalculate_transaction_tax`; grouped charges call `apply_tax`) and committed to the tax connection after the result. Price and discounts were frozen when the charge was scheduled. So one charge mixes two timings: price at schedule time, tax at charge time | `process`, `process_group`, `_process_result` |
| Customer balance timing | Flagged rewards and customer balance are applied when the charge runs, after tax | `process` (`auto_apply_transaction_reward`) |
| Pause | Sets the status to paused; the `pause` batch job then **skips** each charge that comes due, retries included, without checking "skippable". Skips use up steps, so a paused subscription moves through phases and can complete while paused; a declined renewal is forgiven (read from code, PAR-OFF-050) | `pause_order_offer`; `Batch::pause`; `Transaction_m::get_scheduled_pause` |
| Unpause | Sets the status back to active; nothing is rescheduled: the next waiting charge (already moved forward by the skips) is the next charge | `unpause_order_offer` |
| Expiry | Cancels the waiting charges and sets the status to expired; reactivation reschedules | `expire_order_offer`; `reactivate_order_offer` |
| "Days before charge" notices | Sent by the `responder` batch job for waiting charges due within the configured days, on **active** subscriptions only (paused ones receive nothing), using the waiting charge's cycle settings and the "once per cycle" flag | `Responder_m::get_scheduled` |
| Gift subscriptions | The subscription carries the recipient and a `gift_date` that schedules the gift notice | `_order_offers` |
| Gift card balance across lines | Spread across the charge's lines in proportion, with the rounding remainder on the last line | `apply_gift_cards` (corrected from `gift_claim`) |
| Upsell priced from its parent | "Use the parent offer discounted base price for upsell if items match"; the price is then not treated as an override, so discounts still apply | `offer_upsell_parent_price` description; `CartUtilv2` line 1280 |
| Cart-level flat discount across offers | Split evenly by the number of offers for most merchants; weighted by line value for four named hosts (a trial never made general). Two allocation rules for the same discount | `format_discounts` (`weighted_cart_discount` versus division) |

**In the new model:** one timing for the whole quote (price, discounts, tax, balance all at charge time, §2.2); pause is a state with an optional resume date that does not consume phase charges unless the merchant's skip rule says so; notices on paused subscriptions are a stated rule; one allocation rule for any amount spread across lines (largest remainder, the proposed money rule), used by discounts, gift cards, balances and refunds alike.

### 2.8 Design principle: one place per concept

Every concept is configured in exactly one place, and other records point to it. The old system breaks this repeatedly, which is where most of the interactions above come from:

| Concept | Places today | One place in the new model |
|---|---|---|
| Shipping price | Cycle shipping price, campaign shipping profile, the campaign's "recurring" flag, added together | **Shipping rates**: one table of rules, each a condition and a price. Conditions on what is in the shipment (product, category, quantity, weight), destination, charge number or phase, subtotal thresholds and sales channel. A stated way to combine lines (highest, sum, or a base per shipment plus per item). Offers and channels point to a rate table or override one rule; they never hold a shipping price |
| Price | Cycle row, variation prices, item price, subscription signup price, staff edits on a waiting charge | **Prices** on products and variants, per currency and market; customer-specific prices as explicit, audited overrides |
| Discounts | Eight sources in a fixed order (doc 05 §1.2) | **Discount rules** in one ordered list the merchant can see, each with its source, scope and allocation rule |
| Notices | Fields on offers (16), cycles (5), campaigns and reward profiles | **Notice rules on events**, scoped to an offer, phase, channel or account |
| Webhooks and postbacks | URL fields on offers and cycles, push events, merchant webhooks | **Versioned webhooks** on events |
| Date rules | `timeframes` used in five places with different meanings | **One date-rule component** (§2.3) |
| Routing | Campaign route, a dead offer route, the last merchant, dunning merchant | **Routing policy** per channel, offer or phase, with "keep the last merchant" as a rule |

Distinct costs by what is bought remain possible ("free shipping on the box, $4 on add-ons, $0 after charge 3"); they are rules in one table the merchant can read, and the preview shows the result.

## 3. Field-by-field mapping

### 3.1 Offer (edit and add forms)

| Field(s) | New home |
|---|---|
| `offer_id`, `original_offer_id` | Offer ID; version ID replaces "original" copies |
| `offer_name`, `offer_code`, `offer_notes` | Offer |
| `offer_title`, `offer_description`, `offer_image*`, `offer_url`, `offer_terms` | Store-front content on the offer (shown by Webdra or any store) |
| `primary_offer_category_id`, `secondary_offer_category_id` | Offer categories (any number) |
| `offer_type_id` | Implied by phases: one charge and end = one-time; anything else = recurring |
| `offer_active` | Offer version status (draft, active, retired) |
| `campaign_id`, `offer_global` | Where it is sold: sales channels or campaigns list the offer; "all channels" is a channel setting |
| `connection_id`, `connection_offer_id` | Import mapping in the migration toolkit; not on the offer |
| `offer_configuration`, `offer_price`, `offer_cycles`, `initial_item_id` | Quick-setup inputs on the screen that create phases and prices; not stored |
| `offer_one_per_customer`, `_period`, `offer_one_per_card` | Policies: eligibility |
| `offer_discount_exclude` | Policies: discount eligibility |
| `offer_pause` | Policies: customer actions |
| `offer_add_shipment` | Policies: customer actions |
| `offer_frequency_editable`, `offers_timeframes` | Policies: frequency changes, allowed schedules, phases where allowed |
| `expired_timeframe_id` | Policies: expiry (date rule); reminder becomes a notice rule |
| `offer_loop_cycles` | Last phase: "then go to phase *k*" |
| `offer_giftable` | Policies: gifting |
| `dunning_id` | Link to a dunning profile |
| `offer_upsell`, `offer_upsell_parent_price`, `upsell_profile_id`, `offers_upsells`, `post_upsell_profile_id`, `offers_post_upsells`, `recurring_upsell_profile_id`, `offers_recurring_upsells` | Upsell rules (before checkout, after purchase, on renewal) referencing offers and prices; checkout flow steps |
| 16 notices: `initial_charge_`, `refund_`, `void_`, `cancel_`, `reactivate_`, `pause_`, `unpause_`, `expired_`, `expired_reminder_`, `shipped_`, `rma_`, `return_`, `decline_`, `gift_`, `claimed_gift_`, `claimed_giftor_` `responder_id` | Notice rules on events, scoped to the offer |
| `offer_cancel_postback_url`, `offer_reactivate_postback_url`, `offer_expire_postback_url` | Versioned webhooks (subscription cancelled, reactivated, expired); the old URL formats served by a compatibility adapter during migration |
| `created_by`, `modified_by`, `date_created`, `date_modified` | Audit on every version |

### 3.2 Offer cycle

| Field(s) | New home |
|---|---|
| `offer_cycle_id`, `offer_id`, `offer_cycle_weight` | Phase ID, offer version, phase order |
| `offer_cycle_product_type_id`, `item_id`, `product_id` | Phase products (references to catalog products) |
| `offer_cycle_price`, `offers_cycle_variations_price` | Prices (per product or variant, per currency and market) referenced by the phase |
| `offer_cycle_shipping_price` | Shipping price on the phase, or a shipping profile; one rule, not both charged by surprise |
| `charge_timeframe_id`, `timeframe_frequency`, `offer_cycle_length` | Phase schedule (interval or date rule) |
| `offer_cycle_trigger_type_id`, `offer_cycle_trigger_hour` | Schedule: start event and hour |
| `offer_cycle_deliver_extend`, `_value` | Schedule: delivery event with allowed extension |
| `charge_ship_cutoff`, `shipping_cutoff_timeframe_next` | Schedule: cutoff rule |
| `offer_cycle_multiple_shipments`, `_count`, `_interval`, `shipping_timeframe_id`, `shipping_timeframe_frequency` | Fulfilment plan: shipments per charge and their schedule |
| `fulfillment_delay`, `fulfillment_delay_timeframe_id`, `fulfillment_delay_timeframe_disable`, `fulfillment_quantity`, `fulfillment_quantity_initial_only` | Fulfilment plan: delay and quantity rules |
| `offer_cycle_skippable`, `offer_cycle_shipment_skippable` | Policies (per phase): skip a charge, skip a shipment |
| `offer_cycle_final`, `offer_cycle_completion_status_type_id` | Phase: length and "then end with status" |
| `offer_cycle_trial` | Phase: trial flag |
| `offer_cycle_auth_next_charge` | Phase: authorise next phase's first charge |
| `offer_cycle_active` | Phase status within a draft version |
| `quantity_discount_id`, `offer_cycle_price_minimum`, `discount_calculation_total` | Discount rules on the phase; price floor; percentage basis |
| `offer_cycle_reward_type_id`, `_flat_rate`, `_percentage`, `_expiration` | Reward rule on "charge succeeded", scoped to the phase |
| `offer_cycle_gift_card_total`, `_expiration` | Gift card product settings (a gift card is a product) |
| `return_profile_id` | Return policy on the phase or product |
| `responder_id`, `responder_trigger_type_id`, `responder_trigger_days`, `responder_once_per_cycle`, `charge_responder_id`, `charge_responder_id_bypass`, `fulfillment_responder_id`, `shipped_responder_id`, `delivered_responder_id` | Notice rules on events with timing, scoped to the phase |
| `transaction_postback_url` | Versioned webhook "charge succeeded" (compatibility adapter during migration) |
| `preview_offer_result` | The 12-month preview (computed) |
| `created_by`, `modified_by`, `date_created`, `date_modified` | Audit |

Nothing is dropped as a capability. Dropped as **mechanisms**: hidden screens per named host (C4, C6, delivery trigger), the implicit "last cycle repeats", pre-priced next charges, float price columns, notices and postbacks as fields.

## 4. Against competitors (from `docs/inventory/competitor-capabilities.md`)

| Outcome | Old Vrio CRM | Proposal v1 |
|---|---|---|
| Ramp pricing (Recurly, Zuora) | Matched by per-cycle prices | Phases with prices; matched |
| Price versioning across cohorts (Stripe) | Not versioned (revisions only) | Offer versions with grandfathering choice; matched |
| Coupons, several per account (Recurly, Stripe) | One code per subscription line; fixed stacking order | Ordered discount rules, several per subscription; matched |
| Prepaid subscriptions (Recharge) | Yes | Fulfilment plan; parity |
| Pause, skip, swap, change frequency or quantity (Recurly, Recharge) | Yes | Policies; parity, plus automatic resume date |
| Proration on changes (Stripe, Recurly, Chargebee) | Not in core | Phase-aware proration as a price rule; gap closed |
| Usage-based and metered pricing (Stripe, Zuora, Chargebee) | No | Price types open for usage and meters (Phase 5); no migration needed |
| Tiered and per-seat (Stripe, Recurly, Zuora) | No | Price types (tiered, per unit); open |
| Build-a-box (Recharge, Zuora) | No | Phase products chosen per charge; Phase 2 |
| Test clocks (Stripe) | No | Simulator and preview on an injectable clock |
| Multi-currency local prices (Recurly, Recharge) | Weak (fails M1, M2, M5 to M7) | Prices per currency and market; matched |
| Delivery or event-triggered billing | Yes, hidden | Events start the clock; exceeds |

## 5. What gets better

- Every behaviour is a visible setting, and the preview shows the next 12 months for any offer version.
- Prices are integers with a currency, per market, and are applied when the charge is made.
- Changing an offer never silently changes live subscriptions; the merchant chooses.
- One date-rule component, one notice-rule component, one webhook model, instead of fields on every record.
- Room for usage, tiered and per-seat pricing, build-a-box and outside-event schedules without changing the foundation.

## 6. Open questions for JB

1. **Names on screen:** keep "offer" and "cycle" for merchants used to them, or "plan" and "phase"? (The model is the same either way.)
2. **Grandfathering default** when an offer changes: keep existing subscriptions on their version (proposed), move them at their next phase, or move them now.
3. **Discount order:** keep the old fixed order as the default with the option to reorder (proposed), or one order for everyone.
4. **Shipping price on the phase and a shipping profile on the campaign** are both charged today. Keep that, or one rule wins?
5. **Store-front content** (title, image, terms): on the offer (proposed, so any store can show it), or only in Webdra?
6. **Skip:** does a skipped charge use up one of a phase's charges (a 6-charge plan still ends after 6 paid charges, or after 6 scheduled ones)? Today it does (PAR-OFF-048). Superseded by decision D8 in the requirements: a merchant setting, proposed default "uses one up".
7. **Swap fallback:** when a customer swaps at phase 3 to an offer with fewer phases, start at its last phase, its first phase, or refuse the swap? Today it is refused (PAR-OFF-052). Superseded by decision D9: a merchant setting, proposed default "refuse".

Questions 1 to 5 are decisions D15, D13, D16, D17 and D18 in `docs/requirements/offers-and-billing.md`.

## 7. Not in this proposal

Campaign and sales channel model (decided direction: storefront dropped, sales channel kept), checkout flow steps, dunning profile design, routing, tax engine choice, the screens.

## 8. Tests that lock it

Scenario tests in the simulator (§ core loop slices), each with a mutant that must fail them:
1. Trial 14 days at $4.95, then $59.95 monthly, then $49.95 from charge 3 onward: dates and amounts for 12 months.
2. Loop: phases 2 and 3 alternate after the last phase.
3. Final: billing stops after charge 6 and the subscription reads complete; final beats loop; a final middle phase stops there; a declined final charge goes to dunning and completes when recovered; reactivation refuses a fully billed plan and undoes a staff end.
3a. Authorise first renewal with a final phase 2: the subscription ends after phase 2 (the old system may not; see §2.5).
3b. Skip: the merchant's rule decides whether a skipped charge uses up a phase charge.
3c. Swap at phase 3 to an offer with two phases: the stated fallback applies.
4. $0 phase: no payment attempt, the subscription advances.
5. Prepaid: one charge, three shipments 30 days apart; skipping a shipment moves the next charge.
6. Delivery-started schedule: next charge 30 days after delivery, plus up to 5 extra days granted by staff.
7. Offer price changed: a grandfathered subscription keeps its price; a moved one changes at its next phase.
8. Discounts: the merchant's order is applied, the floor holds, percentages follow the basis switch.
9. Customer changes frequency in an allowed phase and is refused in a disallowed one.
10. Multi-currency: the same offer charged in USD and JPY with correct exponents.

## 9. To prove on a running copy of the old system

Read from the code but not proven. Each becomes a scenario run on the old system (local Docker or a development environment), and its result recorded here.

1. "Authorise first renewal" with a final step 2: does the subscription end after capture? (§2.5)
2. Swap at step 3 to an offer with two steps: what happens? (§2.5)
3. Does a skipped charge use up a step? (§2.5)
4. Shipping profile thresholds on renewals: are discounts taken as charge 1? (§2.6)
5. Does completing a plan fire "order offer updated"? (§2.6)
6. Upsell parent price: how it flows to renewals. (§2.6)
7. Recovered decline on a day-of-month plan: billing day moves? (§2.6, read from code; confirm)
8. Pause across a phase boundary: does a paused subscription advance phases or reach final while paused? (§2.7)
9. Cart-level flat discount across two offers: even split versus weighted, and the rounding. (§2.7)
10. Upsell priced from its parent: price and discounts on the upsell's first charge and renewals. (§2.7)

**Answered from code on 2026-12-05 (parity matrix):** item 1 refined (PAR-OFF-016, still to confirm); item 2 refused, no fallback (052); item 3 yes, a skip uses up a step (048); item 4 yes, charge-1 discounts (042); item 5 no event at all (073); items 6 and 10 the parent price applies to charge 1 only, discounts still apply (079); item 7 yes when "original attempt date" is off (023); item 8 yes, and retries are skipped too (050); item 9 even split with a lost cent, weighted on four hosts (037). The remaining "to confirm" items are listed per row in the parity matrix; 24 rows in all.
