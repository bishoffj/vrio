# Competitor comparison: the new design against the market

**Date:** 2026-12-08. **Builds on:** `docs/inventory/competitor-capabilities.md` (2026-12-03 ledger of the old system against seven vendors). **Answers:** the outside review's request (plan doc 17 §6, §14) to score each competitor on a fixed checklist and to record "dropped because" for anything two competitors offer that Vrio drops.

**Method and limits:** vendor documentation, help centres, app-store listings and changelogs, read 2026-12-03 and 2026-12-08 (sources at the end). These are vendors' own claims, not tested behaviour. "Old" is the old system as read in code or run locally; "New" is the rebuild design as decided (`docs/decisions.md`) and specified (`docs/requirements/`).

**Market changes worth knowing:** Skio now lists itself as a Recharge company, so they are scored together. Stripe completed its acquisition of Metronome (usage billing) in January 2026, and Adyen completed its acquisition of Orb on 2026-07-01: usage billing now sits inside payment companies. Stripe Billing has Verifi RDR, Order Insight and Ethoca alerts built in.

**Key:** ● offers it · ◐ partly or as an add-on · ○ not offered or not found · — not checked.
**Verdict:** **ahead** (better than the market), **par**, **par (decided)** (par once built as decided), **gap** (the market has it and the design does not yet), **deferred** (a later phase, with reason), **dropped** (not offered, with reason).

---

## 1. Scorecard

| Capability | Recharge / Skio | Ordergroove | Chargebee | Recurly | Stripe Billing | Usage (Metronome, Orb) | Sticky.io / Konnektive | Old Vrio | New design | Verdict |
|---|---|---|---|---|---|---|---|---|---|---|
| Configurable retries and dunning | ● | ● | ● | ● (every 2 days, up to 5, then pause or cancel) | ● | — | ● | ● (four retry systems) | Collection policy as automations; outside services (FR-PAY-011) | par |
| Model-driven retry timing ("smart retries") | ● (Skio: smart payment recovery) | — | ● | ● | ● | — | ● (Sticky) | ○ (outside services only: FlexPay, FlexFactor) | Outside service per policy; no native model | **gap** (see 3.5) |
| Retry at a discount; retry on another merchant account | — | — | — | — | — | — | ● | ● | Collection policy steps with discount and merchant account | ahead |
| Backup payment method | — | — | — | ● | — | — | — | ○ | Not specified | **gap** (3.3) |
| Account updater (expired cards) | — | — | — | ● | ● | — | — | ○ | Not specified (a Vrio Payments item) | **gap** (3.4) |
| Proration on plan change | — | — | ● (configurable, immediate or at renewal) | ● | ● (default) | ● | — | ○ (next charge) | Next cycle by default; prorated "apply now"; downgrade credit | par (decided) |
| Grandfathering (existing subscribers keep their price) | — | — | ● (new price applies to new subscriptions only) | ● | ● (price versions) | ● | — | ○ (edits reach every subscriber) | Versions; subscribers stay unless moved, with notice | par (decided) |
| Multi-currency, local prices | ● | — | ● | ● | ● | ● | — | ◐ | Price per currency, no live conversion | par (decided) |
| Tax calculation | ● (via platform) | ● (via platform) | ● | ● | ● | ● | ● (connectors) | ● (connectors) | Tax service behind a small function, fallback recorded | par |
| Business-to-business terms, invoices on terms | ○ | ○ | ● | ● | ● | ● | ○ | ○ | Same money model; Phase 6 | deferred (3.8) |
| Usage meters, credits, commitments | ○ | ○ | ● | ◐ | ● (Metronome) | ● | ○ | ○ | Phase 5 | deferred (3.8) |
| Gift subscriptions | ● | ● (needs finite and prepaid) | — | ● | ○ | ○ | — | ● | Carried (FR-OFF-048) | par |
| Prepaid subscriptions | ● | ● | — | — | ○ | ○ | — | ● | Carried (prepaid count and interval) | par |
| Build-a-box, mix-and-match | ● (static, dynamic, sectioned) | ● | ○ | ○ | ○ | ○ | ○ | ○ (fixed bundles only) | Fixed bundles; build-a-box not specified | **gap** (3.6) |
| Rotating or curated programmes (what ships changes by order number or date) | ◐ | ● (ordinal and time-window rotation) | ○ | ○ | ○ | ○ | ○ | ● (offer steps) | Edition or sequence per programme (D15) | par |
| Pause, skip, swap, frequency and quantity change | ● | ● | ● | ● | ◐ | ○ | ● | ● | Carried; frequency per changeable phase (D5) | par |
| Cancel at the end of the paid period | ● | ● | ● | ● | ● | ● | — | ○ | Both offered (D10) | par (decided) |
| Multi-step cancel flows (offer pause, swap, discount before cancelling) | ● | ● | ◐ | ◐ | ● | ○ | ● (Sticky) | ○ | Not specified | **gap** (3.2) |
| Hosted customer portal, passwordless sign-in | ● | ● | ● | ● | ● | ◐ | ● | ◐ (customer API) | Self-service access in Accounts; portal owner not decided | **gap** (3.1) |
| One-click actions from email or SMS | ● (Skio: text or email) | ● | — | — | — | ○ | — | ○ | Signed customer links (FR-NOT-003) | par (decided) |
| Out-of-stock policy on renewals | ● | ● | ○ | ○ | ○ | ○ | ○ | ○ | Stock source and policy (K1) | par (decided) |
| Backup products when an item is out of stock | ● (Skio) | — | ○ | ○ | ○ | ○ | ○ | ◐ (item substitute on charge 1) | Not in the out-of-stock policy | **gap** (3.7) |
| Shipment consolidation | ● | — | ○ | ○ | ○ | ○ | — | ◐ (look-ahead) | Hold-to-group (F1) | par (decided) |
| Charge on delivery | ○ | ○ | ○ | ○ | ○ | ○ | ○ | ● | Event-started schedules with a timeout (FR-OFF-012, 013) | ahead |
| Consent before a renewal | ○ | ○ | ○ | ○ | ○ | ○ | ○ | ◐ (Paysafe only) | Consent policy per plan (O5) | ahead |
| Pre-dispute alerts (Ethoca, RDR, Order Insight) | — | — | — | — | ● (built in) | ○ | ● (Konnektive integrations) | ◐ (one refund flag that cannot say which outside route returned the money) | Partner contract; optional RDR decisions (FR-PAY-034) | par (decided) |
| Multi-merchant-account routing, cascades, caps | ○ | ○ | ◐ | ◐ | ◐ (multiprocessor add-on) | ○ | ● | ● | Routing conditions, outside router (P11) | ahead |
| Merchant-account health alerts (chargeback ratio, approval rate) | ○ | ○ | ○ | ○ | ◐ | ○ | ● (Sticky) | ◐ (report alerts) | Routing health from reporting (FR-PAY-034 item 11) | par |
| Webhooks: complete, signed, replayable | ● | ● | ● | ● | ● | ● | ◐ | ◐ (dropped after 3 tries) | FR-FND-008 | par |
| Test clocks (simulate time) | — | — | ● | — | ● | — | — | ○ | Test mode with simulated time; 12-month preview | ahead (preview) |
| Revenue recognition, receivables aging | ○ | ○ | ● | ● | ● | ● | ○ | ○ | Not offered | dropped (3.9) |
| Lifecycle journeys and flows | ● | ● | ◐ | ◐ | ○ | ○ | ● | ○ | Automations and rules; no merchant flow builder specified | **gap** (3.2) |
| Retention analytics (skip, pause, cancel reasons, surveys) | ● (Skio: skip and pause surveys) | ● | ● | ● | ● | — | ◐ | ◐ | Reporting; reasons recorded on actions | par |
| Importers from other platforms | ● | ● | ● | ● | ● | ● | ● | ● | One import contract (I1) | par |
| AI configuration from a plain request | — | — | — | — | — | — | — | ○ | Plan doc 17 §10 | ahead (if built) |

**Count (35 rows):** ahead 6 (one of them, AI configuration, only if built), par or par once built as decided 18, gap 8, deferred 2, dropped 1.

---

## 2. Where the design is ahead

Charging on delivery; consent before a renewal; retries at a discount and on another merchant account; multi-merchant-account routing with an outside router; a 12-month preview before publishing; AI configuration. The first four are things the old system already does that the subscription platforms do not; the rebuild keeps them and makes them configuration instead of special cases.

---

## 3. Gaps, deferrals and drops, with a proposal for each

**Decided 2026-12-08 (JB)** for 3.1 to 3.7, recorded with the rejected options in `docs/decisions.md`. Each subsection keeps the proposal as made and adds the decision beneath it. 3.8 and 3.9 were not put to JB separately and stand as written. The scorecard in §1 (and its counts in doc 17 §6) is as scored before these decisions; its verdicts move when the requirements written from them are built.

### 3.1 Hosted customer portal (gap; Recharge/Skio, Ordergroove, Chargebee, Recurly, Stripe)
Every subscription platform ships a no-code portal with passwordless sign-in. The design has the self-service API and policies (which actions each customer may take) but names no owner for the portal itself.
**Proposal:** Billing owns the self-service API, the policies and signed one-click links; the portal UI is a Webdra surface (Webdra owns customer-facing pages), with a hosted default page for merchants without a Webdra storefront. *Alternative:* a Billing-owned hosted portal (duplicates storefront work).

**Decided (JB):** Webdra builds the portal (it already has sign-in and user management, and needs the order and account capabilities); Billing supplies the self-service API, the policies and signed one-click links. A hosted default page for merchants without Webdra is not decided. Sign-in: staff through Vrio Workspace; portal customers expected through Workspace, not decided; Billing trusts a signed identity from the tenant's named source either way.

### 3.2 Multi-step cancel flows and lifecycle flows (gap; Recharge/Skio, Ordergroove, Stripe, Sticky.io)
Cancel flows that offer a pause, skip, swap or discount before cancelling, by reason, are standard and measured as retention tools.
**Proposal:** a "save" policy per plan as rules (reason → offers, in order), served by the self-service API and shown by the portal; outcomes recorded for retention reporting. Merchant-built journeys beyond cancel flows stay as automations through the API, the advanced view or the AI operator, not a separate flow builder.

**Decided (JB), changing the proposal:** cancel flows are built on Webdra's funnel node builder, the nodes being downsell pages; Billing supplies the actions the nodes call (pause, skip, swap, discount, frequency change), records the cancel reason and the outcome for retention reporting, and keeps a direct cancel action no funnel can hide. No Billing save policy. To check first: state auto-renewal limits on save attempts (California).

### 3.3 Backup payment method (gap; Recurly)
**Proposal:** the collection policy may try the customer's other saved payment method after a named retry step, with consent recorded at the time the method was saved. One vendor offers it, so it is optional, but it costs little given the policy model.

**Decided (JB), widening the proposal: required, not optional.** Several methods per customer with a default per subscription; automatic fallback to the other saved methods after the default's retries run out (consent at save, switched on per plan, each attempt merchant-initiated with its own network reference); staff move subscriptions between methods with a permission; method type (card, ACH, wallet) from Vrio Vault, usable in routing and release rules; limits and fraud checks on each method's fingerprint.

### 3.4 Account updater (gap; Recurly, Stripe)
**Proposal:** a Vrio Payments interface item (network account updater on stored cards), added to the Phase 0 interface list; Billing receives "payment method updated" events and fires pending retries at once (already decided for updated cards).

**Decided (JB):** as proposed. Vrio Vault's side; added to the Vrio Vault interface list (run sheet 3.7; doc 17 §3).

### 3.5 Model-driven retry timing (gap; Chargebee, Recurly, Stripe, Skio, Sticky.io)
**Proposal:** keep outside recovery services as one option (P4) and add retry timing as a rule input fed by Vrio's own recovery data (decline code, issuer, hour, day of month), backtested on history with the dry run before use. Quantify recovery against the market (doc 17 §6) before claiming it.

**Decided (JB), narrowing the proposal:** explore, not committed. Retry timing is a decision a partner (FlexPay today) or a later in-house model can supply, with Billing's recovery data available to it; no native model promised.

### 3.6 Build-a-box (gap; Recharge/Skio, Ordergroove)
**Proposal:** deferred to Phase 2 on the catalogue's bundle model (static, dynamic and sectioned boxes as bundle rules), as the 2026-12-03 ledger proposed; the money model needs no change because each chosen item is an invoice line linked to its shipment line.

**Decided (JB):** needed, Phase 2. Selection UI is a Webdra page; Billing records each cycle's chosen items, prices the box with the bundle rules, and links each item to its invoice and shipment lines. Two or three Shopify box apps are researched before the requirement.

### 3.7 Backup products when out of stock (gap; Skio)
**Proposal:** add "substitute a named backup product" to the out-of-stock policy options (K1), with the customer's consent where the plan requires it.

**Decided (JB), widening the proposal:** out-of-stock option "substitute", from a merchant-named backup or a recommendation function (timeout and fallback), with consent where the plan requires it, recorded on the cycle.

### 3.8 Deferred: business terms (Phase 6) and usage billing (Phase 5)
Chargebee, Recurly, Stripe and the usage specialists offer both. Deferred because Vrio's merchants are direct-to-consumer today; the money model (every amount owed is an invoice) carries both without a rebuild, which is the test of Phase 1.

### 3.9 Dropped: revenue recognition and receivables aging
Chargebee, Recurly, Stripe and the usage specialists offer them. Dropped because Vrio's merchants run finance in their own systems; Billing supplies the facts (invoice lines, allocations, ledger) through reporting exports and rETL to accounting tools. Revisit if B2B (Phase 6) brings merchants who need it.

---

## 4. What this changes

- **Plan doc 17 §6 (done 2026-12-08):** summarises this scorecard and its verdict counts; the decision table and the "where Vrio is ahead" paragraph stay.
- **Requirements (written 2026-12-08):** self-service API, policies and signed links, FR-CUS-013, with sign-in by a signed identity from the tenant's named source, FR-CUS-009 (3.1); cancel kept as one direct action, reason and outcome recorded, FR-OFF-037 (3.2); several methods, defaults, fallback consent, method type and fingerprints, FR-CUS-007, FR-PAY-035, 001, 011, 017, 028, FR-FUL-002, FR-FND-013 (3.3); retry timing supplied by a partner or later model, FR-PAY-011 (3.5); the "substitute" out-of-stock option, FR-CAT-015 (3.7). Build-a-box (3.6): researched and reviewed as doc 19, written as FR-CAT-016 and FR-OFF-063. Vrio Vault interface list (run sheet §3, doc 17 §3): account updater (3.4); method type, a fingerprint per method with wallets, a network reference per stored method (3.3).
- **Still open:** quantified decline recovery against the market (needs production data, run sheet 2.5).

---

## Sources

- Skio: https://apps.shopify.com/skio, https://skio.com/v2/home, https://changelog.skio.com/, https://skio.com/subscriber-retention
- Ordergroove: https://help.ordergroove.com/hc/en-us/articles/14593111835411, https://developer.ordergroove.com/docs/queries, https://changelog.ordergroove.com/date/2025/2, https://www.ordergroove.com/subscribe-and-save
- Chargebee: https://chargebee.com/docs/2.0/product-catalog/articles-and-faq/will-a-new-plan-price-affect-the-existing-subscriptions.html, https://www.chargebee.com/docs/billing/2.0/subscriptions/proration, https://chargebee.com/docs/dunning.html
- Recurly: https://support.recurly.com/hc/en-us/articles/37860180543124, https://docs.recurly.com/recurly-commerce/docs/intelligent-retries
- Stripe: https://docs.stripe.com/disputes/get-started/prevention, https://stripe.com/blog/metronome-stripe-building-the-future-of-billing
- Orb and Metronome: https://www.withorb.com/blog/usage-based-billing-software-stripe-payments, https://www.withorb.com/blog/metronome-vs-chargebee-vs-orb
- Earlier sources (Recharge, Zuora, Sticky.io, Konnektive, Stripe Billing features): `docs/inventory/competitor-capabilities.md`.
