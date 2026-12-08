# Requirements: segments and audience sync

**Status:** draft 1, 2026-12-07. Replaces the old "marketing automations" (cohort to email-list sync).
**Scope:** customer segments (saved rules over customer facts) and keeping a list in an outside marketing tool in step with a segment.
**For:** Vrio's AI framework. Business and functional requirements only.
**Cross-cutting rules:** `foundations.md` (FR-FND-001 to 015: actions, rules, automations, the delivery-to-payment chain, money, small functions, events, one public API, tenancy, principles 3, 4, 6, 8 and 9) applies here and is not repeated.

## Why this is being redesigned

Measured on the Sublytics account (2026-12-07, Performance Insights, one week): the largest writer of database I/O is this feature. On godzilla, 34.0M inserts into `connections_marketing_actions_customers`, 18.5M deletes from and 17.0M re-inserts into `connections_marketing_lists_customers`; godzilla is 58% of all billed I/O, and the I/O also drives backup cost.

How the old feature works (`Batch::marketing` 1544, `Marketing::run_cohort_import` 659, `add_customers` 367, `delete_old_customers` 432, `marketing_action` 509):
- A segment is a saved Customers search (`cohorts.cohort_url`), any of the 63 filters of `Search::customer`.
- An automation (`connections_marketing_automations`) links a segment to a list in Klaviyo, ActiveCampaign, SendGrid, Sendlane or Ontraport, with a frequency of every 5 minutes, hourly, daily, weekly or monthly (`Options::automation_frequency` 5438) and an optional "remove customers who leave".
- Each run recomputes the whole segment, compares it with a full copy of the list kept in the database, optionally fetches the whole list back from the tool, and writes one log row per customer added or removed. The log is never cleared.

Work grows with segment size x runs (288 runs a day at "every 5 minutes"), not with what changed. Why the same customers leave and come back (deletes are almost equal to re-inserts) is not known; to confirm with Vrio (merchant, automations, frequency, customers moved per run).

## Decisions for JB

| # | Question | Today | Proposed | What the choice changes | Entries |
|---|---|---|---|---|---|
| S1 | Which customer facts a segment can use | all 63 Customers-search filters, including single order, transaction and shipment IDs | **Decided 2026-12-07 (Claude, delegated by JB; principle 7):** a curated set of customer facts (profile, purchases, status, dates); single-record IDs dropped | what merchants can segment on; how much has to be tracked | FR-SEG-001 |

## FR-SEG-001 A segment is a rule over customer facts
**Business need:** merchants group customers to market to them.
**The system must:** let a merchant define a segment as conditions on customer facts (the curated set, S1), preview its members and count, and use it in audience syncs and reports.
**Today:** a saved search URL; any Customers-search filter.

## FR-SEG-002 Membership changes only when something happens to the customer
**Business need:** segments are current without re-running them.
**The system must:** when an event changes a customer's facts, evaluate only that customer, only against segments that use those facts, and record an "entered" or "left" change only when membership flips. Nothing runs for customers nothing happened to.
**Acceptance:**
- Given a segment "active subscribers" and no customer events for a day, then no membership writes and no outside calls happen that day.
- Given a customer's subscription is cancelled, then that customer leaves "active subscribers" within a minute and no other customer is evaluated.

## FR-SEG-003 Relative dates use one timer per customer
**Business need:** segments such as "ordered in the last 30 days" stay correct as time passes.
**The system must:** when a customer enters a segment with a relative date condition, set one timer for the moment the condition stops holding; a newer qualifying event moves the timer; the timer re-checks the condition when it fires (automation rule) before removing the customer.
**Built as (FR-FND-003):** as stated: one timer per customer and condition, re-checking the condition when it fires.
**Acceptance:** given a customer who ordered on 1 March and a segment "ordered in the last 30 days", then they leave on 31 March, and a second order on 20 March moves that to 19 April.

## FR-SEG-004 Full evaluation only when a segment is created or changed
**Business need:** a new or edited segment is filled straight away.
**The system must:** evaluate all of the tenant's customers once when a segment is created or its rule changes, then maintain it by FR-SEG-002 and 003; offer a scheduled reconciliation (default weekly) that reports and corrects drift.

## FR-SEG-005 Membership is stored once and changed only on a flip
**Business need:** cost and storage follow what changes.
**The system must:** keep one membership row per member per segment, written only when membership changes; append each change (who, segment, entered or left, why, when) to the event history in low-cost storage; keep no per-run copy of the list and no per-run per-customer log in the transactional database.

## FR-SEG-006 Audience sync sends changes only
**Business need:** the marketing tool's list matches the segment.
**The system must:** send the tool only entered and left changes, in batches, with retries and the tool's rate limits; never fetch the tool's whole list on every change; reconcile against the tool's list on the reconciliation schedule (FR-SEG-004); show the merchant the last sync, the pending changes and any failures. Where the tool builds its own segments from customer events and properties (for example Klaviyo), offer to send those instead of a list.
**Today:** every run fetches and compares whole lists; no frequency setting is needed in the new design.
**Built as (FR-FND-003):** trigger: a membership change; action: add it to the tool's next batch, sent within the tool's rate limits with retries.

## Every Customers-search filter and what changes it

All 63 filters of `Search::customer`, grouped by what can change a customer's membership. Each maps to an event the system already produces or to a timer; none needs a recurring re-run.

| Group | Filters | Which ones | What can change membership |
|---|---|---|---|
| Customer profile, address or card changed | 22 | Customer ID, Connection Customer ID, Connection, First Name, Last Name, Email, Phone, IP Address, Shipping Address, Shipping City, Shipping State, Shipping Zipcode, Shipping Country, Billing Address, Billing address main, Billing City, Billing State, Billing Zipcode, Billing Country, Card First 6, Card Last 4, Is Blacklist | customer created or edited; address or card added, edited or removed |
| What they bought | 10 | Order ID, Connection Order ID, Order Offer ID, Connection Order offer ID, Offer ID, Campaign ID, Discount Code, Merchant Account, Recurring order offers, Tests orders | order placed; subscription created, swapped or its merchant account changed |
| Current status | 14 | Order Offer Status, Transaction Type, Transaction ID, Connection Transaction ID, Has transaction, Declined transactions, Current Billing Cycle, Billing Cycle, Shipment ID, Connection Shipment ID, Shipment Status, RMA Number, RMA Status, Tracking Number | charge succeeded, declined, refunded or voided; subscription status changed; shipment created, shipped, delivered, returned; RMA opened or closed |
| Relative dates (a timeframe such as "last 30 days") | 5 | Acquired Date, Order Created Date, Order Ordered Date, Transaction Complete Date, Shipment Created Date | the event that sets the date, plus one timer per customer for the moment the window passes |
| Fixed date ranges (from / to) | 12 | From Acquired Date, To Acquired Date, From Modified Date, To Modified Date, From Order Created Date, To Order Created Date, From Ordered Date, To Ordered Date, From Transaction Complete Date, To Transaction Complete Date, From Shipment Created Date, To Shipment Created Date | the event that sets the date; nothing after the range ends |
