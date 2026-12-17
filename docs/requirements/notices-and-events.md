# Requirements: notices and events

**Status:** draft 1, 2026-12-05. From `docs/parity/notices-and-events.md` (6 scenarios) and the notice and event rows of offers and billing. Decisions held until the whole review is done.
**Scope:** notice templates and rules, sending and its record, links in notices, abandoned-checkout messages, outbound events and webhooks.
**For:** Vrio's AI framework. Business and functional requirements only.
**Cross-cutting rules:** `foundations.md` (FR-FND-001 to 015: actions, rules, automations, the delivery-to-payment chain, money, small functions, events, one public API, tenancy, principles 3, 4, 6, 8 and 9) applies here and is not repeated.

## Decisions for JB

| # | Question | Today | Proposed | What the choice changes | Entries |
|---|---|---|---|---|---|
| N1 | Who sends marketing messages (abandoned checkout) | Vrio sends them, without checking consent | **Decided 2026-12-07 (Claude, delegated by JB; principle 5):** Vrio publishes the event; the merchant's messaging tool sends, checking consent (rETL or the merchant's own) | consent risk and ownership | FR-NOT-004 |
| N2 | Events that cannot be delivered | dropped after the third batch run | **Decided 2026-12-07 (Claude, delegated by JB; principle 3):** retried with exponential backoff for up to 3 days (Stripe's norm), then held in a dead-letter list the merchant can replay for 30 days | integrations that miss updates | FR-NOT-005 |

## FR-NOT-001 Notice templates and rules
**Business need:** merchants tell customers about orders, charges, shipments and changes, in their own words.
**The system must:** hold templates (email or text, sender, subject, body with merge tags, sending connection, active) with platform defaults; hold rules (event, scope: phase, offer, dunning step, channel; template; delay; grouping) and use the most specific rule; never send an inactive template; every subscription event has a notice slot (FR-OFF-043, including plan completed).
**Today:** templates and five source levels; completion has no notice (PAR-OFF-073).
**Acceptance:**
- Given a refund notice on the offer and another on the channel, when a refund completes, then the offer's notice is sent.
**Covers:** PAR-NOT-001, 002.

## FR-NOT-002 Sending and the notice log
**Business need:** merchants and support must see what a customer was sent and whether it arrived.
**The system must:** queue each notice with its time, send it, and record template, order, subscription, charge, message and the scheduled, sent, delivered and read times from the provider; let staff resend or send by hand; keep transactional and marketing sending apart.
**Today:** as stated.
**Built as (FR-FND-003):** each notice rule is an automation: trigger: its event or time; condition: the subject is still in the state the rule names, re-checked when it fires; deadline: required notices fire late until the event they announce has happened (FR-OFF-044); action: send.
**Acceptance:**
- Given no notice due, when time passes, then no subject is read and nothing is sent.
- Given a sent receipt, when the provider reports delivery, then the log shows the delivered time.
**Covers:** PAR-NOT-003.

## FR-NOT-003 Links that act for a customer are signed
**Business need:** only the customer may consent, cancel or opt out through a link.
**The system must:** put a signed, expiring token bound to the customer and action in every such link; record each use.
**Today:** unsigned base64 IDs; the receiving application is not in this repository (security finding 7, to confirm).
**Acceptance:**
- Given a cancel link for subscription 100, when its ID is changed to 101, then the request is refused.
**Covers:** PAR-NOT-004.

## FR-NOT-004 Marketing messages respect consent
**Business need:** merchants must not message people who have not agreed to it.
**The system must:** publish an "abandoned checkout" event with the steps' timing; whoever sends marketing messages (N1) checks recorded consent per channel (email, text) and records the check; texts never go without express consent.
**Today:** sent to every unpaid order's customer (DEF-066).
**Acceptance:**
- Given a customer who did not opt in, when their checkout is abandoned, then no marketing email or text is sent and the log says why.
**Covers:** PAR-NOT-005; DEF-066.

## FR-NOT-005 Outbound events and webhooks
**Business need:** other systems must learn of every change once, reliably, and be able to trust the sender.
**The system must:** publish one versioned event per change for every tenant and entry point (FR-OFF-046); deliver webhooks through rETL (FR-FND-008 item 3), which signs every webhook, retries with exponential backoff for up to 3 days, then keeps undelivered events in a dead-letter list the merchant can replay for 30 days (N2); log each request and response; never drop an "updated" event without delivering the latest state.
**Today:** 36 event types; three tries then dropped; updates within 60 seconds skipped; signing only on the v2 webhook connection; events differ by host (DEF-039).
**Acceptance:**
- Given a subscriber down for six hours, when it returns, then every event of those six hours is delivered in order or available to replay.
**Covers:** PAR-NOT-006; DEF-039.

## FR-NOT-006 Migration
As FR-OFF-059 for these scenarios; templates and rules carried per tenant; notice logs carried as history; webhook subscribers moved to the signed format with notice.
**Covers:** all rows of the notices matrix.
