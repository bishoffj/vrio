# Vrio Billing Rebuild — Verification Pack for the Vrio Team

**Version:** 1 (2026-12-11) · **Owner:** JB (product owner, Vrio) · **Prepared by:** Claude, working in the `vrio` repository · **For:** Vrio engineering, infrastructure, payments and security teams

**Purpose.** This document lets the Vrio team check, independently, what we found in the current billing system (SBL, the `sublytics` repository), what we propose to build, and how we will prove it works. Every claim names its evidence and how to check it. Where something is an estimate or still open, it says so.

**What we ask of you.** Verify the findings, challenge the approach, and tell us where the design, the infrastructure choices or the build process conflict with how Vrio works. Section 15 is a checklist you can work through claim by claim. Section 14 lists what we still need from you.

**What this is not.** It is not a build specification for code. The build follows Drew's engineering framework (§10). Our output is business and functional requirements, the parity proof and the evidence behind them.

**Related documents (all in the `vrio` repository):**
- `docs/plan/17-rebuild-plan-for-audit.md`: the same plan written for outside auditors (no internal names or paths). This pack supersedes it where they differ; differences are listed in Appendix E.
- `docs/requirements/*.md`: 13 requirement documents, 232 requirements.
- `docs/parity/*.md` and `*.csv`: 11 parity matrices, 321 behaviours of the old system with verdicts.
- `docs/defect-findings.md`: 89 defects in the old system.
- `docs/security-findings.md`: 14 security findings (details held with Vrio's security team; referenced here by number only).
- `docs/decisions.md`: every product decision with the options rejected and why.

---

## Contents

1. How to read and verify this pack
2. Summary and the decision asked for
3. What we reviewed, and how
4. Findings: cost, defects, security, root causes
5. What the system actually computes
6. Target applications and boundaries
7. Billing's design
8. Infrastructure
9. Cost
10. How it gets built: Drew's framework
11. Proving it works
12. How updates and changes are handled
13. The Vault interface
14. Open items
15. Verification checklist
- Appendix A. Requirements index
- Appendix B. Decision index
- Appendix C. Evidence map
- Appendix D. Glossary
- Appendix E. Differences from doc 17

---

## 1. How to read and verify this pack

### 1.1 Evidence labels

Every factual claim carries one of these labels:

| Label | Meaning | How you check it |
|---|---|---|
| **Measured** | Read from production billing, production metrics or production configuration | Re-run the read (Cost Explorer, CloudWatch, Performance Insights, resource configuration) in the account named |
| **Run** | Reproduced on a running local copy of the old system | Re-run the named script in `tools/oldsys/` against the local stack (§1.3) |
| **Read from code** | Traced in the old source, commit `0a3a5a6db` of `sublytics` | Open the cited file and line; citations are checked automatically (§1.4) |
| **Estimate** | Our judgement; may be off by a fair margin | Challenge the assumptions stated with it |
| **Decided / Proposed** | A product decision by JB (decided) or a choice not yet made (proposed) | `docs/decisions.md` |

### 1.2 Repositories and accounts

| What | Where |
|---|---|
| Old system source (read-only reference) | `sublytics` at commit `0a3a5a6db` |
| Rebuild requirements, parity, tools | `vrio` repository (this pack is `docs/plan/20-verification-pack.md`) |
| Old system production | AWS account 520103767978 (Sublytics), resources in us-east-2 |
| Vrio production (Vault and other services) | AWS account 309036586226, resources in us-east-2 and us-west-2, edge in us-east-1 |

All production reads were read-only, through the Okta-federated AWS MCP connectors with the Claude audit roles (no secrets, stored data or database queries; every call is in CloudTrail with the requesting user's Okta id). Claude made no AWS writes.

### 1.3 Running the old system locally

The old-system scripts drive a local Docker copy of SBL with the QA seed (`playwright/setup/seeds/`). From the `sublytics` clone: `./local_development.sh start -d`. Then, from `vrio/tools/oldsys/`: `python3 run_all.py <script names>`; each result is written to `vrio/_diag/oldsys/<name>.json` and a summary to `summary.md`.

Every script follows the same rules: one behaviour per script; a **control** case that must behave as expected first, or the script reports `PROBE INVALID` and draws no conclusion; it restores every setting it changes; it uses the offline test cards (approve `4111222233334444`, decline `4111222233335555`), which never reach a gateway. 63 scripts exist (`tools/oldsys/par_*.py`).

### 1.4 The checking tools

From the `vrio` repository root:

| Tool | What it checks |
|---|---|
| `python3 tools/verify_citations.py <path to sublytics>/application` | Every code citation in the parity matrices points at code that exists and says what we claim (381 citations, 0 failed at last run) |
| `python3 tools/parity_crosscheck.py <path to sublytics>/application/controllers` | Every routable controller method is placed in a parity row or listed out with a reason |
| `python3 tools/parity_coverage_<domain>.py` | Every admin form field of the domain is traced to a parity row or listed out with a reason |
| `python3 tools/parity_matrix_csv.py <domain>` | Regenerates the domain's CSV from its matrix |
| `python3 tools/requirements_coverage.py` | Every defect and every parity row is covered by at least one requirement; no "proposed" markers left (currently: none uncovered) |
| `python3 tools/review_sorting.py` | Sorts every finding into relay, Drew session, production read or done |

---

## 2. Summary and the decision asked for

**The old system.** SBL is a PHP application grown since at least 2018: one database per merchant across 7 clusters, about 436 tables (77 of them revision tables), 1,408 routable controller methods, 352 admin forms, 63 timed batch processes and 115 connection libraries, about 734,000 lines of PHP (measured, §6.3). It works, but:

- **It costs about $20,600 a month to run** (measured, November 2026), half of it the database. The cost is structural: 86% of billed database I/O is writes, mostly from two sync processes that rewrite unchanged data on a clock; renewals are 0.3% of database load (measured, §4.1).
- **Its behaviour is hard to predict.** 89 defects: 31 move the wrong money, 20 stop, continue or move billing wrongly, 23 leave a wrong record or status; 38 are confirmed on a running copy (§4.2). 14 security findings went to Vrio's security team.
- **The defects share three root causes:** settings whose meaning depends on other settings; the same "when X happens, do Y" logic built many times; behaviour coded for named merchants (§4.4).

**The proposal.** Rebuild around the outcomes the old system produces, not its code:

1. **Split SBL by what each part does** into seven applications on Drew's framework: Workspace, Webdra, ScriptGate, Billing, Vault, rETL and Reporting (§6). About 56% of today's code leaves Billing for the application that owns it (measured by folder, §6.3).
2. **Build Billing on one loop** (trigger, rules, action, record, next or end) instead of one mechanism per outcome (§5), with a stored money model: Order → Sale → Transaction, every shipment line linked to the Sale line that paid for it (§7).
3. **Run it serverless on shared infrastructure** where work follows change: nothing scans all records on a clock, and cost does not grow with the number of merchants or years of history (§8).
4. **Prove parity before any merchant moves:** every one of 321 documented behaviours has a verdict; the same scenarios run on old and new; each merchant gets a shadow run of one full billing cycle compared on money (§11).

**Expected running cost:** about $2,500–4,700 a month against $20,600 today (estimate, top-down; to be replaced by a bottom-up model and Phase 0 load tests, §9).

**The decision asked of Vrio now:** confirm that the approach, the application boundaries and the infrastructure candidates are sound enough to proceed to **Phase 0** (prove the database, timers, cap reservation, tenant isolation and checkout latency; freeze the Vault interface), and supply the inputs in §14. The go/no-go for Phase 1 is payback against the fixed-old-code baseline, with the one-time build cost Vrio engineering estimates (§9.3).

---

## 3. What we reviewed, and how

### 3.1 Scope

| Measure | Value | Label |
|---|---|---|
| Domains reviewed | 11: offers and billing; payments and routing; orders and subscriptions; catalogue; sales channels (campaigns); notices and events; integrations; fulfilment; customer; reporting; tenant settings | — |
| Database tables | about 436, including 77 revision tables | read from schema |
| Routable controller methods | 1,408, every one placed | read from code; `parity_crosscheck.py` |
| Admin forms | 352, every one placed; about 3,300 fields traced or listed out with a reason | read from code; `parity_coverage_*.py` |
| Timed batch processes | 63 | inventory of schedules and jobs |
| Connection libraries | 115 in `libraries/connection`, plus 66 gateway libraries in `libraries/gateway` | read from code |
| Lines of PHP | about 734,000 in `application/` (front-end JavaScript not counted) | measured (§6.3) |
| Old behaviours documented | 321, each with a verdict: 159 match, 105 intended change, 57 design gap | `docs/parity/*.md` |
| Code citations checked by tool | 381, 0 failed | `verify_citations.py` |
| Scenario scripts run on a local copy | 63, plus 62 of 78 pricing combinations | `tools/oldsys/` |
| Defects | 89 | `docs/defect-findings.md` |
| Security findings | 14 | `docs/security-findings.md` (held with the security team) |
| Requirements | 232 in 13 documents, each with acceptance criteria | `docs/requirements/` |
| Product decisions | 60+ with rejected options | `docs/decisions.md` |
| Competitors scored | 7 platforms on 35 capabilities | `docs/plan/18-competitor-comparison.md` |
| Production reads | the November 2026 bill, database spend by type, top writing statements, scheduler load, Vault resources | measured |

### 3.2 Method

1. **Inventory.** Generated lists of every controller method, form, field, batch job, money column, report and API endpoint (`docs/inventory/generated/*.csv`).
2. **Parity matrices.** For each domain, every behaviour the old code supports is written as given / when / then, with its code citation, the new design's result and a verdict: *match*, *intended change* (with the reason) or *design gap* (fixed in the design). Coverage tools fail while any form field, controller method or setting lacks a row.
3. **Defects.** Where the old code's result is wrong (wrong money, billing stopping or continuing by accident, a wrong record, a broken setting), it is a defect with a paste-ready draft for Vrio's team. "To confirm" defects are run on a local copy where possible; the rest wait for production data or Drew's session.
4. **Running the old system.** Where reading was not enough, a script reproduces the behaviour on the local copy with a control (§1.3).
5. **Requirements.** Each domain has business and functional requirements: business need, "the system must", today's behaviour, acceptance criteria, the reporting it enables, and which parity rows and defects it covers. A tool fails while any defect or parity row is uncovered.
6. **Decisions.** Each open choice was put to JB or decided under his principles (§7.1), recorded with the options rejected.
7. **Market check.** Each capability compared with Recharge/Skio, Ordergroove, Chargebee, Recurly, Stripe Billing, Metronome/Orb and Sticky.io/Konnektive.

**What we did not do:** run anything against production databases (the connectors refuse it by design); test real gateways (the offline cards fake gateway responses); see production usage of individual features (requested, §14).

---

## 4. Findings

### 4.1 Cost (measured, November 2026)

| USD a month | Amount | Notes |
|---|---|---|
| Database (RDS) | 10,900 | servers 56%, I/O 20%, backup 15%, storage 8%; 12 always-on database servers on 7 clusters, sized for short peaks (14-day average CPU 6–35%, peaks 64–100%) |
| Analytics engine (Firebolt, outside AWS) | ~4,500 | full copies of merchant data |
| Servers and upkeep | 3,200 | EC2 instances and EC2-other, Trend Micro agents, hardened images, ElastiCache |
| Logging, encryption keys, other | 1,900 | CloudWatch, KMS, other lines |
| **Total** | **~20,600** | matches the account's bill; excludes card vaulting, tax-service, messaging, ScriptGate and alert-provider fees |

**Why (measured):**
- **86% of billed database I/O is writes.** The top writers: a marketing-list sync that recomputes whole customer segments up to every 5 minutes and logs every customer it touches (one week: 34.0M inserts, 18.5M deletes, 17.0M re-inserts); a catalog sync that rewrites offers and their steps (about 12M updates a week), with one lookup reading about 870K rows per call. Neither does necessary work.
- **Load by statement (one week):** list totals on screens and the API 11.5%, repeated lookups 8.8%, revision writes 6.8%, offer lists 6.3%, marketing 6.2%; **renewals 0.3%**.
- **Scheduling:** a cloud scheduler calls the application once per merchant per job, about 1.12 million job page loads a day; a second, undocumented scheduler on a jump server triggers 12 jobs whose cloud schedules are disabled, through a notification channel with no retries.

**Verify:** Cost Explorer for account 520103767978, November 2026, Service = RDS grouped by usage type; RDS Performance Insights top SQL by writes for one week; EventBridge Scheduler and CloudWatch for the job invocations. (The jump-server scheduler is in the open questions to Vrio, §14.)

### 4.2 Defects (89)

| Impact | Count |
|---|---|
| Wrong money | 31 |
| Billing stops, continues or moves wrongly | 20 |
| Wrong record or status | 23 |
| Wrong date | 4 |
| Nothing visible to the customer (risk, consent, data kept too long) | 6 |
| Still to confirm | 4 |
| Withdrawn (not a defect) | 1 |

| Evidence | Count |
|---|---|
| Confirmed on a running copy | 38 |
| Read from code | 40 |
| To confirm (production, real gateways or Drew's session) | 10 |
| Withdrawn | 1 |

**Relayed to Vrio so far:** 15 (`docs/relays/2026-12-08-defects-for-vrio.md` and `-2.md`). 22 more are verified and ready; the rest wait on production data or Drew's session. Each defect in `docs/defect-findings.md` has: the old behaviour with code citations, the impact, the rebuild rule, how it was confirmed, and a paste-ready draft.

**Examples, each confirmable on the local copy:**
- **DEF-088:** bulk reactivate skips the past-expiry check single reactivate applies; it reports success and the next expiry job expires the subscription again (`par_ord_058.py`, plus a staff-screen step).
- **DEF-089 (new):** a declined renewal billed apart from another renewal on the same order has no Sale; the Sale list shows only the approved one (`par_sal_002.py`).
- **DEF-086:** a charge refunded in full with its subscription cancelled still ships its delayed shipment unless staff tick an option that is off by default.
- **DEF-074:** a stale lock makes every renewal run answer 200, do nothing and leave no activity record.

### 4.3 Security (14 findings)

Twelve were reported to Vrio's security team; two newer ones are provisional and held for JB's decision. Details are not repeated here, to keep them with the security team. Each finding will get the same chain as a defect: finding → requirement → test, signed off by the security team before any merchant moves. Numbers and status are in `docs/security-findings.md`.

### 4.4 Root causes

1. **Settings whose meaning depends on other settings.** Example: a "trial" flag with no billing effect that silently redirects refunds to the second charge and unlocks an option whose card hold expires before most trials end.
2. **One idea built many times.** "Do this when that happens" exists separately for capture, schedules, notices, four retry systems, fulfilment release and lock-flag batch jobs, each with different gaps.
3. **Behaviour coded for named merchants.** Capture on shipment works for a few hosts only; one merchant has its own shipment-grouping rule.
4. **Silent outcomes.** A blocked customer may still be charged depending on how they were blocked; a repeated checkout silently reuses an earlier order; events are dropped after three tries.
5. **Missing links between money and goods.** A shipment points only to the charge that created it, and a Sale is not stored, so returns, trials, prepaid bundles, refunds and past-due amounts need special cases or are invisible.

---

## 5. What the system actually computes

Whatever the outcome (a checkout, a renewal, a retry, a shipment, a dispute, a notice), the old system and the new one compute the same loop:

**Trigger → Rules → Action → Record → Next or end**

| Step | What it is |
|---|---|
| **Trigger** | A request (a shopper, staff, a partner, an agent), a due time, or an event |
| **Rules** | Decide whether, where and how much: eligibility, price, route, retryable or not |
| **Action** | One step that is safe to repeat: charge, capture, refund, release, notify, advance, pause, end |
| **Record** | The fact and its event, written together in one transaction |
| **Next or end** | Schedule the repeat (a retry, the next cycle) or stop at a final state |

| Outcome | Trigger | Rules decide | Action | Records | Repeats until |
|---|---|---|---|---|---|
| Checkout | Shopper submits | Eligibility, price, route, risk | Charge; cascade to another account on a soft decline | Sale, Transaction, ledger | Approved or refused |
| Renewal | Cycle comes due | Still active? Stock? Route | Charge, merchant-initiated | The cycle's Sale and Transaction | Next cycle scheduled |
| Recovery | Decline, or card updated | Retryable? Which account or method? | Retry charge | Transaction; Sale past due | Paid, or the policy ends it |
| Fulfilment | Sale paid | Release policy, stock, grouping | Release shipment | Shipment lines | Delivered |
| Disputes | Alert or chargeback | Refundable balance, alert policy | Refund or record a network credit | Ledger reversal | Won or lost |
| Notices | Event, or a date ahead | Required? Consented? | Send | Notice log | Sent, late if missed |

**Updates are triggers too.** A customer's pause or swap is a request that changes what is scheduled next. A merchant's offer edit publishes a new version that current subscribers keep unless moved. An outside update (a new card from Vault's account updater, tracking from rETL, a stock change) is an event that unblocks a waiting loop. No update edits a loop in flight: scheduled work re-checks the agreement's state and version in the same transaction as the charge, so a cancel can never race a queued retry.

**Why it matters.** The old system builds this loop separately for each outcome. The rebuild builds it once, from three building blocks (§7.2). That is where most of the maintenance and most of the defects go away.

---

## 6. Target applications and boundaries

### 6.1 The applications

All applications are built on **Drew's engineering framework** (the base layer: SAM, Node 22, strict TypeScript, shared quality, PCI and SOC 2 gates, shared sign-in). **Workspace** is the interface shell every application's screens live in.

| Application | Owns | Hands to others |
|---|---|---|
| **Framework** | Build standards, pipelines, quality and compliance gates, shared libraries | Every application is created from it |
| **Workspace** | Sign-in, organisations, roles and permissions; the interface shell | Applications trust its signed identity |
| **Webdra** | Websites and checkout pages, the customer account portal and cancel flows, experimentation | Calls Billing's public API like any client |
| **ScriptGate** | Front-end JavaScript for compliance and consent, fraud scoring, marketing attribution; agent verification | A risk verdict to Billing at checkout, with a timeout and fallback |
| **Billing** | Offers, agreements, Sales and the ledger; routing, retry and dunning decisions; fulfilment release; required notices; the event contract | Publishes every change as an event |
| **Vault** | PCI card collection and tokens, movement to gateways, account updater, decline-code standards | Executes the attempts Billing decides; Billing holds tokens only |
| **rETL** | Non-PCI connections, data movement, outbound webhooks; translation layers between partner formats and each application's contract | Delivers events to merchants and partners; feeds stock and tracking back |
| **Reporting** (name to be chosen) | Change capture from every application, metrics defined once, pivot in the browser | Never touches a live database |

### 6.2 Contracts between them

- **Billing ↔ Vault:** the payment provider interface, frozen in Phase 0 (§13). Billing decides whether, where and how much; Vault executes. Billing is provider-agnostic: Spreedly or a merchant's own vault plug in through the same interface.
- **Billing → rETL:** Billing writes each event to its outbox in the same transaction as the change; rETL reads from its own queue, delivers webhooks (signed, retried for 3 days, replayable for 30) and runs partner adapters. A slow or failing partner never blocks Billing (decided 2026-12-11).
- **rETL → Billing:** stock and tracking through adapters, translated into Billing's contract.
- **Webdra, partners, agents → Billing:** the public API: binding quote → charge, self-service actions, idempotency keys, named refusal reasons.
- **ScriptGate → Billing:** a risk verdict, recorded as "unknown (fallback)" when it does not answer in time.
- **Everything → Reporting:** change capture into Iceberg on S3; no application reads another's database.

### 6.3 How SBL breaks apart (measured)

Lines of PHP under `sublytics/application`, grouped by the folder's destination:

| Goes to | Lines | Share | What it is |
|---|---|---|---|
| Billing (stays) | ~324K | 44% | controllers 94.8K, models 71.7K, form and search definitions (`libraries/config`) 104.6K, helpers 11.5K, core libraries 41.6K |
| rETL | ~152K | 21% | 115 connection libraries 146.6K, carriers 4.3K, trackers 1.2K |
| Workspace and Webdra (screens) | ~152K | 21% | 945 view files 144.0K, sign-in 4.6K, admin 2.6K, sessions 0.4K |
| Vault | ~50K | 7% | 66 gateway libraries 49.9K |
| Reporting | ~44K | 6% | 94 report libraries 44.4K |
| Removed | ~12K | 2% | 207 merchant-specific customisation files |
| **Total** | **~734K** | | |

**Verify:** `find <dir> -name "*.php" | xargs cat | wc -l` per folder. The split is by folder, so Billing's 44% is an upper bound (some controllers and models also serve gateways, reports and connections). About 164K lines of front-end JavaScript (`assets/`, `client/`) are not counted; some of it is vendored.

**Estimate:** the rebuilt Billing at about 65–100K lines, roughly 85–90% smaller than SBL as a whole, because 436 tables become an estimated 40–60 record types, four retry systems become one, and 352 forms become schema-driven from the API. This estimate may be off by a fair margin.

---

## 7. Billing's design

### 7.1 Principles

Every decision was checked against these (60+ decisions, `docs/decisions.md`):

| # | Principle | In practice |
|---|---|---|
| 1 | Defaults copy today; change only where today is wrong | Wrong = wrong money, billing stopping or continuing by accident, legal risk, or behaviour contradicting its label |
| 2 | Merchants configure business choices, never correctness | The correct part is fixed; the business part is a setting with a default |
| 3 | Nothing silent | Hold or refuse with a reason; bypassing a check is a separate recorded permission |
| 4 | The past is fixed; changes apply forward | Settings are versioned; subscribers keep their version unless moved |
| 5 | Billing owns money and obligations; channels belong elsewhere | Storefront, marketing, referrals and integrations live in sibling applications |
| 6 | "Same customer" or "same card" means a verified key | A card fingerprint, a checkout key, a signed-in identity; never a guess |
| 7 | Carry only what is in use | Measured, or confirmed by the merchant |
| 8 | No setting's meaning depends on another setting | Checked mechanically by a test over the settings schema |
| 9 | Work follows change | Every process does work in proportion to what changed; "if nothing changed, nothing runs" is a test |

### 7.2 Three building blocks (FR-FND-001 to 003)

| Block | What it is |
|---|---|
| **Actions** | The verbs each part offers; idempotent; each records who, when and why, and raises one event |
| **Rules** | Decide at the moment an action runs; versioned data, not code; previewable over real history |
| **Automations** | Trigger + optional condition + deadline and what happens if it is missed + action; they re-check their condition when they fire |

They replace capture by date, capture on shipment, staff capture, authorise-ahead for trials, event-started schedules, "days before charge" notices, bill-after-delivery, four retry systems, fulfilment release and lock-flag batch jobs.

**Resolution policies** (FR-FND-016) sit on top: when something stops an agreement, charge or shipment (out of stock, a decline, a bank approval, a price change, an expiring card, an undeliverable shipment, a missing box selection, a cancel request), the merchant chooses ordered options with a deadline and a default, over a fixed floor no policy can loosen (network retry rules, no charge above what the customer agreed, no goods released unpaid, a direct cancel always available).

### 7.3 The data model

Vrio's own words are kept (`docs.vrio.com/docs/data-hierarchy`): **Order** is the purchase arrangement; **Order Offer** is one line of it (one item with one offer); a **Sale** is one billing occasion; a **Transaction** is a payment event within that Sale.

**What changes (decided 2026-12-11):** today the Sale is not stored; it is rebuilt on every read from charge rows. The rebuild stores it.

| Today (run, PAR-ORD-059) | Rebuild (FR-FND-017) |
|---|---|
| A Sale's id is its first attempt; its status is the latest attempt | A Sale is its own record per billing occasion |
| No balance, no due date | Lines, due date, total, paid, refunded, network-credited, under dispute, voided, written off, balance |
| A refund and a full chargeback leave it "Paid" | Every amount is an entry; the state and balance follow |
| The next unbilled cycle is listed as a Sale | A scheduled cycle is a forecast, not a Sale |
| A renewal billed apart from another on the same order has no Sale (DEF-089) | Every billing occasion has its Sale |

**Record types, grouped (full list with owners and fields: the data design document, next deliverable):**

| Area | Records | Status |
|---|---|---|
| Foundation | action record, rule, automation, resolution policy, event and outbox, settings version, tenant, change set, actor and delegation | specified (FR-FND) |
| Customer | account and contacts with roles, address, payment method (token only), consent, accepted-terms record with disclosure hash, agent mandate, risk flags, activity log, balance, gift card, rewards | specified (FR-CUS, FR-CMP, FR-ORD) |
| Catalogue | item, variant, bundle, price (flat, per unit, tiered, package), meter, stock source, box definition, discount code, quantity discount, promotion, upsell profile, tax rate, shipping rate | specified (FR-CAT) |
| Offer | offer and versions, phase, date rule, release rule, return policy, notice rule | specified (FR-OFF) |
| Order and agreement | order, order offer, agreement state, cycle, box selection, quote, checkout key | specified (FR-ORD, FR-OFF-064) |
| Money | **Sale** and Sale line (service period, in advance or in arrears), Transaction, allocation, ledger entry, refund and void, dispute and alert, prepaid credit, usage event and period total | specified (FR-FND-005, 017; FR-OFF-065, 066; FR-PAY) |
| Payments | route and routing condition, merchant account, cap reservation, account health, retry policy, 3DS policy | specified (FR-PAY) |
| Fulfilment | shipment, shipment line, routing table, shipment group, return, exceptions queue, bulk batch | specified (FR-FUL) |
| Notices, segments, reporting | template, notice log, segment and membership, metric definition, saved report, alert, export, sales channel | specified (FR-NOT, FR-SEG, FR-REP, FR-CMP) |

**The delivery-to-payment chain (FR-FND-005):** every shipment line records the Sale line it fulfils; every payment is allocated to Sale lines; the database refuses a broken link. Returns refund exactly what was paid for the returned items, whatever the plan shape; a shipment never leaves ahead of the payment it depends on, and a refunded, voided or disputed line never releases. A replacement parcel is a 0.00 Sale line with a reason.

**Money (FR-FND-006):** integer minor units with an ISO 4217 currency; unit rates finer than a minor unit for usage prices, rounded only when a line is computed; "not set" is never zero. Order of money is fixed: discounts, then tax, then gift balance and credit applied as payment.

### 7.4 Agreement states (FR-OFF-064)

| State | Meaning |
|---|---|
| **pending** | Signed up, not yet in force (first payment not settled, or a future start) |
| **active** | In force: cycles scheduled and charged; a trial is a phase label, not a state |
| **paused** | In force, no new cycles; a Sale already owed stays owed |
| **ending** | In force until a set end date (cancel at period end, or a final phase) |
| **ended** | Not in force, always with a reason: cancelled, completed, expired, did not start |

Fourteen allowed moves, each a named action with its checks and event; every other move refused with a reason. Derived, never stored: **past due** (an open Sale past its due date, *collecting* or *not collecting*), **collection stopped**, **in trial**. Confirmed 2026-12-11: archive is not a state (archived subscriptions migrate as ended); a scheduled cancel can be undone until its end date; paused cannot move to ending; did not start is final.

**Past due and the end of collection (decided 2026-12-11):**
- While a Sale is owed, the next cycle is held by default; a plan may keep billing on schedule instead.
- When collection ends unpaid, the decline policy's option applies: **cancel** (default, as today), **skip and continue** (cancel after N failed cycles in a row), **pause until the payment method is updated**, or **stay active and keep it owed**. The unpaid balance is voided on cancel, kept owed when paused or kept active, or written off by the merchant's choice. A stop by the customer's bank (Mastercard advice code 21; Visa revocation codes) always ends billing.
- A payment-method update retries every open Sale at once.

**Market reference (researched 2026-12-08):** Chargebee and Recurly keep subscriptions "active" during dunning and treat past due as a filter; Stripe uses a `past_due` status; Ordergroove cancels after three consecutive failed orders; Loop and Bold offer skip, pause or cancel at the end of retries.

### 7.5 Payments: routing, declines and retries (FR-PAY)

- **Routing** decides from a stated set of candidates in a stated order: routing conditions over merchant-account attributes (group, processor, acquirer, bank, category code) and the customer's history; caps and priorities are counters reserved atomically on every path; an outside routing service is a stated step with a fallback.
- **Decline classification (decided 2026-12-08):** common decline reasons come from the Vrio Payments team's mapping of gateway codes (hard and soft standardised there; mislabels fixed in the mapping, no merchant overrides); a fixed network floor (Visa Category 1, Mastercard MAC 03 and 21, Visa revocation codes, the retry budget); merchant stop rules on common reasons replace today's stop and kill codes.
- **One retry policy** for checkout and renewals (FR-PAY-009, 011): scheduled steps or an outside service; a hard decline on the default method starts fallback to the customer's other saved methods at once where the plan has fallback on (off by default).
- **Renewals are merchant-initiated** with the original network reference (FR-PAY-017).
- **Errors are not declines;** every attempt is idempotent; pending results end (FR-PAY-014, 015).
- **Disputes and pre-dispute alerts** (FR-PAY-034): one dispute record per network case; every alert states its resolution (refund now through Vrio, refunded outside Vrio, network credit for Visa RDR, not refunded); only money that moved reaches the ledger; partners use the public API.

### 7.6 Workflows

**Customer-initiated (checkout).** Before the shopper sees "approved" (target 150–250 ms of Vrio's own processing at p95, plus gateway time; estimate, to be measured):

1. **Quote:** price, tax, stock and risk; binding and single-use (FR-ORD-019).
2. **Decide:** eligibility rules; pick the merchant account; reserve its cap atomically.
3. **Attempt:** Vault charges the token; on a soft decline, cascade to the next account inside checkout.
4. **Record:** one transaction writes the Sale, the Transaction, the ledger entry and the outbox event.
5. **Respond:** approved, or one named reason the storefront can show.

After the response, from the outbox through EventBridge to one SQS queue per consumer, with dead-letter and replay: `sale.paid` → fulfilment release → `shipment.released` → rETL to the 3PL; receipt and tax commit; `agreement.started` → the next cycle's due row and the renewal reminder; `payment.attempted` → ScriptGate feedback and reporting; `payment.declined` → cap reservation released; webhooks to merchants through rETL.

**Merchant-initiated (renewal).**

1. **Due:** a scheduler each minute; a function takes what is due, by time and tenant shard. Nothing scans all subscriptions.
2. **Check:** re-check state and version (no cancelled charge); stock through the rETL adapter.
3. **Sale:** create the cycle's Sale, exactly once.
4. **Attempt:** Vault charges, flagged merchant-initiated with the original network reference.
5. **Outcome:** paid, or a decline classified as soft, hard or stop billing.

Outcomes: `sale.paid` (same fan-out as checkout; next cycle's due row); `sale.past_due` collecting (retry automation or fallback account; dunning notice with an update-card link); `sale.past_due` not collecting (the end-of-collection option); `payment_method.updated` (immediate retry); `shipment.held` (out of stock: hold, retry daily, skip after 30 days by default); `agreement.cancelled` or `paused` (webhooks; involuntary churn reported apart from voluntary).

### 7.7 Fulfilment (FR-FUL)

Set up once per merchant (release rules on the offer, routing table, grouping window, out-of-stock and undeliverable policies; the 3PL connection lives in rETL). The system releases paid Sale lines, posts through rETL, and takes tracking and delivery back. People work an **exceptions queue** (FR-FUL-010): held for address or stock, 3PL posting errors, refused cancels, likely duplicates, undeliverable packages, each with its reason, age, policy deadline and owner. **Bulk shipment actions** select by condition, show a preview (count, customers, refusals, money effect) and apply as a recorded, reversible batch (FR-FUL-011).

### 7.8 Usage billing (Phase 5; foundation from Phase 1)

Meters and usage prices (FR-CAT-017): per unit with rates finer than a cent, graduated tiers, volume tiers, packages, included allowances, minimum commitments. Usage events through the API or rETL, idempotent, with a grace window for late events; each period closes into Sale lines in arrears beside the next period's fee in advance (FR-OFF-065). Threshold notices and optional early billing. Prepaid credits drawn down, with automatic top-ups and a cap; reported as owed service until used (FR-OFF-066). Worked example in FR-CAT-017: 18,000 API calls on a $20 plan including 10,000 calls at 0.002 per call over = 20.00 + 16.00.

### 7.9 AI and agents

**The merchant's AI operator** acts through the same typed, permission-checked API as the screens, as the signed-in user with no extra rights. Every change it drafts is a **change set** (FR-FND-018): draft → preview (who and what is affected, money effects) → approval → applied as new versions → undo. Money, consent, pricing, routing, subscriber terms and disclosures always need a person.

**Customers' agents** (market as of December 2026: OpenAI and Stripe's Agentic Commerce Protocol, Google and Shopify's Universal Commerce Protocol, Google's AP2 mandates, Visa Intelligent Commerce and Mastercard Agent Pay with agent-bound tokens). An agent is not a customer type; it is an actor acting for a customer within a delegation:
- **Actors and delegation** (FR-FND-019): every action names its actor; a customer grants an agent a scope with limits and an expiry, revocable at any time; the API refuses outside the scope with a reason the agent can read.
- **Mandates and agent policy** (FR-CUS-015): the agent's signed mandate is stored with the order beside the consent record; the merchant decides whether agents may buy, which ones and within what limits; by default an agent starting a recurring plan needs the customer's confirmation unless the mandate covers the recurring terms, which Billing hands the agent in machine-readable form with the quote.
- **Agent-initiated transactions** (FR-PAY-036): attempts are flagged with the agent, platform, credential type and mandate; renewals are merchant-initiated with the original reference; the mandate goes into dispute evidence.
- **Protocols stay outside Billing:** rETL or Webdra translates ACP, UCP or AP2 into Billing's quote → charge contract, because those protocols are still changing.

---

## 8. Infrastructure

### 8.1 Today and the rebuild, side by side

| Area | Today (measured) | Rebuild | Why |
|---|---|---|---|
| Compute | EC2 servers, hardened images, Trend Micro agents | Lambda + API Gateway | Pay per request; no servers to patch or size for peaks |
| Database | One database per merchant: 7 clusters, 12 always-on servers (engine to confirm: RDS or Aurora MySQL) | One shared Aurora PostgreSQL cluster, row-level tenancy | Cost stops growing with merchants; only recent data kept live |
| Scheduling | A cloud scheduler calling the application per merchant per job (about 1.12M page loads a day), plus a jump-server scheduler | EventBridge Scheduler each minute + a due-work table | Runs only what is due |
| Cache | ElastiCache | None expected | Rules precompiled; quotes carry their prices |
| Events | Webhooks dropped after three tries; 115 libraries in the application | Outbox → EventBridge → SQS per consumer; rETL delivers | No lost events; a slow partner blocks no one |
| Reporting | Reports on production MySQL; full copies to Firebolt | Change capture → Iceberg on S3 → semantic layer → serverless query engine | Reports never load the live database; pay per query |
| Cards | Card keys in billing's KMS | Vault; Billing holds tokens only | Billing leaves PCI card scope |

### 8.2 Service choices and their status

| Concern | Service | Status |
|---|---|---|
| API | API Gateway + Lambda (Node 22, TypeScript, SAM); provisioned concurrency on checkout functions only | **Decided** (framework standard) |
| Transactional database | Aurora PostgreSQL, one shared cluster, row-level tenancy; Serverless v2 or provisioned chosen from measured load | **Lean**; Phase 0 decides, DynamoDB the alternative |
| Due work | EventBridge Scheduler each minute draining a due-work table partitioned by due time and tenant shard; per-subject schedules where volumes are small | **Candidate** |
| Events | Transactional outbox → EventBridge → SQS per consumer with dead-letter and replay; rETL delivers webhooks | **Decided** shape |
| Rules | CEL expressions, versioned, evaluated in-process, with evaluation limits | **Candidate** |
| Reporting | Change capture → Apache Iceberg on S3 → semantic layer (Cube candidate) → DuckDB on serverless compute (benchmarked against Firebolt and ClickHouse) → in-browser pivot (Perspective candidate) | **Candidates** |
| Payments | Vrio Vault, tokens only; other providers through the same interface | **Decided** |
| AI | AWS Bedrock with tool use against the public API | **Candidate** |
| Secrets | KMS and Secrets Manager; connector credentials never readable back | **Decided** |
| Region | Same region as Vault (us-east-2), multi-region per framework standards | **Decided** |

All candidates are handed to Drew's framework, which decides (§10).

### 8.3 Design rules that keep cost and scale in check

- **Work follows change** (principle 9), applied to all 63 timed processes: for example, the marketing-list sync becomes "send changes only" (segment membership changes when a customer fact changes, never recomputed on a clock); the catalog sync becomes event-driven.
- **No cost that grows with tenant count:** shared database, row-level isolation, no per-tenant job fan-out or copies.
- **No cost that grows with history on the request path:** the live database keeps active records and open money; older facts move to Iceberg, which reporting still reads.
- **No idle capacity** except checkout's provisioned concurrency.
- **Cost budgets per flow are tests:** a maximum number of cloud operations per checkout, renewal, retry and report query, checked in CI.
- **Cost is attributed per tenant** (compute, events, storage).

### 8.4 Scale

| Dimension | How it scales |
|---|---|
| Merchants | Adding a merchant adds rows, not databases, jobs or servers |
| Subscriptions | Each subscription's automations fire only when due |
| Renewal peaks | Due work spread by scheduled time; idempotent handlers allow parallel runs and safe retries |
| History | Hot and cold split keeps the live database small |
| Checkout bursts | Stateless functions; atomic counters for caps; no long workflows on the path |
| Integrations | Outside the core (rETL); every outside call has a timeout and fallback |

**Likely first breakpoint:** the due-work drain at a renewal peak competing with a reporting backfill; Phase 0 tests them together. "10×" is tested three ways: 10× merchants, 10× volume, 10× history.

---

## 9. Cost

### 9.1 Today and the options (USD a month)

| | Today | Vrio's optimisation plan | Plus fixes in old code | Rebuild |
|---|---|---|---|---|
| Database | 10,900 | 8,200–8,700 | 6,800–7,300 | 1,300–2,000 |
| Analytics engine | ~4,500 | ~4,500 | ~4,500 | 300–800 |
| Servers and upkeep | 3,200 | ~2,800 | ~2,800 | 300–700 |
| Logging, keys, other | 1,900 | 1,900 | 1,900 | 600–1,200 |
| **Total** | **~20,600** | **17,400–17,900** | **16,000–16,500** | **2,500–4,700** |

Column 1 is measured; the others are estimates. Both sides exclude card vaulting, tax-service fees, message delivery, ScriptGate and alert-provider fees, and both include database, compute, events, logs, encryption keys and analytics. One-time build and migration cost is separate (§9.3). Engineering time saved (no per-merchant database upkeep, no second scheduler, 115 fewer libraries in the billing code) is not yet counted.

### 9.2 How the estimate will be replaced

1. **A bottom-up unit-cost model:** each flow (checkout, renewal, retry, refund, report query, sync) as cloud operations × verified rates, plus a fixed baseline and third-party fees, with data growth over 36 months. It must include the charges that dominate at high event counts: NAT gateway or VPC endpoints, event-bus publishing, queue requests, any workflow state transitions and log ingestion.
2. **Phase 0 load tests** of the checkout path and the renewal peak.
3. **Inputs needed from Vrio:** monthly volumes split three ways (§14).

Today's floor is at least about $0.71 per thousand "transactions" at the stated upper volume of 30 million a month; the unit is still to be defined (§14).

### 9.3 The go/no-go test (before Phase 1)

The rebuild stops if any of these holds:
1. **Payback:** the bottom-up running cost plus the one-time build and migration cost does not pay back against the fixed-old-code baseline ($16,000–16,500 a month) within an agreed period.
2. **Correctness under load:** Phase 0 fails on the chosen database (latency missed with cap reservation, ledger entry and event written in one transaction under concurrent checkouts; or a double renewal or an over-reserved cap).
3. **Configurability:** more than 5% of the 321 documented behaviours need merchant-specific exceptions standard configuration cannot express.

---

## 10. How it gets built: Drew's framework

**Direction from Drew (2026-12-05, recorded in `docs/decisions.md`):** our output is business and functional requirements; development, unit tests, end-to-end tests and deployment are solved by Vrio's AI framework with his team. He creates the Vrio Billing project from Vrio's standards, and its `CLAUDE.md` guides the build. Claude makes no direct AWS writes.

| We hand in | The framework owns | We confirm with Drew |
|---|---|---|
| 232 requirements with acceptance criteria | The Vrio Billing project created from Vrio's standards; its `CLAUDE.md` | The format requirements go in, converted once |
| The parity matrices: 321 behaviours with verdicts and citations | Code, unit tests, end-to-end tests and deploys | Our rules written into the project's `CLAUDE.md` (below) |
| The decision log with rejected options; defects mapped to requirements | AWS SAM, Node 22, strict TypeScript; shared quality, PCI and SOC 2 gates | Who builds the parity harness (§11) |
| The data design document (next deliverable) | Architecture choices among our candidates (§8.2) | Owners and dates for the open items (§14) |

**Rules we ask to carry into the project's `CLAUDE.md`:** no card data anywhere (code, tests, logs, prompts, fixtures); money as integer minor units with a currency; every correctness test carries a mutant it must kill; a tenant on every record and every read; no account or infrastructure identifiers in code; handlers idempotent under at-least-once delivery; no suppression directives.

**The rule when they differ:** where our plan and the framework disagree, the framework wins and we change the plan.

### 10.1 Phases

| Phase | Delivers | Proven before moving on |
|---|---|---|
| **0: Decide and prove** | Tests on the candidate database and timers: one payment allocated across Sales; a renewal advanced exactly once despite duplicate or concurrent triggers; cap reservation under simultaneous checkouts; ledger entry and event written together; no double charge across restarts; no cross-tenant read; checkout latency; renewal peak during a reporting backfill. Vault interface frozen | Each test kills its mutant; p95 and concurrency set from the measured volume split; zero double renewals and zero over-reserved caps; cost model within ±20% at current and 3× volume; go/no-go checked |
| **1: Foundation and checkout** | Building blocks; tenancy through Workspace; accounts; catalogue and simple offers; binding quote → charge through Vault; Sales, ledger and allocations; events and webhooks; test mode | Checkout and refund scenarios match the old system or are justified |
| **2: Subscriptions and payment policy** | Phases and cycles; renewals; routing, caps, health; decline classification, retries, cascades and fallback; disputes and alerts; notices; release and grouping; self-service; 12-month preview | Renewal, decline and recovery, skip, swap, pause, cancel and dispute scenarios match on money for at least one pilot merchant per plan shape |
| **3: Reporting and AI operator v1** | Reporting store, semantic layer, pivot; AI drafting of offers and pricing as change sets | Core metrics match finance's numbers; AI evaluations pass |
| **4: Migration** | Importers, parity harness, per-merchant confirmations, shadow run, cutover per merchant | One-cycle shadow run matches on money per merchant |
| **5: Usage and event billing** | Meters, usage events and period close, prepaid credits | First usage customer live, with no foundation change |
| **6: Business-to-business** | Company accounts, price lists, net terms, invoice documents, credit holds | First wholesale merchant live, with no foundation change |

Phases 5 and 6 needing no foundation change is the test that Phase 1 was built correctly; the foundation requirements for both are written now (FR-FND-017 lines with service periods and timing; FR-ORD-019 quote states; FR-CUS-014 contacts and roles).

---

## 11. Proving it works

### 11.1 Still works (parity)

- **Every behaviour has a verdict.** 321 rows across 11 matrices: 159 match, 105 intended change (each with its reason), 57 design gap (each fixed in the design). Coverage tools fail while any form field, controller method or setting lacks a row.
- **The same scenarios run on old and new.** The scenario format is shared; every difference must be a recorded defect fix or intended change. Vrio's framework tests new code against its own specification but has nothing that compares with a legacy system, so this harness must be built; who builds it is for Drew (§14).
- **Shadow run per merchant:** the new system computes one full billing cycle while the old one executes; results are compared on money (amounts, allocations, Sale lines), not only counts. Then cutover.
- **Rollback:** the old system stays warm for one cycle after cutover; halt triggers come from each merchant's measured baseline (decline rate, unallocated amounts).
- **In-flight records** (mid-retry, authorised but not captured, mid-pick at the warehouse) move once they settle.
- **Quiet import:** history is written without charges, emails or webhooks; network references carry over so merchant-initiated renewals keep working.

### 11.2 Fixed (defects and security)

- Every defect maps to the requirement that prevents it (`requirements_coverage.py`: 89 of 89). Before migration each becomes an acceptance scenario and a test with its mutant; a wrong-money defect without a scenario blocks migration.
- Every "to confirm" defect gets a disposition (confirmed, not a defect, or accepted risk) with an owner and date.
- Every security finding gets the same chain (finding → requirement → test), signed off by Vrio's security team before any merchant moves.

### 11.3 Expanded (beyond today)

The competitor comparison (doc 18) scores the target ahead on 6 capabilities (charge on delivery, consent before renewal, retry at a discount or on another merchant account, multi-account routing, 12-month preview; AI configuration once built) and lists 8 gaps, each decided and assigned (portal and cancel flows to Webdra; account updater to Vault; several payment methods with fallback; build-a-box in Phase 2; out-of-stock alternatives through resolution policies; retry timing from a partner). Added since: usage billing, prepaid credits, quotes, account contacts and agent commerce (§7.8, §7.9). Decline recovery is claimed as an advantage only once quantified from production data.

### 11.4 In every build

- Every correctness test carries a deliberately broken copy of the code (a mutant) it must catch; a suite that cannot kill its mutant does not count as passing.
- Property-based tests for pricing, proration and allocation over generated combinations.
- Cost budgets per flow (§8.3).
- A cross-tenant read attempted through every repository method.
- The AI operator's evaluation suite (expected change sets and known-bad requests, prompt injection included) on every model or prompt change.

---

## 12. How updates and changes are handled

| Kind of change | How it lands |
|---|---|
| **Merchant changes** (offers, prices, rules) | Never edited in place: each change is a new version. Existing subscribers stay on their version unless moved, with any notice the law requires. A 12-month preview and who is affected before publishing; undo to the prior version |
| **Customer and staff changes** to agreements and shipments | Named actions with checks; they change what is scheduled next and never edit a loop in flight |
| **Bulk and AI changes** | Change sets: preview, approval, recorded batch, undo (FR-FND-018) |
| **Our releases** | Every release replays the parity scenarios and kills each test's mutant; cost budgets fail a build like a latency regression; API and webhook events are versioned by date so integrations do not break |
| **Outside changes** | Card-network and decline-code changes: the mapping is owned by Vrio Payments and reviewed quarterly. Auto-renewal and tax rules are versioned data with effective dates. Contract tests against the payment provider catch gateway drift. Agent-commerce rules are versioned policies, since networks and law are still settling |
| **Rule changes across all merchants** | Search and audit across every tenant's configuration, bulk migration, and a blast-radius view before anything ships |

---

## 13. The Vault interface

### 13.1 What Billing needs from Vault (frozen in Phase 0)

From the run sheet for Drew's session (`docs/notes/drew-session-run-sheet.md` §3):

| # | Item | Why |
|---|---|---|
| 3.1 | ARN, auth code and network transaction ID per charge (ARN after settlement) | Dispute partners match on them; merchant-initiated renewals need the original network reference; the old system stores neither ARN nor network transaction ID |
| 3.2 | Fingerprint per payment method, wallets included | "One per card" and "one per customer" limits; fraud checks |
| 3.3 | BIN and last 4 on the charge | Partner lookups |
| 3.4 | Decline categories with network advice codes, owned by the Payments team | Retry rules; the stop floor |
| 3.5 | A feed of gateway refunds Billing did not start | External refunds from alert partners; reconciliation |
| 3.6 | Other providers (Spreedly; a merchant's own vault) through the same interface | Billing is provider-agnostic |
| 3.7 | Account updater with a "payment method updated" event | Immediate retry of open Sales |
| 3.8 | Payment method type on every method | Routing and release rules |
| 3.9 | A network reference per stored method from its first customer-initiated use | Fallback attempts are merchant-initiated with the method's own reference |
| 3.10 | Flags for a retry of a declined checkout after the customer has left; the current Visa reattempt limit; decoupled 3-D Secure | Pending approval cannot be switched on until answered |
| 3.11 | Agent payments: which network agent programmes Vault supports; whether an agent-bound token allows later merchant-initiated renewals; the agent fields passed to the network | FR-PAY-036, FR-CUS-015 |
| 3.12 | The payments API's request and response schemas, or the SDK's typed client | The Billing side of the interface |

### 13.2 What is deployed today (measured, 2026-12-09, account 309036586226, read-only)

| Piece | What it is |
|---|---|
| CloudFront `payments.vrio.app` | "Payments Vault SDK Distribution" (the browser SDK) |
| CloudFront `vault.vrio.app` | Card-data retrieval edge for machine callers, viewer mTLS required |
| HTTP API `payments-vault-payments` | `POST /payments`; `GET /payments/{paymentId}`; `GET /payments/{paymentId}/transactions`; `POST .../capture`, `.../complete`, `.../refund`, `.../void` |
| HTTP API `payments-vault-tokenize` | `POST /tokenize` |
| REST API `payments-vault-chd` | `GET /chd` (machine-to-machine) |
| Functions | tokenize, payments, chd and signer, SDK and tokenize authorizers, deny-by-default authorizers, PCI network validator, idempotency sweeper |
| Regions | us-east-2 and us-west-2 (same functions), edge pieces in us-east-1 |

**Fit:** a Vault payment holding many transactions matches a Sale paid by one or more attempts. **Not yet known:** request and response schemas (the API exports carry none), what `complete` is for (possibly after a customer step such as 3-D Secure), and coverage of items 3.1 to 3.11. Details: `docs/notes/vault-sdk-first-look.md`.

---

## 14. Open items

### 14.1 Needed from Vrio

| # | What | Decides | Who |
|---|---|---|---|
| 1 | Monthly volumes split three ways: payment attempts at gateways; renewal and timer evaluations; non-money events (shipment updates, webhooks, record writes); plus active subscriptions and tenants | The meaning of "30 million transactions"; cost per thousand; Phase 0 load figures | Vrio engineering |
| 2 | A rough one-time build and migration estimate | The payback test (§9.3) | Vrio engineering |
| 3 | The Vault items 3.1 to 3.12 (§13.1) | The frozen interface | Vrio Payments / Vault team |
| 4 | Feature use in the last 90 days: the hidden child-merchant retry, merchant-specific rules, stock reports, partner enrolments, "item of the month" rules, alert connections in use | What is carried (principle 7) | Vrio engineering |
| 5 | API calls by partner key: endpoints, fields, volume, share of list queries | The API every partner keeps; how much list-query load is partner polling | Vrio engineering |
| 6 | Declines and recovery: decline-code distribution, retry recovery by step, cascade lift | Retry defaults; whether recovery is claimed as an advantage | Vrio Payments |
| 7 | Production database engine (RDS MySQL or Aurora MySQL) and the jump-server scheduler's crontab | §4.1, §8.1 | Vrio infrastructure |
| 8 | The requirements format and location in the Vrio Billing project | Converting once | Drew |
| 9 | Who builds the parity harness | §11.1 | Drew |
| 10 | Whether Workspace can sign in merchants' subscribers (branded, passwordless, at subscriber volumes) | Who signs in portal customers: Workspace or Webdra | Drew |
| 11 | About 25 parity rows still "to confirm" that need production, real gateways or outside services | Their verdicts | Drew session (`drew-session-run-sheet.md` §5) |

### 14.2 Decisions still open on our side

- The reporting application's name.
- The ten requirements drafted 2026-12-11 (marked "Added") are under JB's review; changes will be recorded in the decision log.
- Security findings 13 and 14: relay or hold (JB).
- DEF-089 and the 22 verified defects not yet relayed (JB).

### 14.3 Our next deliverables

1. The data design document: every record type with its owning application, fields, links, states and the reporting it feeds.
2. The bottom-up cost model, using the November bill, production metrics and the volumes in §14.1.
3. The parity harness design.
4. The Billing side of the Vault interface, once the schemas arrive.

---

## 15. Verification checklist

| # | Claim | Label | How to check |
|---|---|---|---|
| 1 | Running cost about $20,600 a month, database 53% | Measured | Cost Explorer, account 520103767978, November 2026, by service; RDS by usage type |
| 2 | 86% of database I/O is writes, led by the marketing-list and catalog syncs | Measured | RDS Performance Insights, top SQL by writes over one week |
| 3 | Renewals are 0.3% of database load | Measured | Performance Insights, load by statement over one week |
| 4 | About 1.12M job page loads a day from per-merchant scheduling | Measured | Scheduler and CloudWatch invocation counts; the job fan-out code (`Batch.php`) |
| 5 | 734K lines of PHP; 56% leaves Billing | Measured | `wc -l` per folder (§6.3) |
| 6 | 321 behaviours, each with a verdict and citations | Read from code | `docs/parity/*.md`; `verify_citations.py` (0 failed) |
| 7 | Every form field and controller method is placed | Read from code | `parity_coverage_*.py`; `parity_crosscheck.py` |
| 8 | 89 defects, 38 confirmed on a running copy | Run / read from code | `docs/defect-findings.md`; rerun the named `tools/oldsys/` script |
| 9 | Every defect and parity row is covered by a requirement | Tool | `requirements_coverage.py` |
| 10 | The old Sale has no balance and can lose a renewal (DEF-089) | Run | `run_all.py par_sal_001 par_sal_002 par_sal_003 par_sal_004 par_sal_005` |
| 11 | Bulk reactivate skips a check single reactivate applies (DEF-088) | Run | `par_ord_058.py` plus the staff-screen step |
| 12 | The loop in §5 covers every outcome | Design | Map any behaviour in `docs/parity/` onto trigger, rules, action, record, next |
| 13 | The state table refuses every move not listed | Design | FR-OFF-064; try any move against the table |
| 14 | Webhooks are never lost and a slow partner blocks no one | Design | FR-FND-008; Phase 0 test with a consumer down for six hours |
| 15 | No process scans all records on a clock | Design | FR-FND-015 and each "Built as" line; each requirement's "nothing changed, nothing runs" acceptance |
| 16 | Rebuild cost $2,500–4,700 a month | Estimate | Challenge §9.1; the bottom-up model replaces it |
| 17 | Rebuilt Billing about 85–90% smaller | Estimate | Challenge §6.3's assumptions |
| 18 | Vault's deployed API matches a Sale with many attempts | Measured | API Gateway routes in account 309036586226, us-east-2 |
| 19 | The build follows Drew's framework, which wins where it differs | Decided | `docs/decisions.md` 2026-12-05 |
| 20 | Usage, quotes, contacts and agents need no foundation change later | Design | FR-FND-017 item 2, FR-ORD-019, FR-CUS-014, FR-FND-019 |

---

## Appendix A. Requirements index

232 requirements in 13 documents under `docs/requirements/`. Each has: business need, "the system must", today's behaviour, acceptance criteria, the reporting it enables where it changes design, and what it covers. Those marked † were added 2026-12-11 and are under JB's review.

**`foundations.md`** (19)

FR-FND-001 Actions; FR-FND-002 Rules; FR-FND-003 Automations; FR-FND-004 Merchants configure plans; the system compiles building blocks; FR-FND-016 Resolution policies; FR-FND-005 Every delivery traces to what paid for it; FR-FND-006 Money values and order; FR-FND-007 Small functions with a timeout and a stated fallback; FR-FND-008 Events and webhooks; FR-FND-009 One public API for every client; FR-FND-010 Tenancy enforced by the data layer; FR-FND-011 Nothing silent (principle 3); FR-FND-012 The past is fixed (principle 4); FR-FND-013 Same customer, same card means a verified key (principle 6); FR-FND-014 No setting depends on another (principle 8); FR-FND-015 Work follows change (principle 9); FR-FND-017 † The Sale: what each billing occasion owes and delivers; FR-FND-018 † Change sets: AI drafts, bulk actions and imports; FR-FND-019 † Actors and delegation: people, systems and agents.

**`offers-and-billing.md`** (66)

FR-OFF-001 One-time and recurring plans are phases; FR-OFF-002 Phases in order, with every phase's length stated; FR-OFF-003 A plan can loop back to phase k; FR-OFF-004 A plan can end after a set phase; FR-OFF-005 Staff can end one subscription after its next charge; FR-OFF-006 $0 charges; FR-OFF-007 Authorise the next phase's first charge at the start; FR-OFF-008 A trial is an ordinary phase; FR-OFF-009 A live version's phases cannot change; FR-OFF-010 Charges run on an interval or a date rule, anchored to the signup day; FR-OFF-011 One date-rule component, worked from the date it is given; FR-OFF-012 What starts the clock; FR-OFF-013 Event-started schedules have a timeout; FR-OFF-014 Hour of the charge; FR-OFF-015 Signup cutoff for a box; FR-OFF-016 A next date is never in the past; FR-OFF-017 Dates after a recovered decline; FR-OFF-018 Staff move a charge or the billing day; FR-OFF-019 Customer frequency changes; FR-OFF-020 The price is worked out when the charge is made, and shown step by step; FR-OFF-021 Customer-specific prices have a stated scope; FR-OFF-022 Variant and dynamic item prices; zero is a price; FR-OFF-023 Discounts apply in an order the merchant can see; FR-OFF-024 One price floor for every discount and price; FR-OFF-025 Discount codes are scoped to charges; FR-OFF-026 Quantity discounts are scoped to phases; FR-OFF-027 Recovery discounts last a stated number of charges; FR-OFF-028 An offer can be excluded from discounts; FR-OFF-029 One rule for spreading an amount across lines; FR-OFF-030 Shipping rates in one place; FR-OFF-031 Skip a charge; FR-OFF-032 Pause and resume; FR-OFF-033 Swap offer; FR-OFF-034 Swap item and change quantity; FR-OFF-035 Expiry; FR-OFF-036 Reactivation; FR-OFF-037 Cancel; FR-OFF-038 Add a free shipment; FR-OFF-039 When goods are released, and what ships; FR-OFF-040 Prepaid: several shipments per charge; FR-OFF-041 Fulfilment delay and quantity rules; FR-OFF-042 Return policy; FR-OFF-043 Notices are rules on events; FR-OFF-044 "Before charge" notices catch up; FR-OFF-045 Webhooks are versioned, signed and retried; FR-OFF-046 One event per change, for every merchant and entry point; FR-OFF-047 Rewards to customer balance; FR-OFF-048 Gift card products; FR-OFF-049 Gift subscriptions; FR-OFF-050 Upsells; FR-OFF-051 One per customer, within a period; FR-OFF-052 One per card; FR-OFF-053 Where an offer is sold; FR-OFF-054 Offers are versioned; FR-OFF-055 Retiring a version; FR-OFF-056 Quick setup; FR-OFF-057 Store-front content on the offer; FR-OFF-058 What a subscription shows; FR-OFF-059 Proof of parity before any merchant moves; FR-OFF-060 Settings whose meaning changes at migration; FR-OFF-061 Every delivery traces to what paid for it; FR-OFF-062 Billing cycles, and what each programme follows; FR-OFF-063 Box selection per shipment; FR-OFF-064 Agreement states, cycle states and the moves between them; FR-OFF-065 † Usage on plans, and closing a period; FR-OFF-066 † Prepaid credits.

**`payments-and-routing.md`** (36)

FR-PAY-001 A route decides from a stated set of candidates, in a stated order; FR-PAY-002 Checkout chooses by channel; capture follows its authorisation; FR-PAY-003 Routing rules may use the customer's merchant history; FR-PAY-004 Caps and priorities are counters that hold on every path; FR-PAY-005 Renewals keep their merchant account by stated rules; FR-PAY-006 A due charge no merchant account can take is held visibly; FR-PAY-007 An outside routing service is a stated step; FR-PAY-008 Merchant account health; FR-PAY-009 One retry policy; at checkout, only the steps that run while the customer waits; FR-PAY-010 A declined checkout ends, or waits for the bank's approval where the channel allows it; FR-PAY-011 The retry policy on renewals; FR-PAY-012 No hidden retries; FR-PAY-013 A retry collects what is owed; FR-PAY-035 Fallback to the customer's other saved methods; FR-PAY-014 Errors are not declines; every attempt is idempotent; FR-PAY-015 Pending results end; FR-PAY-016 One 3DS policy; FR-PAY-017 Renewals are merchant-initiated; FR-PAY-018 Descriptor, channel and card checks are Billing settings; FR-PAY-019 Checkout eligibility; FR-PAY-020 No rule depends on the host; FR-PAY-021 Renewal eligibility; FR-PAY-022 Merchant account record; FR-PAY-023 No credentials in Vrio Billing; FR-PAY-024 Tax never depends on the merchant account; FR-PAY-025 Fees and deposits are reporting outputs; FR-PAY-026 Refund and void; FR-PAY-027 Capture policy; FR-PAY-028 Staff retry and staff moves pass the same checks; FR-PAY-029 Cash and check payments; FR-PAY-030 Side effects run after the result, each on its own; FR-PAY-033 Routing simulator; FR-PAY-034 Disputes and pre-dispute alerts (Ethoca, CDRN, RDR): the partner contract; FR-PAY-036 † Agent-initiated transactions; FR-PAY-031 Proof of parity before any merchant moves; FR-PAY-032 Settings carried at migration.

**`orders-and-subscriptions.md`** (19)

FR-ORD-001 Customer and refusal; FR-ORD-002 Addresses; FR-ORD-003 A repeated checkout is the same order; FR-ORD-004 Credits, gift cards, codes and supplied tax at checkout; FR-ORD-005 Authorise, add, capture; FR-ORD-006 3DS data, browser details, test orders, carts; FR-ORD-007 Staff place and extend orders; FR-ORD-008 No checkout behaviour depends on the host; FR-ORD-009 Order record, edits and archive; FR-ORD-010 Line states; FR-ORD-011 Subscription actions from the order screens; FR-ORD-012 Records owned elsewhere; FR-ORD-013 What a charge is; FR-ORD-014 Staff charge actions; FR-ORD-015 Gift cards; FR-ORD-016 Customer balance; FR-ORD-018 Bulk actions; FR-ORD-019 † The quote record; FR-ORD-017 Proof of parity and settings carried.

**`catalogue.md`** (17)

FR-CAT-001 Items, variations and bundles; FR-CAT-002 Stock; FR-CAT-015 Stock source and out-of-stock policy; FR-CAT-016 Box definitions; FR-CAT-003 Discount codes: values and scope; FR-CAT-004 When a code is valid; FR-CAT-005 Quantity discounts; FR-CAT-006 Promotions; FR-CAT-007 Upsell profiles and upsell offers; FR-CAT-008 Referral programmes; FR-CAT-009 Tax rates; FR-CAT-010 Shipping rates; FR-CAT-011 Offer setup screens; FR-CAT-012 Date rules; FR-CAT-014 Retiring items instead of deleting them; FR-CAT-017 † Meters and usage prices; FR-CAT-013 Proof of parity and carried settings.

**`fulfilment.md`** (11)

FR-FUL-001 One shipment state machine with its history; FR-FUL-002 Release from a charge, and routing; FR-FUL-003 Posting through rETL; FR-FUL-004 Tracking, shipped and delivered; FR-FUL-005 Changes before release; FR-FUL-006 Cancelling a shipment; FR-FUL-007 Reships and free shipments; FR-FUL-008 Returns; FR-FUL-009 Migration; FR-FUL-010 Exceptions queue; FR-FUL-011 Bulk shipment actions with a preview.

**`customer.md`** (15)

FR-CUS-001 The customer record; FR-CUS-002 Marketing consent; FR-CUS-003 Risk flags and the block list; FR-CUS-004 Customer activity log; FR-CUS-005 Deletion and erasure; FR-CUS-006 Addresses; FR-CUS-007 Payment methods on file; FR-CUS-008 Test payment methods; FR-CUS-009 Customer sign-in; FR-CUS-010 Orders, rewards and balances from the customer page; FR-CUS-012 Merging customers; FR-CUS-013 Self-service API, policies and one-click links; FR-CUS-014 † Accounts, contacts and roles; FR-CUS-015 † Agent mandates and the merchant's agent policy; FR-CUS-011 Migration.

**`campaigns.md`** (5)

FR-CMP-001 A sales channel holds the billing settings of its orders; FR-CMP-002 Customer accounts belong to the portal; FR-CMP-003 Payouts and pixels leave billing; FR-CMP-004 Accepted terms are recorded; FR-CMP-005 Migration.

**`notices-and-events.md`** (6)

FR-NOT-001 Notice templates and rules; FR-NOT-002 Sending and the notice log; FR-NOT-003 Links that act for a customer are signed; FR-NOT-004 Marketing messages respect consent; FR-NOT-005 Outbound events and webhooks; FR-NOT-006 Migration.

**`integrations.md`** (11)

FR-INT-001 One contract in, events out, adapters outside; FR-INT-002 Outside billing platforms and imports; FR-INT-003 Disputes and alerts; FR-INT-004 Services Vrio Billing calls during a charge; FR-INT-005 Payments services belong to Vrio Payments; FR-INT-006 Storefronts and webhooks; FR-INT-007 Partner enrolment on purchase; FR-INT-008 Postbacks become webhooks; FR-INT-009 The old core connection and exports; FR-INT-011 Partners integrate through the public API; FR-INT-010 Migration.

**`reporting.md`** (14)

FR-REP-001 Metrics and reports; FR-REP-002 Saved segments; FR-REP-003 Threshold alerts; FR-REP-004 Dashboards; FR-REP-005 Exports; FR-REP-006 Saved analyses library; FR-REP-007 Cohorts sent to marketing tools; FR-REP-008 Grouping dimensions; FR-REP-009 Data scope; FR-REP-011 Scheduled report deliveries; FR-REP-012 Eligible and billed cycles, by cohort; FR-REP-014 Goods committed, forecast and stopped; FR-REP-013 Box measures; FR-REP-010 Migration.

**`segments.md`** (6)

FR-SEG-001 A segment is a rule over customer facts; FR-SEG-002 Membership changes only when something happens to the customer; FR-SEG-003 Relative dates use one timer per customer; FR-SEG-004 Full evaluation only when a segment is created or changed; FR-SEG-005 Membership is stored once and changed only on a flip; FR-SEG-006 Audience sync sends changes only.

**`tenant-settings.md`** (7)

FR-TEN-001 Tenant keys; FR-TEN-002 Discount behaviour is set on the discount; FR-TEN-003 Refunds and disputes; FR-TEN-004 Tax base and reporting variants; FR-TEN-005 Scheduled jobs; FR-TEN-006 Settings not carried; FR-TEN-007 Migration.

Total: 232.

## Appendix B. Decision index

Every entry in `docs/decisions.md` records what was decided, what was rejected and why. Newest first:

- 2026-12-11 — The Sale, past due and end of collection; agreement-state choices confirmed; webhooks through rETL; ten gap requirements drafted (JB)
- 2026-12-08 — Agreement states written (FR-OFF-064) (JB's go; choices by Claude for JB to confirm)
- 2026-12-08 — Resolution policies; payment-method choice 5 closed; written into the requirements (JB)
- 2026-12-08 — Decline classification and stop rules: one layered rule list (JB, on Claude's proposal)
- 2026-12-08 — A refunded or cancelled charge never ships; every design states the reporting it enables (JB)
- 2026-12-08 — One retry policy for checkout and renewals; manual retries; pending approval for bank approvals (JB; code read by Claude)
- 2026-12-08 — Build-a-box written into the requirements (JB, after review of doc 19)
- 2026-12-08 — Doc 18 gaps 3.1 to 3.7: portal, cancel flows, payment methods, account updater, retry timing, build-a-box, substitutes (JB)
- 2026-12-08 — Doc 17 supersedes doc 11 as the target design (Claude, on JB's go for the doc 11 revision)
- 2026-12-08 — Partners integrate through the public API; alert providers are API clients (JB; Claude)
- 2026-12-08 — Outside review of the rebuild plan, and disputes with Ethoca and RDR (Claude, delegated by JB; JB on disputes)
- 2026-12-07 — Principles 2 to 7, and the 42 decisions left (Claude, delegated by JB)
- 2026-12-07 — Principle 1: defaults copy today; change only where today is wrong (JB)
- 2026-12-07 — H1: blocking a customer, and what a chargeback does (JB)
- 2026-12-07 — Principle 9: work follows change (JB)
- 2026-12-07 — D15: "cycle" keeps its industry meaning; the engine and reporting stay separate (JB)
- 2026-12-07 — P11: routing conditions, and Billing as a caller of small functions (JB)
- 2026-12-07 — K1: stock comes from the merchant's source of record; the renewal applies the out-of-stock policy (JB)
- 2026-12-07 — D10, D11, O3, O5, P6, P13 settled by the building blocks (JB accepted Claude's recommendations)
- 2026-12-07 — The engine's core building block is the automation (JB)
- 2026-12-07 — D2: a trial is a preset, and every delivery traces to what paid for it (JB)
- 2026-12-05 — What "verified" means before relays, and how findings are sorted (Claude)
- 2026-12-05 — Cross-checks against the inventories, and tenant settings as a domain (Claude)
- 2026-12-05 — Reporting coverage denominator (Claude)
- 2026-12-05 — Customer coverage denominator (Claude)
- 2026-12-05 — Fulfilment release coverage denominator (Claude)
- 2026-12-05 — Security finding 5 relayed before the review ends (JB)
- 2026-12-05 — Integrations reviewed by outcome group (Claude)
- 2026-12-05 — Notices and events coverage denominator (Claude)
- 2026-12-05 — Campaign settings coverage denominator (Claude)
- 2026-12-05 — Catalogue coverage denominator (Claude)
- 2026-12-05 — Orders and subscription lifecycle coverage denominator (Claude)
- 2026-12-05 — Payments and routing coverage denominator (Claude; JB: the review is Claude's to run)
- 2026-12-05 — Offers and billing decisions D1 to D18 held until the whole review is done (JB)
- 2026-12-05 — Finish the whole review before sorting findings (JB)
- 2026-12-05 — Our work stays at business and functional requirements; building follows Vrio's AI framework (direction from Vrio)
- 2026-12-03 — Parity means the outcome, not the mechanism; every integration uses one defined process
- 2026-12-03 — Activity after a payment: one dispute record, money moved only by Vrio Payments
- 2026-12-03 — Split: Vrio Payments (security team) and Vrio Config (this repository)
- 2026-12-03 — The old system's outputs are the acceptance bar; the API is as powerful as the screens
- 2026-12-03 — Storefront dropped; Campaign splits; the sales channel is the checkout's context
- 2026-12-03 — Decisions are flows built from nodes; settings stay settings
- 2026-12-03 — Migration is designed per capability, in the ledger
- 2026-12-03 — Every concept carries guardrails; pivot analytics is its own module
- 2026-12-03 — A data design comes before the money spec
- 2026-12-03 — Vrio Billing drives the payment attempt loop
- 2026-12-03 — Vrio Billing is vault-agnostic; Vrio Vault is the first provider
- 2026-12-02 — Catalog is standalone; built-in stock count by default
- 2026-12-02 — Language: TypeScript for the engine and API, Python allowed for analytics and AI evaluation
- 2026-12-02 — Repository skeleton tooling
- 2026-12-02 — Build standalone, portable to Vrio later
- 2026-12-02 — Nothing copied from the old system
- 2026-12-04 — Admin screens live in Vrio Workspace; every action goes through the public API
- 2026-12-04 — Scope: Vrio Billing manages the billing of Vrio and its sister services

## Appendix C. Evidence map

| Evidence | Where |
|---|---|
| Parity matrices (behaviour, citation, verdict) | `docs/parity/<domain>.md`, `.csv`, `-coverage.csv` |
| Citation check results | `docs/parity/citation-check.csv` |
| Controller and form cross-checks | `docs/parity/cross-checks.md`, `.csv` |
| Pricing combinations run | `docs/parity/pricing-pairs.md`, `pricing-inputs.md` |
| Defects with paste-ready drafts | `docs/defect-findings.md` |
| Defects relayed to Vrio | `docs/relays/2026-12-08-defects-for-vrio.md`, `-2.md` |
| Security findings (numbers and status) | `docs/security-findings.md` |
| Old-system scripts | `tools/oldsys/par_*.py`, `sal_common.py`, `oldsys.py`, `run_all.py` |
| Script results | `_diag/oldsys/*.json`, `summary.md` (local, not committed) |
| Generated inventories | `docs/inventory/generated/*.csv` |
| Requirements | `docs/requirements/*.md` |
| Decisions | `docs/decisions.md` |
| Plan documents | `docs/plan/01` to `19` (cost baseline 09; audit plan 17; competitor comparison 18; build-a-box 19) |
| Vault first look | `docs/notes/vault-sdk-first-look.md` |
| Drew session run sheet | `docs/notes/drew-session-run-sheet.md` |
| Resolution policies note | `docs/notes/resolution-policies.md` |
| Status and handoffs | `docs/status.md` |

## Appendix D. Glossary

- **Action:** a verb a part performs (charge, capture, refund, release, notify, advance, pause, end); idempotent and recorded.
- **Automation:** trigger + condition + deadline + action; decides *when* something happens.
- **Rule:** decides *whether, where or how much* at the moment an action runs.
- **Resolution policy:** for a trigger that stops normal progress, the merchant's ordered options with a deadline and a default, over a fixed floor.
- **Order:** the purchase arrangement (Vrio's term); renewals do not create new orders.
- **Order offer:** one line of an order: one item with one offer.
- **Agreement:** the customer's deal (one-time order, subscription, contract, usage plan) with its state.
- **Sale:** one billing occasion, stored, with lines, a due date, a balance and a state. "Invoice" is only the document a Sale renders as.
- **Sale line:** an amount owed, with the service period it covers and whether it bills in advance or in arrears.
- **Transaction:** a payment attempt or event against a Sale (approval, decline, refund, void, alert, chargeback).
- **Allocation:** a payment applied to Sale lines.
- **Past due:** derived: an open Sale past its due date, collecting or not collecting.
- **Binding quote:** a priced cart with every rule applied, charged later by its id for exactly that amount, once.
- **Change set:** a drafted change (by a person, the AI operator, a bulk action or an import) with its preview, approvals, result and undo.
- **Delegation:** a scope a customer grants an agent, with limits and an expiry.
- **Mandate:** the agent's signed proof of what the customer authorised (for example AP2 intent, cart and payment mandates).
- **Parity matrix:** every documented old behaviour with its verdict in the new design.
- **Shadow run:** the new system computes outcomes without moving money; results are compared with the old system's.
- **Mutant:** a deliberately broken copy of code that a correctness test must catch.
- **Cap reservation:** an atomic hold against a merchant-account cap, released on decline, void or expiry.
- **Due work:** automations whose time has come and whose handler has not yet completed.
- **Work follows change:** every process does work in proportion to what changed, never to data size or clock ticks.

## Appendix E. Differences from doc 17 (audit plan, version 2)

| Topic | Doc 17 | This pack |
|---|---|---|
| Counts | 84 defects, 320 behaviours, 318 citations, 217 requirements | 89 defects, 321 behaviours, 381 citations, 232 requirements |
| Money record | Invoice and invoice lines | The stored **Sale** (Vrio's term); "invoice" only for the document (decided 2026-12-11) |
| Past due | Listed as a state to define | Derived from open Sales; next cycle held; end-of-collection options (decided 2026-12-11) |
| Webhook delivery | Billing delivers | rETL delivers for every application; Billing defines the events (decided 2026-12-11) |
| Applications | Billing among sibling products | Seven applications on Drew's framework, with the measured split of SBL's code (§6) |
| Reporting | A part inside Billing ("Insights") | Its own application |
| Decline handling | Classification to be designed | Decided 2026-12-08: Payments-team mapping, network floor, merchant stop rules |
| Added scope | Usage and B2B as later phases | Usage, prepaid credits, quote states, account contacts and agent commerce written as requirements now (foundation from Phase 1) |
| Fulfilment operations | Not covered | Exceptions queue and bulk actions with preview |
| Vault | Interface items requested | Plus the first look at what is deployed (§13.2) |
| Names and paths | Left out for outside auditors | Included for Vrio's own team; security findings by number only |
