# Vrio CRM — Phase 1d: Catalog, Pricing and a Foundational Commercial Model

Measured from code on 2026-12-02, repository `sublytics`, head `0a3a5a6db`.

**Guiding principle for this and every later review (set 2026-12-02):** the system runs on one idea, *a commercial event happens → policy decides → outcomes follow*. We review each capability for what it does today, and also ask whether the foundation could support models the current product doesn't have: event- and usage-based billing; B2B and wholesale (invoice, ship, pay on terms); prepaid credits. Delivery can target one market at a time, **but the foundation must not hard-code one market's assumptions.** "They don't do X, so skip it" isn't an acceptable conclusion when X can be built in at the foundation for little extra cost.

---

## 1. What exists today

### 1.1 Catalog tables (seed plus migration-added columns, parsed from both)

| Concept                | Tables                                                        | Notes                                                                                                                            |
|------------------------|---------------------------------------------------------------|----------------------------------------------------------------------------------------------------------------------------------|
| Item (SKU)             | `items` (`item_sku`, `item_price`, `item_cost`, `item_weight`) | Has its own price                                                                                                                |
| Options and variations | `items_options`, `items_options_values`, `items_options_variations` (`…_sku`, `…_price`, `…_quantity`) | Variations carry their own price as well                                                       |
| Product (kit)          | `products` + `products_item` (item × quantity)                | A bundle of items                                                                                                                 |
| Offer                  | `offers`: 30 seed + 22 migration columns                      | Holds **all** of: the plan (`offer_type` One Time Sale / Recurring), routing (`route_id`, `merchant_id`, `payment_type_id`), dunning link, page content (`offer_url`, `offer_image`, `offer_body_html`), gifting, upsell profile links, ~15 notification IDs, `offer_one_per_customer`, connector keys |
| Billing schedule       | `offers_cycle`: 40 seed + 8 migration columns, one row per cycle "weight" | Price, shipping, length, trigger, final, trial, product type, consent, ~9 notification IDs, rewards, price minimum, multi-shipment (prepaid) settings |
| Subscription price override | `orders_offer.order_offer_price`, `order_offer_price_override` | A fourth price source                                                                                                        |
| Upsells, swaps         | `offers_upsells`, `offers_post_upsells`, `offers_recurring_upsells`, `offers_swaps`, `upsell_profiles`, `items_swaps` |                                                                                         |
| Discounts              | `discounts` + `discounts_cycle` (codes, per-cycle flat or percentage), `quantity_discounts` (+ cycle), `promotional_profiles` (time-boxed), dunning discounts (`dunnings_cycle`), order-level discount, customer balance, gift cards, rewards | **Eight sources** |
| Tax                    | `tax_profiles` + `tax_profiles_record`, plus tax connectors (Avalara)  |                                                                                                                          |

Lookup values:
- **Product type:** 1 Product, 2 Item, 3 Reward, 4 Gift Card, 5 Dynamic Item, 6 Other (digital or charge only)
- **Cycle trigger:** 1 Time of Scheduled Charge, **2 Delivered**, 3 Time of Completed Charge
- **Discount application:** 1 Offer level, 2 Cart level
- **Payment methods:** 1 Card, 2 Check, 5 Cash, 6 PayPal, plus BNPL IDs used in code (11 Afterpay, 12 Klarna, 14 Sezzle)

### 1.2 How a charge amount is built

In `_transaction_id` and `format_discounts`, when the charge is **scheduled**:
1. Price comes from the cycle row × quantity, unless the subscription has a price override.
2. Discounts are applied in a **fixed, hard-coded order**: promotional profile → order discount → dunning discount → quantity discount → discount code (offer or cart level, flat or percentage, optional shipping-only). Each is bounded by the remaining discount and a price floor (`offer_cycle_price_minimum`). A per-cycle flag decides whether each step works on the running price or the original.
3. Customer balance and gift cards are subtracted. Tax is added (first cycle only from the cycle row; later recalculated at process time). Shipping comes from the campaign or shipping profile.
4. The result is frozen into the `transactions` row (see doc 04, issue 2).

### 1.3 Event-triggered billing exists, hard-wired and hidden

Trigger type 2, **Delivered**, leaves the next charge with `date_scheduled = 0000-00-00`. When a shipment is marked delivered, `Ship.php` (~line 1166) finds that charge and sets its date to delivery date + `offer_cycle_length` days (or a per-transaction "deliver extend" value), then dates the pending shipment to match. The option is **hidden in the admin UI** (`Options.php` ~3705: "remove delivered for now because of USPS tracking issues").

So the concept "an outside event decides when billing happens" is already wanted by the business. It just exists as one hard-coded case inside the shipping code.

### 1.4 What doesn't exist (measured)

A search of controllers, models and libraries for invoice, net terms, payment terms, due date, metered, usage, purchase order, credit limit, wholesale and b2b found no native support. Every hit was something else:
- "invoice": connectors to other billing platforms (Recurly, Chargebee, Zuora, Stripe, Aria, Ordergroove, Avalara)
- `net_terms`: commented-out Recurly code
- `po_number`: shipping connector field
- "b2b": a Stytch auth URL

There are no accounts with multiple contacts, no price lists, no tiered or volume pricing beyond quantity discounts, no usage meters, no invoices, no accounts receivable, no credit holds, and no ship-before-pay flow.

---

## 2. What must not carry over

| # | Issue                                                                                          | Consequence                                                                                                             |
|---|------------------------------------------------------------------------------------------------|-------------------------------------------------------------------------------------------------------------------------|
| 1 | The offer mixes product page, plan, routing, dunning, notifications, gifting and upsells        | Every change touches a 52-column record; the same plan can't be sold through two storefronts with different routing    |
| 2 | Four price sources (item, variation, cycle row, subscription override), no reusable price object, no currency on the price | Price lists, contract prices and multi-currency are impossible without more columns                     |
| 3 | Schedule as numbered cycle rows                                                                 | Covered by doc 04 (phases)                                                                                               |
| 4 | Eight discount and credit sources with a hard-coded stacking order; credits (balance, gift card, rewards) treated as discounts | A new promotion type is a code change; credits distort revenue reporting                         |
| 5 | Notifications as ~24 ID columns on offers and cycles                                            | Each new notification is a migration; these should subscribe to events                                                  |
| 6 | Billing triggers as an enum handled in different files (the batch sweep for time, `Ship.php` for delivery) | A new trigger means editing whichever module emits the event                                                   |
| 7 | One money model: card-on-file, auto-charge, pay-before-ship                                      | B2B and usage need a different collection method and fulfillment order that the data model can't express               |

---

## 3. Foundational commercial model

### 3.1 One idea, five layers

```
Commercial event  ──►  Policy (versioned rules)  ──►  Outcomes
(order placed, period elapsed,      (pricing, triggers,            (charge lines, invoice issued,
 shipment delivered, usage            collection, fulfillment,       payment attempted, fulfillment
 reported, payment failed, …)         adjustments, notifications)    released, notification, …)
```

The same three foundations from doc 02 carry all of it: the **event log**, the **policy engine** (versioned rules as data) and the **durable workflow** with timers. Card retries, subscription renewals, usage billing and net-terms collection are different policies on one engine, not separate subsystems.

### 3.2 Entities

| Layer              | Entity                         | Purpose                                                                                                                                       |
|--------------------|--------------------------------|-----------------------------------------------------------------------------------------------------------------------------------------------|
| **What**           | `product`                      | Something sellable: physical, digital, service, gift card, or charge only                                                                     |
|                    | `variant`                      | SKU with option values, weight, cost; inventory belongs to fulfillment                                                                        |
|                    | `bundle_component`             | Kits (replaces `products_item`)                                                                                                               |
| **For how much**   | `price`                        | Attached to a product or variant. **Pricing model:** flat, per unit, tiered (graduated), volume, package, **metered (usage)**, or custom. Currency, interval (one-time or recurring), tiers, `meter_id`. Immutable versions |
|                    | `price_list` + entries         | Segment or contract pricing (retail, wholesale tier, one account's negotiated prices) that overrides the default price                        |
|                    | `meter`                        | A usage dimension: event name, aggregation (sum, count, max, last), unit                                                                       |
|                    | `adjustment_rule`              | Coupons, promotions, volume breaks, loyalty, retention (today's dunning discount), contract discounts. **Explicit stacking policy:** priority, compound or not, caps, exclusivity, line or invoice scope |
| **Who, on what terms** | `account`                  | A person (B2C) or a company (B2B) with a parent/child hierarchy, contacts, currency, tax exemption, **default collection method** (charge automatically, or send invoice), **payment terms** (due on receipt, net 15/30/60, end of month), credit limit, credit hold |
|                    | `agreement`                    | The generalized subscription (doc 04): lines → prices, quantities, phases, **triggers**, collection method, terms, commitments and minimums, prepaid credit balance. A one-time order is an agreement with no recurrence |
|                    | `trigger`                      | When charges arise: **time** (interval or anchor), **fulfillment event** (shipped, delivered: today's trigger type 2, generalized), **usage period close**, **milestone or acceptance** (manual or API), **external event** (a merchant's webhook) |
| **What's owed**    | `usage_event`                  | Idempotent (client key), account, agreement, meter, quantity, timestamp, properties. Stored raw so usage can be re-rated                       |
|                    | `invoice` + `invoice_line`     | **Replaces the `charge_obligation` term in docs 02 and 04.** Lines come from agreement lines, rated usage, one-time charges and adjustments, each with its period. Status: draft → open → paid / void / uncollectible. Due date from terms. **A B2C renewal is a one-line invoice collected automatically**, the same model Stripe Billing uses |
|                    | `credit_note`, `balance`       | Refunds, credits, overpayments, gift cards and rewards as credit applied to invoices, not as discounts                                         |
| **Getting paid**   | `payment_attempt` (doc 02)     | Card or wallet charges through the vault, for automatically collected invoices or a customer paying an invoice online                         |
|                    | `payment` + `allocation`       | Any payment (card, ACH, wire, check, cash) applied to one or many invoices; partial payments; unapplied cash                                 |
|                    | Collection workflow            | Automatic: doc 02 retry policy. Send invoice: deliver it, remind at due date −N / +N, apply late fees, place a credit hold, escalate. **Same engine, different policy** |
| **Delivering**     | `fulfillment_order`            | **Release policy:** on payment (B2C default), on order acceptance (B2B on terms: ship, then invoice), on schedule (prepaid multi-shipment), or on a manual release |

### 3.3 Same model, different markets

| Model                                     | Triggers                         | Price model           | Collection                       | Fulfillment release       |
|-------------------------------------------|----------------------------------|-----------------------|----------------------------------|---------------------------|
| DTC subscription (current market)         | Time                             | Flat, per phase       | Automatic charge                 | On payment                |
| Replenish on delivery (today's hidden type 2) | Fulfillment: delivered + N days | Flat               | Automatic charge                 | On payment                |
| Consumables / metered service             | Usage period close               | Metered, tiered       | Automatic charge                 | n/a or on payment         |
| Prepaid credits / top-ups                 | Purchase; low-balance event      | Package               | Automatic charge                 | n/a                       |
| Wholesale / B2B on terms                  | Order acceptance; shipment       | Price list, volume    | **Send invoice, net terms**       | **On acceptance (ship first)** |
| B2B contract with a commitment            | Time + usage                     | Minimum + overage     | Send invoice                      | Per contract              |

The rows differ only in policy values. None needs a separate subsystem.

### 3.4 Discounts and credits, clarified

- **Discounts** (`adjustment_rule`) reduce price and are reported as discount.
- **Credits** (balance, gift cards, rewards, refunds as credit) are payments or credit notes against an invoice, and are reported as liabilities and settlements.
- Today these are mixed into transaction amounts; separating them fixes both revenue reporting and stacking.

---

## 4. Delivery approach: build the foundation once, open markets in phases

| Phase | Market enabled                                                 | Uses from the foundation                                                                              | Foundation must already have                                                                                           |
|-------|----------------------------------------------------------------|-------------------------------------------------------------------------------------------------------|------------------------------------------------------------------------------------------------------------------------|
| A     | DTC subscription parity (current customers)                    | Time triggers, flat prices with phases, automatic collection, pay-before-ship, coupons and promotions | **`collection_method`, `trigger`, `pricing_model` and `release_policy` fields in the schema from day one**, even if the screens only offer the DTC values; invoices as the money model |
| B     | Event-triggered and usage                                      | Fulfillment triggers (delivered + N, rebuilt properly), meters and usage events, prepaid credits      | Event ingestion with idempotency; rating                                                                                  |
| C     | B2B / wholesale                                                | Company accounts and contacts, price lists, volume and tier pricing, PO numbers, net terms, invoice delivery, accounts receivable aging, credit limits and holds, ship-before-pay, partial payments, statements | Payment allocation; collection workflow policies                     |

**Design rule for Phase A:** nothing in Phase A may assume card-on-file, automatic charge, a price per cycle row, or pay-before-ship. Those become *default policy values*, not structure.

---

## 5. Options considered

| Option                                                                                   | Decision    | Reason                                                                                                                                                       |
|------------------------------------------------------------------------------------------|-------------|--------------------------------------------------------------------------------------------------------------------------------------------------------------|
| Invoice as the core money model, with B2C renewals as automatically collected one-line invoices | **Chosen**  | One model for every market; reporting and accounts receivable read one structure                                                                              |
| Keep "charge obligation" for B2C and add an invoicing module later for B2B               | Rejected    | Two money models is exactly what makes today's reporting hard; B2B would always be a second-class path                                                         |
| Usage as a quantity field updated by API                                                 | Rejected    | No audit trail, can't re-rate, easy to double-count; idempotent usage events plus rating is the standard approach                                              |
| A hard-coded stacking order for discounts                                                 | Rejected    | Today's approach; every new promotion type is a code change                                                                                                    |
| Buy the billing engine (Stripe Billing, Chargebee, Recurly, Orb, Metronome) instead of building | **Rejected** (corrected 2026-12-02) | Vrio **is** a billing engine: it's the product tenants pay for. Buying one would outsource the core product and make Vrio a reseller of someone else's. These products are used as **reference designs and benchmarks** only (data models, proration and usage-rating behavior, API shape) |
| Buy non-differentiating components inside the engine (tax calculation, FX rates, address validation, email/SMS delivery) | **Chosen, case by case** | Commodity services where specialists are better and cheaper to rent; Avalara and SendGrid/Twilio already work this way. Each sits behind an interface so it can be swapped |
| A separate subsystem per market                                                           | Rejected    | Violates the guiding principle; the policy engine covers the differences                                                                                       |

---

## 6. Changes to earlier docs

- Docs 02 and 04 use `charge_obligation` for "an amount owed". **It's superseded by `invoice` / `invoice_line`.** The payment workflow in doc 02 runs per invoice that needs automatic collection; the subscription in doc 04 is an `agreement` whose time trigger generates invoices.

## 7. Open questions

1. How much do current tenants use hidden or advanced features: the "Delivered" trigger (existing rows with `offer_cycle_trigger_type_id = 2`), multi-shipment prepaid cycles, quantity discounts, promotional profiles?
2. Is there an existing B2B or wholesale demand signal among current tenants? This sets Phase B vs C order.
3. Inventory: does it stay in fulfillment connectors (Shopify, 3PLs), or does the CRM need its own stock for ship-before-pay B2B?

## 8. Next steps

- Reporting and the pivot architecture, built on the event log, invoices and ledger defined here.
- Then integrations: the connector layer and outbound events, which these events also feed.
