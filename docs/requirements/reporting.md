# Requirements: reporting

**Status:** draft 1, 2026-12-05. From `docs/parity/reporting.md` (11 scenarios) and doc 06 (target architecture). Decisions held until the whole review is done.
**Scope:** metrics and reports, saved rule groups, threshold alerts, dashboards, exports, saved analyses, cohorts sent to marketing tools, grouping categories and data scope. How the analytics store is built is doc 06's; this document states what merchants must be able to do.
**For:** Vrio's AI framework. Business and functional requirements only.
**Cross-cutting rules:** `foundations.md` (FR-FND-001 to 015: actions, rules, automations, the delivery-to-payment chain, money, small functions, events, one public API, tenancy, principles 3, 4, 6, 8 and 9) applies here and is not repeated.

## Decisions for JB

| # | Question | Today | Proposed | What the choice changes | Entries |
|---|---|---|---|---|---|
| R1 | Which stock reports carry over | every stock report and stock dashboard carried by default | **Decided 2026-12-07 (Claude, delegated by JB; principle 7):** carry those used in the last 90 days (doc 06 open question 3, measured from request logs); the rest on request; Waits for the request-log measurement | migration effort and what merchants find on day one | FR-REP-001, 010 |
| R2 | How long exports are kept | 30 days, fixed | **Decided 2026-12-07 (Claude, delegated by JB; principle 2):** a tenant setting, default 30 days | storage and what staff can re-download | FR-REP-005 |

## FR-REP-001 Metrics and reports
**Business need:** merchants see revenue, subscriptions, churn, declines, shipments and costs, grouped and filtered as they need, with numbers they can trust.
**The system must:** define each metric once, as reviewed and versioned code, answered from one analytics store with its freshness shown; offer reports as saved views (metrics, dimensions, filters, timeframes, totals, links to the customer); let tenants make their own views without writing SQL; never take query text, table names or index hints from stored or posted data.
**Today:** two engines chosen by heuristics and a tenant hard-code (DEF-058); report rows hold SQL fragments; index hints written into SQL as stored (security finding 9, confirmed for a stored value 2026-12-08).
**Acceptance:**
- Given a saved view with a posted field holding SQL text, when it is saved and run, then the text is refused or treated as a literal value and no query changes.
- Given a user with access, when they open the add screen for an alert, counter, report, schedule or dashboard widget, then it loads (today: six screens fail with HTTP 500, DEF-013).
**Covers:** PAR-REP-001, 002; DEF-058.; DEF-013

## FR-REP-002 Saved segments
**Business need:** reuse the same customer or transaction slice across reports, alerts and lists.
**The system must:** save named rule groups usable by views, alerts and cohorts; let a view lock its segment.
**Today:** rulesets as stated.
**Acceptance:**
- Given a view locked to segment "Trials", when a user opens it, then they cannot change the segment.
**Covers:** PAR-REP-003.

## FR-REP-003 Threshold alerts
**Business need:** merchants hear when a number crosses a line (approval rate, refunds, stock) without watching dashboards.
**The system must:** alert chosen users by chosen channels when a metric, per group, crosses a threshold (with an optional minimum volume) in a timeframe, from a chosen hour; once per group per timeframe; keep each alert event with its message and recipients.
**Today:** as stated, hourly.
**Acceptance:**
- Given an alert on approval rate below 70% with at least 50 attempts per gateway today, when one gateway reaches 65% on 60 attempts, then each chosen user is told once today for that gateway.
**Covers:** PAR-REP-004.

## FR-REP-004 Dashboards
**Business need:** a merchant's key numbers at a glance, against targets.
**The system must:** hold dashboards of widgets (a view, graph type, trend, limit), counters and cohorts, with targets per metric; answer from the analytics store with no per-tenant cache jobs.
**Today:** caches filled by batch jobs per tenant.
**Acceptance:**
- Given a widget with a target of 1,000 sales, when the dashboard opens, then the widget shows the value, the target and the freshness.
**Covers:** PAR-REP-005.

## FR-REP-005 Exports
**Business need:** take data out for finance and other tools.
**The system must:** export any view in the background with exactly the columns the user may see on screen; keep the file for the tenant's retention (R2); record who exported what.
**Today:** background exports to S3 deleted after 30 days; administrator-only columns included for every user.
**Acceptance:**
- Given a user who cannot see an administrator-only column on screen, when they export the view, then the file does not contain it.
**Covers:** PAR-REP-006; DEF-012.

## FR-REP-006 Saved analyses library
**Business need:** staff find the right view quickly.
**The system must:** keep saved views in ordered folders with titles, descriptions and search.
**Today:** analyses, categories and a searchable list.
**Acceptance:**
- Given a saved analysis "Refunds by offer", when a user searches "refund", then it is listed.
**Covers:** PAR-REP-007.

## FR-REP-007 Cohorts sent to marketing tools
**Business need:** reach a slice of customers in the merchant's marketing tool, kept up to date.
**The system must:** publish a segment's members as they are added and removed (FR-SEG-002), as events to rETL, each with the customer's consent per channel (FR-CUS-002), so no tool adds someone who has not agreed.
**Today:** lists pushed through marketing connections whatever the customer's opt-in.
**Built as (FR-FND-003):** trigger: a segment membership change (FR-SEG-002); action: publish the change to rETL with the customer's consent per channel.
**Acceptance:**
- Given no membership change, when a day passes, then nothing is published.
- Given a cohort of 100 customers, 10 of whom have not consented to email, when it syncs to an email tool, then the 10 are sent without email consent marked and the tool's list adds only 90.
**Covers:** PAR-REP-008; DEF-066.

## FR-REP-008 Grouping dimensions
**Business need:** group results by the merchant's own categories of merchant accounts and channels.
**The system must:** hold tags on merchant accounts (primary, secondary) and channels as dimensions in the analytics store.
**Today:** merchant and campaign categories, used only by reports and lists.
**Acceptance:**
- Given merchant accounts tagged "High risk", when revenue is grouped by merchant category, then they form one group.
**Covers:** PAR-REP-009.

## FR-REP-009 Data scope
**Business need:** staff, partners and affiliates see only the data they are allowed.
**The system must:** take each user's data scope from their grants on the server, for views, alerts, dashboards and exports, never from the request.
**Today:** taken from the request in the snapshot reviewed (security finding 3; confirmed on that snapshot 2026-12-08; reported fixed in newer code).
**Acceptance:**
- Given a user restricted to campaign A, when they change the request to campaign B, then no campaign B data is returned.
**Covers:** PAR-REP-010.

## FR-REP-011 Scheduled report deliveries
**Business need:** managers get the numbers they watch without logging in.
**The system must:** send a saved view to chosen users by chosen channels daily, weekly or monthly at an hour, optionally with a CSV or a file saved to a storage destination through rETL, with each user's data scope applied.
**Today:** as stated.
**Built as (FR-FND-003):** trigger: the delivery's time; action: run the saved view on the reporting store with each recipient's data scope and send it.
**Acceptance:**
- Given a scheduled delivery, when it runs, then no query reaches the transactional database.
- Given a weekly schedule on Monday at 08:00 with CSV, when Monday 08:00 passes, then each chosen user receives the view and a CSV limited to their scope.
**Covers:** PAR-REP-011.

## FR-REP-012 Eligible and billed cycles, by cohort
**Business need:** compare cohorts fairly (January signups have had more chances to be billed than February ones) and see skips as missed opportunities.
**The system must:**
1. Stamp on every billing event the values reporting needs, at the moment it happens: cycle number, outcome, phase, paid cycles so far, renewals so far, signup cohort, offer and channel. Reporting reads them and never redefines the engine's concepts.
2. Offer eligible cycles and billed cycles as metrics, by cohort, aligned by cycle number; a skip is an eligible cycle not billed; whether paused cycles are eligible is a report choice.
3. Label every count as "this cycle" or "total so far".
**Today:** none; charge counts include skips and are not labelled.
**Acceptance:**
- Given a January and a February cohort, when compared over their first 3 cycles, then each shows billed cycles per customer out of eligible cycles, with skips counted as eligible and not billed.
**Covers:** PAR-REP-001; D15.

## FR-REP-014 Goods committed, forecast and stopped
**Business need:** merchants plan stock and fulfilment from what is owed to customers but not yet shipped, and see what was stopped and why (JB 2026-12-08: every design is checked for the reporting it makes possible).
**The system must:** report, by item, variation, stock location and date: committed units (paid shipment lines not yet released), forecast units (renewals and box selections scheduled but not yet charged), and released units awaiting a carrier; shipments stopped before release by reason (refund, void, cancel, dispute, alert) and the units returned to stock; shipments released anyway after a refund ("ship anyway"), by user and reason; cancellations refused by the 3PL ("expected return"); all from the delivery-to-payment chain (FR-FND-005) and the shipment events, never recomputed from settings.
**Today:** no committed or forecast view; the old stock counter is not linked to any outside system (FR-CAT-015); shipments of refunded charges are not stopped by default.
**Acceptance:**
- Given 40 paid, unreleased lines of item A and 100 scheduled renewals of A, when the report runs, then committed is 40 and forecast 100.
- Given a refunded charge whose shipment was stopped, when the report runs, then the stop appears with reason "refunded" and its units are back in available stock where Billing's counter is the source.
**Covers:** JB 2026-12-08 (new).

## FR-REP-013 Box measures
**Business need:** merchants selling build-a-box see what customers choose and how the box performs (doc 19 §12).
**The system must:** report selections per item and shipment (upcoming demand); swaps in and out per item; the share of customers who chose, kept a standing selection, repeated or were held; held boxes and how they ended; average box value by size and tier; surcharge revenue; substitution rate; returns per item; all from values stamped on each event (FR-REP-012).
**Today:** no build-a-box.
**Acceptance:**
- Given 100 boxes locked in a period, 60 chosen, 30 repeated and 10 held, when the period's box report runs, then it shows 60%, 30% and 10%.
**Covers:** doc 19 §12 (new).

## FR-REP-010 Migration
As FR-OFF-059 for these scenarios; stock reports carried as shipped metric sets (R1); tenant views, segments, alerts, dashboards, cohorts and categories carried per tenant, with any SQL in them rewritten as metrics or dropped with a note to the tenant; export files not carried.
**Covers:** all rows of the reporting matrix.
