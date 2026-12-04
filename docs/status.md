# Status and next step

Updated 2026-12-04. Read this first in a new session, after `CLAUDE.md`.

## Where things stand

- Planning is complete: `docs/plan/01`–`13`. Roadmap summary: https://claude.ai/artifact/CyjdP9TfyKW8TnB49iqbpj
- Decisions: `docs/decisions.md` (standalone build, nothing copied from sublytics, TypeScript core, standalone catalog, vault-agnostic, Vrio Billing drives the attempt loop).
- Step 1 (skeleton) and step 2 (local stack: Postgres 18.4 and DynamoDB Local in Docker, smoke test, integration job in CI) are done.
- **Current work: the capability inventory** of the old Vrio CRM (`docs/inventory/`). Step 3 (money spec) is paused until the inventory shows what the old system does with money.

## Session handoff (2026-12-04) — read this one first

**Access:** as before, plus `~/vrio-workspace` connected read only. AWS: the "AWS Sublytics Production" connector (load the `aws-mcp` skill first; sessions last about an hour). It is the legacy Sublytics account only. Vrio Security (Drew) will not grant SSM values, Secrets Manager or EC2 access in it (PCI / SOC 2, least privilege); every further permission is one consolidated, justified list. Vrio Billing's future home is the Vrio environment, which holds every application except Sublytics; its setup is Drew's, and he has asked for no input on it.

**Done:**
- Production discovery, read only: `_diag/production-discovery-2026-12-04.md` (gitignored; no account IDs). AWS bill $16.8K in November; Firebolt $13,750 a quarter through Marketplace; database $10.9K (7 Aurora MySQL clusters, 12 instances mostly r5, about 12.5 TB, 35-day backups, no reservations anywhere). Step 1 savings re-estimated at about $4–5K a month; Aurora I/O-Optimized rejected (about $0.8K a month dearer).
- Batch schedule: EventBridge → SNS `vrio-jobs` → `master.vrio.com/trigger/sns`. Renewals (`process`), capture, ship and responder are disabled there; Drew says the other batch jobs run on the EC2 batch servers (not visible to us).
- Production databases: one per merchant (`vrio-<subdomain>`, `config/database.php`); 159 `/vrio/<name>/db` parameter names (includes environments).
- `_diag/production-aggregate-queries.sql`: read-only aggregate queries (sizes, largest tables, live types of the 23 floating-point money columns, batch runs per merchant from `cron_activity`, currencies per merchant), tested on MariaDB 10.11 against a fixture with a write mutant; for someone with database access.
- Vrio Workspace reviewed (`~/vrio-workspace` at `666ebcb`): every Vrio project is seeded from `vrio-framework-and-standards` and syncs through a `framework-and-standards` branch; Bitbucket → CircleCI; SAM, Node 22, strict TypeScript, Playwright e2e as a deploy gate, LocalStack; sign-in through accounts.vrio; applications register in the framework (Sublytics is a "coming soon" entry).
- Decided (`docs/decisions.md`): admin screens in Workspace with every action through the public API; Vrio Billing manages the billing of Vrio and its sister services.
- Security team doc for AWS access: https://claude.ai/artifact/X2LEak2DfDHUeG5ZJ14E9L (now out of date; becomes the consolidated request for the Vrio account).

**Next, in order:**
1. Send Drew the closing note (no new Sublytics permissions; ask Ryan for batch job names and times; the query file for someone with database access).
2. JB to decide: reshape this repo to the framework's layout now (proposed: yes, before step 3, staying in JB's environment), which would supersede "Build standalone, portable to Vrio later". Get `vrio-framework-and-standards` read only first.
3. Ledger steps 1 to 3 as listed below.
4. When the Vrio account exists: one consolidated permission list with a reason for each item.

## Session handoff (2026-12-03, end of second session)

**Access:** `~/Projects/vrio` read and write; `~/sublytics`, `~/Projects/vrio-api` and `~/Projects/commercecloud-catalog` read only (hard rules). Tests and lint run in a Linux scratch copy (`~/scratch-vrio` in the session shell) because the repo's `node_modules` are macOS; extract test runs go to `_diag/runN` (last: `run28`).

**Done this session (all committed, last `1042eaa`):**
- Code-based inventory complete: screens, columns, reports, exports, legacy API, events, notices, tenant branches, money, batch jobs, placeholders and postbacks, `api.vrio.app` routes and schemas (`docs/inventory/README.md`).
- The extractor now reads `config/routes.php`. Correction: `order/doProcessPaypal` (and Afterpay, Sezzle) run `order/doProcess3ds`; nothing is missing. 10 allowlisted endpoints really have no method. Four screens have a second address (`subscription`, `partial_order`, `credit`, `item_bundle`). Lesson: check routing before calling anything missing.
- Competitor capabilities (`docs/inventory/competitor-capabilities.md`): Stripe Billing, Chargebee, Recurly, Zuora, Recharge, Sticky.io, Konnektive, by concept, every row with a measured old-system answer and a proposal. Gaps, parity outcomes and where the old system is ahead are listed at the end.
- Decisions (`docs/decisions.md`): parity means the outcome, not the mechanism, and every integration uses one defined process (published API in, versioned webhooks out, vendor adapters in rETL); activity after a payment is one dispute record per transaction, money moved only by Vrio Payments.

**Next, in order:**
1. **Production, read only (JB has AWS read access from 2026-12-04):** batch schedule (EventBridge or cron), live merchants (`/admin/clients/domains` in SSM), `api.vrio.app` usage, database sizes, costs. Aggregates only; no customer records; no account IDs or regions in the repo. Main question: which merchants rely on each parity outcome, which sets the migration order.
2. **Ledger, step 1:** generate one row per measured output (screens, columns, reports, exports, API endpoints, events, notices, batch jobs, routes, competitor rows), each with empty slots for disposition, public API operation (or "screen only" with a reason), phase, the four migration answers and guardrails. Old integrations become one row per outcome, never a connector to rebuild.
3. **Ledger, step 2:** a coverage checker that refuses to pass while any measured output has no ledger row, with a mutant.
4. **Ledger, step 3:** dispositions by concept, starting with subscriptions and dunning.
5. When the newer sublytics code passes QA: re-run the extract and record differences.

**Still for JB:** the five decisions in `docs/inventory/core-concepts-draft.md`; the fixed flow backbone; the name "sales channel"; import ownership; agreement on money contract additions M8. Send the Vrio team questions (drafted earlier; the PayPal question is answered, drop it).

## Session handoff (2026-12-03, end of first build session, superseded)

**Access in the next session:**
- `~/Projects/vrio`: this repo, read and write.
- `~/sublytics`: connected for reading only (hard rule 11). Code at `0a3a5a6db`. Newer code is waiting on the Vrio team's QA; when JB pulls it, re-run the extract and record the differences.
- Demo admin: `https://preview.vrio.app` in the built-in browser, signed in by JB as user 4 (administrators group). Read only: list, add, edit and view pages; no form submits or action buttons. Seven operator modules refuse even this user (`docs/inventory/hidden-screens.md`).

**Inventory so far (`docs/inventory/README.md` has the method):**
- `npm run inventory:extract -- 0a3a5a6db` writes `generated/controller-methods.csv` (1,408 routable methods; 566 render screens) and `generated/fields.csv` (7,058 declared field definitions, 6,733 live: 5,799 form fields, 401 list columns, 533 search filters; with list-column flags), refusing to write if a parsed count differs from an independent count.
- `hidden-screens.md`: 37 controllers with screens no menu links.
- `screens-capture.md` and `generated/screens-captured.json`: 234 admin pages captured read only; 795 fields on screen, about 1,260 declared fields not seen.

**Next, in order:**
1. ~~**Extractor: list-column flags.**~~ Done 2026-12-03 (`docs/inventory/README.md`, second run). Correction to this handoff: `Search.php` holds search filters, not columns. Columns come from any record handed to a list view with `display` true, which includes 1,820 form fields in `Fields.php` as well as the 370 in `Search_fields.php`. 325 of the 7,058 definitions are commented out; 6,733 are live. Sales offers 48 columns (not about 55) and the code matches the 14 the capture saw.
2. **Core concepts:** drafted (`docs/inventory/core-concepts-draft.md`) and revised with JB 2026-12-03 (six decisions in `docs/decisions.md`: outputs and API parity; storefront dropped and sales channel; flows of nodes; migration in the ledger; guardrails and pivot module; data design before money). Open for JB: the five decisions in the draft, fixed backbone or free canvas, the name "sales channel".
3. **Measure the remaining outputs** (`docs/inventory/README.md`, "Outputs to account for"): reports done 2026-12-03 (91 reports, 1,489 live metrics, 455 dimensions; replay of migration changes checked against the live P&L picker, 83 of 85 match; 34 dimension IDs with no definition in code to check live). Exports done 2026-12-03 (78 export calls, 1,271 exported columns; formats CSV, Google Sheets, S3 part files). Legacy API done 2026-12-03 (267 endpoints; 141 allowed but undocumented; security finding 4: password in URLs). `api.vrio.app` waits on access. Events and notices done 2026-12-03 (36 event types, 25 in merchant webhooks; 28 notice slots); postbacks, push data, channels and templates still to map. `api.vrio.app` done 2026-12-03 (a proxy to the legacy API: 161 routes, 73 schemas; `POST /orders/{id}/complete` forwards to `order/doProcessPaypal`, which `config/routes.php` sends to `order/doProcess3ds`; corrected 2026-12-03 after the extractor learned to read the routes file). Notices, postbacks, staff alerts and files done 2026-12-03 (372 placeholders; `order_postback` replaces none; delivery Email and Text only; no document generation). **Code-based inventory complete.** Batch jobs done 2026-12-03 (63 jobs; outputs three calls deep; schedule outside the repo, live merchant list in `/admin/clients/domains`). Money done 2026-12-03 (161 money columns, 23 floating point including the renewal price `offers_cycle.offer_cycle_price`; measured against CommerceCloud's M1 to M7: fails M1, M2, M5, M6, M7). Tenant branches done 2026-12-03 (1,826 gates; 62 merchants in 504 branches; `parasio`/`paraiso` and `fp` answered by JB; import ownership open in `docs/decisions.md`). Still to do: API request and response shapes; outbound events and webhooks; customer notices; staff alerts; generated files; batch job effects; money movements; tenant-specific branches listed per tenant. Then competitor capabilities (Stripe Billing, Chargebee, Recurly, Zuora, Recharge, Sticky.io, Konnektive): what the old system lacks.
4. **Ledger and coverage checker:** one row per output, with concept, disposition, public API operation, phase, the four migration answers and the concept's guardrails; the checker fails on a missing row, a kept row with no API operation, or a blank migration answer; its mutant deletes a row.
5. **Data design document** (events, raw and normalized values, late outcomes linked to attempts, storage tiers, deletion model, semantic layer, AI access, and the money contract: CommerceCloud's M1 to M7 plus the proposed M8 additions in `docs/decisions.md`), then step 3 (money spec), steps 4 and 5 (interfaces, database tests), then architecture, cost and migration documents.

**Split decided 2026-12-03:** Vrio Payments (security team: cards, gateways, inbound payment API) and Vrio Config (this repo). `api.vrio.app` is the second codebase (a proxy to the legacy API); repository `~/Projects/vrio-api` connected read only.

**Needs production, read only (ask when ready):** live column types of the 23 floating-point money columns; which merchants have more than one currency; API calls per endpoint per merchant; webhook and push-event subscribers per merchant; which tenants are live; transactions per tenant per month; history size; peak concurrent report queries; which reports and dashboards are used.

**CommerceCloud:** `~/Projects/commercecloud-catalog` connected read only on 2026-12-03 to align the flow builder with the funnel builder (`docs/FUNNEL-CORE-2026-10-04.md`). Read, `grep` and `find` only; no git, installs or writes there.

**Ways of working agreed this session:**
- Answer from the code or the live screens before asking JB; ask only for what neither can show (a login, a business decision).
- Raise any considerable security risk the moment it is found, with a paste-ready message for the team, and record it in `docs/security-findings.md`.
- Product defects (not security) go in the inventory docs; six demo pages fail with HTTP 500 on load (`screens-capture.md`), not yet relayed.

## Decided 2026-12-03

- Vrio Billing is vault-agnostic; Vrio Vault is the first payment provider. Vrio Billing drives the attempt loop. Names fixed in `CLAUDE.md`. Three questions for the security team in doc 03 (items 9 to 11).
- Whiteboard of the attempt loop: https://claude.ai/artifact/AUBzNzJhbysAkC7TMBNWJd

## Raised by JB 2026-12-03: completeness is the acceptance bar

The team judging the rebuild will reject it unless every capability of the old Vrio CRM, in code and in its screens, is shown to be accounted for: kept, merged into a core concept, moved to another product, or dropped with a reason. Plan in progress; see the next steps.

## Security findings to relay now

`docs/security-findings.md`. Finding 1 (2026-12-03): credentials and private keys in `sublytics` history. Relayed; the team confirmed all were already revoked. Closed.
Finding 2 (2026-12-03): money-moving actions (refund, void, chargeback, credit and others) skip the permission level check because unlisted methods fail open. Relayed; the team reports it fixed in newer code. Closed.
Finding 4 (2026-12-03): the legacy API's documented sign-in sends the user's password in the query string (25 of 27 GET operations). Open; relay now.
Finding 3 (2026-12-03): the report controller takes the user whose data scope applies from the request body (`user_id` with `counter_id` or `graph_type_id`; `export_user_id` with `export`), so a restricted user can read unrestricted report data. Relayed; the team reports it fixed in newer code. Closed.

## Known stale spots

- `docs/plan/11-vrio-rebuild-proposal.md` still says the repo is seeded from Vrio's framework and runs inside Vrio's AWS. Superseded by `docs/decisions.md` (standalone, portable later). Fix in proposal v2.
- `docs/plan/05` lists inventory and product-record ownership as open. Both decided in `docs/decisions.md`.
- `docs/plan/02` and `11` treat Vrio Vault as the only vault and leave open who drives the loop. Superseded by the 2026-12-03 decisions.

## Phase 0 steps (from `docs/plan/12-phase-0-test-plan.md`)

1. ~~Step 2: local stack.~~ Done.
2. Step 3: money rules spec, money type, allocation, golden files, mutant; remove `passWithNoTests`; mutation testing in CI. **Paused for the inventory.** Proposed rules are in the session notes of 2026-12-03: amounts as `bigint`; fixed currency list from ISO 4217; largest-remainder splits; payer-named invoices first, then oldest due date; partial payment proportional across an invoice's lines (to confirm with JB's bookkeeper); round half away from zero for rates.
3. Step 4: interfaces (storage, provider-neutral payment provider stub plus a Spreedly-shaped fake, clock).
4. Step 5: tests T2, T3, T5 on both databases.
5. Then a new AWS account in JB's organization for T7 (in us-east-2), T8, T10; then the decision memo.

## Still to write (documents, not blocking Phase 0)

Proposal v2 with the reviewer log; vault contract update (doc 03); compliance and retention table.
