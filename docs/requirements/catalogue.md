# Requirements: the catalogue beyond the offer

**Status:** draft 1, 2026-12-05. Written from the parity matrix (`docs/parity/catalogue.md`, 29 scenarios traced from `sublytics` `0a3a5a6db`) and doc 05. Not agreed: every "proposed" answer waits for JB, and all decisions are held until the whole review is done (decisions 2026-12-05).
**Scope:** items, products, options and variations, stock, discount codes, quantity discounts, promotions, upsell, reward, tax and shipping profiles, offer setup screens and date rules. Offer and phase behaviour is in `offers-and-billing.md`.
**For:** Vrio's AI framework (decisions 2026-12-05). Business and functional requirements only.
**Cross-cutting rules:** `foundations.md` (FR-FND-001 to 015: actions, rules, automations, the delivery-to-payment chain, money, small functions, events, one public API, tenancy, principles 3, 4, 6, 8 and 9) applies here and is not repeated.

## How to read an entry

As `offers-and-billing.md`. Covers name parity rows (PAR-CAT) and defects (DEF).

## Decisions for JB

Held (JB, 2026-12-05).

| # | Question | Today | Proposed | What the choice changes | Entries |
|---|---|---|---|---|---|
| K1 | Stock on renewals, and reservation | checked at new orders only, not reserved; renewals ignore stock and ship anyway (no back-order state); a basic stock counter with no link to Shopify, Woo, a warehouse or an ERP | **Decided 2026-12-07 (JB):** Billing is not an inventory system: stock facts (available, back-orderable) come from the merchant's source of record through rETL, with a basic counter as the fallback; the renewal applies the merchant's out-of-stock policy before any payment; Payments never reads inventory; default policy: hold and retry daily until back, then skip after 30 days with a notice | oversells and renewals of out-of-stock boxes | FR-CAT-002, 015 |
| K2 | How "one per customer" on a discount code recognises a customer | by customer record | **Decided 2026-12-07 (Claude, delegated by JB; principle 6):** by a stated key: record, email, or card fingerprint (as D12 for offers); Until Vrio Vault supplies fingerprints, the customer record is the key (today) | whether codes can be reused under a new record | FR-CAT-004 |
| K3 | Where referral programmes live | in the old CRM: links, referred discount, tiers, claims | **Decided 2026-12-07 (Claude, delegated by JB; principle 5):** the programme (links, tracking, tiers, claims) lives outside Billing, in the merchant's referral app or Webdra through rETL; Billing supplies the money parts: discount codes, credit as ledger entries and free-item orders by API with a reason and referral reference, and events carrying that reference for first approved orders, refunds and chargebacks so rewards can be earned and reversed | ownership of a growth feature | FR-CAT-008 |
| K4 | An order outside every shipping tier | ships free | **Decided 2026-12-07 (Claude, delegated by JB; principles 2 and 3):** refused with the reason, or a stated fallback rate per profile; Default with no fallback: refused. Before a tenant migrates, each profile with gaps gets a fallback rate the merchant confirms | shipping revenue on large or heavy orders | FR-CAT-010 |
| K5 | Monthly linked items | stored, read by nothing in billing, shown on five hosts | **Decided 2026-12-07 (Claude, delegated by JB; principle 7):** carried as a fulfilment rule only for merchants who confirm they use it; Waits for the production read and merchant confirmation | "item of the month" boxes | FR-CAT-001 |

## 1. Items and products

### FR-CAT-001 Items, variations and bundles
**Business need:** merchants sell items in variations and bundles, with their own codes, prices, costs and weights.
**The system must:**
1. Hold for each item: name, SKU, UPC, price, list price, cost, weight, shippable, tax code, active, default offer, notes, and revisions.
2. Hold options, values and variations, each variation with its own SKU, UPC, price, list price, cost, weight, stock and image.
3. Hold products as bundles of items with quantities, a tax code and an active flag; a bundle's stock and cost come from its items.
4. Hold swap choices per item, and cost history with effective dates for reports.
5. Keep store content (descriptions, media, categories, tags, slugs) for Webdra; keep perishable and turnaround time as fulfilment attributes; carry monthly linked items only as a fulfilment rule where confirmed (K5).
**Today:** as stated; billing ignores monthly links, but shipment item lists and exports show the month's item's name and image with the bought item's SKU (DEF-087, run 2026-12-08).
**Reporting:** with the month's item on the shipment line itself, units committed per month's item are reported against that item's stock (FR-REP-014).
**Acceptance:**
- Given a variation with its own price on an offer, when it is chosen, then that price applies.
**Covers:** PAR-CAT-001, 003, 004, 005, 006, 007, 008, 009, 010, 011, 012; DEF-087.

### FR-CAT-002 Stock
**Business need:** merchants must not sell what they do not have, and must know what happens to renewals when stock runs out.
**The system must:** take stock facts (available quantity; back-orderable or not) from the item's stock source (FR-CAT-015); where Billing's basic counter is the source, reserve stock when an order or renewal is confirmed and release it if the charge fails; apply the out-of-stock rule at checkout, and the out-of-stock policy to renewals (FR-CAT-015; K1 decided); count prepaid and bundle quantities per shipped unit; record every stock change with its cause; never move stock for test orders.
**Today:** checked at new orders only, without reservation; renewals not checked; stock goes down on approval.
**Acceptance:**
- Given 1 left and two checkouts at the same moment with the block on, when both confirm, then one succeeds and one is refused "out of stock".
**Covers:** PAR-CAT-002.

### FR-CAT-015 Stock source and out-of-stock policy
**Business need:** merchants keep stock where they already do (store platform, warehouse, ERP) and decide what happens to renewals when something runs out, without Billing becoming an inventory system.
**The system must:**
1. Let each item name its stock source: an rETL adapter (Shopify, WooCommerce, a warehouse or 3PL, an ERP), a stock API the merchant calls, Billing's basic counter, or "not tracked".
2. Read from the source the facts only: available quantity and whether the item may be back-ordered. The source never decides a charge.
3. Before any payment on a renewal, apply the merchant's out-of-stock policy, set once per tenant with an override per item, as merchant choices: process anyway; ship what is in stock and charge for that; charge now and ship when back (back-order, new: the old system has no back-order state); or hold and retry daily until back, then skip or cancel after a stated number of days, with notices; or skip this cycle; or refuse (at checkout only); or offer alternatives to the customer (new, doc 18 §3.7): in-stock items from the suggestions source (FR-FND-016 item 4: a connected provider such as Webdra, then same product in another variant, same tag, same category, or a list the merchant names), each at its own price unless the merchant marks the option "at the original price", the customer choosing by link or through the storefront, recorded on the cycle with the original item, the item chosen, where it came from and the price agreed. These are the options of the out-of-stock resolution policy (FR-FND-016): the merchant orders them, with a deadline and a default. Default: hold, retry daily, skip after 30 days, tell the customer.
4. Run the policy on the building blocks: a condition on the renewal automation, with the retry and the deadline as the automation's own; no separate mechanism.
5. Keep inventory out of Payments: Payments receives an amount to collect, never stock facts.
6. Publish demand by item, date and stock location, as events and a report, so the merchant's inventory system can plan, in two numbers that are never added together: committed (paid shipment lines not yet released, FR-FND-005 item 6) and forecast (renewals and box selections scheduled but not yet charged); each change to either is an event, so an outside stock source can hold the committed units.
**Today:** renewals ignore stock and ship anyway, taking the counter below zero; no back-order state; the counter is not linked to any outside system; the shipment's back-order date is written by nothing in the repository (PAR-FUL-016).
**Built as (FR-FND-003, FR-FND-016):** before a renewal's charge, the out-of-stock resolution policy runs as a rule over facts from the stock source; a hold is an automation on the renewal that re-checks stock daily, with a 30-day deadline whose missed-deadline action skips the charge with a notice; an offered option waits for the customer's link until its deadline, then the next option runs.
**Acceptance:**
- Given no renewal due for an item, when a day passes, then its stock source is not read.
- Given an item sourced from Shopify with 0 available and not back-orderable, under the default policy, when its renewal comes due, then no payment is attempted, the renewal is retried daily, and it is skipped with a notice to the customer on day 30 if stock has not returned.
- Given the same item set to "charge now and ship when back", when its renewal comes due, then the charge is made and the shipment waits in a back-ordered state until stock is reported.
- Given a red shirt out of stock, the policy "offer alternatives, then skip after 3 days" and no provider connected, when its renewal comes due, then the customer is offered the black shirt (same product, other variant, in stock) at its own price by link; on choosing it, the black shirt ships, its line is charged at the price shown and the cycle records red, black, "same product" and the price agreed.
- Given a connected suggestions provider that times out, when alternatives are needed, then the built-in rules supply them and the timeout is recorded.
- Given no answer by the deadline, when it passes, then the policy's next option runs (here: skip, with a notice).
**Covers:** PAR-CAT-002; PAR-FUL-016; doc 18 §3.7 (new).

### FR-CAT-016 Box definitions
**Business need:** merchants sell boxes their customers fill (build-a-box), in the shapes the market offers, without the money losing track of what was paid for each item (doc 19).
**The system must:**
1. Hold a versioned box definition sold through an offer phase like any product, with: its shape (preset; choose a number of items at a fixed price; priced by its contents; sectioned); its pool of items and variations, or catalogue categories read when a selection is made, one pool per section for sectioned boxes; minimum and maximum item counts per box and per section, a maximum per item, and a minimum value for boxes priced by their contents; sizes, each with its count and its price per currency; pricing (fixed per size, or the sum of the chosen items' prices less a discount tier by count or by amount, under the fixed order of money); an optional surcharge per item per currency in fixed-price and sectioned boxes; an optional default selection; the missed cut-off policy, the cut-off rule and the held-box deadline (FR-OFF-063).
2. Make every change a new version; subscribers stay on theirs unless the merchant moves them, with notice (FR-OFF-054). Removing or archiving an item, directly or through its category, lists the subscriptions whose next or standing selection holds it.
3. Refuse to save a version whose limits cannot be met from its pool; whose sizes lack a price in a currency the offer sells in; whose default selection breaks its rules; whose policy is "send the default selection" without a valid default; or that is priced by its contents and sold on a prepaid plan of more than one shipment. Refuse to archive or retire an item in a box's default selection until the default is changed.
**Today:** fixed bundles only (FR-CAT-001); no build-a-box (doc 18 §3.6).
**Acceptance:**
- Given a box needing 6 items from a pool of 4, when it is saved, then it is refused with the reason.
- Given a box with policy "send the default selection" and no default, when it is saved, then it is refused.
- Given a box priced by its contents, when an offer sells it on a 3-shipment prepaid plan, then the offer version is refused.
- Given a product added to a category that supplies a box's pool, when a customer next selects, then it can be chosen and the box's version is unchanged.
**Covers:** doc 18 §3.6 (new); doc 19 §4.

## 2. Discounts

### FR-CAT-003 Discount codes: values and scope
**Business need:** merchants run codes that differ by charge, apply to an offer or the whole cart, or to shipping only.
**The system must:** hold each code's steps per charge number (percentage or amount, final step, active), whether it applies at offer or cart level, shipping only, global or limited to offers and items, a category, and related codes a store may suggest; apply them as FR-OFF-023 to 025, 029.
**Today:** as stated.
**Acceptance:**
- Given a code with 50% on charge 1 and 10% after, when charges 1 and 2 run, then 50% and 10% apply.
**Covers:** PAR-CAT-014, 015, 016.

### FR-CAT-004 When a code is valid
**Business need:** limits on a code must hold.
**The system must:** refuse a code, with a reason code, when the offer excludes discounts, the code is inactive, expired, not valid for the offer or item, at its usage limit, or already used by this customer (recognised as stated, K2); count uses with a reservation at confirmation.
**Today:** usage counted without reservation; "one per customer" by customer record only.
**Acceptance:**
- Given a code with one use left and two checkouts at the same moment, when both confirm, then one gets the discount.
**Covers:** PAR-CAT-013.

### FR-CAT-005 Quantity discounts
**Business need:** merchants reward larger quantities and may sell only certain quantities.
**The system must:** hold tiers by quantity (percentage or amount) and apply them as FR-OFF-026; when "restrict to the tiers" is set, refuse other quantities on every entry point, API included.
**Today:** the restriction is applied only by the hosted cart and Builder.io (DEF-064).
**Acceptance:**
- Given tiers of 1, 3 and 6 with the restriction, when an API order asks for 4, then it is refused naming the allowed quantities.
**Covers:** PAR-CAT-017; DEF-064.

### FR-CAT-006 Promotions
**Business need:** merchants run time-limited automatic discounts.
**The system must:** hold promotions (percentage or amount, start and end dates, offers, active) and apply them automatically in the stated discount order, within the price floor (FR-OFF-024).
**Today:** applied before other discounts, without checking the floor (PAR-OFF-034).
**Acceptance:**
- Given a promotion of 15.00 and a price floor leaving 10.00 of room, when priced, then 10.00 comes off and the price steps say the floor limited it.
**Covers:** PAR-CAT-018.

## 3. Profiles

### FR-CAT-007 Upsell profiles and upsell offers
**Business need:** merchants offer add-ons in the cart, after purchase and on renewals.
**The system must:** hold ordered upsell lists (in-cart, post-purchase, recurring) and an offer's upsell settings (global, title, description, image, quantity discount, priced from its parent), applied as FR-OFF-050.
**Today:** as stated.
**Acceptance:**
- Given an upsell priced from its parent, when bought with the parent, then charge 1 uses the parent's price and renewals the upsell's own (PAR-OFF-079).
**Covers:** PAR-CAT-019, 027.

### FR-CAT-008 Referral programmes
**Business need:** merchants grow by rewarding customers who refer others.
**The system must (K3):** leave the programme (links, tracking, tiers, claims) to the merchant's referral app or Webdra through rETL; issue its rewards through Billing's own parts: discount codes, credit as ledger entries and free-item orders, by API with a reason and the referral reference; publish first approved orders, refunds and chargebacks with that reference so rewards can be earned and reversed. The programme must still: give the referred customer the programme's discount; earn the referrer one action per referred customer's first approved order, never their own; reverse it on refund or chargeback within a stated window; reward tiers (free order, item, discount code, free shipment) by threshold, with claims and notices; restart after the last tier unless "one per customer"; record every reward as a ledger entry or order with a reason.
**Today:** as stated, except that a refunded or charged-back referred order keeps its action (never reversed); renewals and later orders with the same token add nothing (run 2026-12-08).
**Reporting:** actions earned, reversed and claimed per programme, and reward cost against the referred customers' net revenue after refunds and chargebacks.
**Acceptance:**
- Given a referred customer's first approved order, when it is approved, then an event carrying the referral reference is published.
- Given a referral credit issued by API and the referred order refunded within the window, when the programme reverses it, then a reversing ledger entry with the reason is recorded.
**Covers:** PAR-CAT-020, 021.

### FR-CAT-009 Tax rates
**Business need:** merchants without a tax service charge tax by region.
**The system must:** hold rates by country and region; use them when no tax service answers; never use a merchant account's rate (FR-PAY-024); record a caller-supplied amount only with permission (FR-ORD-004).
**Today:** tax profile is used after a supplied amount, a tax connection and a merchant account rate.
**Acceptance:**
- Given no tax service and a rate of 6% for Utah, when a Utah order is priced, then tax is 6% whichever merchant account is routed.
**Covers:** PAR-CAT-022.

### FR-CAT-010 Shipping rates
**Business need:** shipping must be charged for every order the merchant ships.
**The system must:** hold shipping rate tables by order total or weight (minimum, range, price), countries, carrier and code, or an outside rating service; refuse, or use the profile's stated fallback, when no tier matches (K4); accept a caller-supplied shipping price only with permission; no tenant-specific pricing code.
**Today:** no tier means free shipping (DEF-065); any caller can post a shipping price; one tenant has its own branch (DEF-058).
**Acceptance:**
- Given tiers up to 100.00 and a 150.00 order with no fallback, when priced, then it is refused naming the shipping profile.
**Covers:** PAR-CAT-023; DEF-058, DEF-065.

## 4. Setup and date rules

### FR-CAT-011 Offer setup screens
**Business need:** merchants set up offers quickly and keep them organised.
**The system must:** offer a wizard (one-time, quick recurring, advanced) that sets the same settings as the offer and phase forms with the 12-month preview; item-specific and variation prices per offer; swap targets; categories.
**Today:** as stated.
**Acceptance:**
- Given a quick recurring setup at 29.00 monthly, when saved, then the offer and its phase match what the full form would create, and the preview shows 12 charges.
**Covers:** PAR-CAT-024, 025, 026, 028.

### FR-CAT-012 Date rules
**Business need:** merchants bill and ship on calendars, not only every N days.
**The system must:** hold named date rules (start and optional end by days, weeks, months, weekday, month day, quarter, year, with operators), platform-provided rules for every tenant, and which rules customers may choose as frequencies; one component used by phases, retries, caps, cutoffs and reports (FR-OFF-011).
**Today:** as stated, with month-end drift (DEF-014).
**Acceptance:**
- Given "monthly on day 31", when started on 31 January, then charges fall on the last day of each month and return to the 31st when the month has one.
**Covers:** PAR-CAT-029.

### FR-CAT-014 Retiring items instead of deleting them
**Business need:** an item that has been sold stays explainable on every charge and shipment that used it.
**The system must:** retire an item in use (no new sales, existing subscriptions keep it or are moved by a stated rule); refuse to delete an item or category while anything uses it; record who retired or deleted what.
**Today:** items and categories are deleted outright; a waiting renewal of the item is still charged and queues a shipment line with no name or SKU, and the database strips the item from every offer step, campaign, bundle and discount (DEF-076, run 2026-12-08).
**Reporting:** live subscriptions and waiting charges per retired item, so merchants see what still depends on it.
**Acceptance:**
- Given an item on an active subscription's next phase, when staff delete it, then the request is refused and they are offered retirement.
**Covers:** PAR-CAT-030; DEF-076.

## 5. Migration

### FR-CAT-017 Meters and usage prices
**Added:** 2026-12-11 (JB: decisions of 2026-12-11; gaps drafted for review).
**Business need:** merchants price usage the ways the market does, per unit, by tier or in blocks, with an allowance and a minimum.
**The system must:**
1. Define meters per tenant: name, unit, and how usage adds up over a period (sum, maximum, last value, unique count).
2. Price a meter per unit (rates finer than a minor unit allowed, rounded only when the Sale line is computed; the money contract), by graduated tiers (each tier's units at its own rate), by volume tiers (all units at the rate of the tier reached), or per package (per block of N units), with an included allowance and a minimum commitment; per currency; versioned with the offer (FR-OFF-054).
**Today:** none; flat and quantity-discounted prices only.
**Reporting:** usage and revenue by meter, price type and tier.
**Acceptance:**
- Given graduated tiers of 0.002 for the first 10,000 calls and 0.001 after, when 18,000 calls are billed, then the line is 28.00 (20.00 + 8.00).
- Given volume tiers where 10,001 to 50,000 calls are 0.0015 each, when 18,000 calls are billed, then the line is 27.00.
- Given a $20 base fee including 10,000 calls and 0.002 per call over, when 18,000 calls are billed, then the Sale holds 20.00 and an overage line of 16.00.
**Covers:** doc 05 §3.3; decision on the money contract (unit rates finer than a minor unit).

### FR-CAT-013 Proof of parity and carried settings
As FR-OFF-059, for this document's scenarios. At migration: stock counts as opening stock entries; codes with their use counts; referral programmes, claims and actions per K3; shipping profiles listed where tiers leave gaps (K4); monthly links listed for confirmation (K5).
**Covers:** all rows of the catalogue matrix.
