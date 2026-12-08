# Status and next step

Updated 2026-12-08. Read this first in a new session, after `CLAUDE.md`.

## Where things stand

- Planning is complete: `docs/plan/01`–`13`. Roadmap summary: https://claude.ai/artifact/CyjdP9TfyKW8TnB49iqbpj
- Decisions: `docs/decisions.md` (standalone build, nothing copied from sublytics, TypeScript core, standalone catalog, vault-agnostic, Vrio Billing drives the attempt loop).
- Step 1 (skeleton) and step 2 (local stack: Postgres 18.4 and DynamoDB Local in Docker, smoke test, integration job in CI) are done.
- **Current work (from 2026-12-05): business and functional requirements, plus an on-paper parity matrix** (every scenario the old code supports, its old result traced from code, and whether the new design gives the same result). Architecture, test tooling, pipeline and deploy belong to Vrio's AI framework, not to us (Drew, 2026-12-05; `docs/decisions.md`).

## Handoff 2026-12-08 morning — read this first

JB answered the doc 18 gap proposals (07:39) and answered item 3 at 07:44. **Recorded** 2026-12-08 in `docs/decisions.md` (with rejected options) and doc 18 §3; sign-in recorded (staff through Workspace; portal customers expected through Workspace, not decided, run sheet 1.6). Steps (a), (b) and (c) are done: requirements written on JB's go (FR-CUS-007, 009, 013; FR-PAY-001, 011, 017, 028, 035; FR-OFF-037; FR-FUL-002; FR-FND-013; FR-CAT-015), coverage full; Vault items added (run sheet 3.7 to 3.9, doc 17 §3). JB to confirm the choices listed in the decision entry. Next: (d). JB's answers, and the shape proposed back to him (he has not yet said "go" to writing):

1. **Customer portal:** Webdra is planning it; it already has working sign-in and user management and needs the order and account capabilities. Billing supplies the self-service API, the policies (which actions each customer may take) and signed one-click links. Rejected: a Billing-owned portal (duplicates Webdra's sign-in and pages).
2. **Cancel flows:** built on Webdra's funnel node builder, nodes being downsell pages. Billing supplies the actions the nodes call (pause, skip, swap, discount, frequency change), records the cancel reason and the outcome (saved by what, or cancelled) for retention reporting, and keeps a direct cancel action no funnel can hide. Rejected: a Billing "save policy" as rules (a second flow builder). To check: state auto-renewal limits on save attempts (California's current rule) before Webdra designs the flow.
3. **Several payment methods on file:** required, not optional; JB says it is critical for company operations as well as customers. Shape: several methods per customer, which method each subscription uses, a fallback order the collection policy may try, consent recorded when a method is saved. **Open question to JB:** what operations need beyond customer choice (staff moving a subscription to another card; automatic fallback after declines; routing by method type; ACH or wallets; other). Answer decides the requirement.
4. **Account updater:** Vault side. Billing listens for "payment method updated" and fires pending retries at once (already decided). Add to the Vault interface list (run sheet, doc 17 §3).
5. **Model-driven retry timing:** interesting, explore, not committed. FlexPay (partner) does AI dunning today and stays an option. Design: retry timing is a decision a partner or a later in-house model can supply, with Billing's recovery data available to it. No native model promised.
6. **Build-a-box:** needed, Phase 2 (Shopify apps do it). Selection UI is a Webdra page; Billing records each cycle's chosen items, prices the box with the catalogue's bundle rules, and links each item to its invoice line and shipment line. Before the requirement: research two or three Shopify box apps.
7. **Backup product when out of stock:** pursue. New out-of-stock policy option "substitute", from a merchant-named backup or a recommendation function (timeout and fallback), with customer consent where the plan requires it, recorded on the cycle.

**Next, in order:** (a) record 1–7 in `docs/decisions.md` with rejected options, and mark doc 18 §3 decided (update project copy `claude/18`); (b) get JB's answer on 3; (c) propose where the new requirements go (payment methods and the cancel guardrail in payments and offers; the substitute option on the out-of-stock policy; portal and cancel-flow actions in the self-service requirements), then write them on JB's go and run `python3 tools/requirements_coverage.py`; (d) build-a-box app research; (e) the 28 locally runnable "to confirm" scenarios (needs the old-system stack). Relays (JB's call): DEF-083 and DEF-084 ready; security findings 13 and 14 held. Drew session: `docs/notes/drew-session-run-sheet.md`.

## Competitor comparison (2026-12-08)

- `docs/plan/18-competitor-comparison.md`: 35 capabilities scored against seven vendor groups; verdicts ahead 6 (AI configuration only if built), par 18, gap 8, deferred 2, dropped 1. Doc 17 §6 now points to it.
- **Awaiting JB:** the eight gap proposals (§3.1 to 3.7 of doc 18). None is recorded as decided, and no requirement has changed; requirements follow once accepted.
- **Next:** the 28 locally runnable "to confirm" scenarios (needs the old-system stack running).

## Morning 2026-12-08 — read this first

- **Plan for outside audit:** `docs/plan/17-rebuild-plan-for-audit.md` (project copy `claude/17-rebuild-plan-for-audit.md`), shareable: no tenant names, infrastructure identifiers or security-finding details. **Version 2** folds in the first outside review (Appendix A lists each point: accepted, changed or corrected).
- **Decisions 2026-12-08** (`docs/decisions.md`): proration (next cycle by default), currency (price per currency), tax fallback (quote stays binding, reconciled), money order (discounts, tax, then credit), disputes and alerts (JB: merchants use Ethoca and RDR; explicit resolutions; RDR is a network credit; amends 2026-12-03), erasure, $0 compensating lines, cancel-vs-retry guard, compliance basis (FTC click-to-cancel vacated 2025-07-08; ROSCA and state laws), AI auto-approval limits, shadow run and rollback, kill criteria, decline-code ownership.
- **Disputes:** new FR-PAY-034; new defects DEF-082 (prevention alert refunds the whole remainder), DEF-083 (alert "no refund" counts as refunded), DEF-084 (provider alerts never stop the disputed charge's pending shipment), all read from code, to confirm on the local copy with `prevention_match` / `rdr_match` webhooks. Coverage: 84 of 84 defects, 320 of 320 parity rows.
- **Partners and alerts (later 2026-12-08):** partners such as Chargeblast integrate through the public API (JB); FR-PAY-034 rewritten as the partner contract with the field table; new FR-INT-011; security findings 13 (rewritten provider-neutral: Optimalalerts checks nothing) and 14 (hard-coded webhook key) recorded, held; DEF-082 Midigator-only (closed); DEF-084 widened; script `tools/oldsys/par_dis_alerts.py` (API path first, Optimalalerts for the connection path; first run invalid: wrong transaction row, fixed).
- **Requirements pass (2026-12-08):** every domain document points to `foundations.md`; 28 timed or event-driven requirements carry a "Built as" automation line (trigger, condition, deadline, action) and, where they run on time, a "nothing changed, nothing runs" acceptance test; FR-OFF-037 (cancel at period end offered, D10), FR-REP-007 (members published as they change) and FR-TEN-005 (due work by due time) corrected; "step" changed to "phase" in 11 places where it meant an offer stage (price, retry and pipeline steps kept); D8 wording and the pause-resume default (original schedule, as today) set. Tools: `review_sorting.py` reads decided status (self-test with a mutant) and splits defect confidence into confirmed, read from code and to confirm; `requirements_coverage.py` fails on leftover "proposed X" markers (self-test).
- **Doc 11 superseded by doc 17** (2026-12-08, `docs/decisions.md`); `CLAUDE.md` read-first updated.
- **Foundations (2026-12-08):** `docs/requirements/foundations.md`, FR-FND-001 to 015: actions, rules, automations (state re-checked in the action's transaction), plans compiled to building blocks, the delivery-to-payment chain, money values and order, small functions with fallbacks, events and webhooks, one public API, tenancy in the data layer, principles 3, 4, 6, 8 and 9 as tests. Domain documents are to point here (not yet done).
- **Production read for Drew, added:** API calls by partner key (endpoints, fields, frequency); active alert connections by type (Midigator, Optimalalerts, Transactclear, Chargebackdotcom).
- **Alert runs (2026-12-08, `par_dis_alerts.py`):** DEF-083 confirmed (alert with refund off counts 50.00 as returned; later refund refused; chargeback then counts it again: 100.00 on a 50.00 charge); DEF-084 confirmed (Optimalalerts alert refunds and cancels but the charge's shipment stays unposted; API with cancel_active_shipment cancels it); RDR recorded through the API then a second alert: refused (setting 8 off), no second refund; finding 13 confirmed locally (unauthenticated Optimalalerts webhook processed into a refund).
- **Next:** `foundations.md`; doc 11 revision; `review_sorting.py` decided status; competitor comparison (Appendix A, §14).

## Evening 2026-12-07 — read this first

- **Old-system runs** (`tools/oldsys/`, `python3 run_all.py [names]`): offers and billing 010, 015, 016, 019/020, 021, 027, 039, 041, 053, 055, 059, 061, 071, 075, 077, 083, 008, 038; customer 003. Confirmed: DEF-001 (held: ask why the 2024 fix was reverted), 002, 004 (critical, **relayed**), 007, 014, 015, 020, 024, 025, 040, 043; new DEF-077. Readings corrected: signup does not skip an inactive step 1; the charge-hour option comes from the step just charged. DEF-005 not reachable from the screens (imports only). PAR-OFF-022 resolved from code. 031 run: **DEF-021 confirmed** at signup and renewal (a $0 step billed the variation's $2.00; typing 0.00 as the step's variation price works around it). Still to write: 028, 062. Quantity discount "Buy 2 Get 1 Free" $60 off $60: explained from code (flat quantity discounts × quantity).
- **Decisions:** H1 (option 2) after running both blacklist paths; principle 9 "work follows change".
- **Cost:** doc 09 and the cost doc rewritten against Vrio's improved baseline (today ~$20.6K; Vrio's plan ~$17.4-17.9K; plus old-code fixes ~$16.0-16.5K; rebuild ~$2.5-4.7K, estimate). Measured: I/O 86% writes (marketing sync, catalog sync); load mostly request paths (list totals 11.5%, lookups 8.8%, revision writes 6.8%, offer lists 6.3%); about 1.12M job calls a day; Performance Insights call counts unreliable (`_diag/process-cost.md`).
- **Doc 16** (`docs/plan/16-work-follows-change.md`): all 63 timed processes plus request paths against principle 9; the second scheduler (jump-server crontab curling `/trigger/sns/v3` for 12 jobs whose rules are disabled; SNS with 0 retries).
- **Segments:** `docs/requirements/segments.md` (FR-SEG-001 to 006, S1 held) replaces marketing automations.
- **Security:** finding 10 (gateway request params in batch log; provisional), finding 11 (internal secret in ALB rule; provisional; in the Vrio message). Message sent to Vrio 2026-12-07 (Vrio aware of all of it): finding 11, the jump-server crontab and SNS retries, the DEF-001 revert, performance_schema, the logging check (finding 10). Awaiting answers.
- **Pricing inputs** (`docs/parity/pricing-inputs.md`): 39 inputs from code, 13 pricing paths, doc vs code differences, new readings N1 to N5 (N2 = DEF-078, staff item swap prices one unit: **confirmed** 2026-12-07, `par_pricing_n2.py`), run plan (proposal, about 60 to 90 runs). 028 first run (20:26 Eastern) took today from the UTC MySQL and shifted every cutoff a day; it still showed the cutoff day itself counts as passed (cutoff on PHP's today moved charge 2 from Jan 1 to Feb 1). Rerun with today from PHP's own signup date: **as read** (cutoff today or earlier moves charge 2 one month; the cutoff day counts as passed; "next" does not change charge dates).
- **Pricing pairs** (`docs/parity/pricing-pairs.md`): 78 pairs in 8 groups, 62 run. G2 signup override run: all as read (an override switches off quantity and promotional discounts, contrary to Vrio's doc; upsell-parent-priced offers are never treated as overridden). New input D11: a restricting quantity discount refuses other quantities at signup.
- **G4/G5 part A** (charge 1): all matched the `format_discounts` model; DEF-022 and DEF-027 confirmed.
- **G4/G5 part B** (renewals, retries): all totals matched the model; new DEF-079 (order-discount part not recorded on charges); order discount is per order (PAR-OFF-040 now a design gap).
- **G6 shipping:** all as read; DEF-010 and DEF-065 (narrowed) confirmed; new DEF-080 (offer-level shipping codes do nothing on profile shipping). G3 quantity: 3 pairs covered by earlier runs.
- **G7 tax and balance:** all as read; DEF-057 confirmed (merchant account rate overrides the campaign tax profile); posted tax does not carry to renewals; a balance does not lower tax. Company setting 6 (tax shipping) is on by default locally.
- **H2 renewal-side leftovers:** all as read; DEF-010 widened (step 1 quantity discount makes every renewal pay shipping; sticky left out) and DEF-027 widened (order, dunning, sticky still apply on renewals).
- **H1 signup-side leftovers:** DEF-023 confirmed; DEF-021 widened (blank vs 0.00 variation price); DEF-080 widened (recurring offer-level shipping codes do nothing on renewals with the campaign flag off).
- **H3:** two-step checkout as modelled; the local copy takes the weighted cart split (host `local`), so DEF-011's even split needs another host. Same offer posted three times kept one subscription silently. **Security finding 12 (provisional; message given to JB for relay 2026-12-07):** the charge-response permission check runs on `local`, `crm`, `lxcrm`, `srcrm` only; restricted API users elsewhere receive gateway fields.
- **Pricing review, local part done:** 62 of 78 pairs run; C1×P6 and P11 with variations read from code and left unrun with reasons (`pricing-pairs.md`). For Vrio: T2 (outside tax connection), G8 (host branches), DEF-011 on a non-`local` host, the per-unit-or-per-line question for flat quantity discounts, the local MySQL time zone.
- **062 run** (`par_off_062.py`, `par_off_062b.py`): all as read; new DEF-081 ("not on the initial shipment" uses this month's date of the delay rule: 2026-12-15 or 2026-12-01 for an order on 2026-12-07); recovered retries get their shipment (from the original attempt's date with a delay rule); on `local`/`demo`/`staging`/`shakerspoon` a test rule holds renewals behind the previous shipment. A suspected "no shipment after a recovered retry" was my setup (step 2 sells the seed's "QA Not Shippable" item), not a defect.
- **PAR-PAY-010 run:** DEF-052 confirmed (a retry re-reads the step price: a staff price of 12.00 became 15.00; an offer raised to 18.00 after scheduling made the retry 18.00).
- **Requirements coverage:** DEF-012, 013, 075, 077, 078, 079, 080, 081 added to requirements (FR-OFF-020, 030, 041, 055; FR-ORD-014; FR-CUS-007; FR-REP-001, 005), with "Today" lines updated from the runs. New tool `tools/requirements_coverage.py` (self-test with a mutant; also caught a hand-made removal): 81 of 81 defects and 320 of 320 parity rows covered. Run it after any change to defects, matrices or requirements.
- **Principles walkthrough complete (evening):** principle 1 decided by JB; principles 2 to 7 and every remaining held decision decided by Claude on JB's delegation (industry norm or better, easier to maintain, cheaper to run). All 60 decision rows in the requirements tables are now marked decided; eight changed from their proposals (F1 grouping recast as hold-to-consolidate after JB's point on back-to-back purchases; D3, D5, D18, K3, K4, N2, P9), with requirement text and acceptance criteria updated (`docs/decisions.md`). Waiting on data: P5, R1, K5, I2 (production read); D12, K2 (Vault fingerprints); T2, P9 switch-on (tenants); D7 migrated value. `tools/review_sorting.py` still titles them "held for JB": it does not read decided status yet. Coverage after the change: 81 of 81 defects, 320 of 320 parity rows.
- **Security finding 12:** relayed by JB 2026-12-07; the goal was to notify, no answer awaited (`docs/security-findings.md`).
- **Next:** requirements and doc 11 revision (apply the decisions throughout, not only the changed eight); teach `review_sorting.py` decided status; payments-and-routing "to confirm" rows on the local copy.

## Old system running locally (2026-12-07, afternoon) — read this first

The old system (sublytics, JB's clone at `~/sublytics`, 0a3a5a6db) runs on JB's Mac in Vrio's Docker stack. How it was set up, so it can be rebuilt:

1. Vrio developer keys (temporary, from the Vrio SSO portal's "Access keys") go in `~/.aws-vrio/credentials` under `[default]`. JB's own `~/.aws` is untouched (it holds his personal default and `scriptgate-prod`).
2. `docker/docker-compose.override.yml` in the sublytics clone (excluded through `.git/info/exclude`) mounts `~/.aws-vrio` in place of `~/.aws` for the `web` and `localstack` services.
3. PHP libraries: `docker run --rm -v "$PWD":/app -w /app composer:2 install --ignore-platform-reqs` in the clone. The start script never runs it; without `vendor/` the migrations fail and the web container restarts silently (`set -e`).
4. Batch jobs: seed `/admin/cron/instance_id` = `i-0123456vriodev000` in LocalStack SSM (`docker exec sublytics-localstack-crm2 awslocal ssm put-parameter ...`). Locally ENVIRONMENT is `developer`, so `Batch.php` reads that parameter and silently does nothing without it. Then `POST https://localhost/batch/<job>`.
5. Start in the background: `./local_development.sh start -d`; stop: `./local_development.sh stop`. Keys expire: refresh `~/.aws-vrio/credentials` and `./local_development.sh restart`.

Fix requests sent to Vrio: run `composer install` on start, make a failed migration print its error, add it to the README, seed the cron instance id. Not yet sent: set the local MySQL time zone to US/Eastern, as in production.

**Driving it:** `tools/oldsys/oldsys.py` (API as legacy user 2, SQL through `docker exec`, batch jobs, offline test cards 4111222233334444 approve / …5555 decline / …6666 prepaid). Test-card orders are flagged test and skip stock updates, tax commit, merchant volume and the subscription-capacity check: scenarios touching those need a sandbox gateway card. PHP runs on US Eastern time (`config.php` 28: UTC only for ENVIRONMENT development or staging; locally it is `developer`). **The local MySQL runs on UTC** (measured 2026-12-07: CURDATE gave the 8th at 20:26 Eastern), while production's 7 clusters use US/Eastern (parameter group `vrio-mysql8`, `time_zone` set by user; read 2026-12-07). About 40 SQL `NOW()`/`CURDATE()` uses in the app (delayed capture, one-per-customer period, expiries) therefore run 4 to 5 hours off locally and not in production; scripts take today from a date PHP wrote, not from MySQL. Fix request for Vrio: set the local MySQL `time_zone` to US/Eastern to match production. A renewal pays with the order's card, not the charge's.

**Results so far:** PAR-OFF-010 / DEF-001 confirmed (`tools/oldsys/par_off_010.py`, with a control). Next: the other ~19 locally runnable "to confirm" rows in offers and billing, one script each with a control, then payments and routing. Production-only questions sent to Vrio: one-time offers with a non-final step (002), $0 steps on items with variations (031), production PHP version (008), `quantity_discount` step column (038).

## Session handoff (2026-12-07) — read this one first

**Where we are:** the review is complete on paper and committed (5cd9f63): 11 matrices (321 scenarios), requirements per domain, cross-checks (every form, batch job, state-changing endpoint and money action placed), 318 citations checked, `docs/review-sorting.md` (59 decisions, 76 defects, 9 security findings, 66 to confirm). Sheet of all of it: https://claude.ai/artifact/DsdA3jXzp6q5e5rED9o6Dc (a copy as of 5cd9f63; rebuilt by `_diag/build_review_xlsx.py` on request).

**Next, in order:**
1. **JB walks the ten product calls one at a time** (`docs/decision-walkthrough.md`), starting with D2 (what "trial" means); then the seven principles, which settle most of the other 49. Claude records each answer in `docs/decisions.md` and the requirements tables.
2. **JB:** say whether security finding 4 was relayed with 1 to 3 (no relay status recorded).
3. **From Vrio (Drew):** a local running copy of the old system (the 66 to-confirm scenarios and the to-confirm defects); read access to production data (what is in use: P5, P9, R1); the Vrio Billing project in their framework (where requirements go and building starts; comes with Drew's walkthrough); Vault answers on card fingerprints and network references (D12, K2, P6).
4. **Claude, after the decisions:** update the requirements; write the Drew session run sheet; revise doc 11 with the refactor shape; after the runs, mark findings verified and relay in the sorting list's order.

**To commit (JB):** `git add -A`, then commit.

## Session handoff (2026-12-05, evening)

**Update since this handoff (2026-12-05, afternoon run):**
- Offers and billing requirements (step 2) drafted in 9803d44; D1 to D18 held until the whole review is done (JB, `docs/decisions.md`); D1's "Today" corrected from code.
- **Payments and routing parity matrix complete** (`docs/parity/payments-and-routing.md`, CSV and coverage from `tools/parity_matrix_csv.py payments-and-routing` then `tools/parity_coverage_payments.py`): 59 scenarios, 28 match, 16 intended change, 15 design gaps, 13 "to confirm". Coverage: 209 of 209 payment form fields, 22 of 22 business gateway settings (139 labels classified), 12 of 12 pipeline steps, 6 of 6 stages, 8 of 8 retry mechanisms. Rulesets moved to reporting.
- Defects DEF-046 to 060 added (60 in all); security findings 5 (routing API returns a gateway credential slot: Gr4vy key, Payarc and Revolv3 tokens) and 6 (processor portal passwords in plain text and exports). Finding 5 relayed by JB 2026-12-05 (exception to the hold); waiting for Vrio's answer. Findings 6 to 9 (7, 8 and 9 provisional) held.
- JB asked the review to run without him watching: Claude continues batch after batch, keeps this section current, and schedules its own resumption. JB commits when convenient.

**To commit (JB, from `~/Projects/vrio`; regenerates the CSVs first):** `python3 tools/parity_matrix_csv.py payments-and-routing`, `python3 tools/parity_coverage_payments.py`, `python3 tools/parity_matrix_csv.py orders-and-subscriptions`, `python3 tools/parity_coverage_orders.py`, `python3 tools/parity_matrix_csv.py catalogue`, `python3 tools/parity_coverage_catalogue.py`, `python3 tools/parity_matrix_csv.py campaigns`, `python3 tools/parity_coverage_campaigns.py`, `python3 tools/parity_matrix_csv.py notices-and-events`, `python3 tools/parity_coverage_notices.py`, `python3 tools/parity_matrix_csv.py integrations`, `python3 tools/parity_coverage_integrations.py`, `python3 tools/parity_matrix_csv.py fulfilment`, `python3 tools/parity_coverage_fulfilment.py`, `python3 tools/parity_matrix_csv.py customer`, `python3 tools/parity_coverage_customer.py`, `python3 tools/parity_matrix_csv.py reporting`, `python3 tools/parity_coverage_reporting.py`, `python3 tools/parity_matrix_csv.py tenant-settings`, `python3 tools/parity_coverage_tenant.py`, `python3 tools/parity_crosscheck.py`, `python3 tools/verify_citations.py`, `python3 tools/review_sorting.py`, then `git add -A`, then commit.

- Payments and routing requirements drafted: `docs/requirements/payments-and-routing.md`, FR-PAY-001 to 032, decisions P1 to P13 (held); every PAR-PAY row and DEF-046 to 060 is covered by a requirement (checked by script).

**Next, in order:**
1. ~~Payments and routing requirements.~~ Done.
2. Orders and the subscription lifecycle beyond offers (denominator set: 89 forms, 775 fields, five batches; `docs/parity/orders-and-subscriptions.md`; tool `tools/parity_coverage_orders.py` with three mutant-proved guards; batch 1, placing an order, drafted: PAR-ORD-001 to 012, DEF-061; fields 86 of 775; batch 2, the order record, drafted: PAR-ORD-013 to 024, DEF-026 widened to order discount and shipping profile changes; fields 286 of 775, statuses 5 of 10; batch 3, subscription actions, drafted: PAR-ORD-025 to 038, DEF-062 (archiving a subscription stops its renewals); fields 392 of 775, statuses 10 of 10; batch 4, the transaction record, drafted: PAR-ORD-039 to 052; fields 729 of 775; batch 5, gift cards and balances, drafted: PAR-ORD-053 to 057, DEF-063; **orders matrix complete**: 57 rows (39 match, 11 intended change, 7 design gaps), fields 775 of 775, statuses 10 of 10; orders requirements drafted: `docs/requirements/orders-and-subscriptions.md`, FR-ORD-001 to 017, decisions O1 to O6 (held), every PAR-ORD row covered (checked by script, mutant caught); **catalogue** (`docs/parity/catalogue.md`, denominator 50 forms, 604 fields; tool `tools/parity_coverage_catalogue.py`): batch 1, items, products and options, drafted: PAR-CAT-001 to 012; fields 244 of 604; batch 2, discounts and promotions, drafted: PAR-CAT-013 to 018, DEF-064; fields 324 of 604, types 4 of 4; batch 3, profiles, drafted: PAR-CAT-019 to 023, DEF-065 (orders outside every shipping tier ship free), DEF-058 widened; fields 431 of 604; batch 4 drafted: PAR-CAT-024 to 029; **catalogue matrix complete**: 29 rows (18 match, 6 intended change, 5 design gaps), fields 604 of 604; catalogue requirements drafted: `docs/requirements/catalogue.md`, FR-CAT-001 to 013, decisions K1 to K5 (held), every PAR-CAT row covered (script, mutant caught); **campaigns** (sales channels) complete: `docs/parity/campaigns.md` 12 rows (8 match, 2 intended change, 2 design gaps), 198 of 198 fields traced or listed out with a reason (tool `tools/parity_coverage_campaigns.py`, five guards proved), requirements `docs/requirements/campaigns.md` FR-CMP-001 to 005, decision C1 (held); **notices and events** complete: `docs/parity/notices-and-events.md` 6 rows (3 match, 1 intended change, 2 design gaps), 139 of 139 fields traced or listed out (tool `tools/parity_coverage_notices.py`, five guards proved), DEF-066 (abandoned-checkout messages ignore opt-in), security finding 7 provisional (unsigned IDs in notice links; to confirm), requirements FR-NOT-001 to 006, N1 and N2 held; **integrations** complete: `docs/parity/integrations.md` 18 rows (115 connection libraries in 15 outcome groups, each with its new owner; 179 form fields traced or listed out; tool `tools/parity_coverage_integrations.py`, guards proved), requirements FR-INT-001 to 010, I1 to I3 held; **fulfilment release** complete: `docs/parity/fulfilment.md` 16 rows (9 match, 4 intended change, 3 design gaps; 6 to confirm), 176 of 176 fields of 22 forms traced or listed out (tool `tools/parity_coverage_fulfilment.py`, five guards proved), DEF-067 (removing a shipment item with refund refunds the whole charge) and DEF-068 (business transit days), requirements `docs/requirements/fulfilment.md` FR-FUL-001 to 009, F1 to F4 held, every PAR-FUL row covered (script, mutant caught); **customer** complete: `docs/parity/customer.md` 11 rows (4 match, 4 intended change, 3 design gaps; 4 to confirm), 208 of 208 fields of 21 forms traced or listed out (tool `tools/parity_coverage_customer.py`, five guards proved), DEF-069 (deleting a customer leaves subscriptions renewing), DEF-070 (checkout overwrites an existing customer's profile), DEF-066 widened, security finding 8 provisional (legacy salted SHA-1 password hashes), requirements `docs/requirements/customer.md` FR-CUS-001 to 011, H1 to H3 held, every PAR-CUS row covered (script, mutant caught); **reporting** complete: `docs/parity/reporting.md` 10 rows (5 match, 3 intended change, 2 design gaps; 3 to confirm), 249 of 249 fields of 22 forms traced (tool `tools/parity_coverage_reporting.py`, five guards proved), DEF-058 widened (QBOPS grouping, capture hosts, malemd warehouse rule), security finding 9 provisional (report index hints written into SQL as posted; Vrio's 2026-10-20 fix pinned four other fields), requirements `docs/requirements/reporting.md` FR-REP-001 to 011, R1 and R2 held, every PAR-REP row covered (script, mutant caught); **cross-checks** done: `docs/parity/cross-checks.md`, tool `tools/parity_crosscheck.py` (eight guards, each proved by a mutant): 352 of 352 forms, 63 of 63 batch jobs, 129 of 129 routable state-changing API endpoints and 20 of 20 money actions placed; what it found was added: counters and scheduled reports to reporting (300 fields, PAR-REP-011), a new **tenant settings** matrix (`docs/parity/tenant-settings.md`, PAR-TEN-001 to 008, 52 fields; requirements FR-TEN-001 to 007, T1 and T2 held), PAR-ORD-058 bulk updates, PAR-CUS-012 merging customers, PAR-PAY-060 route testing, PAR-CAT-030 deleting items, DEF-071 to 076, DEF-069 widened; **all domains drafted**); **verification (what can be done without the old system running):** `tools/verify_citations.py` checks all 318 code citations in the defects, security findings and matrices against `sublytics` (every `Class::method` exists, every `File.php` line is inside the file; 0 failed; guards proved by mutants); **sorting:** `docs/review-sorting.md`, generated by `tools/review_sorting.py`: 59 decisions held, 76 defects by impact (none relayed), 9 security findings (1, 2, 3 and 5 relayed; 4 has no relay status recorded; 6 to 9 held), 66 scenarios to confirm with Drew on a running copy; **next:** JB reviews the sorting list; the Drew session runs the 66 "to confirm" scenarios and the "to confirm" defects; then relays go out in the order the sorting list gives (money and billing first)); catalogue beyond the offer; campaign settings that change billing; notices and events; integrations (outcome level); fulfilment release; customer; reporting (rulesets land here); cross-checks against the API and the batch job inventory.
3. Then verification and sorting, as decided 2026-12-05.

**Offers and billing parity review: all seven batches drafted** (`docs/parity/offers-and-billing.md`, generated `offers-and-billing.csv` and `offers-and-billing-coverage.csv`; sheet https://claude.ai/artifact/B7yeogfL2bW4xNV9meUPuX, copied from the CSVs). 90 scenarios: 42 match, 36 intended change, 11 design gaps, 1 moved to integrations. Coverage: capabilities 40 of 40, interaction rows 36 of 39 (3 routing rows belong to the payments domain), form fields 199 of 199 (offer, offer cycle, subscription record). "Covered" means traced in a row; 24 rows are marked "to confirm" and need a run on the old system.

**Defects:** `docs/defect-findings.md`, 45 entries (DEF-001 to 045), each typed, with trigger, impact, confidence and rebuild rule. Nothing relayed: JB holds all relays until the whole review is done and findings are verified (decisions 2026-12-05). DEF-038 and DEF-041 are flagged to consider for `security-findings.md` at sorting time.

**Tools:** `tools/parity_matrix_csv.py` (matrix document → CSV) then `tools/parity_coverage.py` (coverage list), run from the repository root after any change to the matrix. They analyse review documents only; no product code.

**Design gaps for JB at the recast (each has a proposed fix in its row):** 013 ($0 signup card check), 014 (trial flag), 025 (customer frequency scope, past dates), 026 (next date in the past, catch-up rule), 027 (event-started schedule timeout), 030 (signup price override scope), 039 (sticky dunning discount duration), 057 (one per card needs a card fingerprint from the provider), 059 (cancel missing from the catalogue, proposed C41), 070 ("days before" notice catch-up), 083 (what retiring an offer blocks). Also doc 14 §6 questions 6 and 7: both proposed defaults differ from today (048, 052).

**Doc 14 corrections:** 32 listed at the end of the parity document, to apply in the recast.

**Next, in order:**
1. JB locks this section; commit.
2. Doc 14 recast into the requirement format (status 2026-12-05 afternoon, next step 2), fed by the matrix and its corrections; add C41 cancel and the parity requirement.
3. Payments and routing next (the 3 routing interaction rows start it), then subscription actions outside offers, notices and events, integrations (PAR-OFF-087).
4. Drew session list unchanged (afternoon handoff), plus: the 24 "to confirm" rows as the first run on their local setup.

## Session handoff (2026-12-05, afternoon)

**Uncommitted at the start of this handoff, committed with it:** `docs/plan/14-offer-model-proposal-v1.md` (now with §2.7 third pass, §2.8 one place per concept, §9 items 8 to 10; project copy `claude/14-offer-model-proposal-v1.md` matches), `docs/notes/sublytics-scriptgate-connection.md`, `docs/status.md`, `docs/decisions.md`.

**Direction from Vrio (Drew, 2026-12-05), which changes what we produce:**
- Claude does no direct AWS writes, ever (enforced for everyone). We never asked for any; the earlier "skeleton through his branch" idea is dropped until his walkthrough next week.
- Keep our work at business and functional requirement level. Do not architect solutions: development, unit tests, end-to-end tests and deploy follow Vrio's AI framework. He will clone their standards to create the Vrio Billing project; its `CLAUDE.md` then guides the work. Goal: requirements go straight into their framework from inception, with nothing to port (unlike CommerceCloud).
- Recorded in `docs/decisions.md` (2026-12-05 entry).

**What that changed:**
- **Dropped from our side:** the scenario-checker code in `tools/`, the scenario-to-old-settings translator, the fake-clock approach for the old system, pipeline and repo-shape work, AWS service choices. The core loop (Proposal v1 in `decisions.md`) is to be restated as functional flows, not architecture.
- **Kept, as requirements:** capability catalogue, measured current behaviour, one place per concept (the rule, not our entity design), every UX action through the API, the merchant simulation ("run 12 months on this offer") as a product feature, scenarios as given / when / then acceptance criteria.
- **Proof of parity kept (JB, firm):** written as a migration requirement (every acceptance scenario runs on old and new before any merchant moves; results match or each difference is justified as a fix or an intended change). Their framework tests new code against its own spec; nothing in `vrio-framework-and-standards` compares against a legacy system, so it is a gap to raise with Drew, not something already solved.
- **Running the old system ourselves:** checked (`docker/localstack-entrypoint.sh`): the local stack needs a LocalStack Pro token, the real Vrio API key, and QA and partner parameters from Vrio's AWS. A stripped billing-only copy (no AWS, made-up data, fake gateways) is possible, roughly 2 to 4 days, but held: Drew asked for time on local, a homemade copy can disagree with theirs, and the requirements do not depend on it. Running PHP in the browser (WebAssembly) was raised by JB: same objections, more stubbing; not pursued.

**Requirement format (agreed shape, walked with JB):** one document per domain; each requirement has business need, numbered "the system must" statements, measured current behaviour with code references, given / when / then acceptance criteria, and a "covers" line (capabilities, interaction rows, old fields). Example walked: FR-OFF-012 "A plan can end after a set phase" (adds a "plan completed" event, which the old system lacks).

**Next, in order:**
1. **On-paper parity matrix for offers and billing** (JB said go): scenario catalogue from the 40 capabilities, 39 interaction rows (§2.5 to §2.7) and 121 fields, combined where they interact; per scenario the old result traced from code (marked read from code or to confirm) and the new design's result; verdict match, intended change (with why) or design gap (fix the design). Record in the repo; also a sortable sheet for JB. Walk the first batch with JB before doing the rest.
2. Doc 14 recast into the requirement format, fed by the matrix; add the parity requirement.
3. Then payments and routing, subscription actions, notices and events, in the same way.
4. For Drew's session next week (JB's list): how parity against Sublytics is proven and who builds it; a run of the 10 §9 items by their team or through their local setup; where our requirements docs go in the new project; whether our repo rules carry into their `CLAUDE.md`.

**Still open for JB:** doc 14 §6 questions 1 to 7; core-concepts draft decisions; M8 money rules; import ownership.

## Session handoff (2026-12-05, morning)

**Committed already:** `62af1d4` (admin in Workspace via the public API; scope covers Vrio and sister services; 2026-12-04 handoff) and `3b98b4a` (Proposal v1 core loop; first version of the ScriptGate note).
**Uncommitted (JB holding commits until verified):** `docs/plan/14-offer-model-proposal-v1.md` (also in the project as `claude/14-offer-model-proposal-v1.md`), `docs/notes/sublytics-scriptgate-connection.md` (account-wide block, JB's settled points), `docs/status.md`.

**Access:** as on 2026-12-04, plus `~/Projects/scriptgate` (read only) and the "AWS Vrio Production" connector (its own account, role `Vrio-Claude-AIAgent-ProdRole`; only the identity check run).

**Done since the 2026-12-04 handoff:**
- Core loop recorded as **Proposal v1**, not a decision (JB: nothing is "decided" until tested). Measured fit: all 1,408 routable methods have a home (`_diag/process-fit/`).
- Merchant-specific branches explained (`_diag/tenant-branches-explained.md`): mostly features trialled with one merchant; FlexPay is live (decline recovery for merchants on Recurly, Chargebee, Ordergroove, Sticky, Zuora); Quickbox is not live; the `admin` install is Vrio billing its own merchants (plan price, $0.015 per transaction and 0.08% of revenue on three plans, $3,500 minimum otherwise).
- ScriptGate connection designed for Sublytics as an account-wide inbound payment block under Other Connections (`docs/notes/sublytics-scriptgate-connection.md`); JB: checkout continues if ScriptGate is unavailable; no per-campaign off switch, a possible exclusion list later. JB asked the Vrio team for development access to build and test it.
- **Offer model Proposal v1** (doc 14): 40 capabilities from the code (not usage, JB 2026-12-05), the model (product, price, versioned offer with phases, schedule, fulfilment plan, policies, subscription, rules on events), all 121 offer and cycle form fields mapped, §2.5 and §2.6 interactions measured from code (final beats loop; final only on success; staff final versus reactivation; price override sets the first charge only, correcting doc 05; routing on the offer is dead code; recovered declines can move the billing day; renewal shipping adds cycle and campaign shipping), §9 seven items to prove on a running copy.

**JB's direction (2026-12-05):**
- 100% coverage of the old system's capabilities is the bar for stress-testing the new design.
- **Differential testing:** one scenario format, run against the old system (local Docker) and the new (simulator, then Lambda); every difference classed as a new-system bug, an old-system defect with the measurement, or an intended change with its decision; a coverage checker fails while any capability, interaction row or field lacks a scenario; pairwise combinations; mutants for the harness.
- **One place per concept:** shipping as one rate-rule component (conditions on product, quantity, weight, destination, phase, subtotal, channel), not cycle plus campaign plus flag; the same test for discounts, notices and prices.
- Deploying into Vrio's environment should take little effort; the code moves without rewrites, the first deploy will need some parameter and permission fixes.

**Waiting on others:**
- Vrio team: developer AWS access for the local Sublytics Docker stack (it reads `/vrio/developer/localstack/auth/token` and other developer parameters through the mounted `~/.aws`); batch jobs then run locally without the production cron lock (`Batch.php` line 33).
- Drew: said we don't need the framework (FAS) tools and asked what the skeleton and pipeline are. Reply drafted (skeleton = one Lambda, one unit test, one end-to-end test, parameterised template; Claude gets no new access; three questions on what his pipeline needs, which non-production environment, and constraints). **The repo reshape to the framework layout is on hold until he answers.**

**Next, in order:**
1. Third pass from code into doc 14: tax at schedule versus process time, pause, unpause and expiry dates, notice timing, gift claims, discounts with upsells; add the "one place per concept" principle and the shipping rate-rule sketch.
2. Scenario format and coverage checker (every capability, interaction row and field gets a scenario ID marked "not run"), with a mutant.
3. When the local stack is up: the old-system driver; run §9 and record the results in doc 14.
4. When Drew answers: set up the repo to his pipeline's contract; the skeleton through his branch early.

## Session handoff (2026-12-04)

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
- Product defects (not security) go in `docs/defect-findings.md` (from 2026-12-05): type, trigger, impact, confidence, rebuild rule, relay status. Nothing is relayed until verified (JB, 2026-12-05); money-impact findings carry a held paste-ready draft.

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
