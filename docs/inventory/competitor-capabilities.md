# Competitor capabilities

Third source for the ledger, beside the code extraction and the production answers. Purpose: no capability a merchant can get from a competitor should surprise us later ("we didn't account for that because the old system doesn't have it").

## Method and limits

- Read on 2026-12-03 from vendor product pages, vendor docs and review-site feature lists (links at the end). These are marketing claims, not tested behaviour.
- Two groups. **Direct-response peers** (Sticky.io, Konnektive) sell to the same merchants as Vrio: offers, campaigns, multi-MID routing. **Subscription billing platforms** (Stripe Billing, Chargebee, Recurly, Zuora, Recharge) set the bar for billing, portals, invoicing and finance.
- The "Old system" column says only what has been read in the sublytics code (`0a3a5a6db`, routes file included). "Not found" means a search of controllers, models, libraries, helpers and the schema dump turned up nothing; it is weaker than "No". Read on 2026-12-03 (second pass); the search output is in `_diag/notchecked/keywords.txt`, which is not committed.
- **Parity** means the old system gives merchants this outcome, so the outcome must exist before a merchant who relies on it can migrate. It is never a promise to rebuild the old mechanism: integrations follow one defined process (published API in, webhooks out, vendor adapters in rETL; `docs/decisions.md`, "Parity means the outcome"). Which merchants rely on what is a production question for tomorrow.
- "Owner" follows the split: Config (this repo) or Payments (security team). "Proposal" is mine, for JB to accept, change or reject.

## 1. Catalog and pricing

| Capability | Who offers it | Old system | Owner | Proposal |
|---|---|---|---|---|
| Fixed recurring, one-time, tiered, per-seat, multiple prices per product | Stripe, Recurly, Zuora | Fixed recurring and one-time, priced per cycle with trial cycles (`offers_cycle`). Tiered and per-seat not found in core code (only inside the Shopify and Zuora import connectors) | Config | Phase 1: fixed, one-time, cycle-based. Tiered later. |
| Usage-based and metered pricing, credit burndown, minimum commitments | Stripe (Metronome), Zuora, Chargebee | Not found | Config | Not offered at launch; DTC merchants rarely need it. Keep the price model open so it can be added without a migration. |
| Price versioning across cohorts | Stripe | Partly: each subscription line keeps its own price (`orders_offer.order_offer_price`); whether editing an offer reaches existing subscriptions is not traced. Offers have revision history, not versions | Config | Phase 1. A price change must not rewrite what existing subscribers pay. |
| Ramp pricing (price changes on a schedule) | Recurly, Zuora | Offer cycles give per-cycle prices (measured) | Config | Matched by cycle pricing; record as matched. |
| Bundles, build-a-box, mix-and-match | Recharge, Zuora | Fixed bundles: a product made of items (`products_item`; the `item_bundle` addresses route to `product`). Build-a-box not found | Config | Fixed bundles: parity. Build-a-box Phase 2. |
| Coupons, bulk unique codes, several coupons per account | Recurly, Stripe | Yes: codes that apply once or on every renewal, expiry date, one per customer, different discounts per cycle (`discounts`, `discounts_cycle`). One discount per subscription line (`orders_offer.discount_id`). Bulk unique codes not found (one code per discount) | Config | Parity, then bulk unique codes and stacking as Phase 2. |
| Gift subscriptions, gift cards | Recurly, Recharge | Yes: gift subscriptions (recipient name, email, phone and date on `orders_offer`; view, edit and resend through the API) and gift cards with balance and claim (`Gift_card`, `gift_cards` table added by migration) | Config | Parity. |
| Entitlements (what a customer may access) | Stripe | Not found | Config | Not offered; DTC goods, not software seats. Record the reason. |
| Offers per channel (storefront, portal, staff) | Recharge | Campaign concept (measured) | Config | Matched by the sales channel concept. |

## 2. Subscription lifecycle

| Capability | Who offers it | Old system | Owner | Proposal |
|---|---|---|---|---|
| Upgrade, downgrade, change plan, prorations | Stripe, Recurly, Chargebee | Swap offer, swap item, change quantity, change frequency, swap and frequency options, all in the API (`Order_offer`). Proration not found in core code (only in import connectors) | Config | Swaps: parity. Prorations Phase 2 (physical goods rarely prorate). |
| Pause, postpone, skip, reschedule, change frequency or quantity, swap product | Recurly, Recharge | Yes, all in the API: pause and unpause (open-ended; no automatic resume date found), skip and unskip a charge or a shipment (cycles can be marked skippable), reschedule a charge (`Transaction/doChangeScheduled`, plus a bulk change), reactivate, expire | Config | Parity. Automatic resume date as an improvement. |
| Multiple subscriptions per customer, account hierarchy | Recurly, Zuora | Multiple: yes (subscription lines per order, orders per customer). Hierarchy: no (`groups` are staff permissions) | Config | Multiple: parity. Hierarchy: not offered (B2B). |
| Prepaid subscriptions | Recharge | Yes (`campaigns.campaign_prepaid`, `shipments.shipment_prepaid_cycle`) | Config | Parity. |
| Shipment consolidation across subscriptions | Recharge | Not found | Config | Phase 2; needs the fulfillment decision first. |
| Test clocks (simulate time to test renewals) | Stripe | No (batch jobs run on the real clock, measured) | Config | Phase 1. Cheap if timers take an injectable clock, and it is how we prove renewals in tests. |
| Charge when the package is delivered, not on a date | None of the seven list it | Yes (`offer_cycle_trigger_type`: Time of Charge or Delivered Package) | Config | Parity. The old system is ahead here. |
| Out-of-stock policy on renewals (process, part-ship, hold and retry, skip, back-order) and stock read from the store, feed or warehouse | Recharge, Ordergroove, Yotpo (added 2026-12-07) | Partly: a basic stock counter, checked at new orders only, not linked to any outside system; renewals ignore it; no back-order state (PAR-CAT-002) | Config | Upgrade: FR-CAT-015 (K1 decided 2026-12-07). |
| Forecast of upcoming subscription demand for inventory planning | Ordergroove, Yotpo (added 2026-12-07) | Not found | Config | Upgrade: publish renewal demand by item and date (FR-CAT-015). |
| Sequence programmes (what ships follows the customer's progress, so a skip delays the series) | Not checked against competitors (added 2026-12-07 from D15) | Partly: a skip counts as a completed charge and moves the plan to the next step, so a skipped step's item is never sent (edition behaviour, FR-OFF-031); moving the charge date instead (PAR-ORD-047, PAR-OFF-024) keeps the step, which gives sequence behaviour, but only if staff or the customer postpone rather than skip, and the programme cannot state it | Config | Upgrade: FR-OFF-062. |
| Ask the customer to consent before a renewal charge | None of the seven list it | Yes (`offer_cycle_require_consent`, with consent, success and decline notices) | Config | Parity. Ahead of competitors; also a compliance tool for negative-option rules. |
| Customer credit balance applied to charges | Stripe, Chargebee | Yes (`customers.customer_balance`, `Transaction/doApplyBalance`) | Config | Parity. |

## 3. Customer portal and retention

| Capability | Who offers it | Old system | Owner | Proposal |
|---|---|---|---|---|
| Hosted, no-code customer portal with passwordless sign-in | Recharge, Chargebee, Recurly | Not found as a hosted portal; the self-service actions exist in the API (rows above). Shopper sign-in is an open decision (concepts draft) | Config | Phase 1 as API first; a hosted portal page is a Phase 2 product decision. |
| Cancellation surveys and multi-step cancel flows (offer pause, swap, discount) | Stripe, Recharge | Cancel reasons are recorded (`cancel_type` on subscription and shipment). No save step in `Order_offer/doCancel` (read) | Config | Phase 1. Fits the flow builder: a cancel request is a flow with offer nodes. |
| Lifecycle journeys and flows with branching nodes | Recharge (Flows), Sticky.io | Not in old system as a builder (measured: fixed batch jobs) | Config | Exceeded by the flow builder, if the node palette covers them. |
| Customer action analytics (skip, pause, swap counts, churn after skip) | Recharge | Partly: retention and cancellation reports; changes logged with a type in the revision tables. Skip-to-churn analysis not found | Config | Phase 1 through events into the pivot module. |

## 4. Revenue recovery

| Capability | Who offers it | Old system | Owner | Proposal |
|---|---|---|---|---|
| Configurable retries and dunning sequences | All | Yes: a dunning profile is chosen by the decline code (`dunnings_codes`); each step waits a number of days or a timeframe, sends a notice and can cut the price, up to a maximum discount (`dunnings_cycle`) | Config decides, Payments attempts | Parity, including retry-at-a-discount, which the competitors do not list. |
| Model-driven retry timing ("smart retries") | Stripe, Chargebee, Recurly, Sticky.io | Not found (rules by decline code only) | Config | Phase 2: needs our own decline history first. Design the decision node so a model can replace a fixed schedule. |
| Account updater, expired card updates | Stripe, Recurly | Not found (one connector sends a flag set to false) | Payments | Payments team; record the dependency. |
| Backup payment method | Recurly | Not found | Config (which method), Payments (the token) | Phase 1. |
| Dunning emails | All | Email and Text slots exist (measured: 28 notice slots) | Config | Matched; channel list stays open. |
| Recovery analytics (failure rate, recovery rate) | Stripe, Chargebee | Dunning and decline reports exist (`Report_dunning`, `Report_dunning_new`, `Report_declines`); their metrics are in `generated/report-metrics.csv` | Config | Phase 1 metric in the pivot module. |

## 5. Routing and MID health (direct-response peers)

| Capability | Who offers it | Old system | Owner | Proposal |
|---|---|---|---|---|
| Load balancing across MIDs, cascading on decline | Sticky.io, Konnektive | Exists (measured) | Config decides, Payments executes | Phase 1. |
| Routing by issuer, BIN, card type, geography, live approval rates | Sticky.io | Card type, payment method, BIN lists per merchant (`bin_profiles`), monthly processing limit, weights, priorities and capped volume per timeframe (`Routing.php`, `routes_merchant`). Live approval-rate weighting not found | Config | Phase 1 for rule inputs; live approval-rate weighting Phase 2. |
| MID health monitoring with alerts before processor thresholds (chargeback ratio, approval rate) | Sticky.io | Yes, built from reports: a staff alert watches any report column with an operator, threshold, minimum volume and timeframe, and fires per report row (`alerts`, `alerts_events.alert_event_row`). Chargeback rate columns exist (`Report_chargebacks` CB Transaction Rate and CB Volume Rate, `Report_dispute` Chargeback Sale Rate). Plus capacity and cap reports. Not a ready-made MID health screen | Config | Phase 1. The routing decision needs these numbers anyway. |
| Chargeback alert integrations (Ethoca, Midigator and others) | Konnektive | Yes: Midigator and Optimal Alerts feed an alert action that can refund, cancel all the customer's subscriptions and keep a case ID (`Sublyticsbilling::alert`, `Transaction/doAlert`). CB911 and Chargeback.com pull chargebacks and record them (`get_cbs`, `add_chargeback`, which calls the chargeback action); CB911 and CB Defense send transaction data out (`post_transactions`), the evidence feed for responses; CB Defense pulls chargebacks too, its recording path not traced | Config (actions), rETL or Payments (the feed) | Phase 1 decision on ownership; open question. |
| Dispute record with full history per transaction, fed by processor webhooks and chargeback services; refunds recorded when done elsewhere | Stripe, Chargebee | Actions on the transaction (`doChargeback`, `doAlert`, `doRefund`); provider data kept as one block in `chargebacks`; no history of states | Config records; Payments moves money | Phase 1, as decided 2026-12-03 (`docs/decisions.md`). Exceeds the old system. |
| Multi-processor through one billing system | Stripe (paid add-on) | Exists (measured) | Payments | Matched. |

## 6. Invoicing and documents

| Capability | Who offers it | Old system | Owner | Proposal |
|---|---|---|---|---|
| Branded invoices, credit notes, debit notes from templates | Zuora, Chargebee, Stripe | **No PDF generation (measured)** | Config | Phase 1: receipts and credit notes as documents. Gap. |
| Hosted invoice page, payment reminders | Stripe | Not found | Config | Phase 2. |
| E-invoicing, country templates, archiving | Zuora | No | Config | Not offered at launch; record as a market-entry requirement (EU). |
| Offline payments (wire, bank) recorded against invoices | Chargebee | Cash and Check gateways exist | Config | Parity for recording cash and check; invoices Phase 2. |

## 7. Tax, currency and finance

| Capability | Who offers it | Old system | Owner | Proposal |
|---|---|---|---|---|
| Automatic tax calculation, filing | Stripe, Zuora (Avalara, Sovos) | Yes: tax profiles of rates (`tax_profiles_record`) and Avalara, TaxJar, TaxCloud and Taxify connectors | Config | Parity through a tax provider interface. |
| 140+ currencies, local prices per currency | Recurly, Recharge | **Weak (measured: fails money rules M1, M2, M5, M6, M7; float price columns)** | Config | Phase 1 by the money contract. Gap. |
| Multi-language notices | Recurly | Not found | Config | Phase 2. |
| Revenue recognition (ASC 606, IFRS 15) | Stripe, Chargebee, Recurly | No | Config | Not offered; export to the finance tool. The append-only ledger must carry what they need. |
| Accounts receivable aging | Stripe | No | Config | Not offered at launch (card-on-file DTC). |
| Data warehouse sync | Stripe, Zuora | No | Config | Phase 1 as the pivot module's export. Supports the no-data-trap guardrail. |

## 8. API, events and developer tools

| Capability | Who offers it | Old system | Owner | Proposal |
|---|---|---|---|---|
| Whole product usable through the API | Stripe, Zuora, Sticky.io | No: 252 of 1,408 routable methods are API (measured) | Config | Phase 1 rule: API parity. Exceeds the old system. |
| Webhooks for lifecycle events | All | 36 event types, 25 in merchant webhooks (measured) | Config | Matched, then extended per capability. |
| Separate test environments (sandboxes) | Stripe | Test orders (`is_test`) and a Test gateway; staging hosts exist. No sandbox per merchant found | Config | Phase 1. |
| Custom fields on records, visible in UI and API | Zuora | Fixed slots only: `customers.custom1` to `custom20` and `tracking1` to `tracking20` | Config | Phase 1 decision; affects the data design. |
| Subscription import or migration tooling | Stripe | Yes: connectors pull customers, orders and updates from Chargebee, Recurly, Zuora, Stripe, Sticky.io, Konnektive, Limelight, Recharge and Ordergroove (read: `process_customer`, `collect_updates`, webhooks), plus API import (FP work) | Config | Parity matters: this is how merchants arrive. Open: import ownership (rETL or us). |

## What this changes

Gaps where competitors set the bar and the old system is measured as missing or weak:

1. Receipts and credit notes as documents.
2. Multi-currency done properly (the money contract).
3. Test clocks.
4. API parity.
5. MID health monitoring with early alerts.
6. Warehouse export.

Deliberately not offered (reason recorded): entitlements, account hierarchy, revenue recognition, AR aging, usage metering at launch, e-invoicing at launch.

The old system already has, and the rebuild must keep (parity): pause, skip, swap, reschedule, change quantity and frequency, gift subscriptions and gift cards, coupons, prepaid, fixed bundles, dunning by decline code with retry discounts, routing by card type, BIN list, caps and weights, chargeback alerts resolved against the right transaction, tax calculated by a provider, credit balance, cash and check, merchants able to arrive from competing platforms. Each is an outcome; the old connectors behind several of them are not rebuilt.

The old system is ahead of the seven on: charging on delivery, consent before renewal, retry at a discount, importers from competing platforms.

Still open: which merchants use each parity feature (production, tomorrow).

## Sources

- Stripe Billing: https://stripe.com/billing, https://stripe.com/billing/features, https://docs.stripe.com/billing/revenue-recovery
- Chargebee: https://www.chargebee.com/billing/manage-subscriptions/, https://support.chargebee.com/support/solutions/articles/215970
- Recurly: https://docs.recurly.com/docs/heap, https://recurly.com/content/ten-things-recurly-can-do-for-your-subscription-business/
- Zuora: https://docs.zuora.com/en/zuora-billing/bill-your-customer, https://www.zuora.com/startups/
- Recharge: https://rechargepayments.com/subscriptions/, https://changelog.getrecharge.com/date/2026/1, https://getrecharge.com/subscriptions
- Sticky.io: https://www.sticky.io/lp/performance-crm, https://www.sticky.io/how-we-help/payment-orchestration
- Konnektive: https://help.konnektive.com/konnektive-crm/admin-setup/plugins/chargeback-management
