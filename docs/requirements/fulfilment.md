# Requirements: fulfilment release

**Status:** draft 1, 2026-12-05. From `docs/parity/fulfilment.md` (16 scenarios) and the fulfilment rows of offers and billing (PAR-OFF-055, 060 to 067). Decisions held until the whole review is done.
**Scope:** the shipment record, releasing goods from a charge, routing to a fulfilment connection, posting, tracking, delivery, changes before release, cancel, reship and returns. Each 3PL and carrier integration is rETL's (doc 10); this document states what Vrio Billing asks of it and records.
**For:** Vrio's AI framework. Business and functional requirements only.
**Cross-cutting rules:** `foundations.md` (FR-FND-001 to 015: actions, rules, automations, the delivery-to-payment chain, money, small functions, events, one public API, tenancy, principles 3, 4, 6, 8 and 9) applies here and is not repeated.

## Decisions for JB

| # | Question | Today | Proposed | What the choice changes | Entries |
|---|---|---|---|---|---|
| F1 | Grouping shipments to one address | shipments due up to 6 hours later are posted with the first, so some go out early; one tenant has its own rule | **Decided 2026-12-07 (Claude, delegated by JB; principles 1 and 2):** a released shipment waits up to the tenant's window (default 6 hours, today's reach) for other paid shipments to the same customer and address, then all post as one; a later shipment joins early only if its payment is secured; identical orders are not merged but shown to staff; different warehouses or out-of-stock items are not merged; off when the merchant's fulfilment platform consolidates | whether goods can leave before their date | FR-FUL-003 |
| F2 | Staff setting a status, tracking or date directly | allowed, with no event or notice | **Decided 2026-12-07 (Claude, delegated by JB; principles 3 and 4):** removed; staff use the actions, plus a "correct shipment" action with a reason that raises an event | whether downstream systems and customers hear of every change | FR-FUL-001 |
| F3 | Which pool sends fulfilment and shipped notices | the marketing pool | **Decided 2026-12-07 (Claude, delegated by JB; principle 5, compliance):** transactional | whether customers who left marketing still get shipping updates | FR-FUL-004 |
| F4 | Staff skip ignoring the step's "skippable" setting | allowed | **Decided 2026-12-07 (Claude, delegated by JB; principle 3):** allowed as a recorded override | whether staff can skip what customers cannot | FR-FUL-005 |

## FR-FUL-001 One shipment state machine with its history
**Business need:** merchants, support and other systems must know where every shipment is, and every change must be told once.
**The system must:** hold each shipment's state (pending release, released, shipped, delivered, cancelled, skipped, error, held for address, returned) and change it only through the actions in this document, each recording who, when and why and raising one event; keep the dates of each transition as history; correct a shipment only through a "correct shipment" action with a reason (F2).
**Today:** ten statuses, jobs select by dates; "Bad Address" is never set; staff can set status, tracking and dates with no event or notice (PAR-FUL-015).
**Acceptance:**
- Given a shipment marked shipped by staff, when it is saved, then a shipped event is raised and the shipped notice rule runs.
**Covers:** PAR-FUL-001, 015.

## FR-FUL-002 Release from a charge, and routing
**Business need:** goods go out only for what has been paid for, from the right warehouse.
**The system must:** create shipments from a charge by the release rule (FR-OFF on release: product type, prepaid count and interval, delay, quantity, item; and the type of the method that paid, card, ACH or wallet, so a merchant may set a longer delay for ACH; doc 18 §3.3); choose the fulfilment connection by the tenant's routing table (country and region, then country, then the phase's default), ignoring inactive tables; record the route chosen and why.
**Today:** as stated (PAR-OFF-060 to 064; campaign router).
**Built as (FR-FND-003):** trigger: the charge succeeded (or was authorised, where the merchant ships before capture), or the shipment's delay or date has come; condition: the invoice lines it fulfils are still paid (not refunded, voided, reversed or disputed; FR-FND-005 item 5), re-checked when it fires; action: release, writing shipment lines linked to the invoice lines they fulfil (FR-FND-005).
**Acceptance:**
- Given a router with a record for US and one for US-CA, when a California customer is charged, then the US-CA connection is chosen.
- Given a release rule that delays ACH-paid shipments by 5 days, when one renewal is paid by ACH and another by card, then the ACH one is released 5 days after its charge and the card one at once.
**Covers:** PAR-FUL-002, 003.

## FR-FUL-003 Posting through rETL
**Business need:** released shipments reach the warehouse once, combined where it saves cost, never ahead of the payment they depend on.
**The system must:** post a shipment only when it is due and its charge is complete, not declined and not skipped; group shipments to the same customer and address (F1): a released shipment waits up to the tenant's window (default 6 hours, today's reach) for other paid shipments there, then all post as one; a later shipment joins early only if the payment it depends on is secured; identical orders are not merged but shown to staff; items from different warehouses or out of stock are not merged; grouping is off when the merchant's fulfilment platform consolidates; send the corrected address when one exists; record the fulfilment id or the failure reason from rETL; let staff mark an error and repost; keep request and response logs in rETL with retention, not on the shipment.
**Today:** grouping reaches 6 hours ahead; one tenant has its own grouping rule (DEF-058); full request and response texts stored on the shipment.
**Built as (FR-FND-003):** trigger: a shipment released; condition: the payment it depends on is secured; deadline: the tenant's grouping window, when the group posts; action: post through rETL.
**Acceptance:**
- Given no shipment released, when the window period passes, then nothing is read or posted.
- Given a paid order released at 09:00 and a second paid order to the same address at 11:00, with a 6-hour window, when the window closes at 15:00, then both post as one shipment.
- Given a shipment to the same address whose payment is not yet secured, when the group posts, then that shipment is not in it.
- Given two orders with the same items and total to one address inside the window, when the group posts, then they are not merged and staff are shown both.
**Covers:** PAR-FUL-004, 011; DEF-058.

## FR-FUL-004 Tracking, shipped and delivered
**Business need:** customers and merchants know when goods ship and arrive.
**The system must:** accept tracking and delivery from rETL or staff; validate the tracking number; apply it to grouped shipments unless staff choose otherwise; raise shipped and delivered events; send the shipped notice by the most specific rule through the transactional pool (F3); record scan and delivery dates and the 3PL's backorder, allocation and cutoff detail as events; compute transit days in reporting with a tenant calendar.
**Today:** as stated, except notices go through the marketing pool; business transit days are wrong (DEF-068); backorder, allocation and cutoff dates are written by something outside the repository (PAR-FUL-016, to confirm); capture on shipment on 4 hosts (DEF-058).
**Acceptance:**
- Given a customer who unsubscribed from marketing, when their order ships, then they get the shipped notice.
**Covers:** PAR-FUL-005, 006, 016; DEF-058, 068.

## FR-FUL-005 Changes before release
**Business need:** staff and customers can fix or adjust a shipment until it leaves.
**The system must:** while a shipment is not released, allow: changing the address (and after release, a request to the 3PL through rETL with its answer recorded); moving the date, posting now, or charging now and posting; skip and unskip (skipping the charge when it has not happened, moving later prepaid shipments; staff override of the phase's skippable setting recorded, F4); adding, changing, removing or swapping items from the phase's allowed list. A refund for a removed item is that item's share through the refund rules, and the change and the refund succeed or fail together.
**Today:** staff and customers alike may skip only the next pending shipment and only when the step is skippable; there is no staff override (PAR-FUL-009, run 2026-12-08). After release only an event is raised for an address change (PAR-FUL-007, to confirm); swaps take any item at no price change; removing an item with refund refunds the whole charge, and deletes the item even if the refund fails (DEF-067).
**Resolution policy (FR-FND-016):** trigger: a shipment that cannot be delivered (address rejected, carrier return); options: hold and ask the customer to correct it, reship to a corrected address, refund the line; default: hold and ask the customer.
**Acceptance:**
- Given a charge of 60.00 for three items, when staff remove one item worth 20.00 with refund, then 20.00 is refunded and the item is removed only if the refund succeeds.
**Reporting:** skips by who made them (customer, staff within the policy, staff override) and reason, per phase and offer, and units moved by skips against forecast.
**Covers:** PAR-FUL-007, 008, 009, 012; PAR-OFF-065; DEF-067.

## FR-FUL-006 Cancelling a shipment
**Business need:** a shipment no longer wanted is stopped wherever it is.
**The system must:** cancel an unreleased shipment at once, recording the reason and returning its units to the committed and stock counts; for a released one, ask the 3PL through rETL and cancel only on its confirmation, recording the answer, and when the 3PL refuses, mark the shipment "expected return" so the merchant can plan for it; re-post the rest of a group without it; raise the cancelled event; leave refunds to the refund action.
**Today:** as stated; 37 connection libraries can cancel.
**Acceptance:**
- Given a released shipment whose 3PL refuses the cancel, when staff cancel it, then it stays released and the refusal is shown.
**Covers:** PAR-FUL-010.

## FR-FUL-007 Reships and free shipments
**Business need:** replace lost or damaged goods, or add a free shipment, without charging.
**The system must:** create a linked shipment with a reason, items and quantities (or another item), a shipping profile and a short edit window; against the original charge at no charge; raise an event.
**Today:** as stated (PAR-OFF-055 for free shipments).
**Acceptance:**
- Given a shipped order, when staff reship one item with reason "damaged", then a new shipment linked to the first is released after the edit window with no charge.
**Covers:** PAR-FUL-013; PAR-OFF-055.

## FR-FUL-008 Returns
**Business need:** returns are authorised, received and settled by the offer's policy.
**The system must:** issue an RMA (with an optional label request through rETL and an optional cancel); record a return once with quantities per item; send return notices; settle by the returns policy (trial, window, RMA or not, refund percentage or cancel, the partial-return rule).
**Today:** as stated (PAR-OFF-066, 067; partial returns DEF-036); labels only through the two ShipStation connections.
**Acceptance:**
- Given an RMA issued with a 30-day window and 80% refund, when the package is received on day 10, then 80% of the charge is refunded once.
**Covers:** PAR-FUL-014; PAR-OFF-066, 067; DEF-036.

## FR-FUL-009 Migration
As FR-OFF-059 for these scenarios; open shipments carried in their state with their fulfilment ids; history carried as transitions; routing tables and return profiles carried per tenant.
**Covers:** all rows of the fulfilment matrix.

## FR-FUL-010 Exceptions queue
**Business need:** operations staff work only the shipments that need a person, in order of urgency, and nothing waits unseen.
**The system must:**
1. Show every shipment that needs a person in one queue: held for address, held for stock, posting error from the fulfilment connection, cancel refused by the 3PL ("expected return"), likely duplicate (FR-FUL-003), undeliverable awaiting the customer (FR-FUL-005 resolution policy), and any shipment past its expected next step by the tenant's threshold.
2. Give each entry its reason, its age, the deadline of the resolution policy that applies (FR-FND-016) and what happens at that deadline, the owner (unassigned, or a staff member) and the actions allowed from its state.
3. Let staff assign, filter (reason, age, warehouse, offer, item, country) and act from the queue; every action is the shipment's own action (FR-FUL-005 to 008), recorded as usual.
4. Remove an entry only when the shipment leaves the exception state, whether by a person, an automation or an outside update; never by hiding it.
5. Offer the same queue through the public API, so a merchant's own tools or the AI operator can work it.
**Today:** no queue; staff find problem shipments through shipment search filters; "Bad Address" is never set (PAR-FUL-001).
**Acceptance:**
- Given a shipment held for stock for 3 days under a 30-day skip policy, when staff open the queue, then it shows reason "held for stock", age 3 days and "skips in 27 days".
- Given a held-for-address shipment whose customer corrects the address in the portal, when the correction is saved, then the shipment leaves the queue and the change is recorded with the customer as the actor.
**Reporting:** exceptions opened and resolved per day by reason; time to resolve by reason, owner and warehouse; how each was resolved (person, automation, policy deadline); exceptions still open by age.
**Covers:** PAR-FUL-001.

## FR-FUL-011 Bulk shipment actions with a preview
**Business need:** a stock problem, a warehouse change or a carrier outage affects many shipments at once, and staff must act on all of them safely.
**The system must:**
1. Select shipments by a saved condition (state, item, offer, warehouse, country and region, scheduled date range, exception reason), not only by ticking rows.
2. Apply one action to the selection: hold until a date, release now, move the date, change the fulfilment connection, swap an item for an allowed one, skip, or cancel.
3. Show a preview before applying: how many shipments and customers, which would be refused and why (for example already released, or the item not allowed in that phase), and any money effect (refunds, skipped charges).
4. Apply as a recorded batch: each shipment changes through its own action with the batch id and reason, refusals are listed, and the batch can be reversed where each action allows it.
5. Require a separate permission for bulk actions, and a second person's approval above a tenant-set size.
**Today:** bulk actions exist for subscriptions (for example bulk reactivate, which skipped a check single reactivate applies: DEF-088); no condition-based bulk action on shipments.
**Acceptance:**
- Given 40 pending shipments of item X, when staff preview "hold until the 20th" for item X, then the preview lists 40 shipments, 38 customers and no money effect, and applying it holds all 40 with the batch id.
- Given a selection that includes 2 released shipments, when staff apply "change fulfilment connection", then those 2 are refused with reason "already released" and the rest change.
**Reporting:** batches by action, size, user and reason; refusals per batch; shipments changed by batch against those changed one at a time.
**Covers:** DEF-088 (the same rule as single actions applies to bulk).
