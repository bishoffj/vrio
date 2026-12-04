# Competitor capabilities

Third source for the ledger, beside the code extraction and the production answers. Purpose: no capability a merchant can get from a competitor should surprise us later ("we didn't account for that because the old system doesn't have it").

## Method and limits

- Read on 2026-12-03 from vendor product pages, vendor docs and review-site feature lists (links at the end). These are marketing claims, not tested behaviour.
- Two groups. **Direct-response peers** (Sticky.io, Konnektive) sell to the same merchants as Vrio: offers, campaigns, multi-MID routing. **Subscription billing platforms** (Stripe Billing, Chargebee, Recurly, Zuora, Recharge) set the bar for billing, portals, invoicing and finance.
- The "Old system" column says only what has been measured. "Not checked" means nobody has looked in the sublytics code yet; it does not mean absent. Each "Not checked" row is a search to run against sublytics before the ledger is built.
- "Owner" follows the split: Config (this repo) or Payments (security team). "Proposal" is mine, for JB to accept, change or reject.

## 1. Catalog and pricing

| Capability | Who offers it | Old system | Owner | Proposal |
|---|---|---|---|---|
| Fixed recurring, one-time, tiered, per-seat, multiple prices per product | Stripe, Recurly, Zuora | Fixed recurring and one-time measured (offers, offer cycles); tiered and per-seat not checked | Config | Phase 1: fixed, one-time, cycle-based. Tiered later. |
| Usage-based and metered pricing, credit burndown, minimum commitments | Stripe (Metronome), Zuora, Chargebee | Not checked | Config | Not offered at launch; DTC merchants rarely need it. Keep the price model open so it can be added without a migration. |
| Price versioning across cohorts | Stripe | Not checked | Config | Phase 1. Needed anyway: a price change must not rewrite what existing subscribers pay. |
| Ramp pricing (price changes on a schedule) | Recurly, Zuora | Offer cycles give per-cycle prices (measured) | Config | Matched by cycle pricing; record as matched. |
| Bundles, build-a-box, mix-and-match | Recharge, Zuora | Not checked | Config | Phase 2. |
| Coupons, bulk unique codes, several coupons per account | Recurly, Stripe | Not checked (coupon tables exist in the money columns) | Config | Phase 1. |
| Gift subscriptions, gift cards | Recurly, Recharge | Not checked | Config | Phase 2. |
| Entitlements (what a customer may access) | Stripe | Not checked | Config | Not offered; DTC goods, not software seats. Record the reason. |
| Offers per channel (storefront, portal, staff) | Recharge | Campaign concept (measured) | Config | Matched by the sales channel concept. |

## 2. Subscription lifecycle

| Capability | Who offers it | Old system | Owner | Proposal |
|---|---|---|---|---|
| Upgrade, downgrade, change plan, prorations | Stripe, Recurly, Chargebee | Not checked | Config | Phase 1 for change plan; prorations Phase 2 (physical goods rarely prorate). |
| Pause, postpone, skip, reschedule, change frequency or quantity, swap product | Recurly, Recharge | Not checked | Config | Phase 1. These are the main save actions in DTC. |
| Multiple subscriptions per customer, account hierarchy | Recurly, Zuora | Not checked | Config | Multiple: Phase 1. Hierarchy: not offered (B2B). |
| Prepaid subscriptions | Recharge | Not checked | Config | Phase 2. |
| Shipment consolidation across subscriptions | Recharge | Not checked | Config | Phase 2; needs the fulfillment decision first. |
| Test clocks (simulate time to test renewals) | Stripe | No (batch jobs run on the real clock, measured) | Config | Phase 1. Cheap if timers take an injectable clock, and it is how we prove renewals in tests. |

## 3. Customer portal and retention

| Capability | Who offers it | Old system | Owner | Proposal |
|---|---|---|---|---|
| Hosted, no-code customer portal with passwordless sign-in | Recharge, Chargebee, Recurly | Shopper sign-in is an open decision (concepts draft) | Config | Phase 1 as API first; a hosted portal page is a Phase 2 product decision. |
| Cancellation surveys and multi-step cancel flows (offer pause, swap, discount) | Stripe, Recharge | Not checked | Config | Phase 1. Fits the flow builder: a cancel request is a flow with offer nodes. |
| Lifecycle journeys and flows with branching nodes | Recharge (Flows), Sticky.io | Not in old system as a builder (measured: fixed batch jobs) | Config | Exceeded by the flow builder, if the node palette covers them. |
| Customer action analytics (skip, pause, swap counts, churn after skip) | Recharge | Not checked | Config | Phase 1 through events into the pivot module. |

## 4. Revenue recovery

| Capability | Who offers it | Old system | Owner | Proposal |
|---|---|---|---|---|
| Configurable retries and dunning sequences | All | Retry and cascade logic exists (measured, batch jobs) | Config decides, Payments attempts | Phase 1. |
| Model-driven retry timing ("smart retries") | Stripe, Chargebee, Recurly, Sticky.io | Not checked | Config | Phase 2: needs our own decline history first. Design the decision node so a model can replace a fixed schedule. |
| Account updater, expired card updates | Stripe, Recurly | Not checked | Payments | Payments team; record the dependency. |
| Backup payment method | Recurly | Not checked | Config (which method), Payments (the token) | Phase 1. |
| Dunning emails | All | Email and Text slots exist (measured: 28 notice slots) | Config | Matched; channel list stays open. |
| Recovery analytics (failure rate, recovery rate) | Stripe, Chargebee | Report coverage measured; recovery metrics not checked | Config | Phase 1 metric in the pivot module. |

## 5. Routing and MID health (direct-response peers)

| Capability | Who offers it | Old system | Owner | Proposal |
|---|---|---|---|---|
| Load balancing across MIDs, cascading on decline | Sticky.io, Konnektive | Exists (measured) | Config decides, Payments executes | Phase 1. |
| Routing by issuer, BIN, card type, geography, live approval rates | Sticky.io | Not checked beyond existing rules | Config | Phase 1 for rule inputs; live approval-rate weighting Phase 2. |
| MID health monitoring with alerts before processor thresholds (chargeback ratio, approval rate) | Sticky.io | Not checked | Config | Phase 1. The routing decision needs these numbers anyway. |
| Chargeback alert integrations (Ethoca, Midigator and others) | Konnektive | Not checked | Config (actions), rETL or Payments (the feed) | Phase 1 decision on ownership; open question. |
| Multi-processor through one billing system | Stripe (paid add-on) | Exists (measured) | Payments | Matched. |

## 6. Invoicing and documents

| Capability | Who offers it | Old system | Owner | Proposal |
|---|---|---|---|---|
| Branded invoices, credit notes, debit notes from templates | Zuora, Chargebee, Stripe | **No PDF generation (measured)** | Config | Phase 1: receipts and credit notes as documents. Gap. |
| Hosted invoice page, payment reminders | Stripe | Not checked | Config | Phase 2. |
| E-invoicing, country templates, archiving | Zuora | No | Config | Not offered at launch; record as a market-entry requirement (EU). |
| Offline payments (wire, bank) recorded against invoices | Chargebee | Not checked | Config | Phase 2. |

## 7. Tax, currency and finance

| Capability | Who offers it | Old system | Owner | Proposal |
|---|---|---|---|---|
| Automatic tax calculation, filing | Stripe, Zuora (Avalara, Sovos) | Tax connectors not checked | Config | Phase 1 through a tax provider interface. |
| 140+ currencies, local prices per currency | Recurly, Recharge | **Weak (measured: fails money rules M1, M2, M5, M6, M7; float price columns)** | Config | Phase 1 by the money contract. Gap. |
| Multi-language notices | Recurly | Not checked | Config | Phase 2. |
| Revenue recognition (ASC 606, IFRS 15) | Stripe, Chargebee, Recurly | No | Config | Not offered; export to the finance tool. The append-only ledger must carry what they need. |
| Accounts receivable aging | Stripe | No | Config | Not offered at launch (card-on-file DTC). |
| Data warehouse sync | Stripe, Zuora | No | Config | Phase 1 as the pivot module's export. Supports the no-data-trap guardrail. |

## 8. API, events and developer tools

| Capability | Who offers it | Old system | Owner | Proposal |
|---|---|---|---|---|
| Whole product usable through the API | Stripe, Zuora, Sticky.io | No: 252 of 1,408 routable methods are API (measured) | Config | Phase 1 rule: API parity. Exceeds the old system. |
| Webhooks for lifecycle events | All | 36 event types, 25 in merchant webhooks (measured) | Config | Matched, then extended per capability. |
| Separate test environments (sandboxes) | Stripe | Not checked | Config | Phase 1. |
| Custom fields on records, visible in UI and API | Zuora | Not checked | Config | Phase 1 decision; affects the data design. |
| Subscription import or migration tooling | Stripe | API import exists (FP work, measured in tenant gates) | Config | Open: import ownership (rETL or us). |

## What this changes

Gaps where competitors set the bar and the old system is measured as missing or weak:

1. Receipts and credit notes as documents.
2. Multi-currency done properly (the money contract).
3. Test clocks.
4. API parity.
5. MID health monitoring with early alerts.
6. Warehouse export.

Deliberately not offered (reason recorded): entitlements, account hierarchy, revenue recognition, AR aging, usage metering at launch, e-invoicing at launch.

Next: run the "Not checked" searches against sublytics so every row has a measured old-system answer.

## Sources

- Stripe Billing: https://stripe.com/billing, https://stripe.com/billing/features, https://docs.stripe.com/billing/revenue-recovery
- Chargebee: https://www.chargebee.com/billing/manage-subscriptions/, https://support.chargebee.com/support/solutions/articles/215970
- Recurly: https://docs.recurly.com/docs/heap, https://recurly.com/content/ten-things-recurly-can-do-for-your-subscription-business/
- Zuora: https://docs.zuora.com/en/zuora-billing/bill-your-customer, https://www.zuora.com/startups/
- Recharge: https://rechargepayments.com/subscriptions/, https://changelog.getrecharge.com/date/2026/1, https://getrecharge.com/subscriptions
- Sticky.io: https://www.sticky.io/lp/performance-crm, https://www.sticky.io/how-we-help/payment-orchestration
- Konnektive: https://help.konnektive.com/konnektive-crm/admin-setup/plugins/chargeback-management
