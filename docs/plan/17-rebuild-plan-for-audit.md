# Vrio Billing Rebuild — Plan for Independent Audit

**Version:** 2 (2026-12-08), revised after a first outside review · **Owner:** JB (product owner, Vrio) · **Status:** for outside review

Version 2 folds the first review into the text. Appendix A lists every review point and whether it was accepted, changed or corrected, and why.

**What we ask of you:** test whether this plan will produce a billing platform that is (1) cheaper to run, (2) cheaper to maintain, (3) able to scale, (4) at par with or better than current market solutions, and (5) configurable by AI from a plain request such as *"I want to sell a monthly coffee subscription with a 14-day trial; set it up for me."* Section 15 lists the questions we most want challenged. Please say where we are wrong, and what you would measure to prove it.

**How to read the evidence labels:** *measured* means read from production billing, production metrics or a run of the old system; *read from code* means traced in the old source code; *estimate* means our judgement, which may be off by a fair margin.

**Left out on purpose:** customer and merchant names, infrastructure identifiers, and the details of security findings (they have been reported to Vrio's security team).

---

## 1. Summary

Vrio's current billing system ("the old system") is a PHP application that has grown since at least 2018: one database per merchant across 7 database clusters, about 436 tables, 1,408 routable controller methods, 63 timed batch processes and 115 connection libraries. It works, but:

- **It costs about $20,600 a month to run** (measured, November 2026), 53% of it the database. Vrio's own optimisation plan brings that to about $17,400–17,900; fixing the worst patterns in the old code could reach about $16,000–16,500 (estimates). The rebuild targets **about $2,500–4,700** for the same workload (estimate).
- **The cost is structural, not tuning.** 86% of billed database I/O is writes, driven mostly by two sync processes that recompute and rewrite unchanged data on a clock (measured). Per-merchant databases, per-merchant job fan-out (about 1.12 million job page loads a day) and revision tables make cost grow with the number of merchants and the years of history.
- **Behaviour is hard to predict.** A full review found 84 defects (30 that move the wrong money, 16 where billing stops or continues wrongly) and 14 security findings. Many come from the same root causes: settings whose meaning depends on other settings, the same "do this when that happens" logic built many times, and behaviour coded for named merchants.

The plan is a **redesign around the outcomes the old system produces, not a port of its code.** Nothing is copied from the old system. Every one of its 320 documented behaviours is placed in a parity matrix with a verdict: *same result*, *intended change* (with the reason), or *design gap* (fixed in the design). Before any merchant moves, the same scenarios run on old and new, and every difference must be explained.

The new design rests on:
1. **Nine principles** (§4) that settled 60 product decisions.
2. **Three building blocks** (§5.1): *actions* (charge, capture, refund, release, notify, advance, pause, end), *rules* (decide at the moment an action runs), and *automations* (when something should happen: a time, an event or a person, with a deadline). One building block replaces the old system's separate capture, schedule, notice, release, retry and batch-job mechanisms.
3. **Merchants configure plans, not mechanics** (§5.2): the setup screen asks business questions with defaults; the system compiles the answers into actions, rules and automations. The same structured form is what an AI operator drafts (§10).
4. **Every delivery traces to what paid for it** (§5.3): shipment lines, invoice lines and payment allocations are linked, and the database refuses a broken chain.
5. **Work follows change** (principle 9): every process does work in proportion to what changed, and its requirements test that nothing runs when nothing changed.

**What would stop the rebuild (decided before Phase 1 is committed):**
1. **Payback:** the bottom-up cost model plus the one-time build and migration cost does not pay back against the *fixed-old-code* baseline ($16,000–16,500 a month) within an agreed period. Payback, not a fixed monthly figure, is the test, because the one-time cost is not yet estimated.
2. **Correctness under load:** the Phase 0 tests fail on the chosen database (latency target missed with cap reservation, ledger entry and event written in one transaction under concurrent checkouts; or a double renewal or over-reserved cap).
3. **Configurability:** more than 5% of the 320 documented behaviours need merchant-specific exceptions that standard configuration cannot express.

**Like for like:** both sides of every cost comparison exclude card vaulting, tax-service fees, message delivery (email and SMS), ScriptGate and alert-provider fees; both include database, compute, events, logs, encryption keys and analytics. One-time build and migration cost is reported separately from running cost.

---

## 2. The old system: what we measured

### 2.1 Size

| Measure | Value | Evidence |
|---|---|---|
| Database tables | about 436 | read from schema |
| Revision (history) tables | 77 | read from schema |
| Routable controller methods | 1,408 | generated inventory |
| Admin forms | 352 (all placed in the review) | generated inventory |
| Timed batch processes | 63 | inventory of schedules and jobs |
| Connection libraries (gateways, platforms, partners) | 115, in 15 outcome groups | read from code |
| Merchants served by the per-merchant job fan-out | 107 | measured |
| Volume | at most about 30 million "transactions" a month (unit still to confirm) | owner's statement; to be split into (1) payment attempts at gateways, (2) scheduled renewal and timer evaluations, (3) non-money lifecycle events (shipment updates, webhooks, record writes) before any cost per thousand is used |

### 2.2 Cost (November 2026, measured)

| USD a month | Today | Vrio's optimisation plan | Plus fixes in the old code | Rebuild |
|---|---|---|---|---|
| Database | 10,900 | 8,200–8,700 | 6,800–7,300 | 1,300–2,000 |
| Analytics engine (outside the cloud bill) | ~4,500 | ~4,500 | ~4,500 | 300–800 |
| Servers and upkeep (virtual machines, agents, hardened images, cache) | 3,200 | ~2,800 | ~2,800 | 300–700 |
| Logging, encryption keys, other | 1,900 | 1,900 | 1,900 | 600–1,200 |
| **Total** | **20,600** | **17,400–17,900** | **16,000–16,500** | **2,500–4,700** |

Columns 2–4 are estimates. Column 1 matches the cloud account's bill. Excluded on every side: card vaulting, tax-service fees, message delivery, ScriptGate and alert-provider fees. The rebuild column is a top-down estimate; the bottom-up model (§8.2) must include the charges that dominate at high event counts: NAT gateway or VPC interface endpoints, event-bus publishing, queue requests, any workflow state transitions, and log ingestion. Engineering time saved (no per-merchant database upkeep, no second scheduler, 115 fewer connection libraries in the billing code) is part of total cost of ownership and will be estimated with Vrio engineering.

### 2.3 Why it costs that much (measured)

- **Database spend by type:** servers 56%, I/O 20%, backup 15%, storage 8%. Twelve always-on database servers on 7 clusters, sized for short peaks (14-day average CPU 6–35%, peaks 64–100%).
- **I/O is 86% writes.** The top writers:
  - a marketing-list sync that recomputes whole customer segments up to every 5 minutes and logs every customer it touches (in one week: 34.0M inserts, 18.5M deletes, 17.0M re-inserts);
  - a catalog sync that rewrites offers and their steps (about 12M updates a week), with one lookup reading about 870K rows per call.
  Neither does necessary work; both scale with data size times run frequency.
- **Load by statement (one week):** list totals on screens and API 11.5%, repeated lookups 8.8%, revision writes 6.8%, offer lists 6.3%, marketing 6.2%; renewals themselves 0.3%. Batch jobs are about a quarter of load, request paths most of the rest.
- **Scheduling:** a cloud scheduler calls the application once per merchant per job (about 1.12 million job page loads a day). A second, undocumented scheduler on a jump server triggers 12 jobs whose cloud schedules are disabled, through a notification channel with no retries.

**Why optimisation alone does not close the gap:** a database per merchant, per-merchant job fan-out, revision tables, and list and lookup patterns built into the screens and API cannot be removed by resizing servers or fixing individual queries.

### 2.4 What the review found

The review covered 11 domains: offers and billing; payments and routing; orders and subscriptions; catalogue; sales channels; notices and events; integrations; fulfilment; customer; reporting; tenant settings.

| Output | Count |
|---|---|
| Documented behaviours (parity matrix rows), each with a verdict | 320 |
| Admin form fields traced or listed out with a reason | about 3,300 across 352 forms, every form placed |
| Code citations checked automatically against the source | 318 (0 failed) |
| Defects | 84 (30 wrong money; 16 billing stops or continues wrongly; 19 wrong record or status; the rest dates, visibility or to confirm); 19 still "to confirm" |
| Security findings | 14 (12 reported to Vrio's security team; 2 new and provisional) |
| Product decisions | 60, all settled (§4) |
| Behaviours confirmed by running the old system locally | dozens of scenario runs and 62 of 78 pricing combinations |

**Root causes that recur across the defects:**
1. *Settings whose meaning depends on other settings.* Example: a "trial" flag that has no billing effect but silently redirects refunds to the second charge and unlocks an option whose card hold expires before most trials end.
2. *One idea built many times.* "Do this when that happens" exists separately for capture, schedules, notices, retries, fulfilment release and lock-flag batch jobs, each with different gaps.
3. *Behaviour coded for named merchants.* For example, capture on shipment works for five merchants only; one merchant has its own shipment-grouping rule.
4. *Silent outcomes.* A blocked customer may still be charged depending on how they were blocked; a repeated checkout silently reuses an earlier order; events are dropped after three tries.
5. *Missing links between money and goods.* A shipment points only to the charge that created it, so returns, trials and prepaid bundles need special cases.

**How defects and findings are carried forward:**
- Every defect is mapped to the requirement that prevents it (checked by a tool, currently 84 of 84). Before migration each is extended to an acceptance scenario and a test with its mutant; a wrong-money defect without a scenario blocks migration.
- Every defect still "to confirm" gets a disposition (confirmed, not a defect, or accepted risk) with an owner and date; none may become an "intended change" without one.
- Every security finding gets the same chain (finding → requirement → test), signed off by Vrio's security team before any merchant moves.

---

## 3. Scope and boundaries

The rebuild is **Vrio Billing**: offers, agreements (subscriptions and one-time orders), invoices and payments records, pricing, routing and retry decisions, fulfilment release, required customer notices, reporting data, and the configuration API. It sits among sibling products that stay separate:

| Product | Owns | Relationship to Billing |
|---|---|---|
| **Vrio Payments / Vault** (security team) | Card vaulting, gateway connections, the inbound payment API; in PCI scope | Billing decides *whether, where and how much*; Payments executes the attempt. Billing holds tokens only, never card data. Billing is vault-agnostic: other payment providers (Spreedly; a merchant's own vault) plug in through the same interface |
| **Webdra** (CommerceCloud) | Storefront, checkout pages, landing content, experiments; the customer portal and cancel-flow funnels (doc 18 §3.1, §3.2) | Calls Billing's API like any other client, including the self-service API |
| **rETL** | Non-payment integrations (shipping platforms, stores, marketing tools, ERPs), "a built Zapier" | Receives Billing's events; supplies facts (stock, tracking) through adapters |
| **ScriptGate** | Fraud scoring, approval optimisation, ad-network attribution | Supplies a risk verdict at checkout, with a timeout and fallback |
| **Vrio Workspace** | Sign-in, organisations, the admin screens' home; expected later to sign in portal customers (not decided) | Billing's admin screens live there; every screen action goes through Billing's public API. Billing trusts a signed identity from the sign-in source named for each tenant and holds no passwords |

**Billing is not:** an inventory system (it reads stock from the merchant's source of record), a marketing-message sender (it publishes events; the merchant's messaging tool sends, checking consent), a referral-programme tool (it issues the rewards; the programme lives in a referral app or Webdra), or a card store.

**Build ownership:** architecture, tests, pipelines and deployment follow Vrio's engineering framework (serverless, strict TypeScript, shared PCI and SOC 2 gates). This plan states requirements, design shape and constraints; §7 lists the technology candidates we hand to that framework.

**Contracts fixed early:**
- **Payment provider interface, frozen in Phase 0:** token format, the payment method type (card, ACH, wallet), a fingerprint per payment method with wallets included, a network reference per stored method from its first customer-initiated use or verification (used on renewals, retries and fallback attempts), an account updater with a "payment method updated" event, per-charge network identifiers (ARN, auth code, network transaction ID, card BIN and last 4, descriptor; dispute partners match on them, and the old system stores neither the ARN nor the network transaction ID), decline classification (owned by the Vrio Payments team: soft, hard or error, a common reason, the network category or merchant advice code, retry-timing advice, and the revocation and advice-code-21 cases; corrections made in the mapping with evidence), refunds, and the feed of gateway refunds Billing did not start. Routing, caps, merchant-initiated flags, dunning and dispute handling depend on it.
- **Checkout error contract:** Billing owns one named-reason error set (quote expired, amount changed, out of stock, duplicate checkout key, refused by rule); the storefront owns how each is shown.
- **rETL isolation:** Billing writes events to its outbox; each subscriber, rETL included, reads from its own queue with retries and a dead-letter list. A slow or failing subscriber never blocks the outbox or another subscriber. rETL's own delivery and ordering guarantees are specified in its product.

---

## 4. Principles

Every design decision was checked against these. Principles 1–9 settled all 60 product decisions raised by the review; each decision is recorded with the options rejected and why.

| # | Principle | What it means in practice |
|---|---|---|
| 1 | **Defaults copy today; change only where today is wrong** | Wrong means: wrong money, billing stops or continues by accident, legal or compliance risk, or behaviour contradicting its own label. Each change is named with its reason. Keeps migration unsurprising |
| 2 | **Merchants configure business choices, never correctness** | The correct part is fixed (an order outside every shipping tier never ships free by accident); the business part is a setting with a default |
| 3 | **Nothing silent** | Hold or refuse with a reason; bypassing a check is a separate, recorded permission |
| 4 | **The past is fixed; changes apply forward** | Settings are versioned; existing subscribers stay on the version they bought unless moved deliberately, with any notice the law requires |
| 5 | **Billing owns money and obligations; channels belong elsewhere** | Storefront, marketing, referrals and non-payment integrations live in sibling products |
| 6 | **"Same customer" or "same card" means a verified key** | A card fingerprint from the payment provider, a checkout key, a signed-in identity; never a guess from matching fields |
| 7 | **Carry only what is in use** | Measured, or confirmed by the merchant; unused features are not rebuilt |
| 8 | **No setting's meaning depends on another setting** | Links between answers are facts the engine derives. No feature finds money by step number, charge number or flag |
| 9 | **Work follows change** | Every process does work in proportion to what changed, never to data size or clock ticks; its requirements include the test "if nothing changed, nothing runs" |

**How principles 1 and 7 combine:** principle 7 decides *what* is carried (used in the last 90 days, measured, or confirmed in writing by the merchant at migration; undocumented behaviour with no measured use is dropped); principle 1 sets the defaults of what is carried.

**Principle 8 is checked mechanically:** a test over the settings schema fails the build when one setting's validation or meaning branches on another setting's value, except for a short allow-list with a written reason for each entry.

Plus the original design goals: one API for every client (screens, storefront, integrations, developers, AI); checkout does only what must happen before the shopper sees "approved"; no cost that grows with the number of merchants or years of history on the request path; serverless and pay-for-use where reasonable; Vrio is the billing engine (commodity services such as tax rates, address checks and message delivery are rented behind replaceable interfaces).

---

## 5. Target design

### 5.1 Three building blocks

| Block | What it is | Examples |
|---|---|---|
| **Actions** | The verbs each part offers; idempotent; each records who, when, why and raises one event | Payments: authorise, capture, charge, void, refund. Fulfilment: release. Notices: send. Agreements: advance, pause, skip, swap, end |
| **Rules** | Decide at the moment an action runs; versioned data, not code; can be previewed (dry run) over real history | Is this decline retryable? Which merchant account? What amount and discounts? Is this customer eligible? |
| **Automations** | *Trigger* (a time, an event such as "shipment shipped", or a person) + optional *condition* + *deadline* and what happens if it is missed + *action*. Belong to a subject (a charge, subscription or shipment); re-check their condition when they fire | "Capture when the shipment ships, deadline before the hold expires, else re-authorise"; "retry in 3 days"; "send the renewal reminder 3 days before the charge; if missed, send late until the charge runs"; "end the plan when the paid period runs out" |

A retry is an automation (when) consulting the payment rules (whether, where, how much) and calling the charge action (do). A cascade to another merchant account inside the same checkout is not an automation: nothing waits, so it stays inside the payment attempt.

**Replaces:** capture by date, capture on shipment (five merchants only), staff capture, authorise-ahead for trials, event-started schedules, "days before charge" notices, bill-after-delivery, four retry systems, fulfilment release, and lock-flag batch jobs.

**Delivery guarantee:** timers and events are delivered at least once (no cloud scheduler guarantees exactly once), so every handler is idempotent and refuses to repeat work it has already done.

### 5.2 Offers: merchants configure plans, not mechanics

The offer is the single place where billing, shipping and messaging are linked. The setup asks the merchant's questions with defaults, for example *"14-day free trial, then $59 a month, ships monthly, standard retries"*, and compiles the answers into actions, rules and automations. Building blocks are never required setup.

- **Phases and cycles.** An offer is a versioned sequence of *phases* (introductory, main, final…). A *cycle* is one billing cycle numbered from signup, as Shopify, Chargebee and Recurly use the word; every attempt, payment, shipment and notice belongs to the cycle that caused it, and each cycle keeps its outcome (charged, declined, skipped, paused). Each programme states whether what ships follows the cycle (*edition*: cycle 3's box is cycle 3's box) or the customer's progress (*sequence*: skip, and the next box is still the one you missed).
- **"Trial" is a preset**, not an engine concept: it creates an introductory phase with its own price, length and collection policy, labelled "trial" so the required disclosure, pre-conversion reminder and trial reporting follow.
- **Collection policy per phase:** charge now, or secure funds ahead of a charge, stating what happens when a card hold would expire before the charge date.
- **Grandfathering:** existing subscribers stay on their version by default; the merchant may move them at the next phase or now, with the notice the law requires.
- **Customer changes:** each phase states whether customers may change its frequency; skip, swap, pause and cancel (now or at the end of the paid period) are offered according to the merchant's self-service choices.
- **A 12-month preview** of every charge, shipment and notice, including decline and skip paths, before publishing.
- **Custom logic** (through the API, an AI operator or an advanced view) uses the same small expression language for rules (CEL is the candidate), with a preview before switching on, versions, a permission to change it, and limits so one merchant's logic cannot slow checkout. No arbitrary merchant code.
- **Plan changes mid-cycle:** apply from the next cycle by default; "apply now" charges the prorated difference; a downgrade made now becomes credit, not a cash refund.
- **Currencies:** each price is set per currency by the merchant; renewals charge the subscription's currency at its version's price. No live exchange-rate conversion on renewals.
- **Agreement states:** the full state and transition table (including past due, in dunning, awaiting stock, cancel at period end, paused, disputed) is a requirement in its own right, written before Phase 1; parity tests and AI validation both use it.
- **Cancel, pause or skip racing a retry:** the charge action re-checks the agreement's state and version in the same transaction as the charge, so a retry can never charge a customer who has just cancelled.

### 5.3 Every delivery traces to what paid for it

Every shipment line records what it fulfils; every amount owed is an invoice line recording the deliveries it pays for; every payment is allocated to invoice lines. The engine writes these links when it creates the charge and releases the shipment, and the database refuses a broken chain.

Consequences: returns refund exactly what was paid for the returned items (by the return policy's window and percentage), whatever the plan shape (trials, two-step trials, discounted first months, prepaid bundles, recovered declines); a shipment never leaves ahead of the payment it depends on; revenue recognition and reporting read the same links. Every consumer renewal is a one-line invoice paid automatically, so business-to-business invoicing on terms is the same model, not a second one.

**Operations without breaking the chain:** a replacement for a lost or damaged parcel, or a goodwill shipment, is a $0 invoice line with a reason code (for example carrier loss, goodwill); a back-order split is two shipment lines fulfilling one invoice line. The constraint is never relaxed.

### 5.4 Billing as a caller of small functions

Billing does not grow one large decision file. It calls small functions, each answering one question, each with a timeout and a stated fallback. Each function's contract states its timeout in milliseconds, whether it may be retried (idempotent calls only), its fallback, and what is recorded when the fallback is used:

| Function | Source | Fallback |
|---|---|---|
| Get stock | The item's stock source: an rETL adapter (Shopify, WooCommerce, warehouse, ERP), a stock API, Billing's basic counter, or not tracked | The out-of-stock policy (default: hold, retry daily, skip after 30 days with a notice) |
| Get merchant account | Payment routing conditions over merchant-account attributes (group, processor, acquirer, bank, category code) and the customer's history (where charged or declined); or an outside routing service | The configured route |
| Get tax | Tax service | Stated per tenant |
| Get risk | ScriptGate verdict | Checkout continues if ScriptGate is unavailable |
| Get payment method | Vault or other payment provider | Refuse with a reason |

- **Stock** is checked at quote and again at charge; a change between them follows the item's out-of-stock policy.
- **Tax:** if the tax service is unavailable at quote, the quote stays binding and is marked "tax estimated"; the difference is recorded for reconciliation, never charged to the shopper later.
- **Risk:** when ScriptGate does not answer in time, the attempt records the verdict as "unknown (fallback)", so fraud review and approval analytics separate it from scored traffic.
- **Order of money:** discounts, then tax, then gift balance and credit applied as payment. Fixed, not a setting.

### 5.5 The parts

Parts are modules with strict data ownership inside a small number of deployables, not network microservices, so a checkout touching five parts runs as one fast step.

| Part | Holds |
|---|---|
| Catalogue | Products, variants, bundles, prices (flat, per-unit, tiered, volume, package, usage), price lists, discount rules, shipping-rate tables, stock source per item, product content (description, images, categories) |
| Accounts | People and companies, roles (payer, recipient, ship-to, e.g. gifts), payment terms, tax status, payment tokens and card metadata (no card data), self-service access, blocking (stops new orders; staff choose which existing subscriptions stop) |
| Agreements | One-time orders, subscriptions, contracts and usage plans; an enforced state machine; current phase and cycle; their automations |
| Money | Invoices and lines, an append-only ledger (charge, refund, void, chargeback, reversal), credits and gift balances (as payments, not discounts), allocations, disputes |
| Payments (decisions) | Eligibility, routing conditions, caps with atomic reservation, health and circuit breakers, decline classification, retry and cascade decisions, merchant-initiated flags with the original network reference on every renewal and retry, 3-D Secure policy per sales channel |
| Fulfilment release | Release policy, shipment consolidation (§6), events to rETL or the merchant's fulfilment platform |
| Notices | What the customer must be told and when (receipts, renewal reminders, consent requests, dunning), guaranteed for required notices; sending can be delegated |
| Insights | Reporting on a separate store (§8.4) |
| AI operator | §10 |

### 5.5a Disputes, pre-dispute alerts and refunds

Merchants use network alert products to stop chargebacks, mostly through partners (for example Chargeblast) that call Vrio's public API with credentials the merchant gives them. The API is therefore the partner contract: it takes each alert with an explicit resolution, is idempotent per provider case, returns an outcome the partner can pass straight to the provider, lets partners look a charge up by its network identifiers, and pushes changes as signed webhooks so partners need not poll. Partner credentials are scoped per merchant and partner, and every action is attributed. The products work differently, and the design records each as what actually happened:
- **Ethoca alerts** (Mastercard, some others) and **Verifi CDRN:** the merchant refunds through the gateway (or stops settlement) and returns an outcome (refunded or not refunded) within the window, roughly 24–72 hours. Not refunding is a legitimate choice that lets the dispute become a chargeback.
- **Verifi RDR** (Visa): the acquirer credits the cardholder automatically under rules the merchant set with Verifi. No refund is sent through the gateway, and sending one would return the money twice.

**Rules:**
1. One dispute record per network case, keyed by the provider's case ID, linking alert, inquiry, chargeback and outcome for the same charge. A second alert for the same charge (RDR and CDRN on one Visa dispute; an alert after a refund) is a duplicate with no money action.
2. Every alert, from the screen, the API or a provider connection, states its resolution: **refund now through Vrio**; **refunded outside Vrio** (an external refund with its reference, matched to the gateway refund in the payment provider's feed); **network credit** (RDR); or **not refunded** (dispute record only). A failed refund is recorded as failed.
3. Only money that moved reaches the ledger. Refundable balance = captured − refunds − external refunds − network credits − lost chargebacks. A charge with a network credit or an open chargeback refuses further refunds unless overridden by a recorded permission.
4. An alert refunds its own amount, capped at the refundable balance; refunding the whole remainder only where the merchant's alert policy says so.
5. The outcome the provider expects (refunded, not refunded, previously refunded, duplicate) is returned within its window by an automation with a deadline; a missed deadline alerts staff.
6. Every alert stops pending fulfilment for the disputed charge and stops the disputed subscription; the customer is not blocked automatically (staff decide).
7. An open dispute holds the disputed allocation and stops the charge's retries; a won dispute releases it; a lost one writes a reversal entry.
8. The merchant's alert policy (refund automatically or review first; rules by amount and card brand) is configuration. Reporting separates alerts deflected by RDR, alerts refunded, alerts not refunded and chargebacks, by network and merchant account, with alert fees; RDR-resolved disputes do not count toward the chargeback ratio that feeds routing health.

The review of the old system found that alerts arriving through alert connections do not stop the disputed charge's pending shipment (confirmed on a running copy, 2026-12-08). Its single "refund yes/no" flag records "no" as a refund made outside Vrio, which is intended; a first reading that this was a defect was withdrawn after a run the same day. The explicit resolutions above are kept because one flag cannot say which outside route returned the money. The per-charge network identifiers partners match on are listed in §3.

### 5.6 Data rules

- **Settings** (offers, prices, rules, policies) are never edited in place; every change is a new version.
- **Living records** (accounts, agreements) change only through named actions, each recorded.
- **Facts** (invoices, attempts, ledger entries, events) are append-only; corrections are new entries.
- Every record carries its tenant; every read is filtered by tenant. Tenants share infrastructure and are isolated by design and access control.
- Money is an integer in minor units plus an ISO 4217 currency code; "not set" is never zero.
- **Hot/cold split:** the live database holds active records and recent facts; older facts move to low-cost columnar storage (Apache Iceberg on object storage), which reporting still reads.
- Estimated 40–60 record types against about 436 tables today (estimate).
- **Tenant filtering is enforced by the data-access layer** (a mandatory tenant predicate or row-level security), not by developer discipline; a Phase 0 test attempts a cross-tenant read through every repository method.
- **Erasure and append-only facts:** personal data lives only in account and contact records; facts carry IDs. Erasure anonymises the account in place and writes a tombstone event. The reporting store holds no personal-data columns.
- **The hot window** keeps active agreements, all open money (unpaid invoices, open disputes, holds) and recent facts; support and API reads of older records (a two-year-old invoice) go to a cold-read path with a stated response time, never a dead end.

### 5.7 The API

- **One public API** for screens, storefronts, integrations, developers and AI. Nothing exists only in the admin.
- **Binding quote → charge:** the quote prices the cart with every rule the charge will apply (limits, tax for the full address, stock, minimum prices, eligibility); the charge takes the quote ID and a payment token and charges exactly that amount or refuses with a named reason.
- **Idempotency keys** on every write, scoped per tenant, endpoint and key, kept at least 7 days; a repeat returns the original response, never re-executes. A repeated checkout is recognised by the caller's checkout key (a time-window match only as fallback), and a reused order is reported to the caller, never silent.
- **Binding quotes** have a stated lifetime and are single-use; if price, stock or tax inputs change between quote and charge, the charge is refused with a named reason and a new quote is needed. A quote never re-prices silently.
- **Permission-gated overrides:** naming a merchant account, supplying a tax amount or a shipping price, or overriding a pre-charge check requires a specific permission and is recorded.
- **Signed webhooks**, one versioned event per change, retried with exponential backoff for up to 3 days, then held in a dead-letter list the merchant can replay for 30 days. Each event carries a per-subject sequence number; delivery order is best-effort, so consumers discard an event older than the last one applied for that subject.
- **Test mode** identical to live, with simulated time ("advance a month to see the renewal").
- OpenAPI is the source of truth; date-based versioning.

---

## 6. At par or better: market comparison

This table lists, for each settled decision where the market was checked, today's behaviour, the target and the reference. The systematic comparison across all capabilities is in `docs/plan/18-competitor-comparison.md` (2026-12-08); its summary closes this section.

| Capability | Old system today | Target | Market reference |
|---|---|---|---|
| Stock on renewals | Unlinked counter; renewals ignore it; no back-order | Item names its stock source; renewal applies the out-of-stock policy before payment (process, part-ship, charge-and-ship-later, hold-and-retry); upcoming demand published | Recharge retries out-of-stock charges daily for up to 60 days; Ordergroove holds the item and cancels after 30 days; Yotpo checks stock before billing and lets merchants process, part-ship or skip |
| Shipment consolidation | Pulls forward shipments scheduled up to 6 hours later; never waits; can ship before the renewal is charged; one merchant has its own rule | A released shipment waits up to the merchant's window (default 6 hours) for other paid shipments to the same customer and address; identical orders flagged as likely duplicates; off when the fulfilment platform consolidates | ShipStation order consolidation; Shopify combine-orders apps |
| Cancel at end of paid period | Immediate cancel only | Both, chosen per self-service policy | Common across subscription platforms (e.g. Stripe's cancel at period end) |
| Renewal reminders | Missed reminder is never sent | Sent late until the charge runs | Auto-renewal and negative-option rules expect them |
| Merchant-initiated transactions | Flag sent on 5 gateways when a box is ticked | Every renewal and retry, with the original network reference | Card network stored-credential rules |
| Routing | Twelve pipeline steps, special cases for merchant groups and re-attempt restriction | Routing conditions over account attributes and customer history; outside router with fallback | Payment orchestration platforms route on issuer/acquirer history |
| Webhook delivery | Three tries, then dropped; signed on one connection only | Signed; backoff up to 3 days; replayable dead-letter list | Stripe retries for up to 3 days |
| Product content | On each offer, duplicated | On the catalogue product, served by API | Stripe and Chargebee hold it on the product |
| Billing cycles | "Cycle" means both an offer step and a charge counter that includes skips | Cycle = billing cycle from signup; phases are stages | Shopify, Chargebee, Recurly usage |
| Grandfathering | Every edit reaches every subscriber at the next charge | Subscribers stay on their version unless moved | Versioned prices are standard (Stripe, Chargebee) |
| Referral programmes | Built into the billing system | Dedicated referral apps; Billing issues the rewards | Referral apps (e.g. ReferralCandy, Friendbuy) exceed the old tiers and claims |
| Pre-dispute alerts (Ethoca, CDRN, RDR) | One refund yes/no flag, used by partners through the API, that cannot say which outside route returned the money; no ARN or network transaction ID on charges | Explicit resolutions mapped to each product's outcomes; RDR recorded as a network credit; duplicates answered once (§5.5a) | Ethoca's outcome API (refunded / not refunded); Verifi RDR credits through the acquirer |
| Plan changes mid-cycle | Applied at the next charge | Next cycle by default; prorated "apply now" option; downgrade credit | Stripe Billing prorates by default; subscription apps commonly apply at next charge |
| Back-order, B2B invoicing on terms, usage billing | Not available | Same money model; configuration, not a rebuild | Chargebee, Recurly, Stripe Billing, Orb, Metronome |
| AI-assisted configuration | Not available | §10 | Emerging; we expect to be ahead here |

Where Vrio is ahead today and must stay ahead: linked billing–shipping–messaging configuration on one offer, gateway routing and cascades across many merchant accounts, decline recovery services, and the payment-orchestration depth our merchants rely on.

**The systematic comparison (doc 18, 2026-12-08)** scores Recharge/Skio, Ordergroove, Chargebee, Recurly, Stripe Billing, Metronome/Orb and Sticky.io/Konnektive on 35 capabilities. Result: ahead on 6 (charge on delivery, consent before renewal, retry at a discount or on another merchant account, multi-account routing, 12-month preview; AI configuration if built), par or par once built as decided on 18, **gap on 8** (hosted portal with passwordless sign-in, multi-step cancel flows, backup payment method, account updater, model-driven retry timing, build-a-box, backup products when out of stock, merchant lifecycle flows), deferred 2 (business terms, usage billing) and dropped 1 (revenue recognition: merchants run finance in their own systems; Billing supplies the facts). JB decided the gaps on 2026-12-08 (doc 18 §3; `docs/decisions.md`): Webdra builds the portal and the cancel flows on Billing's self-service API; several payment methods with fallback are required; the account updater is Vrio Vault's; retry timing comes from a partner or a later model, not a native one; build-a-box is Phase 2; out of stock is handled by a resolution policy whose options include offering alternatives (FR-FND-016, 2026-12-08). Requirements are written; the scorecard verdicts move when those requirements are built. Decline recovery is quantified (recovery rate, cascade lift) from production data, or it is not claimed as an advantage.

---

## 7. Technology candidates (handed to Vrio's engineering framework)

The framework (serverless on AWS, strict TypeScript, Node 22, AWS SAM, shared quality and PCI/SOC 2 gates) decides. Our candidates and constraints:

| Concern | Candidate | Constraint it must meet |
|---|---|---|
| API | API Gateway + Lambda; provisioned concurrency on checkout functions only | No cold starts on checkout |
| Transactional database | One shared PostgreSQL (Aurora, provisioned or Serverless v2 chosen from measured load) or DynamoDB; decided by the Phase 0 tests. Lean: PostgreSQL, because the delivery-to-payment chain and multi-line allocations are relational invariants | Ledger integrity; atomic cap reservation; exactly-once effect of renewals; tenant isolation |
| Automations (timers) | Candidate: a coarse scheduled trigger (each minute) draining a due-work table partitioned by due time and tenant shard; per-subject scheduler entries where volumes are small; long workflows never on checkout | At-least-once delivery, idempotent handlers; no table sweeps; no per-subscription scheduler quotas |
| Events | Transactional outbox → event bus → queue per subscriber with dead-letter and replay | Ledger entry and event written together |
| Rules | Versioned rules as data; CEL for conditions; small vocabulary of rule types | Dry-run over history; bounded evaluation time per tenant |
| Analytics | Change data capture → Iceberg on S3 → semantic layer (Cube candidate) → serverless query engine (DuckDB candidate; benchmarked against alternatives) → in-browser pivot (Perspective candidate) | Reporting never touches the transactional database |
| AI | Foundation model through AWS Bedrock with tool use against the public API | No card data in prompts, tool results or logs |

**Checkout path:** validate → eligibility → route (precompiled rules, atomic counters) → payment provider call → ledger and outbox in one transaction → respond. Everything else (receipts, shipping, tax commit, reporting, integrations) runs afterwards from events. Tax, stock and risk are fetched at quote; the charge re-checks stock and runs its remaining checks in parallel, with a budget for pooled database connections and the commit. **Target:** under about 150–250 ms of Vrio's own processing at p95, plus gateway time (estimate, to be measured).

---

## 8. Cost, scale and maintenance

### 8.1 Cost rules built into the design

- Work follows change (principle 9): applied to all 63 timed processes. For example, the marketing-list sync becomes "send changes only" (segment membership is updated when a customer fact changes, never recomputed on a clock); the catalog sync becomes event-driven.
- No cost that grows with tenant count: shared database, row-level isolation, no per-tenant job fan-out or per-tenant copies.
- No cost that grows with history on the request path: hot window only; older facts in Iceberg.
- No idle capacity except checkout's provisioned concurrency.
- Logs structured, debug sampled, 30 days hot.
- **Product metrics from day one:** cost per thousand transactions, and storage growth per tenant per month. Today's floor is at least about $0.71 per thousand transactions (at the upper volume bound).
- **Cost budgets per flow are tests:** a maximum number of cloud operations per checkout, renewal, retry and report query, checked in CI; a change that doubles event fan-out per renewal fails like a latency regression.
- **Cost is attributed per tenant** (compute, events and storage), so one merchant's automations cannot hide in everyone's bill.

### 8.2 How the cost estimate will be replaced

1. A bottom-up unit-cost model: each flow (checkout, renewal, retry, refund, report query, sync) broken into cloud operations × verified rates, plus fixed baseline and third-party fees, with data growth over 36 months.
2. Load-test measurements of the checkout path and the renewal peak in Phase 0.

### 8.3 Scale

| Dimension | How the design scales |
|---|---|
| Merchants | Shared infrastructure; adding a merchant adds rows, not databases, jobs or servers |
| Subscriptions | Each subscription's automations fire only when due; no process scans all subscriptions |
| Renewal peaks | Due work is spread by its scheduled time; idempotent handlers allow parallelism and safe retries |
| History | Hot/cold split keeps the live database small; reporting reads the cold store |
| Checkout bursts | Stateless functions; atomic counters for caps; no long workflows on the path |
| Per-tenant custom logic | Bounded rule language with evaluation limits; no arbitrary code |
| Integrations | Outside the core (rETL); a slow partner cannot slow billing; every outside call has a timeout and fallback |

**To prove in Phase 0 (§12):** latency at the target under concurrent checkouts, renewal of a large due batch without double charges, cap reservation under simultaneous checkouts, tenant isolation.

**The likely first breakpoint** is not checkout but the due-work drain at a renewal peak competing with a reporting backfill; Phase 0 tests the two together. "10×" is tested three ways, because each breaks something different: 10× merchants (tenancy and configuration fan-out), 10× volume (cap counters, outbox drain), 10× history (hot/cold split, reporting).

### 8.4 Reporting

Reporting reads values stamped on each event (cycle, outcome, phase, paid cycles so far, cohort) and does not redefine why something happened. Clean reporting tables come from the new model (payment attempts, invoice lines, ledger, agreement events, fulfilment, usage, attribution keys). A semantic layer defines each metric once as versioned code. Users pivot in the browser without server round trips; only a new dimension or drill-down returns to the server. No fixed index paths. Old reports are carried only where used in the last 90 days (measured from request logs) or on request.

**Freshness:** change capture into the reporting store lags by minutes. Operational views (today's failed renewals, the dunning queue, open disputes, customer lookups) read the live database or a read replica; analytical reporting (cohorts, lifetime value, reconciliation) reads the reporting store. Every screen shows how fresh its data is.

### 8.5 Why it is cheaper to maintain

| Old system | New design |
|---|---|
| The same "when this happens" logic built for capture, schedules, notices, retries, release and batch jobs | One automation building block |
| Behaviour coded for named merchants | Every option available to every tenant as configuration; no tenant names in code |
| Settings whose meaning depends on other settings | Principle 8; links are derived facts |
| 77 revision tables and notes fields | One versioned settings model and an append-only event log |
| Retry logic in four places | One retry automation consulting one set of payment rules |
| Integrations inside the billing code (115 libraries) | Payments in Vrio Payments; everything else as rETL adapters against one event contract |
| Behaviour known only by reading code | Requirements with acceptance criteria, each traced to the old behaviour it replaces; automated coverage checks |

Every test that guards correctness carries a deliberately broken version of the code (a mutant) that it must catch; a suite that cannot kill its mutant does not count as passing.

**Configuration is still a surface to support.** Moving behaviour into versioned rules and automations needs tooling before maintenance is called cheaper: search and audit across all tenants' configuration, bulk migration for rule changes, and a blast-radius view (which merchants and subscribers a rule touches). **The new on-call surface** is the outbox dead-letter list, due-work lag, reporting-store lag and payment-provider errors; each has an alert and a runbook in Phase 1. Pricing, proration and allocation are also tested with property-based tests over generated combinations, not only examples.

---

## 9. Security and compliance by design

- **No card data, ever**, in code, tests, logs, prompts or fixtures; Billing holds tokens only. Card handling stays in the PCI-scoped vault.
- Tenant on every record and every read; isolation tested in Phase 0.
- No infrastructure identifiers in code; all from deployment parameters.
- Every money-moving action is permission-checked; overrides are separate, recorded permissions.
- Customer links in notices are signed.
- Required notices (renewal reminders, trial disclosures, consent before a renewal where the plan or law requires it) are guaranteed and recorded, including the terms version accepted per order.
- **Compliance basis:** the FTC's 2024 "click to cancel" amendments to the Negative Option Rule were vacated by the US Court of Appeals for the Eighth Circuit on 8 July 2025. The requirements therefore follow the federal Restore Online Shoppers' Confidence Act and the strictest state automatic-renewal laws: an immutable consent record (time, session details, and a hash of the exact disclosure shown), and online cancellation wherever signup was online, as easy as signup.
- Privacy erasure as a recorded action that anonymises personal data and keeps the financial records the law requires.
- The old system's security findings (12 reported to Vrio's security team, 2 newer ones provisional) are being checked so that each has a matching rule (not yet verified finding by finding).

---

## 10. AI-assisted configuration: "I want to sell X; set it up for me"

### 10.1 The principle

The AI is an **operator, not a back door.** It uses the same typed, versioned, permission-checked API as the admin screens, acts as the signed-in user with no extra rights, and never writes to storage directly.

**Design rule for every capability:** a capability that cannot be expressed as validated data plus API actions, with a preview, is not AI-ready, and therefore not finished. This is why §5.2's "plans, not mechanics" matters: the merchant's answers are a structured plan, and the AI drafts the same structure the screens do.

### 10.2 The pipeline for every change

```
Intent ("I want to sell a monthly coffee subscription with a 14-day trial")
  → Clarify     ask what is ambiguous; never guess on money, consent or tax
  → Draft       a structured change set: products, prices, offer plan, policies, notices
  → Validate    schemas, state machine, permissions, compliance rules
  → Preview     12-month simulation for a sample customer (charges, shipments, notices,
                decline and skip paths); for changes to live offers: who is affected,
                next-invoice changes, revenue range, routing backtest on history
  → Approve     a person; or auto-approve below a tenant-set impact threshold
  → Apply       new versions through idempotent API actions, one event each
  → Audit/undo  the change set is recorded; versions can be rolled back
```

### 10.3 Worked example

> *"I want to sell my Ethiopia single-origin coffee, 12 oz bags, as a monthly subscription for $24, with a 14-day trial for $4.95 shipping. Ship from my Shopify stock."*

1. **Clarify:** whole bean or ground (variants)? Can customers change the frequency or skip? Which countries? Cancel immediately or at period end in self-service? Trial converts automatically, so the trial disclosure and pre-conversion reminder are required: confirm the reminder timing (default 3 days before).
2. **Draft:** product with variants and content; stock source = the Shopify adapter; price $24/month; offer plan = trial phase (14 days, $0 + $4.95 shipping, labelled "trial") → main phase (monthly, $24, frequency changeable, skippable); default retry and out-of-stock policies; shipping rates for the chosen countries; notices (receipt, shipping, trial reminder, renewal reminder); consent and terms recording at checkout.
3. **Validate:** e.g. refuses if a selling country has no shipping rate (an order would otherwise ship free), or if a required disclosure is missing.
4. **Preview:** a sample customer's first 12 months, including "declines on cycle 2, recovered on retry", "skips cycle 4", "out of stock on cycle 6".
5. **Approve and apply:** the merchant approves; the offer is published as version 1.

Later intents of the same kind: *"Give subscribers who have stayed 6 months a free bag"* (draft a rule + automation; preview who qualifies); *"Raise the price to $26 for new customers only"* (new version; existing subscribers stay); *"Why did approvals drop on Tuesday?"* (semantic-layer query, not free SQL); *"Retry declines on a different acquirer"* (routing condition, backtested on history first).

### 10.4 Guardrails

- Same API and permissions as the user; no extra rights.
- Clarifies rather than guesses on money, consent, tax and anything irreversible.
- Every change previewed before it applies; consent-affecting changes to existing subscribers (adding a recurring charge, raising a price) require the customer consent path, not just merchant approval.
- No card data reaches prompts, tool results or logs.
- **An evaluation suite per capability:** expected change sets for representative requests, plus known-bad requests that must be refused or clarified; runs on every model or prompt change.
- Fine-tuning deferred until evaluations show a gap that tools and grounding cannot close.
- **Auto-approval** (below a tenant-set threshold) never applies to pricing, routing, subscriber terms or disclosures; those always need a person.
- **Generated rules are bounded** in size and nesting depth, and the evaluation suite includes prompt-injection cases (instructions hidden in imported product titles, customer notes or documents).

### 10.5 How AI is woven into the build (not bolted on)

| Phase | AI readiness delivered |
|---|---|
| Foundation | Every capability as schema-validated data + API actions; the preview (dry run) engine; versioning and undo. This is most of the AI work, and it is needed anyway |
| Subscriptions and payments | 12-month preview for offers; routing and retry backtests on history |
| AI operator v1 | Drafting offers, products and pricing from intent; approve and apply; evaluation suite |
| AI operator v2 | Changes to live offers with impact preview; customer-service actions; natural-language analytics; anomaly alerts with suggested fixes |

---

## 11. Migration and proof of parity

- **Parity requirement:** every acceptance scenario runs on old and new before any merchant moves; results match, or each difference is justified as a defect fix or an intended change recorded in the decision log. Vrio's engineering framework tests new code against its own specification but does not yet compare against a legacy system; this harness has to be built.
- **Quiet import:** history (from the old system or another platform) is written without side effects: no charges, emails or webhooks. Network transaction references carry over so merchant-initiated renewals keep working.
- **Per-merchant confirmations at migration:** discount codes that worked on any offer (where each is valid); shipping profiles with gaps (a fallback rate); merchant-specific rules kept as standard options switched on; partner enrolments in use; "item of the month" fulfilment rules in use.
- **Per merchant:** a shadow run of one full billing cycle (the new system computes, the old one executes, every difference reviewed), matching on money (amounts, allocations, invoice lines), not just on counts. Then cutover.
- **In-flight records** (mid-retry, authorised but not captured, mid-pick at the warehouse) move once they settle.
- **Rollback:** the old system stays warm for one cycle after cutover; automatic halt triggers come from each merchant's measured baseline variation (decline rate, unallocated amounts), not fixed percentages.
- **Importers** for other platforms use the same import contract (one contract for subscriptions, customers and orders).

---

## 12. Delivery plan

The build follows Vrio's engineering framework. The proposed order:

| Phase | Delivers | Proven before moving on |
|---|---|---|
| **0: Decide and prove** | Tests on the candidate database and timer approach: allocate one payment across invoices; advance a renewal exactly once despite duplicate or concurrent triggers; reserve against a merchant cap under simultaneous checkouts; ledger entry and event written together; no double charge across restarts; no data leak between tenants; checkout latency; renewal peak during a reporting backfill; payment provider interface frozen | Each test passes with its mutant killed; p95 and concurrency figures set from the measured volume split (§2.1); zero double renewals and zero over-reserved caps; cost model at current and 3× volume within ±20%; kill criteria (§1) checked |
| **1: Foundation and checkout** | Building blocks; tenancy via Workspace; accounts; catalogue and offers (one-time and simple recurring); binding quote → charge through the payment provider; money (invoices, ledger, allocations); events and webhooks; test mode | Checkout and refund scenarios match the old system or are justified |
| **2: Subscriptions and payment policy** | Phases and cycles; renewals priced at renewal time; routing conditions, caps, health; decline classification, retries and cascades; disputes and alerts; notices; consolidation and release; self-service; 12-month preview | Renewal, decline/recovery, skip, swap, pause, cancel and dispute scenarios match on money or are justified, for at least one pilot merchant per plan shape (trial, prepaid bundle, discounted introduction) |
| **3: Insights and AI operator v1** | Reporting store, semantic layer, pivot; AI drafting for offers and pricing | Core metrics match finance's numbers; AI evaluations pass |
| **4: Migration** | Importers, parity harness, per-merchant confirmations, shadow run, cutover per merchant; staffed as its own workstream, merchants batched by plan shape, confirmation packets generated | One-cycle shadow run matches on money per merchant |
| **5: Usage and event billing** | Meters, prepaid credits, usage-triggered phases | First usage customer live |
| **6: Business-to-business** | Company accounts, price lists, net terms, invoice delivery, credit holds, ship-before-pay | First wholesale merchant live |

Phases 5 and 6 should need no foundation change; that is the test that Phase 1 was built correctly.

---

## 13. Risks

| Risk | Mitigation |
|---|---|
| Cost estimate wrong (it is an estimate, possibly by a fair margin) | Bottom-up model and load tests in Phase 0 before commitment; cost per thousand transactions tracked from day one |
| Parity proof underestimated (320 behaviours, many configurations) | Scenario format shared by old and new; coverage checker that fails while any behaviour, setting or field lacks a scenario |
| Merchants depend on undocumented behaviour | Read-only analysis of production data for what is actually in use; per-merchant confirmations; one-cycle shadow run before cutover |
| Rule language becomes a programming language | Small vocabulary; evaluation limits; preview required; new rule types added deliberately |
| AI drafts a harmful change | Same permissions as the user; preview; approval; consent paths; evaluation suite with known-bad cases |
| Dependency on sibling products (Vault fingerprints and network references; rETL adapters; ScriptGate) | Each call has a timeout and fallback; Vault interface items listed and requested |
| At-least-once delivery causes duplicates | Idempotent handlers with stored outcome keys; tested in Phase 0 |
| Gateway and network behaviour drifts (decline codes, reference formats, retry eligibility) | Contract tests against the payment provider; decline-code mapping owned by the Vrio Payments team and reviewed quarterly |
| Tax, auto-renewal and stored-credential rules change by jurisdiction | Compliance rules as versioned data with effective dates; quarterly compliance review |
| The build depends on Vrio's engineering framework and its gates | Name the dependency and what ships if a gate is unavailable |
| Migration fatigue (confirmations and shadow runs for every merchant) | Batch by plan shape; generate confirmation packets; staff migration as its own workstream from Phase 1 |

---

## 14. Open items

- **Waiting on production data:** API calls by partner key (which endpoints and fields each partner uses, and how much list-query load is partner polling); which old features are actually used (a hidden "child merchant" retry, merchant-specific rules, stock reports, partner enrolments, "item of the month" rules); monthly volumes and the meaning of "transaction".
- **Waiting on the Vault team:** a fingerprint per payment method, wallets included (for "one per card" and "one per customer" limits and fraud checks); the method type (card, ACH, wallet); a network reference per stored method (renewals, retries and fallback attempts); the account updater (run sheet §3).
- **Done 2026-12-08:** the systematic competitor comparison (doc 18), with its gaps decided by JB the same day and written into the requirements; build-a-box waits for research on two or three Shopify box apps.
- **Not yet done:** the bottom-up cost model; the parity harness design; requirements written into Vrio's framework format.
- **Estimates to check:** default event timeout (14 days after the expected date), consolidation window (6 hours, today's reach), latency target. The first two are to be decided from data (missed-delivery and missed-reminder harm; the consolidation hit rate, measurable in the old system's records), not kept as defaults.
- **Defects to confirm:** the two live dispute defects in §5.5a and the other "to confirm" defects, on a running copy of the old system.
- **Owners and dates (proposed, to be confirmed by JB and Vrio):** feature-use analysis and volume split: Vrio engineering with Claude; payment provider interface: Vrio Payments team; competitor comparison and parity harness design: Claude, for review by JB; cost model: Claude with Vrio's database team; one-time build estimate and framework-format requirements: Vrio engineering.

---

## 15. Questions for auditors

1. **Cost:** is $2,500–4,700 a month plausible for this workload and design? What would you measure first? Is the comparison against Vrio's optimised baseline fair?
2. **Scale:** which part breaks first at 10× merchants or 10× volume? Is "work follows change" achievable for every process, including reporting and integrations?
3. **Building blocks:** can actions + rules + automations express every subscription and payment behaviour you have seen (including usage billing and business-to-business terms)? Where does it strain?
4. **Delivery-to-payment chain:** is requiring the database to refuse a broken link between shipment lines, invoice lines and payments too strict for real operations (partial shipments, substitutions, manual fixes)?
5. **Market parity:** which capabilities of Recharge, Chargebee, Recurly, Stripe Billing, Ordergroove or Skio are missing here, and which matter most?
6. **Maintenance:** does the design actually reduce what an engineering team must maintain, or move it into configuration that is equally hard to support?
7. **AI configuration:** is "every capability as validated data + API actions + preview" sufficient for safe AI configuration of a system that moves money? What guardrails are missing? How would you evaluate the AI operator?
8. **Migration:** is the parity proof (same scenarios on old and new; every difference justified) sufficient and affordable? What would you add?
9. **Boundaries:** are the splits between Billing, Payments/Vault, the storefront, integrations and fraud right? What would you merge or split?
10. **What is missing?** Compliance (negative-option and auto-renewal rules, PCI boundaries, data retention, privacy), operations, disaster recovery, multi-region, or anything else.
11. **Data for the gates:** what production data (decline-code distribution, retry recovery, cap-hit rates, webhook failures, alert volumes by product) would you need to sign off Phase 2 and Phase 4?
12. **Operability:** which runbooks, alerts and dashboards must exist on day one of Phase 1?
13. **Test strategy:** are mutants, property-based tests and the parity shadow run enough for pricing, proration and allocation, or would you add more?

---

## Glossary

- **Action:** a verb a part performs (charge, capture, release, notify, advance, end); idempotent and recorded.
- **Automation:** trigger + condition + deadline + action; decides *when* something happens.
- **Rule:** decides *whether, where or how much* at the moment an action runs.
- **Offer:** the merchant's plan linking billing, shipping and notices across phases; versioned.
- **Phase:** a stage of an offer (e.g. introductory, main).
- **Cycle:** one billing cycle, numbered from signup.
- **Agreement:** a customer's deal (one-time order, subscription, contract or usage plan) with its state.
- **Invoice line / allocation:** an amount owed and the payment applied to it; the links that tie money to deliveries.
- **Binding quote:** a priced cart with every rule applied, charged later by its ID for exactly that amount.
- **Parity matrix:** every documented old behaviour with its verdict in the new design.
- **Mutant:** a deliberately broken copy of code that a correctness test must catch.
- **Vault / payment provider:** the separate, PCI-scoped service that holds card data and talks to gateways.
- **rETL:** Vrio's integration product for non-payment connections.
- **Webdra:** Vrio's storefront product.
- **ScriptGate:** Vrio's fraud and approval-optimisation product.
- **Binding quote lifetime:** how long a quote's price is honoured; quotes are single-use.
- **Cap reservation:** an atomic hold against a merchant-account cap, released on decline, void or expiry.
- **Due work:** automations whose time has come and whose handler has not yet completed.
- **Fallback verdict:** the recorded "unknown (fallback)" outcome when a small function (tax, stock, risk) timed out.
- **Network credit:** money returned to the cardholder by the card network or acquirer (Verifi RDR), not by a refund through the gateway.
- **Shadow run:** the new system computes outcomes without moving money, and its results are compared with the old system's.

---

## Appendix A. First outside review: what changed

| Review point | Result | Where |
|---|---|---|
| Split the 30M "transactions" by type | Accepted | §2.1 |
| Separate one-time build cost from running cost | Accepted; build cost needs Vrio engineering's estimate | §1, §2.2 |
| Kill criteria before Phase 1 | Accepted, changed: payback against the fixed-old-code baseline instead of a fixed $8,000/month; latency test not tied to one database | §1 |
| Like-for-like baseline; costs in and out | Accepted | §1, §2.2 |
| Hidden variable fees in the cost model | Accepted | §2.2, §8.2 |
| Engineering time in total cost of ownership | Accepted; to estimate with Vrio | §2.2 |
| Defect → requirement → scenario → test chain; disposition of "to confirm" defects | Accepted | §2.4 |
| Security finding → requirement → test, signed off | Accepted | §2.4 |
| Freeze the payment provider interface in Phase 0 | Accepted | §3, §12 |
| Owner of checkout errors | Accepted: Billing owns the error contract, the storefront its display | §3 |
| rETL as a choke point | Accepted: per-subscriber queues; rETL's guarantees belong to its product | §3 |
| Principle 1 vs principle 7 | Corrected: they do not conflict (7 decides what is carried, 1 its defaults); the tie-breaker is adopted to make it explicit | §4 |
| Mechanical test for principle 8 | Accepted | §4 |
| Proration, cancellation races, currency | Accepted as gaps; decided (next cycle by default; re-check in the charge transaction; price per currency) | §5.2 |
| $0 compensating lines for replacements | Accepted; back-order splits need no $0 line | §5.3 |
| Contract per small function; stock timing; risk fallback; tax fallback | Accepted; tax fallback decided (quote stays binding, difference reconciled) | §5.4 |
| Agreement state table | Accepted as a pre-Phase 1 requirement | §5.2 |
| Dispute and chargeback flow; credit order | Accepted; extended with Ethoca, CDRN and RDR at the owner's request | §5.4, §5.5a |
| Tenant filter enforcement; erasure vs append-only; hot/cold boundary | Accepted; decided | §5.6 |
| Idempotency scope, quote lifetime, webhook ordering | Accepted | §5.7 |
| Systematic market comparison; quantify decline recovery | Accepted; comparison done (doc 18); decline recovery still to quantify from production data | §6, §14 |
| PostgreSQL over DynamoDB | Recorded as the lean; Phase 0 decides | §7 |
| Hybrid timers | Accepted as the candidate | §7 |
| Latency budget detail | Accepted | §7 |
| Cost budgets in CI; per-tenant attribution | Accepted | §8.1 |
| First breakpoint; three meanings of 10× | Accepted | §8.3 |
| Operational vs analytical freshness | Accepted | §8.4 |
| Configuration tooling; on-call surface | Accepted | §8.5 |
| Consent record with disclosure hash; cancellation parity | Accepted, corrected basis: the FTC "click to cancel" rule was vacated on 2025-07-08; requirements follow ROSCA and state auto-renewal laws | §9 |
| AI auto-approval limits; bounded rules; prompt injection | Accepted | §10.4 |
| In-flight records at cutover | Accepted | §11 |
| Rollback thresholds (0.5% declines, 0.01% discrepancies) | Changed: thresholds from each merchant's measured baseline; old system kept warm for one cycle | §11 |
| Quantified phase gates; parity on money; shadow run | Accepted; the shadow run replaces the 30-day simulation | §11, §12 |
| New risks | Accepted; decline-code mapping owned by the Vrio Payments team, not one person (key-person risk) | §13 |
| Owners and dates; decide window and timeout from data | Accepted; owners proposed | §14 |
| Property-based testing | Adopted, not only asked | §8.5, §15 |
| Questions 11–13; glossary terms | Accepted | §15, Glossary |
