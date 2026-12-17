# Requirements: foundations (cross-cutting)

**Status:** draft 1, 2026-12-08.
**Scope:** the building blocks, money rules, contracts and principles that every domain document relies on. Domain documents point here instead of repeating these rules; where a domain requirement and a foundation conflict, the foundation wins until the conflict is resolved in `docs/decisions.md`.
**For:** Vrio's AI framework. Business and functional requirements only.
**Sources:** `docs/decisions.md` (2026-12-07 automations, D2, principles 1 to 9; 2026-12-08 review, disputes and partners), `docs/plan/17-rebuild-plan-for-audit.md` §4 to §5.

## How to read this document

Each requirement states the rule, what the old system does instead, and acceptance criteria written so a test can fail. Requirements here are tested once, at the level of the building block or contract; domain requirements test their use.

---

## 1. Building blocks

## FR-FND-001 Actions
**Business need:** every change to money, goods, notices or agreements is one recorded verb, so it can be audited, retried safely and reached by every client the same way.
**The system must:**
1. Offer each part's changes only as named actions (Payments: authorise, capture, charge, void, refund; Fulfilment: release; Notices: send; Agreements: advance, pause, skip, swap, end; Money: record, allocate, reverse).
2. Make every action idempotent on a caller-supplied or derived key: a repeat returns the first outcome and changes nothing.
3. Check the caller's permission for the action, and record who (user, partner key, automation or AI operator acting for a user), when, why and the outcome.
4. Raise exactly one event per completed action.
**Today:** the same change is made by screens, API methods, batch jobs and connection libraries along different paths, with different checks (for example the alert path, DEF-083; capture by date, on shipment and by staff).
**Acceptance:**
- Given a refund action sent twice with one key, when the second arrives, then one refund exists and the second call returns the first outcome.
- Given a user without the refund permission, when they call refund through any client (screen, API, AI operator), then it is refused naming the missing permission.
- Given a completed release, when the event stream is read, then exactly one release event exists for it.
**Covers:** DEF-083.

## FR-FND-002 Rules
**Business need:** decisions (eligible, retryable, which merchant account, what amount) are made the same way everywhere and can be previewed before they change anything.
**The system must:**
1. Hold every rule as versioned data, never as code per merchant.
2. Evaluate a rule at the moment its action runs, against the facts of that moment.
3. Write custom conditions in one small expression language (CEL is the candidate) with limits on size, nesting depth and evaluation time per tenant.
4. Offer a dry run of any rule or rule change over recorded history, showing what it would have decided and for whom, before it is switched on.
5. Require a permission to change a rule; keep every version.
**Today:** rules are code, including branches for named merchants and hosts (DEF-058).
**Acceptance:**
- Given a routing rule edited to exclude an acquirer, when dry-run over last month, then the report lists the attempts whose merchant account would have changed.
- Given a custom condition deeper than the limit, when saved, then it is refused naming the limit.
**Covers:** DEF-058.

## FR-FND-003 Automations
**Business need:** "do this when that happens" is built once, safe to fire twice, and never stops silently.
**The system must:**
1. Represent every timed or event-driven behaviour as an automation: a trigger (a time, an event, or a person), an optional condition, a deadline with what happens if it is missed, and an action.
2. Attach each automation to a subject (a charge, agreement, shipment or dispute); cancel it when its subject ends.
3. Deliver triggers at least once; the action's idempotency (FR-FND-001) makes a repeat harmless.
4. Re-check the condition, and the subject's state and version, inside the same transaction as the action, so a retry can never charge an agreement cancelled, paused or paid a moment earlier.
5. Record every firing (fired, skipped and why, missed deadline and what followed).
6. Never scan all subjects to find due work; due work is found by its due time.
**Today:** separate mechanisms for capture, schedules, notices, retries, release and lock-flag batch jobs (DEF-074); a schedule waiting on an event that never comes stops billing silently (DEF-020).
**Acceptance:**
- Given a retry due at 10:00 and a cancellation committed at 09:59:59.9, when the retry fires, then no charge is made and the firing is recorded as skipped: agreement cancelled.
- Given the same trigger delivered twice, when both fire, then one action is performed.
- Given an automation whose deadline passes, when the deadline is reached, then its missed-deadline action runs and is recorded.
**Covers:** DEF-020, DEF-074.

## FR-FND-004 Merchants configure plans; the system compiles building blocks
**Business need:** merchants answer business questions, not configure mechanics; the same structure is what screens, the API and the AI operator produce.
**The system must:**
1. Offer setup as plans with defaults (for example "14-day free trial, then 59.00 a month, ships monthly, standard retries") and compile them into actions, rules and automations.
2. Never require a merchant to create a building block for an ordinary plan; expose building blocks to the API, advanced views and the AI operator for custom logic, under FR-FND-002's limits.
3. Show a 12-month preview of every charge, shipment and notice, including decline and skip paths, before a plan is published.
4. Treat "trial" as a preset that creates an introductory phase labelled trial; the engine has no trial concept (D2).
**Today:** a trial flag with hidden effects (DEF-006, DEF-007); behaviour spread across offer, step and campaign settings.
**Acceptance:**
- Given the plan "14-day free trial, then 59.00 monthly", when previewed, then the preview shows the trial reminder, the first 59.00 charge on day 14 and a declined-then-recovered path.
- Given the same plan created through the API, when compared with the one created on screen, then the compiled building blocks are identical.
**Covers:** DEF-006, DEF-007.

---

## FR-FND-016 Resolution policies
**Business need:** when something stops an agreement, charge or shipment going ahead normally (out of stock, a decline, a bank approval, a price change, an expiring card, an undeliverable shipment, a missing box selection, a cancel request), the merchant decides what happens from a set of options, in order, with a default, and the customer can be asked, with or without a storefront partner; built once, not once per feature (resolution policies, decision 2026-12-08; `docs/notes/resolution-policies.md`).
**The system must:**
1. Hold a resolution policy per trigger: the trigger and its subject; an ordered list of options, each an action (FR-FND-001) with an optional condition (FR-FND-002) and marked applied automatically or offered to the customer; a deadline; and a default for when the deadline passes. Set once per tenant, overridden per plan and, where the trigger allows, per item; versioned; with a dry run over recorded history (FR-FND-002 item 4).
2. Offer each trigger only its own options; never accept an option that loosens the fixed floor: the network retry rules (FR-PAY-009 item 5), no charge above what the customer agreed without their recorded choice, no release of goods not paid for (FR-FND-005), a direct cancel no policy can hide (FR-OFF-037).
3. Offer options to the customer by a notice with signed, expiring one-click links, one per option, bound to the customer and the choice (FR-NOT-003), and through the public API for a storefront partner (Webdra or another), with the same actions either way; record the customer's choice with what they agreed to (item, price, date).
4. Take suggested alternatives (where a trigger offers them) from a suggestions source built as a small function with a timeout and a fallback (FR-FND-007): a connected provider first (Webdra or another), then built-in rules over catalogue data (same product in another variant, same tag, same category, a list the merchant names); check each alternative against stock before offering it; show it at its own price unless the merchant marks the option "at the original price".
5. Record every firing: trigger, options tried or offered, the customer's answer or the missed deadline, the outcome and who or what decided it (FR-FND-003 item 5).
6. Report, for every trigger: how often it fired by plan, item, payment method and merchant account; which option resolved it, automatically or by the customer's choice, and how long it took; revenue kept against revenue lost.
**Triggers:** out of stock (FR-CAT-015); charge declined (FR-PAY-009, 011, 035; what happens when collection ends is FR-OFF-064 item 10); payment needs the bank's approval (FR-PAY-010, 016); price or offer change for existing subscribers (FR-OFF-054); payment method expiring before the next charge (FR-PAY-011); shipment cannot be delivered (FR-FUL-005); box selection missing at the cutoff (FR-OFF-063); cancel requested (FR-OFF-037: Billing supplies the actions, the save flow is Webdra's).
**Today:** each of these is its own mechanism or missing: four retry mechanisms, stop codes and kill codes as raw gateway codes per tenant, no back-order or substitution, no customer choice by link.
**Built as (FR-FND-003):** a resolution policy compiles to automations on its subject: the trigger fires the first option; an offered option waits for the customer's link or the deadline; each later option and the default are the missed-deadline actions, each re-checking the subject's state in its own transaction.
**Acceptance:**
- Given an out-of-stock policy "offer alternatives, then back-order after 3 days", when an item runs out before a renewal, then the customer is sent the in-stock alternatives with links; if they choose one, its line is charged at the price shown and recorded with their choice; if they do not answer in 3 days, the renewal is charged and the shipment waits as back-ordered.
- Given a merchant trying to add "retry" after a Visa Category 1 decline to a decline policy, when they save, then it is refused naming the network rule.
- Given no Webdra connection, when a policy offers options to the customer, then the customer receives the notice with links and the choice works the same way.
- Given a connected suggestions provider that times out, when alternatives are needed, then the built-in rules supply them and the fallback is recorded.
**Covers:** doc 18 §3.7; decision 2026-12-08 (resolution policies).

## 2. Money

## FR-FND-005 Every delivery traces to what paid for it
**Terms (2026-12-11):** an invoice line is a line of a Sale (FR-FND-017); "invoice" names only the document a Sale renders as.
**Business need:** returns, refunds, revenue and disputes rest on knowing which payment paid for which goods.
**The system must:**
1. Link every shipment line to what it fulfils, every invoice line to the deliveries it pays for, and every payment to the invoice lines it is allocated to; write the links when the charge is created and the shipment released.
2. Refuse, in the database, a shipment line, invoice line or allocation that breaks the chain.
3. Record replacements and goodwill shipments as 0.00 invoice lines with a reason code; record a back-order split as two shipment lines on one invoice line.
4. Never release a shipment ahead of the payment it depends on.
5. Release a shipment only if, at that moment, the invoice lines it fulfils are still paid: lines refunded, voided, reversed or under an open dispute do not release. A shipment waiting on a delay, a date rule, stock or grouping re-checks this when it is due.
6. Report what the chain knows about goods not yet shipped: committed units (paid, not yet released) by item, release date and stock location, apart from forecast units (renewals scheduled but not yet charged); and shipments stopped before release, by reason (refund, void, cancel, dispute, alert) and by what happened to their stock (FR-REP-014).
**Today:** a shipment points only to the charge that created it; returns of trials, prepaid bundles and recovered declines need special cases. Cancelling a subscription cancels shipments of unpaid charges only (`cancel_order_offer`, around 8969), and the refund's "cancel active shipment" option is off by default (`Transaction.php` 2899), so a refunded and cancelled order's delayed shipment is still released (alerts: DEF-084).
**Acceptance:**
- Given a two-phase trial where phase 2's first charge was recovered on retry, when the first box is returned, then the refund is what was paid for that box.
- Given a shipment line with no invoice line, when saved, then the database refuses it.
- Given a lost parcel replaced, when the replacement ships, then it carries a 0.00 invoice line with reason "carrier loss".
- Given a charge paid on day 0 with a 3-day release delay, refunded in full and its subscription cancelled on day 1, when day 3 comes, then nothing is released, the shipment shows cancelled with reason "refunded", and its units leave the committed count.
- Given 40 paid, unreleased shipment lines for item A due next week and 100 renewals of A scheduled for next month, when the commitments report runs, then it shows 40 committed and 100 forecast, separately.

## FR-FND-006 Money values and order
**Business need:** the same cart gives the same total everywhere, and nothing is lost to rounding or units.
**The system must:**
1. Hold every amount as an integer in minor units with an ISO 4217 currency; "not set" is never zero; normalise outside amounts (some partners send major units) at the edge.
2. Apply money in a fixed order: discounts, then tax, then gift balance and credit as payment.
3. Split any amount across its parts by one rule whose parts sum exactly.
4. Compute the refundable balance of a charge as captured less refunds, external refunds, network credits and lost chargebacks; refuse refunds beyond it.
**Today:** parts rounded separately (DEF-060); alerts record refunds made outside Vrio through the same yes/no flag (DEF-083, withdrawn).
**Acceptance:**
- Given 10.00 split three ways, when split, then the parts are 3.34, 3.33, 3.33.
- Given a partner sending 45.15 in major units, when recorded, then 4515 minor units are stored.
- Given a 50.00 charge with a 50.00 network credit, when a refund is asked, then it is refused naming the network credit.
**Covers:** DEF-060.

---

## 3. Contracts

## FR-FND-007 Small functions with a timeout and a stated fallback
**Business need:** an outside service that is slow or down never stops checkout or renewals, and every fallback is visible.
**The system must:**
1. Reach each outside fact through one small function (get stock, get merchant account, get tax, get risk, get payment method), each with a stated timeout in milliseconds, whether it may be retried (idempotent only), its fallback, and what is recorded when the fallback is used.
2. Check stock at quote and again at charge.
3. Keep a quote binding when tax falls back, marked "tax estimated", with the difference recorded for reconciliation.
4. Record a risk verdict that timed out as "unknown (fallback)".
5. Keep off the charge path every outside call the charge does not need: conversion into a reporting currency is a separate operation with a stated rate source and date (money contract addition 8), and never fails a charge.
**Today:** outside calls are made inside long code paths with different behaviour per gateway or connection; a non-USD charge calls the exchange-rate service with a 1-second timeout it cannot catch, and fails with HTTP 500 (DEF-085).
**Acceptance:**
- Given the tax service not answering within its timeout, when a quote is made, then the quote is returned marked "tax estimated" and the fallback is recorded.
- Given ScriptGate unavailable, when a checkout runs, then it completes and the attempt records the verdict "unknown (fallback)".
- Given the exchange-rate source unavailable, when a EUR checkout runs, then it is charged in EUR and the reporting conversion is done later.
**Covers:** DEF-085.

## FR-FND-008 Events and webhooks
**Business need:** other systems learn of every change once, can trust the sender, and never block Billing.
**The system must:**
1. Write each event in the same transaction as the change (outbox).
2. Deliver to each subscriber from its own queue, so a slow subscriber never blocks another or the outbox.
3. Hand outbound webhooks to rETL, which delivers them for every application (decision 2026-12-11): Billing defines and versions the events and keeps each in its outbox until rETL confirms receipt; rETL signs every webhook, carries the per-subject sequence number, retries with backoff for up to 3 days and keeps undelivered events in a dead-letter list the merchant can replay for 30 days.
**Today:** events dropped after three tries; signing on one connection only; events differ by host (DEF-039).
**Acceptance:**
- Given a subscriber down for six hours, when it returns, then every event of those six hours is delivered or available to replay, each with its sequence number.
- Given a webhook body altered in transit, when verified with the signature, then verification fails.
**Covers:** DEF-039.

## FR-FND-009 One public API for every client
**Business need:** screens, storefronts, partners, developers and the AI operator do exactly what the merchant allows, through one door.
**The system must:**
1. Expose every capability through the public API; nothing exists only in the admin.
2. Scope credentials per merchant and per client (user, partner, AI operator acting for a user), rate-limit per key, and attribute every action (FR-INT-011 for partners).
3. Keep idempotency keys per tenant, endpoint and key for at least 7 days.
4. Version by date with a changelog.
5. Treat a capability as unfinished until it is validated data plus API actions with a preview (the AI-ready rule).
**Today:** screen-only actions; legacy API users with full access; permission checks that fail open (security finding 2).
**Acceptance:**
- Given a partner key scoped to "read charges", when it calls refund, then it is refused naming the scope.
- Given a new capability with a screen but no API action, when the release checklist runs, then it fails.

## FR-FND-010 Tenancy enforced by the data layer
**Business need:** no merchant ever sees or changes another merchant's data, whatever a developer forgets.
**The system must:** carry the tenant (organisation and sub-organisation) on every record; enforce the tenant filter in the data-access layer (a mandatory predicate or row-level security), not in each query.
**Today:** one database per merchant; report scope taken from the request (security finding 3).
**Acceptance:**
- Given every repository method, when called with tenant A's context for tenant B's record, then nothing is returned or changed (a Phase 0 test runs this over every method).

---

## 4. Principles as tests

## FR-FND-011 Nothing silent (principle 3)
**The system must:** hold or refuse with a named reason code whenever an action does not do what was asked; make every bypass of a check a separate permission, recorded with who and why.
**Today:** silent outcomes (a repeated checkout reuses an order; a blocked customer keeps being charged depending on the path; refunds skipped with only a note).
**Acceptance:**
- Given any refused action, when the response is read, then it carries a reason code from the published list.
- Given a staff override of a pre-charge check, when used, then it is refused without the override permission and recorded with it.

## FR-FND-012 The past is fixed (principle 4)
**The system must:** never edit settings in place (every change is a new version); keep existing agreements on their version unless moved deliberately, with any notice the law requires; correct facts with new entries; allow one exception, privacy erasure, which anonymises personal data in account records and writes a tombstone event, never touching ledger facts.
**Today:** offer edits reach every subscriber at the next charge; revision tables and editable totals.
**Acceptance:**
- Given a price raised on an offer, when an existing subscriber renews, then they pay their version's price.
- Given an erased customer, when their old invoice is read, then amounts and dates are intact and personal fields are anonymised.

## FR-FND-013 Same customer, same card means a verified key (principle 6)
**The system must:** decide "same customer" and "same card" only by a verified key (the payment provider's fingerprint of each payment method, wallets included; the caller's checkout key; a signed-in identity), never by matching names or addresses; until fingerprints are available from Vrio Payments, use today's keys and say so in the limit's description.
**Acceptance:**
- Given two cards with different fingerprints and the same name, when a one-per-card limit is checked, then both are allowed.
- Given one customer with two saved methods, when a limit or a fraud check runs on a charge, then it uses the fingerprint of the method being charged.

## FR-FND-014 No setting depends on another (principle 8)
**The system must:** give every setting one meaning on its own; derive links between answers as facts; find money by its links, never by step number, charge number or flag; fail the build when a setting's validation or meaning branches on another setting's value, except an allow-list with a written reason per entry.
**Today:** the trial flag, the campaign recurring-shipping flag, "Alert Management" changing what a refund does.
**Acceptance:**
- Given a new setting whose validation reads another setting, when the build runs, then the schema test fails naming both.

## FR-FND-015 Work follows change (principle 9)
**The system must:** do work in proportion to what changed, never to data size or clock ticks; give every process the test "if nothing changed, nothing runs" (no reads of unchanged data, no writes, no outside calls); hold a cost budget per flow (maximum cloud operations per checkout, renewal, retry, report query) checked in CI; attribute compute, events and storage per tenant.
**Today:** a marketing sync recomputing whole segments up to every 5 minutes; a catalog sync rewriting offers; about 1.12 million job page loads a day (doc 16).
**Acceptance:**
- Given no change to any customer fact, when an audience sync's schedule passes, then no read, write or outside call is made.
- Given a change that doubles the events written per renewal, when CI runs, then the renewal cost budget test fails.

## FR-FND-017 The Sale: what each billing occasion owes and delivers
**Added:** 2026-12-11 (JB: decisions of 2026-12-11; gaps drafted for review).
**Business need:** every amount owed is one record with its balance, so past due, collection, refunds, disputes, receivables and invoices read the same fact, and no charge goes missing from view (DEF-089).
**The system must:**
1. Create one Sale per billing occasion: a checkout, a renewal cycle, a charge made by staff or the customer, a usage period close (FR-OFF-065). Subscriptions of one order billed together share one Sale with a line each; billed apart, each has its own Sale. A scheduled cycle is a forecast, not a Sale.
2. Give each Sale its lines: what is owed (item or fee, quantity, unit price, discounts, tax, shipping), the agreement and order line it comes from, the service period it covers (start and end) and its timing: in advance (subscription periods) or in arrears (usage); and a due date (at once for automatic charges; the payment terms when an invoice is sent).
3. Keep on the Sale, from its lines, allocations and ledger entries, enforced by the database: total, paid, refunded, credited by the network, under dispute, voided, written off, and the balance owed; one state (open, paid, voided, written off; "part paid" is open with payments); and while open, a collection status: collecting (retries, fallback or the customer's link running) or not collecting.
4. Change amounts only by entries: payments allocated (FR-FND-005), refunds, network credits, chargebacks and reversals, voids and write-offs, each with a reason and an actor. A billed line is never edited; a correction is a new entry or a new Sale.
5. Record every attempt (a Transaction) against its Sale, so a Sale lists its attempts across merchant accounts and payment methods, and its refunds, alerts and chargebacks.
6. End a checkout Sale whose payment never succeeds as voided with reason "did not start"; keep a renewal Sale open until it is paid or the end of collection settles its balance (FR-OFF-064 item 10).
7. Render a Sale as an invoice document when its collection is "send invoice" (business terms, Phase 6) or a customer asks for one: the invoice is the Sale shown as a document, not a second record.
**Today:** no Sale record. A Sale is rebuilt on every read from charge rows: its id is the first attempt, its status the latest attempt, with no balance, no due date and no refunded or charged-back status; a renewal billed apart from another on the same order has no Sale at all; the next unbilled cycle is listed as a Sale (PAR-ORD-059).
**Reporting:** billed against collected by period; open balances by age (receivables), by plan, offer and merchant account; recovery by path (retry, fallback, updated method, customer link); unpaid amounts by how they ended (voided, written off, kept owed); net per Sale after refunds, network credits and chargebacks; amounts by service period, for deferred revenue.
**Acceptance:**
- Given two subscriptions on one order renewing apart, one approved and one declined, when Sales are listed, then both appear: one paid, one open and collecting.
- Given a renewal declined and recovered on a retry two days later, when its Sale is read, then it is paid, with two attempts and one allocation.
- Given a paid Sale refunded 1.00 and then charged back in full, when it is read, then it shows refunded 1.00 and the rest under dispute, and none of its lines was edited.
- Given a scheduled cycle not yet billed, when Sales are listed, then it is not among them and it appears in the forecast.
- Given a plan with a monthly base fee and metered usage, when March closes, then one Sale holds an in-arrears line for March usage and an in-advance line for April's fee.
**Covers:** PAR-ORD-059; DEF-089; doc 17 §5.3.

## FR-FND-018 Change sets: AI drafts, bulk actions and imports
**Added:** 2026-12-11 (JB: decisions of 2026-12-11; gaps drafted for review).
**Business need:** a change drafted by the AI operator, a bulk action and an imported change are previewed, approved, applied and undone the same way, and each is traceable.
**The system must:**
1. Hold a change set: who drafted it (a user, the AI operator for a named user, a partner key, an import), the intent in words, the changes as API actions with their inputs, the preview (who and what each change touches, money effects, what would be refused and why), the approvals, and the result of each change.
2. Move a change set through: draft, previewed, approved, applied (fully or in part, each change's result recorded), rejected, undone. A change set whose preview is older than a settings version it touches is previewed again before it applies.
3. Require a person's approval for money, consent, pricing, routing, subscriber terms and disclosures; allow automatic approval for other changes below an impact threshold the tenant sets (doc 17 §10.4).
4. Apply each change through its own action with its own checks; undo by the inverse actions where each allows, listing those that cannot be undone.
5. Run bulk actions (FR-ORD-018, FR-FUL-011) as change sets.
**Today:** no change sets; bulk updates skip checks the single action applies (DEF-088); no AI operator.
**Reporting:** change sets by source (person, AI operator, bulk, import), time to approval, changes applied, refused and undone; AI drafts accepted unchanged, edited or rejected.
**Acceptance:**
- Given the AI operator drafting "raise the coffee plan to $26 for new customers", when it is previewed, then it shows a new version, existing subscribers unaffected and the new price for new signups, and nothing changes until a person approves.
- Given an applied change set of 40 shipment holds, when it is undone, then the 40 holds are released and any change that could not be undone is listed with its reason.
**Covers:** DEF-088; doc 17 §10.

## FR-FND-019 Actors and delegation: people, systems and agents
**Added:** 2026-12-11 (JB: decisions of 2026-12-11; gaps drafted for review).
**Business need:** every action names who took it, and a customer can let an AI agent act for them within limits they set, so merchants can sell to and serve customers through agents safely.
**The system must:**
1. Record on every action and event its actor: the customer; a staff user; the merchant's AI operator acting for a named user; a partner key; an automation; or an agent acting for a customer, with the agent's identity and platform, whether it was verified (by ScriptGate or the card network) and the delegation it used.
2. Hold delegations: the customer, the agent, the scope (buy within limits; manage subscriptions: skip, pause, swap, cancel; read only), limits (amount per order and per period, merchants or plans), expiry, and how it was granted (a signed mandate, FR-CUS-015, or the signed-in customer). The customer can revoke one at any time, from the portal or by link.
3. Check the scope on every checkout and self-service call an agent makes, and refuse outside it with a named reason the agent can read.
4. Treat an agent's actions within its delegation as the customer's for consent and cancellation, while recording that an agent took them.
**Today:** actors are staff user ids and API users; no agents or delegations.
**Reporting:** actions, orders and cancels by actor type and agent platform; refusals for scope; delegations granted, used and revoked.
**Acceptance:**
- Given an agent with a "manage subscriptions" delegation, when it cancels a subscription, then it is cancelled and the event names the agent and the delegation.
- Given an agent with a "read only" delegation, when it asks to skip a cycle, then it is refused with "outside delegation scope".
- Given a delegation the customer revoked, when the agent calls again, then it is refused with "delegation revoked".
**Covers:** doc 17 §10; agentic commerce review (2026-12-10).

---

## Not in this document
- Domain behaviour (offers, payments, fulfilment, notices, customers, reporting): the domain documents, which point here.
- Technology choices: Vrio's engineering framework (candidates in doc 17 §7).
