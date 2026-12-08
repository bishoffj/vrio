# Requirements: integrations

**Status:** draft 1, 2026-12-05. From `docs/parity/integrations.md` (18 scenarios: 15 outcome groups covering 115 connection libraries, plus connection records, data pushes and postbacks). Decisions held until the whole review is done.
**Rule:** the defined process of 2026-12-03: facts and requests come in through one published contract per kind of thing; Vrio Billing publishes versioned, signed events; vendor-specific adapters live in rETL; money moves only through Vrio Payments.
**For:** Vrio's AI framework. Business and functional requirements only.
**Cross-cutting rules:** `foundations.md` (FR-FND-001 to 015: actions, rules, automations, the delivery-to-payment chain, money, small functions, events, one public API, tenancy, principles 3, 4, 6, 8 and 9) applies here and is not repeated.

## Decisions for JB

| # | Question | Today | Proposed | What the choice changes | Entries |
|---|---|---|---|---|---|
| I1 | Outside billing platforms (24 connections) | live sync and imports per platform | **Decided 2026-12-07 (Claude, delegated by JB; principle 5):** one import contract in Vrio Billing for subscriptions, customers and orders; live sync only through rETL adapters for platforms merchants still run; the rest used once, for migration | which platforms stay connected after migration | FR-INT-002 |
| I2 | Partner enrolment (memberships, benefits, apps; 9 connections) | enrolled on purchase from push events | **Decided 2026-12-07 (Claude, delegated by JB; principles 5 and 7):** carried as rETL adapters from order events, only for partners merchants confirm; Which partners: waits for merchant confirmation | which partners stay supported | FR-INT-007 |
| I3 | Postback URLs on offers and orders | called on charge, cancel, reactivate | **Decided 2026-12-07 (Claude, delegated by JB; principle 5):** turned into webhook subscriptions at migration, with a notice period before old-style calls stop | partners that read postbacks | FR-INT-008 |

## FR-INT-001 One contract in, events out, adapters outside
**Business need:** merchants keep the outcomes their integrations give them, without vendor-specific code inside billing.
**The system must:** accept facts and requests from third parties only through Vrio Billing's published API, one contract per kind of thing, the same for every vendor; publish every change as a versioned, signed event (FR-NOT-005); leave vendor-specific mapping to rETL adapters; keep credentials for outside services in a secret store owned by the side that runs the integration, never in billing records.
**Today:** 115 connection libraries inside the old CRM, each its own mechanism; credentials on connection rows.
**Acceptance:**
- Given a fulfilment partner that only offers polling, when it is connected, then an rETL adapter reads Vrio Billing's events and the partner's API; Vrio Billing has no code for that partner.
**Covers:** PAR-INT-001, 010, 011, 016, 017.

## FR-INT-002 Outside billing platforms and imports
**Business need:** merchants bring subscriptions from other platforms, and some keep running both for a while.
**The system must:** offer one import contract (customers, payment method references, subscriptions with their phase and next date, orders, history) with a quiet mode (no charges, notices or webhooks) and a dry run; map outside products to offers per channel (PAR-OFF-087); keep the outside platform's status beside the local one while synced (I1).
**Today:** 24 platform connections, backfills by date range, offer maps per campaign.
**Acceptance:**
- Given an import of 1,000 subscriptions in quiet mode, when it completes, then no charge, notice or webhook was sent, and each subscription's next date matches the source.
**Covers:** PAR-INT-002.

## FR-INT-003 Disputes and alerts
As decided 2026-12-03: one disputes contract; one dispute record per transaction; refunds through Vrio Payments; side effects by merchant policy.
**Covers:** PAR-INT-003.

## FR-INT-004 Services Vrio Billing calls during a charge
**Business need:** tax, address checks, routing advice and retry services shape the charge itself.
**The system must:** call tax (FR-PAY-024), address validation (FR-ORD-002), routing services (FR-PAY-007) and retry services (FR-PAY-011) as stated steps with recorded answers and a stated behaviour when the service fails; read the risk verdict from ScriptGate (FR-PAY-019).
**Today:** each called inside the old flow, with differing failure behaviour.
**Acceptance:**
- Given the tax service times out, when an order is priced, then the channel's stated fallback applies and the price steps say so.
**Covers:** PAR-INT-004, 005, 006, 007, 008.

## FR-INT-005 Payments services belong to Vrio Payments
**The system must:** leave 3DS authentication and card vaults (PAAY, Spreedly, Vrio Payment Vault) to Vrio Payments; Vrio Billing passes the 3DS policy and reads results (FR-PAY-016).
**Covers:** PAR-INT-009.

## FR-INT-006 Storefronts and webhooks
**The system must:** serve storefronts (Webdra, Builder.io, partner checkouts) through quotes and checkout; deliver webhooks as FR-NOT-005.
**Covers:** PAR-INT-013, 014.

## FR-INT-007 Partner enrolment on purchase
**Business need:** some merchants enrol buyers in partner programmes.
**The system must:** publish the order events those enrolments need; adapters in rETL only for partners merchants confirm (I2).
**Covers:** PAR-INT-012.

## FR-INT-008 Postbacks become webhooks
**The system must:** replace per-offer and per-order postback URLs with webhook subscriptions to the same events; log every call (I3).
**Covers:** PAR-INT-018.

## FR-INT-009 The old core connection and exports
**The system must:** need no "core billing connection" row (the old type 18 gate on renewals and pushes disappears); file exports belong to reporting.
**Covers:** PAR-INT-015.

## FR-INT-011 Partners integrate through the public API
**Business need:** many partners (dispute and alert services such as Chargeblast, analytics, fulfilment and marketing tools) integrate with Vrio by calling its public API with credentials the merchant gives them. They must keep working, act only within what the merchant allowed, and not load the system by polling.
**The system must:** issue API credentials per merchant per partner, scoped to the actions the partner needs (for example read charges, record alerts, refund); attribute every action to the partner and the key; rate-limit per key; push changes as signed webhooks so partners need not poll; version the API by date with a published changelog; keep an equivalent for every endpoint and field partners call today, measured from the old system's API logs by partner key (not guessed).
**Today:** partners use legacy API users; which endpoints each partner calls, and how much of the list-query load (11.5% of database load) is partner polling, is not yet measured.
**Acceptance:**
- Given a partner key scoped to "record alerts", when it calls refund directly, then the call is refused naming the missing scope.
- Given a partner that read a charge yesterday, when the charge is refunded, then the partner receives a signed webhook without polling.
**Covers:** PAR-INT-003 (the API side of disputes and alerts).

## FR-INT-010 Migration
As FR-OFF-059 for these outcomes: per merchant, list each active connection, its group, and its new owner; nothing is switched off until its replacement has carried the same outcome on that merchant's data.
**Covers:** all rows of the integrations matrix.
