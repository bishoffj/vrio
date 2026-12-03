# Vrio CRM — Phase 1c: Order and Subscription Lifecycle, As-Is and Target Model

Measured from code on 2026-12-02, repository `sublytics`, head `0a3a5a6db`.
This completes the "what is owed" side that the payment design in `02-payment-orchestration.md` depends on.

Sources read: `Sublyticsbilling.php` (`_transaction_id`, `schedule_transaction`, `cancel_order_offer`, `pause_order_offer`, `unpause_order_offer`, `reactivate_order_offer`, `skip`, `unskip`, `change_order_offer_quantity`, `change_order_offer_frequency`, `refund`), the seed schema, and the migrations that seed `status_type`.

---

## 1. Current data model

| Concept (our name)            | Table             | What it actually holds                                                                                                                                       |
|-------------------------------|-------------------|--------------------------------------------------------------------------------------------------------------------------------------------------------------|
| Checkout / order              | `orders`          | Customer, addresses, card, campaign, route + route log, **20 fixed `tracking1..20` columns**, 3DS values, device and browser, notes                            |
| Subscription (one line)       | `orders_offer`    | Offer, quantity, price/shipping overrides, status, cancel/pause/unpause/reactivate/expiration dates, frequency override (`charge_timeframe_id`, day of month), gift fields, linked-offer fields |
| Plan schedule                 | `offers` + `offers_cycle` | One row per cycle "weight": price, shipping, length or timeframe, trigger hour, final flag, trial flag, product/item, consent, responders, reward settings |
| Everything that moves money   | `transactions` (85 columns in the 2019 seed alone) | **Future scheduled charges, every attempt, auth/capture, refunds, voids, chargebacks, alerts, reversals** — distinguished by `transaction_type_id` 1–9 and zero-date sentinels |
| Fulfillment                   | `shipments`       | Created when a charge row is **scheduled**, linked by `transaction_charge_id`                                                                                |

Subscription status values (`status_type`, seed plus four migrations):

| ID | Name      | Notes                                                                                                         |
|----|-----------|---------------------------------------------------------------------------------------------------------------|
| 1  | Active    |                                                                                                               |
| 2  | Cancelled | `cancel_type_id = 2` means "cancelled because dunning failed", which reactivation treats differently          |
| 3  | Complete  | Final cycle billed                                                                                            |
| 4  | Partial   | Successful auth not yet captured                                                                              |
| 5  | Declined  |                                                                                                               |
| 6  | Archive   |                                                                                                               |
| 7  | Rejected  |                                                                                                               |
| 8  | Removed   |                                                                                                               |
| 9  | Paused    |                                                                                                               |
| 10 | —         | **Checked in `reactivate_order_offer` and `MY_Form_validation::order_offer_reactivate`, never created by any migration** |

Transaction types: 1 Sale, 2 Refund, 3 Void, 4 Chargeback, 5 Alert, 6 Auth, 7 Capture, 8 COD, 9 Chargeback Reversal.

---

## 2. How each lifecycle action works today

| Action                   | What it does to the subscription                                     | What it does to scheduled rows and shipments                                                                                     | Inline side effects                                                                 |
|--------------------------|----------------------------------------------------------------------|----------------------------------------------------------------------------------------------------------------------------------|-------------------------------------------------------------------------------------|
| **Create (checkout)**    | Creates `orders` + `orders_offer` lines                               | Cycle 1 row charged now; on approval `schedule_transaction` creates the cycle 2 row with **price, discounts, tax, shipping, USD conversions and forecast odds frozen** at that moment, and a shipment beside it | Pixels, CPA, 3DS, tokens, rewards, notifications, push (see doc 02)                  |
| **Renew**                | —                                                                    | Batch sweep charges the due row; on approval the next row is created the same way                                                 | Same as above                                                                       |
| **Decline**              | → 5 Declined; → 2 Cancelled (`cancel_type 2`) when dunning runs out   | New attempt row (`transaction_attempt + 1`) per the dunning rules (doc 02 §2.5)                                                  | Decline notification                                                                 |
| **Pause**                | → 9 Paused, `date_pause` set                                          | **Nothing changes**; the sweep skips the row because it only selects `orders_offer.status_type_id = 1`, and re-reads it every run | Pause notification, push event                                                      |
| **Unpause**              | → 1 Active, `date_unpause` set                                        | **Nothing changes.** The row keeps its original `date_scheduled`, so a date that passed during the pause looks due on the next sweep (inferred from `get_scheduled`; **verify in data**) | Unpause notification, push event                                                    |
| **Cancel**               | → 2 Cancelled, cancel type, user and date                             | Pending rows cancelled; unsent shipments cancelled through the fulfillment connector; outside-dunning attempts cancelled with that provider | Cancel notification, postback, push event, **Paysafe-only `n4_cancel`** (gateway 18) |
| **Reactivate**           | → 1 Active, expiration recalculated                                   | Three branches: user-cancelled with a pending row → un-cancel it and move a past date to tomorrow; cancelled by dunning → new attempt tomorrow from the last attempt; Complete → schedule the next cycle unless the cycle was final. Each runs the inactive-merchant fallback. **Tenant branch `check_subdomain(['fp'])`** for converted subscriptions | Reactivate notification, postback, push event                                       |
| **Skip / unskip**        | —                                                                    | Skip marks the row and its shipment skipped and schedules the next cycle from the skipped date; unskip clears the marks             | Push event                                                                           |
| **Change quantity**      | Quantity updated                                                     | **Cancels the pending row and creates a new one**, because price is frozen on the row; shipments cancelled and recreated          | Push event                                                                           |
| **Change frequency**     | Frequency override updated                                           | **Edits the pending row's date in place** (and the shipment date); amount unchanged                                                | —                                                                                    |
| **Refund**               | Optional cancel                                                      | New `transactions` row, type 2, `transaction_parent_id` → the charge, amounts split proportionally; if the user lacks the refund permission it becomes a **refund request** instead; check and external refunds are marked complete without the gateway | Refund notification                                                                  |
| **Void, chargeback, alert, reversal** | Optional cancel                                           | New rows of types 3, 4, 5, 9                                                                                                      | Notifications                                                                        |

Cycle number and attempt number are **not stored on the subscription**. `_transaction_id` works them out each time by querying previous rows (`transaction_load_last_complete_or_skip`). Duplicate scheduled rows are avoided by searching on order, merchant, subscription and date before inserting.

---

## 3. What must not carry over

| # | Issue                                                                                     | Evidence                                                                  | Consequence                                                                                              |
|---|-------------------------------------------------------------------------------------------|---------------------------------------------------------------------------|----------------------------------------------------------------------------------------------------------|
| 1 | One table for the schedule, every attempt, refunds, voids, chargebacks, auth and capture  | `transactions`, types 1–9, 85+ columns                                     | Every query has to separate them again; reporting and the batch sweep both pay for it                     |
| 2 | Price frozen when the next charge is scheduled, often a full cycle ahead                  | `_transaction_id`; quantity change = cancel and recreate                   | **Corrected 2026-12-02** (Webdra measured; VRIO's code answer Q7 in `commercecloud-catalog/docs/VRIO-likely-defects-2026-11-17.md`, gap 11): an offer edit reaches existing subscribers **from their next scheduled sale**. The row already scheduled keeps its frozen price; the row created after it uses the current offer. So changes arrive one cycle late, existing subscribers can't be grandfathered, and dunning retries are rebuilt from the current cycle. The earlier wording here ("doesn't reach existing subscribers unless rows are rewritten") was wrong |
| 3 | Cycle and attempt worked out from history on every write                                  | `transaction_load_last_complete_or_skip`                                   | Slow, and wrong whenever history has gaps (deleted, skipped or imported rows)                             |
| 4 | State spread over a status ID, several date sentinels and cancel types, plus a phantom status 10 | `orders_offer`, `status_type`                                         | No enforced state machine; reactivation needs three branches to guess what happened                       |
| 5 | Pause doesn't hold the schedule                                                           | pause/unpause leave the pending row untouched                              | The sweep re-reads paused rows forever; unpause can charge immediately (to verify)                         |
| 6 | Shipments created when a charge is scheduled                                              | `shipment_schedule_charge` inside `_transaction_id`                        | Every reschedule, skip or quantity change must also rewrite shipments                                     |
| 7 | Side effects inline, including gateway-specific calls                                     | Paysafe `n4_cancel` inside cancel                                          | Same as doc 02 issue 5                                                                                    |
| 8 | Tenant branches                                                                           | `fp` in reactivate                                                         | Same as doc 02 issue 6                                                                                    |
| 9 | Attribution as 20 fixed columns                                                           | `orders.tracking1..20`                                                     | A 21st parameter is a migration; reports must know what each slot means per tenant                        |
| 10| Notes fields used as an audit trail, plus 77 revision tables                              | `order_notes`, `order_offer_notes` overwritten on each change              | No reliable "what happened to this subscription" timeline                                                 |

---

## 4. Target model

The model the established billing platforms converged on (Stripe Billing, Chargebee, Recurly): a subscription is a **contract with a schedule**; what's owed is generated **when it becomes due**, not a cycle ahead.

### 4.1 Entities

> **Update (doc 05):** `charge_obligation` is superseded by `invoice` / `invoice_line`, and `subscription` generalizes to `agreement` with triggers, collection method and terms. A B2C renewal is a one-line invoice collected automatically.

| Entity                     | Holds                                                                                                                                                           |
|----------------------------|-----------------------------------------------------------------------------------------------------------------------------------------------------------------|
| `plan` + `plan_version`    | The billing schedule as **phases** (trial, introductory N cycles, regular, loop from cycle K), each phase with price, shipping, interval or calendar rule, product or item. Versions are immutable. Replaces `offers_cycle` weights |
| `subscription`             | Customer, plan version, quantity, **price policy** (follow the plan or keep a locked price), cadence (interval, anchor day, trigger hour), status, `current_cycle`, `current_period_start/end`, `next_bill_at`, `pause` (since, resume at), cancel settings (now or at period end), payment method token |
| `subscription_event`       | Append-only timeline: created, renewed, payment failed, paused, resumed, skipped, plan or quantity changed, cancelled, reactivated, completed. Replaces notes and revision tables for subscriptions |
| `charge_obligation`        | Doc 02: one amount owed, **priced when it's created**, just before `next_bill_at`, from subscription + plan version + discounts + tax                       |
| `payment_attempt`          | Doc 02: append-only gateway calls                                                                                                                              |
| `ledger_entry`             | Typed money movements: charge, refund, void, chargeback, chargeback reversal, alert, each referencing an attempt or obligation. Refund requests stay as an approval step before a refund entry |
| `fulfillment_order`        | Created from an `obligation.paid` event (or ahead of time for prepaid multi-shipment plans), not when a charge is scheduled                                     |
| `attribution`              | Key/value pairs per order (source, campaign, click IDs), with definitions per tenant; replaces `tracking1..20`                                                |

### 4.2 Subscription state machine (enforced)

States: `trialing`, `active`, `past_due` (in dunning), `paused`, `cancelled`, `completed`.
Allowed transitions are a table, not code branches. For example, `reactivate` is legal from `cancelled` or `completed`, and the event records *why* it was cancelled, so reactivation doesn't have to guess. The CRM's current statuses map onto these:
- Declined → `past_due`
- Partial → an authorization state on the obligation, not on the subscription
- Archive, Rejected, Removed → to be confirmed with the business

### 4.3 How the actions become simple

| Action           | Target behavior                                                                                                                         |
|------------------|-----------------------------------------------------------------------------------------------------------------------------------------|
| Renew            | A durable timer fires at `next_bill_at`, creates and prices the obligation, and runs the doc 02 workflow; on approval, advance `current_cycle` and `next_bill_at` |
| Pause            | Cancel the timer; on resume, recompute `next_bill_at` by policy (resume date, or the next anchor day). No surprise immediate charge        |
| Change quantity, plan or price | Update the subscription and record the event; the next obligation is priced from the new state. Proration is an explicit policy option |
| Change frequency | Update cadence; recompute `next_bill_at`                                                                                                 |
| Skip             | Advance the period without an obligation; record the event                                                                               |
| Cancel           | Now, or at period end; cancel the timer and any open obligation; side effects come from the event                                       |
| Reactivate       | From `cancelled` or `completed`, by policy (resume the current cycle or start the next one); routing runs at charge time anyway (doc 02)  |

Every action is one idempotent API command, validated against the state machine, writing one event. Notifications, postbacks, pushes, fulfillment and gateway-specific calls (such as Paysafe's) subscribe to events.

### 4.4 What this removes

- The scheduled-row half of `transactions` and the batch sweep that reads it
- Cycle and attempt history queries
- The cancel-and-recreate pattern for quantity changes
- Shipment rewrites on every schedule change
- Status branches and the phantom status 10
- Revision tables and notes for subscriptions
- The 20 tracking columns

---

## 5. Open questions

1. **Unpause:** does it charge immediately when the paused row's date has passed? Check: subscriptions with a `date_unpause` followed by a charge within the next sweep window.
2. **Status 10:** where does it come from (legacy data, another system, imports)? Count `orders_offer` rows with status 10, and with 6, 7, 8.
3. **Price policy today:** do merchants rely on existing subscribers keeping their price when an offer changes? This decides the default for the price policy.
4. **Refund limits:** the `refund()` function doesn't check the amount against what was charged and not yet refunded; check whether the controller or validation does.
5. **Prepaid and multi-shipment plans:** read `reschedule_prepaid_shipment` and the shipment scheduling path before finalizing the fulfillment trigger.

## 6. Next steps

- Catalog and pricing (offers, cycles, discounts, upsells, rewards) to define `plan_version` phases and the discount model.
- Or reporting, if we want the pivot architecture next. It builds on the ledger and events defined here.
