# Vrio Rebuild — Proposed Approach

> **Superseded 2026-12-08.** The current target design is `docs/plan/17-rebuild-plan-for-audit.md` (version 2, reviewed outside), with its requirements in `docs/requirements/foundations.md` and the domain documents. This document is kept as the 2026-12-02 record; where it differs, doc 17 and `docs/decisions.md` win.

**Status:** proposal for review · **Date:** 2026-12-02 · **Owner:** JB (product owner, not a developer by background)
**Purpose of this document:** a self-contained description of how we propose to rebuild Vrio, so that other reviewers (people or AI models) can critique it without having seen the underlying analysis. Section 14 lists the questions we most want answered.

---

## 1. Context

### 1.1 What Vrio is today

Vrio (codebase name "Sublytics") is a multi-tenant subscription commerce and billing CRM used by direct-to-consumer merchants. It takes orders, charges cards through many payment gateways, runs recurring subscriptions, retries declines, schedules shipments, sends customer messages, syncs with third-party systems and provides reporting.

It is a PHP 8.3 / CodeIgniter 3 monolith on MySQL (Aurora), deployed to EC2, roughly a decade old. A line-by-line review of the code (December 2026) measured:

| Measure | Value |
|---|---|
| Application code | ~578,000 lines of PHP |
| Database tables | ~436 (217 in the 2019 base schema + ~219 added by 685 migrations) |
| Copied "revision" (history) tables | 77 |
| Scheduled batch jobs | 43, each with its own timer and lock flag |
| Third-party connector classes | 115 (~147,000 lines) |
| Payment gateway adapters | 65 (~50,000 lines) |
| Core billing library | one 14,000-line file |
| Report field definitions | one 75,000-line file |
| Monthly infrastructure cost | ~$21.3K (AWS $16.8K, of which the database is $10.9K / 65%; plus ~$4.5K Firebolt analytics) |
| Volume | at most ~30M "transactions" per month (unit to be confirmed) |

### 1.2 What the review found (the reasons to rebuild)

- **The same three capabilities were built over and over.** Every feature built its own way to *remember what happened* (77 revision tables, overwritten notes fields), its own way to *decide what to do* (rules hard-coded, including tenant names written into the code, four separate retry systems), and its own way to *do things on time* (43 batch jobs with unsafe locks). That repetition is the sprawl.
- **Scheduling scans everything, constantly.** Future charges are stored as pre-created rows; batch jobs sweep every tenant's tables on a timer whether or not anything is due. Locks are check-then-set, so a crash silently stops a job for a tenant and overlapping runs could charge someone twice.
- **One table holds all money movement.** Scheduled future charges, every attempt, refunds, voids, chargebacks and authorizations share one 85+ column table, distinguished by type codes and placeholder dates.
- **Prices are fixed a cycle ahead.** The next charge is created and priced the moment the previous one succeeds; offer changes reach existing subscribers one cycle late, with no way to keep them on their old price.
- **Payment routing is chosen when a charge is scheduled, not when it runs.** Caps and round-robin are computed by searching transaction history with no reservation, so simultaneous checkouts overshoot caps.
- **Card data lives in the CRM.** It decrypts the card number on every charge, putting the whole system in PCI scope.
- **Reporting copies the entire database every run** to an analytics engine (Firebolt), and most reports still run on the production database. Metrics are raw SQL fragments stored in table rows.
- **Plaintext credentials** were found for processor portal passwords and connector API keys (reported to the security team).
- **A partner product measured the API's defects** (Webdra's provider contract — see 1.3): the price preview skips the checks the charge applies; tax is quoted without the full address; once-per-customer discount codes are refused only at the charge, returned as "success" with an empty order; unset prices are reported as "0.00"; deleting a plan cycle silently renumbers existing subscribers' terms; gift-card balances cannot pay renewals.

### 1.3 The products around Vrio (they stay separate)

Vrio is one product in a suite. **Nothing moves between products in this rebuild**; Vrio must fit cleanly beside them.

| Product | What it does | How Vrio relates |
|---|---|---|
| **Payments Vault** | Holds card data, issues tokens, connects to payment gateways (one config-driven engine for all gateways) | Vrio never touches card data. Vrio tells the vault: charge this token, on this merchant account, this amount, with this idempotency key |
| **Vrio Workspace** | Shared web app shell, sign-in for merchant staff, the registry of organizations, sub-organizations and users | Vrio's admin screens run inside it; its organization IDs are Vrio's tenant keys |
| **Webdra** (formerly CommerceCloud) | Storefront, pages, funnels, checkout front end, experiments, AI-agent shopping | Vrio's first API client. Vrio's previous storefront attempt failed; storefront is not Vrio's job |
| **ScriptGate** | One script tag + API: sessions, consent, events, bot/agent scoring, fraud signals, delivery to ad networks | Supplies a risk verdict at checkout; consumes Vrio's commerce events (purchase, refund, renewal, dispute) |
| **rETL.ai** (planned) | Non-PCI third-party integrations — "a built Zapier" (ShipStation, marketing, helpdesk, accounting…) | Subscribes to Vrio's events and calls Vrio's API. Vrio no longer maintains those connectors |

---

## 2. Goals and principles

**Goal:** make Vrio the best billing platform available — API-first, configurable without limits, AI-powered — at a fraction of today's cost and maintenance, with ultra-low checkout latency.

Principles that every design decision is checked against:

1. **A thing happens → the merchant's rules decide → outcomes follow.** Billing, shipping, messaging, retries and collections are all expressions of this one idea.
2. **Build the foundation once, open markets in phases.** Delivery can start with today's market (consumer subscriptions), but nothing in the foundation may assume one market (e.g. "always card on file", "always pay before ship"). Event/usage-based billing and B2B (invoice, ship, pay on terms) must be configuration, not a rebuild.
3. **AI-first.** Operators describe what they want; the system drafts it, previews the impact, and applies it after approval. The AI uses the same API as everyone else and can do nothing a permitted person couldn't.
4. **One API for every client.** Admin screens, Webdra, rETL, merchant developers and the AI use the same public API. Nothing exists only in the admin.
5. **Serverless where reasonable; low maintenance; pay for use, not idle capacity.**
6. **Checkout is sacred.** Only what must happen before the shopper sees "approved" happens in the request; everything else happens afterwards.
7. **No cost that grows with the number of tenants or the years of history on the request path.**
8. **Vrio is the billing engine. We do not buy one.** Commodity services (tax calculation, exchange rates, address validation, email/SMS delivery) are rented behind replaceable interfaces.

---

## 3. What Vrio is — and is not

**Vrio is the money engine:**
commercial terms (offers, products as sold, prices, rules) · binding quotes and checkout API · customer deals (one-time, subscription, contract, usage) · invoices, ledger, credits, payments · payment orchestration over the vault (including delegated AI-agent payments) · collections (card retries and invoice-on-terms) · fulfillment release (when to ship, announced as events) · required customer notices · merchant analytics · events and webhooks · AI operator · the billing admin screens (inside Workspace).

**Vrio is not:**
a storefront (Webdra) · an attribution, pixel or ad-network tool (ScriptGate; Vrio only carries attribution keys) · a fraud scorer (ScriptGate supplies a verdict) · a connector platform for non-payment integrations (rETL) · an identity system for merchant staff (Workspace) · a card store or gateway (Vault).

**Integrations Vrio keeps:** only those on the synchronous money path (tax quote/commit, address validation at quote, risk verdict, routing advisors, recovery/dunning services), plus importers that migrate merchants from other platforms (Konnektive, Sticky, Recharge, Recurly…), because those write Vrio's core records.

---

## 4. The proposed shape — three layers

```
            One public API + signed webhooks
   (Workspace screens · Webdra · rETL · developers · AI operator)
─────────────────────────────────────────────────────────────────
 LAYER 1  What merchants set up
          Offers (the blueprint) · catalog · prices · rules · policies
─────────────────────────────────────────────────────────────────
 LAYER 2  What happens for each customer
          Accounts · Agreements · Money · Payments · Fulfillment release
          · Notices · Insights (reporting) · AI operator
─────────────────────────────────────────────────────────────────
 LAYER 3  The engine (shared by everything above)
          Remembers (logbook) · Follows rules · Keeps time
          + Approvals · Quiet import
```

### 4.1 Layer 3 — the engine

Built once, used by every feature:

| Job | What it means | Replaces |
|---|---|---|
| **Remembers** | A permanent, ordered record of everything that happened ("customer subscribed", "charge declined", "price changed by Sarah"); also the source for events, webhooks and reporting | 77 revision tables, notes fields, four separate outbound event mechanisms |
| **Follows rules** | Merchants' business rules stored as versioned, validated data (not code): eligibility, routing, retry and collection schedules, discounts, triggers. Supports **dry-run simulation** over a population or history | Hard-coded rules, tenant-specific branches, four retry systems |
| **Keeps time** | Durable timers and workflows: "do this when that happens" or "do this at a time", surviving crashes. Fires only when something is due. **Delivery is at-least-once**: no AWS scheduler guarantees a single delivery, so every handler is idempotent and refuses to repeat work it has already done (corrected 2026-12-02 after review) | 43 batch jobs, table sweeps, unsafe lock flags |
| **Approvals** | One mechanism for anything needing sign-off: refunds over a staff limit, AI-drafted changes, high-impact settings | Ad hoc refund "requests" |
| **Quiet import** | Writes history (e.g. from the old Vrio or another platform) without side effects — no charges, emails or webhooks | Nothing (imports today run live logic) |

### 4.2 Layer 1 — the Offer (the blueprint merchants configure)

The Offer remains the **single place** a merchant (or developer, or AI) configures how billing, shipping and messaging link together. Under the hood Vrio compiles it into a billing plan, a fulfillment schedule, a notice schedule and rules, run by separate parts — but merchants never configure those separately.

An Offer is a versioned sequence of **steps**. Each step has five groups:

| Group | Contents |
|---|---|
| **Charge** | Price and pricing model (flat, per-unit, tiered, volume, package, usage/metered), shipping price, trial, discounts with explicit caps and stacking, minimum price, consent required, authorize-ahead / capture-later |
| **Deliver** | Exactly what ships (product, variant, bundle, digital, gift card, reward, nothing), delay, prepaid multi-shipment, shipping cadence independent of billing cadence, return policy |
| **Notify** | Any notice on any event with timing ("3 days before charge", "on delivery", "after second decline") |
| **Advance** | What starts the next step: time, delivery, usage, approval or an external event, plus offset and hour; loop from step K; final step |
| **Behaviors** | Skippable, swaps, upsells (at checkout, post-purchase, recurring), gifting, expiration, one-per-customer, rewards, branching ("if skipped twice → offer half-price step") |

Offer-level references: dunning/collection policy, optional routing policy override, retention ("save") offers.

**What the Offer gains over today:**
- Named, versioned steps (no renumbering of existing subscribers).
- Branching.
- Billing and shipping cadences decoupled.
- Every trigger type, including the existing but hidden "bill N days after delivery".
- A **12-month customer preview** before publishing (every charge, shipment and notice, including decline and skip paths).
- A choice on publish: existing subscribers stay on the old version, move at next renewal, or move now.
- The full blueprint can be sent inline in one API call or referenced by the developer's own key.

**Deliberately not carried over from today's offer:** storefront page content, per-offer routing baked in (replaced by references to payment policies), fixed notification slots.

### 4.3 Layer 2 — the parts

Each part **owns its own data**; others reach it only through its interface and events. Parts are **modules of one deployable core, not separate network services**, so a checkout touching five parts runs as one fast step (see §7).

| Part | Plain description | Key contents |
|---|---|---|
| **Catalog** | What you sell and for how much | Products/SKUs/variants, bundles, prices (all models), price lists (wholesale, contract), adjustment (discount) rules, Offers |
| **Accounts** | Who buys | Person or company; contacts; **party roles** (payer, recipient, ship-to — e.g. gifts); payment terms (pay now, net 15/30/60); credit limit/hold; tax status; vault payment tokens and card metadata (BIN, brand, funding, issuer country, last 4, expiry); **shopper access** for a self-service portal |
| **Agreements** | The deal | One concept for one-time orders, subscriptions, B2B contracts and usage; current state (enforced state machine: trialing, active, past due, paused, cancelled, completed); next date; current step; triggers |
| **Money** | What's owed and paid | Invoices and lines (every amount owed is an invoice — a consumer renewal is a one-line invoice paid automatically), immutable ledger entries (charge, refund, void, chargeback, reversal), credits and gift balances (treated as payments, not discounts), payment allocation across invoices, disputes with outcomes, authorized-not-captured state |
| **Payments** | Getting the money in | Eligibility checks, merchant-account routing (filters, caps with atomic reservation, health/circuit breakers), calling the vault, decline classification, retry/cascade decisions, collection for invoices on terms (reminders, late fees, credit hold). Same engine, different policy |
| **Fulfillment release** | When to ship | Fulfillment orders and release policy (on payment, on approval, on schedule, manual), announced as events; rETL or the merchant's 3PL does the shipping |
| **Notices** | What the customer must be told | Decides what notice is due and when (receipts, renewal reminders required by negative-option rules, dunning, consent); guarantees required ones go out; sending/templates can be delegated |
| **Insights** | Reporting | Pivotable analytics on a separate store (§9) |
| **AI operator** | Describe → preview → approve | §10 |

Cross-cutting: **operational search** (support finds a customer by email, order number or card last 4) over live records.

### 4.4 One story through the system

A US customer subscribes to a $50/month t-shirt:
1. **Catalog** supplies the Offer's current version.
2. **Payments** checks eligibility, picks the merchant account and charges through the vault.
3. **Money** records a paid invoice; **Agreements** records an active subscription with its next date. The engine's logbook records each step.
4. The engine sets a timer for next month. **Fulfillment** announces "ready to ship" and rETL sends it to ShipStation. **Notices** queues the receipt.
5. Next month the timer fires and a new invoice is **priced then**, so price changes apply correctly according to the merchant's grandfathering choice.
6. The charge soft-declines. The rules say "try another merchant account now, then in 3 days". The engine holds the retry; nothing scans tables.
7. **Insights** shows the decline and recovery; the merchant asks the AI "why did approvals drop Tuesday?" and gets an answer from the same data.

---

## 5. How data is handled

Three kinds of data, each with one rule:

| Kind | Examples | Rule |
|---|---|---|
| **Settings** | Offers, prices, rules, policies | Never edited in place. Every change creates a new version; old versions remain and are referenced by the customers on them |
| **Living records** | Accounts, agreements | Current state changes only through named actions (pause, cancel, change plan), each recorded with who, when and why |
| **Facts** | Invoices issued, payment attempts, ledger entries, events | Append-only. Corrections are new entries |

Further rules:
- Every record carries the Workspace organization and sub-organization IDs. Tenants share infrastructure and are isolated by design and access control, not by one database per tenant.
- Money is stored as integer minor units plus ISO currency (e.g. `5000` + `USD`), matching Webdra and ScriptGate.
- "Not set" is distinct from zero everywhere, including the API.
- **Hot/cold split:** the live database holds active records and roughly the last 13–25 months of facts. Older facts move to low-cost columnar storage (Apache Iceberg on S3), which reporting still reads.
- Estimated size: ~40–60 record types (vs ~436 tables today). Estimated badly.

---

## 6. The API

**Design rules:**
1. **IDs are optional, never required.** Reference anything by Vrio ID, by the developer's own key (SKU, plan handle, external ID), or describe it inline. Inline descriptions match existing records by key; whether unknown items are auto-created is the merchant's setting.
2. **Binding quote → charge** is the checkout contract:
   - **Quote:** send the cart (described inline or by key), customer, full address, discount codes and shopper risk context. Vrio prices it with *every* rule the charge applies: per-customer limits, tax for the full address, stock, minimum prices, eligibility. It returns exact totals per shipping option, an expiry and a quote ID. Refusals are explained now, in plain words.
   - **Charge:** send the quote ID and payment token. Vrio charges exactly the quoted amount or refuses with a named reason. It never charges a different number. The response returns the order, the agreement (if recurring) and the invoice.
3. **Idempotency keys** on every write: a retried request returns the original result, never a second charge.
4. **One error format** (problem details) with specific reason codes and a human-readable sentence.
5. **Signed webhooks** for every significant event, with delivery log, retries and replay. Event shapes align with ScriptGate's existing event envelope so the suite shares one format.
6. **Date-based versioning:** existing integrations keep working as the API evolves.
7. **Test mode** identical to live, including test cards and simulated time ("advance a month to see the renewal").
8. **OpenAPI is the source of truth**; client SDKs are generated from it.

**First API surface:**
- Checkout: quotes, charges.
- Customers and deals: accounts, agreements (with actions pause, skip, swap, change, cancel, reactivate).
- Money: invoices, payments, refunds, disputes.
- Catalog: products, prices, offers, adjustment rules.
- Usage and shipping: usage events, fulfillment orders.
- Integration: webhook endpoints, events.
- Reporting: report queries.
- Operations: approvals.

**Checkout risk context:** the checkout API accepts shopper IP, browser language, device-check ID, stable device ID, login ID, and ScriptGate's verdict and flags. Vrio passes them to the vault for the authorization (the card network's pre-authorization device check needs them and today receives none).

---

## 7. Technology and architecture (AWS, serverless-first)

| Concern | Proposal |
|---|---|
| Framework | Seeded from Vrio's existing `vrio-framework-and-standards` (AWS SAM, Node 22, strict TypeScript, shared quality and PCI/SOC 2 gates, shared sign-in) as its own repository, like Payments Vault |
| Admin UI | An application inside the Vrio Workspace shell |
| API | API Gateway + Lambda. Checkout functions keep **provisioned concurrency** (no cold starts) |
| Deployment shape | **A small number of deployables.** Parts are modules with strict data ownership inside one core, not microservices, so checkout runs in one step |
| Transactional database | **Open decision (§12):** DynamoDB (framework-native; fastest; no network/connection management; scales to zero; multi-region) vs Aurora Serverless v2 Postgres (relational guarantees, flexible queries). Current lean: DynamoDB, pending a test |
| Engine: timers and workflows | **Open decision:** AWS Step Functions (Standard for long waits, never on the checkout path), EventBridge Scheduler for per-customer timers, the database itself as the workflow store, or AWS Lambda Durable Functions (newer). Chosen by volume and the test |
| Events | Transactional outbox → EventBridge → SQS queue per subscriber, with retries, dead-letter queue and replay |
| Rules engine | Versioned rules as data, evaluated by a small engine. CEL (Common Expression Language) is the leading candidate for conditions; a deliberately small vocabulary of rule types |
| Analytics store | Change data capture → Apache Iceberg on S3 → semantic layer → serverless query engine (§9) |
| AI | Foundation model via AWS Bedrock, with tool use against Vrio's API (§10) |
| Secrets | KMS / Secrets Manager; per-tenant connector credentials never readable back |
| Region | Same region as the vault (us-east-2), multi-region per framework standards |

**Checkout latency plan:**
- The synchronous path is validate → eligibility → route (precompiled rules, atomic counters) → vault call → write ledger + outbox in one transaction → respond.
- Everything else (receipts, shipping, tax commit, reporting, integrations) runs afterwards from events.
- Blocking third parties (risk, 3DS) have strict timeouts and defined fallbacks.
- **Target:** under ~150–250 ms of Vrio's own processing at p95, plus gateway time. Estimated, to be measured.

---

## 8. Cost

| | Monthly |
|---|---|
| Today (Nov 2026) | ~$21.3K (database $10.9K, EC2 and related ~$2.5K, logs, cache, encryption, licences, Firebolt ~$4.5K) |
| Target (same workload; estimated badly) | ~$2–4K — about an 80–90% reduction, mostly from the database and analytics |

Rules built into the design:
- No per-tenant databases or per-tenant batch fan-out.
- No history on the request path.
- No idle capacity except provisioned concurrency for checkout.
- No long-running workflow engine on the checkout path.
- Logs kept 30 days hot.
- **Cost per thousand transactions** and **storage growth per tenant** are tracked as product metrics.

The estimate will be replaced by a bottom-up unit-cost model once billing detail and volumes are available, then by load-test measurements.

---

## 9. Reporting and analytics (pivot)

- Reporting **never touches the transactional database**.
- Changes stream into Iceberg tables on S3 within minutes, replacing full-database copies.
- Clean reporting tables come from the new model:
  - payment attempts
  - invoice lines
  - ledger (one typed table)
  - agreement events (reliable MRR movement, churn, cohorts)
  - fulfillment
  - usage
  - attribution keys
- A **semantic layer** defines every metric once, as versioned code. It handles permissions, currency and time zones and maintains pre-aggregations for dashboards. Cube is the leading candidate.
- **Two-tier pivoting:**
  - The server returns an aggregated result (Apache Arrow) at the grain the user asked for.
  - The browser pivots it interactively in a WebAssembly engine (FINOS Perspective is the leading candidate). Users drag dimensions between rows and columns, filter and sort with no server round trip.
  - Only a new dimension or a drill-down returns to the server.
- Query engine: DuckDB on serverless compute is the leading option, with ClickHouse and Firebolt as alternatives, chosen by benchmark on the same data.
- No fixed index paths for reporting (owner's constraint).
- Exports, scheduled reports and alerts run the same semantic queries on the same engine as billing.

---

## 10. AI operator

The AI operator acts **through the same typed, permission-checked API** as everyone else. Every change follows one path:

> intent → clarify (never guess on money or consent) → draft a structured change set → validate (schemas, state machine, permissions, compliance) → simulate impact (who is affected, next-invoice changes, revenue range, routing backtest) → approve (a person, or auto-approve below a tenant-set threshold; money- or consent-affecting changes always need explicit approval) → apply as new versions → audit and undo.

**Example:** "Add my white t-shirt for $50 a month to US customers who buy monthly."
1. The AI asks whether to *offer* it (an upsell) or *add* it to existing subscriptions. Adding a recurring charge requires the customer's consent.
2. It drafts the price, eligibility rule and offer placement.
3. It shows how many subscribers are eligible and the expected impact.
4. It applies the change only after approval.

**Uses across Vrio:**
- Configure offers and pricing.
- Recommend routing and retry changes, backtested on history first.
- Customer-service actions.
- Natural-language analytics through the semantic layer.
- Anomaly alerts with suggested fixes.

**Model approach:** a strong general model with tools, grounded on the tenant's own configuration and data via the API, hosted through AWS Bedrock.
- **Fine-tuning is deferred** until evaluations show a gap tools can't close.
- **An evaluation suite per capability** (expected change sets, including known-bad cases that must be rejected) runs on every model or prompt change.
- No card data ever reaches prompts, tool results or logs.

---

## 11. Build order (proposed)

| Phase | Delivers | Proven before moving on |
|---|---|---|
| **0 — Decide and prove** | Database test (three hardest jobs: allocate one payment across invoices; advance a renewal only once despite duplicate or concurrent triggers; reserve against a merchant cap under simultaneous checkouts), checkout latency test, engine/timer choice, vault interface agreed | Measured latency and correctness, not estimates |
| **1 — Foundation and checkout** | Engine (remember, rules, time, approvals); tenancy via Workspace; Accounts; Catalog + Offer (one-time and simple recurring); binding quote → charge via vault; Money (invoices, ledger); events and webhooks; test mode; OpenAPI | Webdra can check out on it in test mode; quote always equals charge |
| **2 — Subscriptions and payments policy** | Agreements with full Offer steps; renewals priced at renewal time; routing, caps, health; decline classification and retries/cascades; Notices; self-service portal; operational search | Renewal, decline/recovery, pause/skip/cancel scenarios pass; grandfathering choices work |
| **3 — Insights and AI operator v1** | Lakehouse, semantic layer, pivot UI; AI drafting and preview for offers and pricing | Core metrics match finance's numbers; AI evaluations pass |
| **4 — Migration** | Importers (old Vrio first, then other platforms) using quiet import; network transaction IDs carried over; parallel-run comparison per merchant | A merchant's next 30 days of renewals simulated identically in old and new before cutover |
| **5 — Event and usage billing** | Delivery-, usage-, approval- and external-event triggers; meters; prepaid credits | First usage customer live (ScriptGate itself is a natural candidate) |
| **6 — B2B / wholesale** | Company accounts, price lists, net terms, invoice delivery, payment allocation, credit holds, ship-before-pay | First wholesale merchant live |

Phases 5 and 6 need **no foundation changes**. That is the test of whether Phase 1 was built correctly.

---

## 12. Open decisions

1. **Transactional database:** DynamoDB vs Aurora Serverless v2 Postgres (decided by the Phase 0 test).
2. **Engine timers/workflows:** Step Functions vs database-backed vs Lambda Durable Functions.
3. **Analytics query engine:** DuckDB vs ClickHouse vs Firebolt (benchmark).
4. **Product record ownership** with storefronts: Vrio owns SKUs and prices; sync direction for titles and variants with Webdra.
5. **Notices:** Vrio guarantees required notices; whether it also renders and sends them or hands off to a suite messaging service.
6. **Event envelope:** adopt ScriptGate's existing envelope as the suite standard.
7. **Auto-creation from inline API descriptions:** default on or off per merchant.
8. **Quote expiry:** the default window, and behavior when prices change mid-window.
9. **Multi-currency:** supported in the data from day one; when to expose it.
10. **Vault interface** items requested from the vault team: decline categories with network advice codes; stored-credential (network transaction ID) handling; card metadata on tokenize; lookup by client reference; merchant-credential write API; tenant ID mapping; outbound events; risk context pass-through.

---

## 13. Options considered and rejected

| Option | Why rejected |
|---|---|
| Re-platform the existing design onto new technology | Would reproduce the sprawl; the goal is a redesign |
| Buy a billing engine (Stripe Billing, Chargebee, Recurly, Orb, Metronome) | Vrio *is* a billing engine; buying one outsources the product. They are used only as reference designs and benchmarks |
| Keep scheduled future charges as pre-created rows swept by batch jobs | Cost grows with history; unsafe locks; prices fixed a cycle ahead |
| One database per tenant | Cost and operations grow with tenant count |
| Microservice per part | Adds network hops and failure points to checkout |
| Separate configuration screens for billing, shipping and messaging | Loses the linked configuration that makes Offers powerful |
| A separate invoicing module for B2B alongside a different consumer money model | Two money models make reporting and accounting inconsistent |
| Usage as a quantity field updated by API | No audit trail; can't re-rate; easy to double-count |
| Hard-coded discount stacking order | Every new promotion type becomes a code change |
| Reporting on the production database or a replica | Competes with checkout |
| Full-snapshot ETL to the analytics engine | Cost grows with data size; hours-stale |
| Fixed index paths for reporting | Can't serve arbitrary pivots (owner's constraint) |
| AI writing SQL against storage | Bypasses validation, permissions and audit |
| Fine-tuning a model as the default | Training/retraining cost and drift; tools + grounding usually win |
| A tokenizing proxy in front of Vrio's API for raw-card merchants | Puts the card environment in every request; the vault's tokenize API covers it |
| Long-running Step Functions on the checkout path | Latency and per-transition cost |
| Kafka as the event bus | More throughput and operations than needed |

---

## 14. Questions for reviewers

Please challenge any part of this. We particularly want views on:

1. **Structure:** is "Offer blueprint + parts + shared engine" the right decomposition for a billing platform that must later support usage-based and B2B billing? What would you split or merge?
2. **Offer model:** can the step model (charge / deliver / notify / advance / behaviors, with branching and versioning) express every subscription configuration you have seen in practice? What breaks it?
3. **Invoices for everything:** is treating every consumer renewal as a one-line, auto-paid invoice right, or does it add cost or complexity on the hot path?
4. **Agreements:** is one concept for one-time, subscription, contract and usage too general? Where does it strain?
5. **Database:** given ultra-low checkout latency, serverless preference, multi-tenancy, a strong ledger and a separate analytics store, which transactional database would you choose, and why?
6. **Engine:** which AWS approach for durable timers and workflows at roughly tens of millions of events a month, balancing cost, latency and operations?
7. **Binding quote → charge:** gaps in the contract? How should quote expiry and mid-window price changes behave?
8. **API:** is "IDs optional, describe inline, match by developer key" safe for catalog integrity? What guardrails are missing?
9. **Rules as data:** how do we keep the rule vocabulary powerful enough without it becoming an unmaintainable programming language?
10. **AI operator:** are the guardrails (same API, clarify, simulate, approve, audit, evaluations) sufficient for a system that moves money?
11. **Cost and latency:** do the targets (~$2–4K/month; <150–250 ms of Vrio processing at p95) look achievable for this design? What would you measure first?
12. **Build order:** is anything sequenced too late or too early? What would you prove in Phase 0 that we haven't listed?
13. **What's missing?** Compliance (PCI scope boundaries, negative-option rules, data retention, privacy deletion), operations, multi-region, disaster recovery, or anything else.

---

## Glossary

- **Agreement:** a customer's deal (one-time order, subscription, contract or usage plan) with its current state.
- **Binding quote:** a priced cart with every rule applied, charged later by its ID for exactly that amount.
- **Engine:** the shared foundation that remembers events, follows rules and keeps time for every feature.
- **Idempotency key:** a unique key on a request so retries never duplicate its effect.
- **Invoice:** the record of an amount owed; consumer renewals are one-line invoices paid automatically.
- **Offer:** the merchant's blueprint linking charge, delivery and messaging across steps.
- **Semantic layer:** where business metrics are defined once and compiled into queries.
- **Vault:** the separate service that holds card data and talks to gateways.
