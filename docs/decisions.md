# Decision log

Each entry: what was decided, what was rejected and why. Newest first.

## 2026-12-07 — H1: blocking a customer, and what a chargeback does (JB)

- **Decided (JB), option 2:** "blocked" has one meaning however it is set: no new orders. When staff block a customer they choose what happens to existing subscriptions: stop all future charges and shipments, or select which to stop. A chargeback (or dispute alert) stops the disputed subscription and does not block the customer by itself; it shows staff the customer's other subscriptions with the warning that a further dispute is likely, so they decide whether to block. Refunds, disputes and required notices continue for a blocked customer. Open: the default selection when blocking (proposed: all subscriptions selected, staff deselect to keep).
- **Why (measured 2026-12-07, `tools/oldsys/par_cus_003.py`, and JB's manual test on customer 1313):** today the word "blacklist" is two controls with different effects. The customer edit checkbox (help text: "blocked from future orders") sets the flag and cancels nothing: both subscriptions kept renewing and billing, the pending shipment stayed scheduled, a refund went through. A chargeback sets the flag and cancels the disputed subscription; the customer's other subscription kept billing unless "cancel all customer orders" was ticked on the chargeback form. So whether a blacklisted customer is still charged depends on how they were blacklisted and on a checkbox (principle 8).
- **Rejected:** option 1, every block (including the automatic one from a chargeback) stops everything: turns every dispute into a full cancellation with no staff judgement. Keeping today's split: the flag's effect stays dependent on the path that set it.

## 2026-12-07 — Principle 9: work follows change (JB)

- **Decided (JB):** "I want the best in class approaches; if this is the new norm for engineering then we need to review against the processes we have." Every process, in Billing, rETL or any other service, does work in proportion to what changed, never in proportion to how much data exists or how often a clock ticks. Every requirement for a process carries the test "if nothing changed, nothing runs" (no reads of unchanged data, no writes, no outside calls). Moving a process to another service does not exempt it.
- **Why:** measured on the Sublytics account (2026-12-07): 86% of billed database I/O is writes, 58% on one cluster, and its top writers are a marketing-list sync that recomputes whole segments up to every 5 minutes and logs every customer it touches (34.0M inserts, 18.5M deletes, 17.0M re-inserts in a week), and a catalog sync rewriting offers and steps (about 12M updates a week). Neither is necessary work; both scale with data size times run frequency.
- **Rejected:** treating these as clean-up inside today's design (Vrio's api_logs rebuilds and revision wipes): it removes data after it is written but keeps the pattern that writes it. Moving them to rETL unchanged: the cost moves with them.
- **Applies to:** the review of all 63 batch jobs and timed processes (`docs/plan/16-work-follows-change.md`); requirements FR-SEG-002 and its acceptance test are the first instance.

## 2026-12-07 — D15: "cycle" keeps its industry meaning; the engine and reporting stay separate (JB)

- **Decided (JB):** a **cycle** is one billing cycle, numbered from signup, as Shopify, Chargebee and Recurly use the word; every attempt, payment, shipment and notice belongs to the cycle that caused it ("transaction 3 means billing cycle 3"), and each cycle keeps its outcome (charged, declined, skipped, paused). The offer's stages are **phases** (today's "offer cycle"). Each programme states whether what ships and what it costs follow the cycle (edition: skip cycle 2's peanuts, receive cycle 3's chocolate) or the customer's progress (sequence: skip, and the next box is still peanuts); default the cycle, as today. A phase states whether its length counts cycles or paid cycles (settles D8; default cycles). The engine owns billing, shipping, notices and pricing by cycle; reporting reads values stamped on each event (cycle, outcome, phase, paid cycles so far, renewals so far, cohort) and adds eligible-versus-billed cycles by cohort (FR-REP-012), without redefining why something happened. Counts are labelled "this cycle" or "total so far".
- **Why:** the old system uses "cycle" for the offer's steps and for a charge counter that includes skips, so "charge 3" after a skip looks wrong to a business; and a skip always moves to the next step (edition behaviour); sequence behaviour is available only by postponing the charge date instead of skipping, which the programme cannot state.
- **Rejected:** retiring "cycle" (it is the industry term, and means the billing opportunity); one ambiguous counter for both timing and paid count (today); defining reporting concepts inside the engine's configuration.

## 2026-12-07 — P11: routing conditions, and Billing as a caller of small functions (JB)

- **Decided (JB):** routing is a set of **payment routing conditions** over facts: the merchant accounts' attributes (company or group, processor, acquirer, bank, MCC) and the customer's history (accounts charged or declined on). Example: "must be in group MVVV LLC; try a different acquirer than the one that declined", because the issuer-acquirer relationship matters. An outside routing service (Card Insight, LTVx) is asked where one is set, with a timeout, and the configured route is the fallback. Today's merchant groups ("pairing") and reattempt restriction become such conditions, not separate mechanisms; a customer matching several gets one stated outcome.
- **The wider shape (JB):** Billing stops being one large file and becomes a caller of small, specific functions, each answering one question or doing one thing: *get stock* (stock source, FR-CAT-015), *get merchant* (routing conditions, or an outside router with fallback), *get tax*, *get risk* (ScriptGate), *get payment method* (Vault); and the actions (authorise, capture, charge, refund; release; notify; advance, pause, end). Automations decide when they run; rules decide inside them. Every function that asks an outside source has a timeout and a stated fallback, the same pattern as Card Insight today.
- **Why:** the old routing is twelve pipeline steps inside `Sublyticsbilling.php` and `Routing.php`, with pairing and reattempt as special cases and only the first group's fallback read (PAR-PAY-015, 016). The same "ask a source, fall back" shape already exists for outside routers, tax services and stock.
- **Rejected:** keeping pairing groups and the reattempt restriction as their own mechanisms; routing that cannot see the customer's history (P2 and decline handling need it); combined chargeback ratios as a routing concern (they are reporting, and already available there).

## 2026-12-07 — K1: stock comes from the merchant's source of record; the renewal applies the out-of-stock policy (JB)

- **Decided (JB):** Vrio Billing is not an inventory system. Each item names its stock source (an rETL adapter for Shopify, WooCommerce, a warehouse or an ERP; a stock API; Billing's basic counter; or not tracked), which supplies facts only: available quantity, back-orderable or not. Before any payment on a renewal, the renewal applies the merchant's out-of-stock policy (process anyway; ship what is in stock; charge now and ship when back; or hold and retry until back, then skip or cancel), set per tenant with an item override. Payments never reads inventory. Default: hold, retry daily, skip after 30 days with a notice. Back-order is a capability the old system lacks and is part of the upgrade (FR-CAT-015; competitor ledger). Upcoming renewal demand is published so inventory systems can plan.
- **Why:** the market splits it this way. Recharge leaves inventory in the store platform and reacts to it, retrying out-of-stock charges daily for up to 60 days; Ordergroove reads an in-stock flag from the product feed or a real-time stock API and holds the item back, cancelling after 30 days; Yotpo checks stock before the billing attempt and lets merchants process, part-ship or skip. No inventory system decides a charge; the subscription system decides from its facts. Today Vrio has an unlinked counter, renewals ignore it, and there is no back-order state.
- **Rejected:** Billing as an inventory manager (duplicates the merchant's system and drifts from it); stock rules inside payment routing (tangles two concerns, as the trial flag did); charging by default when out of stock (charges for goods that cannot ship); no default (every merchant with stock would have to choose before migrating).

## 2026-12-07 — D10, D11, O3, O5, P6, P13 settled by the building blocks (JB accepted Claude's recommendations)

- **Decided:** JB asked for guidance and accepted Claude's recommendations for the calls that the day's concepts (automations; the delivery-to-payment chain; plans, not mechanics) settle. Each may be revisited.
  - **D10:** end the plan now (optionally refunding unused time) or by an automation when the paid period runs out; both offered; the merchant chooses which customers get in self-service; staff can do either. *Rejected:* immediate only (today; complaints and chargebacks over lost paid time); end-of-period only (fraud and refund cases need an immediate stop).
  - **D11:** a missed "days before charge" notice fires late, on the first chance after its time, until its charge runs. *Rejected:* never sending (today; renewal reminders that auto-renewal laws expect go missing); sending after the charge (pointless).
  - **O3:** the capture automation waits until a stated time so post-purchase additions join the order; one capture if the hold covers them, else a new authorisation for the difference. *Rejected:* a fixed date on hosted checkout only (today); capturing at once (loses post-purchase upsells).
  - **O5:** a consent step before the charge automation where the plan or the law requires it, with records. *Rejected:* Paysafe v2, Visa and first renewal only (today).
  - **P6:** every renewal and retry is sent as merchant-initiated with the original network reference. *Rejected:* a per-gateway box on five gateways (today; lower approvals and network non-compliance).
  - **P13:** each payment method states whether it can be used for plans that renew; routing respects it. *Rejected:* a hard-coded list checked only when a step is not final (today).
- **Left for JB:** K1 (stock on renewals), P11 (routing on the customer's merchant history), D15 (names on screen).

## 2026-12-07 — The engine's core building block is the automation (JB)

- **Decided (JB):** one building block replaces the old system's separate capture, schedule, notice, release and retry paths: an **automation** = a **trigger** (when: a time, an event such as a shipment shipping or a webhook, or a person) + an optional **condition** (only if) + a **deadline** and what happens if it is missed + an **action** (capture, charge, release, notify, end the plan, …). "Trigger" names the when. Merchants mostly do not see the word "automation": screens offer plain choices ("Capture: when the shipment ships", "End the plan: when the paid period runs out") that build automations underneath. Payment capture is the first case: immediately (one sale call), after a delay, on an event, or manually, with a deadline before the hold expires and an action if it is missed (re-authorise, capture anyway, or release and notify).
- **Why:** the review found the same "do this when that happens" built many times: capture by date, on shipment (four hosts only, DEF-058) or by staff (PAR-PAY-050); "Auth First Renewal" (D2); schedules waiting on an event (D3); "days before charge" notices (D11); bill after delivery; retries and dunning; fulfilment release; and lock-flag batch jobs (DEF-074). One building block, safe to fire twice and recorded every time it fires, replaces them; the screen for each can still be tailored.
- **Requirements on it:** each gateway's abilities (separate capture, extended or incremental holds, re-authorisation) are known, and routing respects the payment policy; "immediately" stays a single sale call.
- **Rejected names:** "trigger" for the whole (a trigger only starts something); "rule" (taken by eligibility, routing and discount rules); "schedule" (time only); "workflow" (multi-step, and avoided on the checkout path); "event" (one kind of trigger).
- **Three building blocks (JB, same day):** *actions* (each part's verbs: Payments charge, capture, void, refund; Release ships; Notices send; Agreements advance, pause, end), *rules* (decide at the moment an action fires: retryable or not, which merchant account, what amount), and *automations* (fire actions on time, events or people, with a deadline). A retry is an automation (when) consulting the payments rules (whether, where, how much) and calling Payments.charge (do). A cascade to another merchant account inside the same checkout is not an automation: nothing waits, so it stays inside the payment attempt. Automations belong to a subject (a charge, subscription or shipment) and re-check their condition when they fire: an updated card fires a pending retry now; a charge paid some other way cancels its pending retries; a cancelled plan fires nothing.
- **Merchants configure plans, not mechanics (JB, same day):** the offer screen asks the merchant's questions with defaults ("14-day free trial, then $59 a month, ships monthly, standard retries"); the system compiles the answers into actions, rules and automations. Building blocks are never required setup. The API, an AI operator or an advanced view may adjust or add automations and rules: this is the door to custom logic, with these guardrails: custom rules in the same small expression language (CEL is the candidate, doc 11), a preview of what they would do before they are switched on (the dry run in doc 11), versions, a permission to change them, and limits so one tenant's logic cannot slow checkout.
- **Rejected:** exposing automations as setup for ordinary plans (the "nightmare to configure"); building each screen's behaviour as its own process (the old system's problem); arbitrary tenant code (unreviewable, and the tenant-name branches showed where that leads).

## 2026-12-07 — D2: a trial is a preset, and every delivery traces to what paid for it (JB)

- **Decided (JB):** "Trial" is a setup preset ("Add trial period") under "What do they pay, and when?": it creates an introductory phase with its own price, length and collection policy, labelled "trial". The label triggers the required disclosure and pre-conversion reminder, and drives trial reporting; the engine has no trial concept. Securing funds ahead of a charge ("authorise the first renewal" today) is a collection-policy option on any phase, which states what happens when a hold would expire before the charge date (capture inside the validity window; otherwise void after the funds check and charge on the date, optionally re-authorising a few days before).
- **Core concept decided with it (JB: "we need to ensure a payment relates to the shipment and then allow rules around returns of shipments"):** every shipment line records what it fulfils; every amount owed is an invoice line that records the deliveries it pays for; every payment is allocated to invoice lines. The engine writes these links when it creates the charge and releases the shipment; the database refuses a broken chain. Returns follow the chain: the return policy refunds what was paid for the returned items, by its window and percentage, and may end the plan when the first shipment comes back. The return policy never mentions trials.
- **Principle 8, decided with it:** no setting's meaning depends on another setting; links between answers are facts the engine derives, never settings. No feature finds money by step number, charge number or flag.
- **Why:** reading the code (`Ship::process_return`; `Order_m::eot_order_offer_transaction`) showed the trial flag patches a missing link: shipments point only to the charge that created them, so a returned trial box would refund the $0 trial charge; the flag redirects the refund to charge number 2. That breaks for two-step trials, conversions recovered on a later attempt, discounted first months and prepaid bundles. On screen the flag also unlocks "Auth First Renewal" (`Fields.php` 19779), whose hold most likely expires before a 14 or 30-day trial converts (card holds last about 5 to 7 days).
- **Rejected:** keeping the trial flag with hidden effects (today; DEF-006, DEF-007); trial as a phase type with its own billing rules (doc 14's draft); keeping the refund redirect keyed to the trial label (a patch for the missing link); tying the funds hold to trials (it is a payment choice for any phase).

## 2026-12-05 — What "verified" means before relays, and how findings are sorted (Claude)

- **Decided (Claude):** verification has two parts. (1) Now, without the old system running: every code citation in the defects, security findings and matrices is checked against `sublytics` by `tools/verify_citations.py` (318 citations, 0 failed). (2) With the Vrio team: the 66 scenarios and the defects marked "to confirm" are run on a copy of the old system in the Drew session. A finding marked "read from code" whose citations pass is ready to relay once JB has read it; one marked "to confirm" waits for the run. `docs/review-sorting.md` (generated by `tools/review_sorting.py`) lists the held decisions, the defects by impact (wrong money and billing first), the security findings with their relay status, and the "to confirm" list.
- **Why:** the hold (2026-12-05) was so that no unwarranted or inaccurate finding goes out; a citation check catches wrong references, and the run catches wrong readings of branches, which reading alone cannot.
- **Rejected:** treating code reading as verified (several findings depend on runtime data or settings); re-reading every finding by hand a second time (slower, and not independent: the same reader repeats the same misreading); waiting for the run before relaying anything (holds back findings that need no run, such as money defects read end to end).

## 2026-12-05 — Cross-checks against the inventories, and tenant settings as a domain (Claude)

- **Decided (Claude):** the review is checked from the inventories' side by `tools/parity_crosscheck.py` (`docs/parity/cross-checks.md`): every live form (352), batch job (63), routable state-changing API endpoint (129) and money action (20) must be counted, traced in rows, or out with its owner. Forms the domains missed went where they belong: counters and scheduled reports to reporting (now 300 fields); the tenant record (`company`, `company_edit`, 52 fields) to a new tenant settings matrix (PAR-TEN), because several of its settings change discounts, tax, refunds and reports; bulk updates, customer merge, route testing and item deletion to rows in orders, customer, payments and catalogue.
- **Why:** each domain chose its own forms; only a check that starts from the full inventory shows what no domain chose. It found untraced forms with billing behaviour (counters, scheduled reports, the tenant settings, bulk updates, route testing) and six new defects (DEF-071 to 076, with DEF-069 widened), which justified it.
- **Rejected:** a field-by-field count for every leftover form (reason lists, payment method lists and logs gain nothing from it; form-level tracing with named rows is checked instead); counting storefront, Workspace, Vault and ScriptGate forms (owners per doc 10, listed with their owner instead); matching API endpoints to rows one by one (the forms an endpoint validates are already counted; only endpoints with no form are traced by hand).

## 2026-12-05 — Reporting coverage denominator (Claude)

- **Decided (Claude):** the reporting matrix (`docs/parity/reporting.md`, rows PAR-REP) covers every live field of the 24 reporting forms (22 at first; counters and scheduled reports added the same day when the forms cross-check found them in no domain; now 300 fields) (reports, report categories, descriptions and metrics; rulesets; alerts and alert events; dashboards, widgets, counters and targets; exports; the saved analyses library; cohorts; merchant and campaign categories; counters; scheduled deliveries): 300 counted per form, all traced in rows (`tools/parity_coverage_reporting.py`). Rows are judged against doc 06's target (one analytics store, metrics as code), not re-designed here.
- **Why:** alerts were listed out of notices and rulesets moved out of payments to land here; merchant and campaign categories were in no other domain's count, and reading the code showed only reports and lists use them.
- **Rejected:** listing reporting out of the review as "replaced by the pivot tool" (would lose settings merchants rely on, such as alert minimums and cohort removal); counting the catalogue's item, offer and discount categories again (already in PAR-CAT); a separate row per stock report (they are data, carried by decision R1).

## 2026-12-05 — Customer coverage denominator (Claude)

- **Decided (Claude):** the customer matrix (`docs/parity/customer.md`, rows PAR-CUS) covers every live field of the 21 back-office customer forms (customer, addresses, payment methods on file, card types, test cards, notes, rewards and balances on the customer, sign-in, placing an order for a customer): 208 counted per form; 197 traced in rows, 11 listed out in `tools/parity_coverage_customer.py` (card numbers, security codes and gateway tokens: Vrio Vault; three screen-only controls).
- **Why:** doc 10 gives card data to Vrio Vault and the storefront to Webdra; Billing keeps the customer, addresses, consent and payment-method references, so those are traced and the card fields are out, visibly.
- **Rejected:** counting the hosted checkout's address and contact forms (`Checkout_fields.php`: storefront, Webdra; what they post was traced in PAR-ORD-001, 002); counting the Gorgias customer form (integration, PAR-INT-010); leaving card number and security code fields out of the count silently (hides the boundary).

## 2026-12-05 — Fulfilment release coverage denominator (Claude)

- **Decided (Claude):** the fulfilment matrix (`docs/parity/fulfilment.md`, rows PAR-FUL) covers every live field of the 22 fulfilment forms (shipments and their actions, shipment items, the fulfilment router and its records, return profiles): 176 counted per form; 173 traced in rows, 3 listed out in `tools/parity_coverage_fulfilment.py` (screen-only text blocks on the return and RMA screens).
- **Why:** doc 10 puts the release of goods and the shipment record in Vrio Billing and every 3PL and carrier integration in rETL; the forms are the Billing side, and carriers have no forms (they are connection libraries, counted in integrations).
- **Rejected:** counting carrier and 3PL connection settings here (rETL, already in PAR-INT); re-tracing when shipments are created, prepaid shipments, delay, quantity, item choice, customer skip and return profiles (done in PAR-OFF-055, 060 to 067; cited); listing the per-item quantity inputs on the reship and return screens as screen-only (they are the quantities used, so traced).

## 2026-12-05 — Security finding 5 relayed before the review ends (JB)

- **Decided (JB):** finding 5 (`route/getMerchant` returns the gateway credential slot for Gr4vy, Payarc and Revolv3 merchant accounts) went to the Vrio team now, as an exception to "nothing relayed until the whole review is done".
- **Why:** a live credential exposure exists whatever happens with the rebuild, the fix is small, and credentials may need rotating; the same reasoning sent security findings 1 to 4 early. Measured before relaying: only signed-in API callers can reach it (no storefront page calls it), so high rather than public.
- **Rejected:** holding it with the other findings (exposure continues meanwhile); relaying finding 6 with it (needs staff access, lower risk; it waits for the full relay).

## 2026-12-05 — Integrations reviewed by outcome group (Claude)

- **Decided (Claude):** the integrations matrix (`docs/parity/integrations.md`, rows PAR-INT) places each of the 115 connection libraries in exactly one of 15 outcome groups (fulfilment, outside billing platforms and imports, disputes, fraud, tax, address validation, routing services, retry services, 3DS and vaults, messaging and CRM, ads and support, partner enrolment, storefronts, webhooks, core and exports), names the owner of each outcome in the new design, and traces or lists out every field of the 21 connection, push-data and postback forms (179). Checked by `tools/parity_coverage_integrations.py`.
- **Why:** the 2026-12-03 decision says parity is the outcome, not the connector; grouping by outcome is the unit that decision needs, and the tool proves no connector was missed.
- **Rejected:** one row per connector (115 rows restating the same outcome); the connection type table as the list (14 older libraries were seeded before migrations and appear only as files); grouping by the old "category" field (it mixes fulfilment and CRMs, and files tax and helpdesk tools under marketing).

## 2026-12-05 — Notices and events coverage denominator (Claude)

- **Decided (Claude):** the notices matrix (`docs/parity/notices-and-events.md`, rows PAR-NOT) covers every live field of the 12 "Engagement" forms (139 counted per form): 82 traced in rows, 57 listed out with a reason in `tools/parity_coverage_notices.py`.
- **Why:** doc 01 put report alerts and staff tasks in "Engagement"; reading the code showed alerts watch report figures (reporting) and tasks are onboarding to-dos for staff users (Workspace), so they are out, visibly.
- **Rejected:** leaving the alert and task forms out of the count silently (hides the decision); re-tracing which subscription event fires which notice (done in offers and billing, PAR-OFF-043 to 046, 070, 073, 074; cited).

## 2026-12-05 — Campaign settings coverage denominator (Claude)

- **Decided (Claude):** the campaigns matrix (`docs/parity/campaigns.md`, rows PAR-CMP) covers every live field of the seven campaign settings forms (198 counted per form); each field is either traced in a row (106) or listed out of scope with its reason in `tools/parity_coverage_campaigns.py` (92), and the tool refuses a field that is neither or both.
- **Why:** the campaign is the sales channel; most of its form is storefront (doc 10 says the storefront is Webdra's), so the useful question per field is "does billing read it", answered by searching the billing code, with each "out" visible and checkable rather than silently left out of the count.
- **Rejected:** counting only the fields the search found (it matched colours and fonts that notices use, and missed settings read under other names, such as the campaign's shipping profiles); counting the page, menu, collection, redirect, review, domain and pixel forms (storefront, Webdra).

## 2026-12-05 — Catalogue coverage denominator (Claude)

- **Decided (Claude):** the catalogue matrix (`docs/parity/catalogue.md`, rows PAR-CAT) must cover the live form fields of 50 forms (604 fields counted per form): items, products and options; discounts, codes, quantity discounts and promotional profiles; upsell, reward, tax and shipping profiles; the offer setup screens and date-rule forms not counted in offers and billing. Plus the discount application and quantity discount type values.
- **Why:** the same counting rule as the other domains; doc 01's "Catalog & pricing" tables mapped to their forms.
- **Rejected:** counting the offer, offer edit and offer cycle forms again (done in offers and billing); including campaign forms (they are the sales channel, reviewed with campaign settings); including the "category" form (it is analytics categories for reports, found when listing it; moved to reporting).

## 2026-12-05 — Orders and subscription lifecycle coverage denominator (Claude)

- **Decided (Claude):** the orders matrix (`docs/parity/orders-and-subscriptions.md`, rows PAR-ORD) must cover the live form fields of 89 forms (775 fields counted per form): placing an order, the order record, subscription actions, the transaction record and actions, gift cards, customer balance and the reward ledger. Behaviours already traced in offers or payments are cited, not traced again.
- **Why:** the same counting rule as the other domains; most of these forms are where the behaviours already reviewed are triggered, so the count shows nothing a merchant can set or do was skipped.
- **Rejected:** counting unique field names across forms (hides an action form whose fields repeat the record's); including shipment, reward profile and postback forms (they belong to fulfilment, catalogue and integrations, where they are counted).

## 2026-12-05 — Payments and routing coverage denominator (Claude; JB: the review is Claude's to run)

- **Decided (Claude):** the payments and routing matrix must cover 215 live form fields (merchant, route, route merchant, dunning profile and step, merchant group, BIN profiles, rulesets, response codes, gateway, 3DS record), the 15 unique gateway library settings, the route pipeline's 5 override paths and 12 steps, the six outcome stages and every retry mechanism. Listed in `docs/parity/payments-and-routing.md`.
- **Why:** the same rule as offers and billing: every setting a merchant can set, and every decision point the code takes, is traced to a row, so "covered" can be counted rather than claimed. Gateway library settings: *corrected the same day* — 14 of the 15 names are numbered slots whose meaning differs per gateway (139 labels as written, 125 ignoring case; 22 classed as business behaviour in batch 4), so each label is classed as connector configuration (out, Vrio Vault) or business behaviour (counted, one row per behaviour), not counted by field name.
- **Corrected the same day (batch 6):** the ruleset form is out (customer segments for reports, alerts, counters and exports, not payment rules); it moves to the reporting domain. Payment form fields: 209.
- **JB's part (2026-12-05):** the review method is Claude's call. JB answers business decisions (held until the review is done), supplies access through Drew, and says what merchants rely on where the code cannot.
- **Rejected:** counting every gateway library field separately (332 fields; the credentials among them are not billing behaviour); counting the 15 field names once each (first version of this decision: the slots mean different things per gateway, so it would have hidden business settings); leaving out gateway library settings as Vrio Vault's (some, such as the $0 bypass, are business behaviour merchants set); including connection fields (integrations domain, judged by outcome under the 2026-12-03 decision).

## 2026-12-05 — Offers and billing decisions D1 to D18 held until the whole review is done (JB)

- **Decided (JB):** D1 to D18 in `docs/requirements/offers-and-billing.md` are not answered now. The review continues (payments and routing next) and the list keeps growing; the decisions are taken once the entire view is in hand.
- **Why:** a later domain may uncover another setting that depends on one of these answers; deciding with the whole picture gives the best solution. Measured case on the first day: D1 ($0 first charge) turned out to rest on a per gateway account setting (`merchant_bypass_zero_auth`, 42 of 64 gateway libraries) that the offers review had not seen, and it belongs as much to payments as to offers.
- **Corrections still go in as found:** a measurement that changes a decision's "Today" column is written into the table, the parity row and the defect entry at once; only the answer waits.
- **Rejected:** walking D1 to D18 one at a time now (answers could need reopening as payments, notices and integrations are reviewed); answering only the decisions that look self-contained (no way to know which are, until the rest is read).

## 2026-12-05 — Finish the whole review before sorting findings (JB)

- **Decided (JB):** keep uncovering differences and gaps until the entire review is complete. Only then sort them: defects in the old system are the Vrio team's to judge and fix; the expected outcome is our north star for the new design; migration of the gap solutions comes after that.
- **Why:** sorting or solving now is a moving target, because later batches keep changing earlier conclusions (batch 3 revised a batch 1 citation; batch 4 answered three "to test" items).
- **Rejected:** relaying or fixing findings batch by batch (unverified, and they may change); designing migration per gap now (the gap list is not final).

## 2026-12-05 — Our work stays at business and functional requirements; building follows Vrio's AI framework (direction from Vrio)

- **Direction (Drew Ronchetti, Vrio):** Claude makes no direct AWS writes, ever (enforced for all). Our output is business and functional requirements; development, unit tests, end-to-end tests and deploy are solved by Vrio's AI framework, used with their team. He will create the Vrio Billing project from their standards, and its `CLAUDE.md` guides the build, so requirements go into the framework from inception with nothing to port.
- **Accepted (JB):** we write requirements per domain (business need, "the system must" statements, measured current behaviour, given / when / then acceptance criteria, coverage), plus an on-paper parity matrix of every scenario the old code supports.
- **Kept as a requirement (JB):** proof of parity with the old system before any merchant moves. Their framework tests new code against its own spec and has nothing that compares against a legacy system, so how parity is proven, and who builds it, is raised with Drew.
- **Rejected:** building our own scenario checker, translator and old-system run now (test tooling is the framework's job, and the old system cannot run without Vrio's developer access); dropping parity (leaves the biggest migration risk unproven); a homemade local or in-browser copy of the old system (Drew asked for time on local; a copy can disagree with theirs; the requirements do not depend on it).

## 2026-12-03 — Parity means the outcome, not the mechanism; every integration uses one defined process

- **Decided (JB):** the old system is studied for what merchants get out of it, never for how it does it. Over the years integrations were built both ways (partners calling the old API, the old system pulling from partners through vendor-specific connectors), often before webhooks existed, and the result is inefficient and inconsistent. The rebuild fixes that rather than reproducing it.
- **What parity means:** a merchant who relies on an outcome today (a chargeback ends up recorded against the right transaction, an alert is resolved, subscriptions arrive from another platform) gets that outcome. It does not mean the same connector, endpoint, polling job or data shape exists.
- **The defined process, for every third party:**
  1. **In:** a third party sends facts or requests through Vrio Config's published API, one contract per kind of thing (for example disputes and alerts), the same for every vendor. No vendor-specific code inside Vrio Config.
  2. **Out:** Vrio Config publishes events as webhooks with a published, versioned schema. Third parties subscribe; Vrio Config does not push to each vendor in its own format.
  3. **Adapters:** where a vendor cannot speak our contract (it only offers polling, or its own format), the adapter lives in rETL, the planned integration application, not in Vrio Config.
- **Rejected:** rebuilding the old connectors one by one (dozens of vendor-specific code paths to maintain; each behaves differently); letting each integration choose push or pull (the inconsistency we are removing).

## 2026-12-03 — Activity after a payment: one dispute record, money moved only by Vrio Payments

- **Decided (JB, on Claude's proposal):** activity that happens to a transaction after it is charged (refunds, voids, alerts, inquiries, chargebacks, responses, won or lost, refunds done directly at the processor) is split by what the call does, not by who sends it.
  1. **Calls that move money** (refund, void) are always carried out by Vrio Payments. When a chargeback service such as Midigator asks for a refund to resolve an alert, the call reaches Vrio Config first, because what else happens is merchant policy (cancel the customer's subscriptions, block the customer, send a notice) run in the flow's After stage; Vrio Config then asks Vrio Payments to refund.
  2. **Calls that record facts** (alert received, inquiry, chargeback filed, response submitted, won, lost, refund done outside Vrio) are records in Vrio Config; nothing is carried out. They arrive from processors' webhooks through Vrio Payments, and from chargeback and alert services through Vrio Config's one published disputes contract, the same for every vendor (see "Parity means the outcome"); a vendor that cannot send it goes through an adapter in rETL.
  3. **One dispute record per transaction with its full history**, whichever way an event arrives. Each event carries the provider, the provider's case ID, the type, the reason code, the amount (integer minor units and currency, money contract rule 3: in the original charged currency) and when it happened. History is only added to, never edited. The same chargeback can arrive from the processor and from a chargeback service; the provider's case ID and the network reference are how the two are matched, so it is never counted twice.
  4. **One outside-facing API:** Vrio Config's API has a transactions section with refunds (a request passed on to Vrio Payments), disputes and alerts (records). Keys for partners are narrow: a chargeback service's key may record disputes and alerts and ask for refunds up to the transaction amount, nothing else. The Vrio Payments API stays the card payment intake plus the internal requests Vrio Config sends it.
  5. **Evidence goes out:** chargeback services need order data and evidence (Midigator's Order Data API takes transaction details and files). Delivery tracking and consent-before-renewal records are planned as an export, not an afterthought.
- **Measured (old system):** the merchant API carries these as actions on a transaction: `Transaction/doChargeback` (amount, date, reason code, reference ID, case ID, flag to cancel all the customer's subscriptions), `Transaction/doAlert` (refund or not, amount, code, case ID, the same flag) and `doRefund`; the `chargebacks` table keeps the provider's chargeback ID and the raw provider data as one block. Midigator and Optimal Alerts call the alert action (`docs/inventory/competitor-capabilities.md`).
- **Competitors:** Stripe gives disputes and early fraud warnings as records attached to the charge, reported by webhook; merchants cannot create disputes. Chargebee records disputes from processor webhooks and separates "refund" (moves money through the processor) from "record refund" (records a refund made elsewhere, with chargeback as a method).
- **Rejected:** a third, separate Transaction API product for these events (a partner would need a second API and keys, and the same dispute would have two homes); letting the caller decide side effects alone, as the old `cancel_all` flag does (side effects are merchant policy; a caller may still pass an override the policy allows); storing provider data as one unstructured block (cannot be reported on or matched across sources).

## 2026-12-03 — Split: Vrio Payments (security team) and Vrio Config (this repository)

- **Decided (JB):** Vrio splits into two products (names are concepts for now). **Vrio Payments**, owned by the Vrio security team, holds the PCI side: card capture and vaulting, gateways, and the **inbound payment API** that receives a checkout or charge request carrying card data, and executes payment attempts. **Vrio Config** (this repository, called Vrio Billing in the code so far) holds configuration and everything decided without card data.
- **Measured:** the old system is two codebases: `sublytics` (admin screens, its own `/api` with 252 API methods, batch jobs, database) and the `api.vrio.app` service (the REST API integrations call: CommerceCloud's Vrio adapter makes 22 calls there, for example `GET /items`, `GET /campaigns/{id}/items`, `POST /carts`, `POST /orders/{id}/process`, `POST /discounts/calculate`, with an `X-Api-Key` header; `sublytics` itself calls it through `libraries/VrioApi.php`).
- **Decided (JB confirmed the three defaults):**
  1. **Checkout entry:** Vrio Payments receives the checkout; it asks Vrio Config for the decision (eligibility, price, tax, route) through the decision endpoint kept as an option on 2026-12-03 ("Vrio Billing drives the payment attempt loop"). Vrio Config still owns the sales channel, its flow and the binding quote; it does not receive card data.
  2. **Routing and retry:** Vrio Config decides (the flow: which merchant account, retry, cascade or stop); Vrio Payments executes each attempt and returns the standard outcome.
  3. **Subscriptions, renewal timing, invoices and the money ledger:** Vrio Config. When a renewal is due, Vrio Config asks Vrio Payments to run the charge.
- **In scope from `api.vrio.app`:** its configuration endpoints (items, campaigns, offers, discounts and similar), and the **transaction payload contract**: what Vrio Payments sends Vrio Config and what Vrio Config sends back. Its inbound payment endpoints are ledger rows with disposition "move: Vrio Payments", not gaps.
- **Not built here:** an inbound payment API.
- **Supersedes in part:** doc 10's "binding quotes and checkout API" under Vrio (the quote stays here; the checkout entry is Vrio Payments'); the 2026-12-03 attempt-loop decision stands, with the entry point now the decision endpoint called by Vrio Payments for checkouts and Vrio Config's own timers for renewals.
- **Open:** read access to the `api.vrio.app` code or its published documentation.
- **Rejected:** Vrio Config receiving checkouts directly (card data would pass through a non-PCI system); Vrio Payments deciding routing and retries (the rules builder and its simulation would sit in the PCI system, which the security team would then maintain).

## 2026-12-03 — The old system's outputs are the acceptance bar; the API is as powerful as the screens

- **Decided:** the inventory records every output of the old Vrio CRM, not only its features: screens, list columns, search filters, report dimensions and metrics, exports, API responses, outbound events and webhooks, customer notices, staff alerts, generated files, batch job effects, money movements and tenant-specific behaviour. Each output is met, exceeded, or dropped with a reason. The rebuild is engineered differently (nothing copied) but must match or beat the outcome.
- **Decided:** API parity. Anything a merchant can do in the screens can be done through the public API; the screens are one client of that API and use no private endpoints. Measured gap today: 252 of 1,408 routable methods (18%) are served as API, against 566 that render screens.
- **Check:** every ledger row kept or merged names the public API operation that delivers it, or says "screen only" with a reason (for example pure screen layout); the coverage checker fails a row with neither.
- **Decided (JB):** the bar is also other systems, not only the old one. Competitor capabilities (Stripe Billing, Chargebee, Recurly, Zuora, Recharge, Sticky.io, Konnektive and others) are a third ledger source beside code and screens; each is matched, exceeded, deliberately not offered (with a reason) or scheduled for a phase. Avoids the outcome "we didn't account for that because the old system didn't have it". A CI check fails if the admin screens call anything outside the public API.
- **Rejected:** screen-first with a partial API (today's model: most work can only be done by hand); a separate internal API for the screens (two surfaces drift apart).

## 2026-12-03 — Storefront dropped; Campaign splits; the sales channel is the checkout's context

- **Decided:** no storefront capability is carried from the old CRM. Webdra is the storefront and nothing is taken from the old pages, menus, templates, collections, redirects, reviews, themes or custom code. Ledger disposition: drop, reason "Webdra replaces the storefront".
- **Measured:** the campaign's main form has 107 settings: 57 billing (offers sold, route and merchant account, allowed countries and states, prepaid cards, BIN block, auto-capture, refund window, fraud, 3DS, tax and address-validation providers, tax and shipping profiles, fulfillment router, notices and sender, terms and consent, customer portal, rewards), 36 storefront, 5 attribution, 9 record basics.
- **Decided:** the billing half becomes a Vrio concept, the **sales channel**: the context every quote names. It holds settings (sender identity, terms, refund window, portal) and names a flow (below) that holds the decisions. Settings resolve organization default, then sales channel, then Offer override. Attribution goes to ScriptGate. CommerceCloud's checkout profile, which passes a Vrio `campaign_id` today (`provider_constraints.py:123`), names a sales channel instead.
- **Supersedes:** doc 10's "a sales channel reference" on orders: the reference points at a full Vrio concept.
- **Rejected:** all of it on the Offer (merchants would copy offers per channel, as `original_campaign_id` shows today); Webdra holds it (routing and tax decided outside the money engine, and the quote could differ from the charge, doc 10 §4); organization defaults only (too coarse for merchants with several brands and merchant accounts).
- **Name:** "sales channel" for now; JB may rename.

## 2026-12-03 — Decisions are flows built from nodes; settings stay settings

- **Decided (direction, JB):** restrictions, risk, tax and address lookups, routing, 3DS, capture, retry, notice triggers, fulfillment release and rewards are nodes in a visual flow builder, as in CommerceCloud's funnel builder, which JB plans to generalise to payment orchestration and subscriptions. Plain settings (sender identity, terms text, refund window, portal on or off) are not nodes.
- **Proposed, JB to confirm:** a fixed backbone with slots rather than a free canvas: Request, Check, Enrich, Quote, Route, Attempt, Classify, Decide, After. Branching is allowed inside a stage. A free graph can express charging before tax, an attempt with no route or a retry loop with no end; the backbone makes those unpublishable. The same backbone runs first orders and renewals; nodes say which they apply to.
- **Node palette:** condition (restrict or branch), lookup (provider call with its own timeout and fallback), choose (merchant account or route group), act (attempt, capture, notify, release, reward), wait (timer). Taken from CommerceCloud's locked rules (`docs/FUNNEL-CORE-2026-10-04.md`): entry only through a trigger; a condition node has a required "otherwise" port so no run can stall; an entry points at a target, so an experiment router can be placed later (for example 50/50 between two routing flows).
- **Engine:** a published flow is compiled once into an in-memory plan; condition and route nodes do no I/O; lookups run in parallel. The quote has a latency budget enforced in CI.
- **Rejected:** separate configuration screens per rule type (today: `Ruleset`, `Bin_profile`, `Route`, `Merchant_group`, `Dunning`, responder triggers, 110 methods); settings as nodes (clutters the builder).

## 2026-12-03 — Migration is designed per capability, in the ledger

- **Decided:** every ledger row records four migration answers, or "not applicable": **data** (quiet import: no charges, emails or webhooks; cards stay as Vrio Vault tokens, owned by the security team; network transaction IDs carried), **configuration** (translated into the new model, not copied: a campaign becomes a sales channel and a generated flow; offers and cycles become offer versions; routes, rulesets and dunning become nodes; reviewed in the builder before use), **callers** (a thin compatibility edge accepts old API calls in their old shape and emits old-shape webhooks, scoped to endpoints merchants actually use, each with an announced retirement date), and **proof** (how equivalence is shown).
- **Cutover, per merchant:** shadow (the new engine computes every decision on the same checkouts and renewals without executing, replaying the old system's tax and risk results; differences explained or fixed) → new sign-ups on the new system → each existing agreement moves at a renewal boundary, after its last successful old charge, with exactly one system owning an agreement at a time (idempotency key: agreement plus cycle) → old system read only → retired.
- **Measured risk:** the old code branches on tenant name 212 times in 63 files, naming 71 subdomains (about 60 look like merchants, the rest environments). Each branch is a ledger row: becomes configuration, or is dropped with that merchant's agreement.
- **Rejected:** big-bang cutover (double or missed renewals); a permanent old-API shim (maintenance forever); copying old configuration as is (carries the old model into the new one).

## 2026-12-03 — Every concept carries guardrails; pivot analytics is its own module

- **Decided:** each concept states its latency budget, its cost driver and the analytics events it emits; a concept is not accounted for without them. Tracked from day one: cost per thousand transactions (today at least about $0.71; target estimate under $0.10, could be well off) and GB per tenant per month (doc 09).
- **Decided:** multidimensional pivot analytics (semantic layer, pivot API, pivot UI component) is built as a separate module with its own contract (tables plus metric definitions in, pivot API and component out), shipped inside Vrio first and extracted as its own vendor-agnostic product when the second consumer arrives (CommerceCloud Phase 2 experiment results; ScriptGate approval reporting).
- **Correction recorded:** the old Analytics module already lets merchants pivot any dimensions in any order with drill-down (JB, `/report/run/117/14`: merchant, BIN, ship country, processor response). Its dimensions and metrics are the minimum the new module must match and are a ledger source. Today it reads recent data from MySQL and older data from Firebolt, refreshed in batches.
- **Rejected:** a standalone analytics product now (a fourth product to design before the first is proven); a Vrio-only build (rewritten for CommerceCloud later).

## 2026-12-03 — A data design comes before the money spec

- **Decided:** a short data design document precedes step 3 (money spec), because the money tables and the event shapes are one decision. It must close these traps: storing only current state (instead: append-only events with the facts as they were at the time); keeping only normalized decline codes (keep raw provider responses too, so history can be reclassified); fixed columns or opaque JSON (typed, addable attributes); outcomes that cannot be joined to the attempt that caused them (a chargeback 60 days later links to the attempt and what was known then, which is also what AI training needs); two analytics stores with two definitions (one store fed continuously; reports never touch the transactional database); pricing that grows with use (open files on S3, an engine that scales to zero, pre-computed summaries for dashboards, compaction for small files); the AI writing raw SQL (it asks through the semantic layer, with a cost limit per query); an append-only store against deletion requests (personal details in one customer record; events carry only the customer ID; no card numbers, BIN and last 4 allowed).
- **Needs production numbers (read only):** transactions per tenant per month, history size, peak concurrent report queries.

## 2026-12-03 — Vrio Billing drives the payment attempt loop

- **Decided:** Vrio Billing calls the payment provider for each attempt ("run this attempt on merchant account X with payment credential Y") and decides what happens next. This holds for customer checkouts, renewals and retries alike.
- **Why:** Spreedly, Basis Theory and Evervault are called; none of them calls out to a routing service. A vault-agnostic Vrio Billing therefore has to drive the loop. One loop also serves renewals, which Vrio Billing starts itself.
- **Kept as an option, not built yet:** a decision endpoint that Vrio Vault's Payment API calls on customer checkouts ("which gateway?", then "what next?"). Each attempt costs one Vrio Billing to Payment API round trip in either direction, so this is a convenience for Vrio Vault, not a speed gain. It depends on the security team (doc 03, item 10).
- **Rejected:** the Payment API as the only entry point, with Vrio Billing answering its questions. It cannot work with providers that never call out, and it puts order data through the cardholder data environment.
- **Design rule:** the decision is one function ("given this charge and the attempts so far, what next?") with thin entry points around it, so adding the optional endpoint later changes no decision code.

## 2026-12-03 — Vrio Billing is vault-agnostic; Vrio Vault is the first provider

- **Decided:** Vrio Billing works with any payment provider behind one interface, the same way CommerceCloud stays vendor-agnostic. Vrio Vault is the first provider built. A merchant whose team requires its own vault (for example Basis Theory) can still use Vrio Billing.
- **Measured (2026-12-03, providers' own docs):** Spreedly vaults cards and connects to gateways (a purchase names a gateway token and a payment method token). Basis Theory and Evervault hold or encrypt the card and swap it into a request someone else writes, through their proxy, on its way to the processor; they have no gateway connectors.
- **So "the vault" is three jobs:** hold the card; speak each gateway's language; translate each gateway's decline reasons into common categories. Vrio Vault and Spreedly do all three. Basis Theory and Evervault do the first, plus a pipe.
- **Interface:** run one attempt on a merchant account with a payment credential, and return a standard outcome. Each adapter declares what it supports (decline categories, card details such as BIN, where the network transaction ID is kept, 3DS, duplicate-charge protection) instead of Vrio Billing assuming it.
- **Records:** a stored payment credential is provider, provider reference and non-sensitive card details. A merchant account is executing provider plus that provider's own reference (for example a Spreedly gateway token or a Vrio Vault merchant ID).
- **Recommended for Basis Theory and Evervault merchants:** Vrio Vault's gateway configuration engine gains a mode that sends through the merchant's own vault proxy (doc 03, item 9). The card never leaves the merchant's vault.
- **Rejected:** Vrio Billing building gateway requests itself (brings back the old CRM's 65 gateway adapters, about 50,000 lines); supporting only providers that connect to gateways themselves (turns away merchants whose team requires their own vault); running connectors inside each vault provider's hosted code (rebuilt for every provider).
- **Phase 0:** the vault stub implements this provider-neutral interface, and a second fake shaped like Spreedly checks that the interface is not shaped around one product (doc 12, amended).

## 2026-12-02 — Catalog is standalone; built-in stock count by default

- **Decided:** Vrio has its own complete catalog: products, variants, bundles, SKUs, prices (all models), tax category, weight, cost, name, plain description and images for receipts and the customer portal. It sells and bills with no storefront connected (API-only, call center, any storefront). Each item carries the merchant's own keys and optional outside references (Webdra, Shopify, old Vrio) so the API and migrations never need Vrio IDs.
- **Decided:** stock comes from a built-in simple count by default; an outside source (3PL via rETL, a storefront) can replace it behind the same interface.
- **Not Vrio's job:** merchandising (page content, rich galleries, funnels, experiments). Storefronts such as CommerceCloud add that on top, referencing Vrio items by key. CommerceCloud stays vendor-agnostic; Vrio stays storefront-agnostic.
- **Rejected:** "the storefront owns presentation" and "stock only from an outside source". Both would make Vrio depend on a neighbor to function.
- **Built in:** Phase 1 (products, variants, bundles, simple prices, keys, outside references, stock interface); Phase 2 (Offer steps referencing items); Phase 5 (metered prices); Phase 6 (price lists).

## 2026-12-02 — Language: TypeScript for the engine and API, Python allowed for analytics and AI evaluation

- **Decided:** TypeScript (Node 22, strict) for the engine, API and admin screens. Python is allowed for Phase 3 analytics and AI-evaluation jobs, which only read events.
- **Why:** strict compile-time checks on state machines and money rules; one shared definition of requests and responses between screens and API; mature mutation testing (Stryker), which the every-test-has-a-mutant rule depends on; matches Vrio Workspace and its framework if this moves there.
- **Rejected:** Python for the core. It matches ScriptGate and CommerceCloud (measured: both Python backends) and has overflow-free integers, but its type checking is optional and its mutation tools are slower and less mature.
- **Guard:** money never touches floating-point arithmetic; a money test with a mutant enforces it (step 3).

## 2026-12-02 — Repository skeleton tooling

- **Decided:** Node 22, strict TypeScript, Vitest for tests, Stryker for mutation testing, ESLint with typescript-eslint strict type-checked rules, GitHub Actions running type check, lint and tests on every push.
- **Rejected:** Jest (slower, needs extra configuration for native ES modules and TypeScript; Stryker supports both, so Vitest costs nothing in mutation coverage).
- **Deferred:** the AWS SAM template. CloudFormation refuses a template with no resources, so it arrives with the first function rather than as an empty file.
- **Temporary:** `passWithNoTests` is on in `vitest.config.ts` so the empty skeleton passes. Remove it when the first real tests land (step 3, money and allocation).

## 2026-12-02 — Build standalone, portable to Vrio later

- **Decided:** a new repository (`bishoffj/vrio` on GitHub) in JB's own environment. Local first; one new AWS account in JB's organization when latency, scale and cost tests need real AWS.
- **Rejected:** building inside Vrio's company AWS, Bitbucket and framework from day one. It put other teams' access and approvals in the critical path before any test could run.
- **Portability rules:** see `plan/13-setup-standalone.md`.

## 2026-12-02 — Nothing copied from the old system

- **Decided:** the old Vrio CRM (`sublytics`) is reference only.
- **Rejected:** porting or seeding from its code. The point is to rebuild around outcomes, not to carry its design forward.

## 2026-12-04 — Admin screens live in Vrio Workspace; every action goes through the public API

- **Decided (JB):** Vrio Billing's admin screens are built in Vrio Workspace. Every action a screen performs is a call to Vrio Billing's public API, so a customer can do anything in the screens through the API too. This matches Stripe, Zuora and Sticky.io, whose whole product is usable through the API, and exceeds the old system, where 252 of 1,408 routable methods are API (`inventory/competitor-capabilities.md`).
- **Rejected:** Vrio Billing as its own registered application with its own UI (a second admin surface for merchants, while Workspace is defined as the configuration surface for Vrio's tools, `vrio-workspace` spec 0040); screens calling private or internal endpoints (breaks API parity, the 2026-12-03 decision).
- **Consequence:** the API is designed first and the Workspace screens are its first client. "Screen only" ledger rows need a stated reason.

## 2026-12-04 — Scope: Vrio Billing manages the billing of Vrio and its sister services

- **Decided (JB):** "make this manage the billing of Vrio and its sister services."
- **Context:** Workspace's organization record already carries billing terms (`auto_charge`, `net_15`, `net_30`), a default currency and up to two payment methods held as Payments Vault tokens (`vrio-workspace` spec 0040), so Vrio bills its own organizations somewhere today.
- **Rejected:** limiting Vrio Billing to merchants billing their own customers (the old Vrio CRM's scope only), which would leave Vrio's own billing to a separate system.
- **Open:** how Workspace's billing fields hand over to Vrio Billing (Workspace keeps them as the record and Vrio Billing reads them, or Vrio Billing becomes the record).

## Proposal v1 (2026-12-04) — the core loop; not decided until tested

- **Status:** current proposal, version 1. Locked only when the full build specification is agreed and Phase 0 has tested it.
- **Proposal:** Vrio Billing is one decision loop. A trigger arrives (a request from the API, a screen or a staff member; a timer; or an outcome reported by an executor). Vrio Billing decides from the merchant's configuration and the current state, then records facts (append-only, money as a rule-bound ledger), schedules follow-ups (durable timers), and instructs executors (Vrio Payments and the vault for payments, rETL for shipping and other connectors, notices, versioned webhooks). It never moves money or ships anything itself. Executors report outcomes back into the loop. Read models serve the screens, the API and reports. Subscriptions, dunning, routing and fulfilment are state and configuration on this loop, not separate subsystems.
- **Measured fit (sublytics `0a3a5a6db`, `_diag/process-fit/`):** all 1,408 routable methods have a home: 1,031 Vrio Billing core loop, 111 Vrio Billing read side, 130 Workspace, 97 rETL, 13 Vrio Payments, 10 ScriptGate, 16 dropped. Inside Vrio Billing (1,142): 448 reads, 261 non-money records, 296 operations on money, orders, shipments or customers, 38 instruct only from requests; 48 timer and 18 outcome processes; 26 not followed by the tracer (calls through a variable) and to be traced by hand.
- **To test before locking:** Phase 0 tests T2, T3 and T5 (allocation, renewal exactly once, merchant cap); a checkout through the loop within the latency budget; the 26 hand traces.
- **Alternatives considered:** one subsystem per domain with its own jobs and tables (the old design: 63 batch jobs sweeping every merchant, events drained from a table); a stateless request pipeline (cannot hold subscriptions, timers or the ledger).

## Proposed — money contract: CommerceCloud's M1 to M7 plus billing additions (2026-12-03)

- **Proposed, for the data design document:** adopt CommerceCloud's money contract (`commercecloud-catalog/docs/BUILD-PLAN-22-money-and-price-scope.md`, M1 to M7) as the shared contract across CommerceCloud and Vrio, and add rules billing needs that a storefront contract does not cover. Assessed on its merits, not adopted because it exists; only plan 22's rules section was read (plans 25 and 27 may cover some additions).
- **M1 to M7, kept as written:** integer minor units plus ISO 4217 code with the exponent from the currency; a price is a scoped row; every price records whether typed or derived; an order records its currencies and rate, settlement filled in later; formatted values never stored; absent is not zero; never sum or compare across currencies.
- **Additions (M8 onward), proposed:**
  1. A unit-rate type finer than a minor unit (usage prices such as 0.0025 per call), rounded only when an invoice line is computed.
  2. Written rounding and allocation rules: where rounding happens (per line or per invoice, tax included), the rounding mode, and largest-remainder allocation when a discount, credit or partial payment is spread across lines.
  3. Refunds and chargebacks settle in the original charged currency and amount, never re-converted at a later rate.
  4. A sign convention and append-only money records: corrections are new entries, never edits.
  5. Price scope includes country and whether tax is included, not currency alone.
  6. ISO 4217 exponents in storage; conversion to a processor's or network's exponent (HUF, ISK, CLP and others differ) happens once, at the Vrio Payments boundary.
  7. Amounts travel as integers within JavaScript's safe range or as strings; the TypeScript core uses `bigint`.
  8. Reports convert into a reporting currency only as an explicit operation with a declared rate source and date.
- **Next:** write these into the data design document; propose the additions to the CommerceCloud side so both products keep one contract.
- **Rejected:** a separate Vrio money contract (two contracts drift, and CommerceCloud is a caller of Vrio); adopting M1 to M7 unchanged (cannot represent usage rates, refund FX or rounding, which billing needs).

## Open — who owns importing data (raised 2026-12-03)

- **Context:** the old system's import by API has special handling for at least one prospect (`fp`, 35 branches); doc 08 §3.5 plans a platform migration toolkit; doc 11 plans quiet import (history written without charges, emails or webhooks).
- **Proposed (not decided; JB unsure):** Vrio Config owns importing billing history and state (customers, agreements and where they are in their cycle, balances, payment tokens through the vault, network transaction IDs), because only its model can write them without side effects and it is the same path used to move merchants off the old system. rETL owns ongoing sync with third-party systems (storefronts, 3PLs, marketing tools).
- **Alternative:** rETL owns all import, writing through Vrio Config's API in a quiet-import mode. Simpler product boundary; but the API must then expose every internal state a migration needs, and rETL takes on billing-specific mapping.

## Open — owned by the Vrio security team (doc 03, items 9 to 11)

- Will Vrio Vault's connector send through a merchant's own Basis Theory or Evervault proxy?
- Will Vrio Vault's Payment API call a Vrio Billing decision endpoint on customer checkouts?
- Can a single-use payment token be retried on a second gateway?

## Open — decided by Phase 0

- Transactional database: DynamoDB versus Aurora Serverless v2 (Postgres).
- Timer approach: one scheduled wake-up per due item versus a due-work table drained by a worker.
