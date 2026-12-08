# Work follows change: review of every timed process

**Status:** first pass, 2026-12-07. Principle 9 (`docs/decisions.md`, decided by JB): every process does work in proportion to what changed, never in proportion to data size or how often a clock ticks; moving a process to another service (rETL included) does not exempt it.

## The test applied to each process

1. **What starts the work?** An event (something happened), a due time for one record, a person's request, or a clock tick.
2. **What does one run read?** Only what changed, or a whole table, segment, tenant or outside account.
3. **What does one run write?** Only changes, or copies, rebuilt mirrors and per-row logs.
4. **Pass:** if nothing changed since the last run, nothing is read, written or called. A clock may *start* work only where the business asks for a time (a report emailed at 9am, a renewal due on the 7th), and then it touches only the records due.

## Best-in-class patterns (what each process becomes)

| Today's pattern | Best-in-class replacement | Nothing-changed cost |
|---|---|---|
| **Due-time sweep:** a cron run queries a table for rows whose date has passed | A durable timer set when the record is created or changed, firing once for that record; the timer re-checks its condition (automation rule). A small daily "due and not done" check on a narrow index catches lost timers. | none between timers |
| **Poll an outside system:** fetch everything on a schedule | The provider's webhooks; where none exist, incremental polling from a stored cursor ("changes since"), backing off when idle | one cheap call per poll window, no writes |
| **Recompute on a clock:** rebuild a cache, count, widget, segment or forecast from production data | Incremental: update the aggregate or membership from each event (change stream into the analytics store); full rebuild only when the definition changes | none |
| **Deliver outward:** sweep a pending-events table | Outbox: the event is written in the same transaction as the change; a worker is triggered by it, retries with backoff, dead-letter queue | none |
| **Requested job polled from a to-do table** (exports, bulk updates) | The request enqueues a message; a worker runs when it arrives and reports progress | none |
| **Housekeeping:** delete or move old rows on a schedule | Storage lifecycle and time-to-live on the data itself; logs written to low-cost storage in the first place | none |
| **Plumbing:** cron fan-out over HTTP, lock flags, warmers | The scheduler and event bus; idempotent handlers instead of lock flags; no warmers | none |

## Every timed process (63), first pass

From `docs/inventory/generated/batch-jobs.csv` (entry points read; the work-selecting call shown). "Pass?" is today's code against the test. Measured cost comes next (see "Next").

| Process | Selects work by | Pattern today | Pass? | Replacement | Owner |
|---|---|---|---|---|---|
| Batch::process (renewals) | `Transaction_m::get_scheduled` | due-time sweep | no | per-charge timer | Billing |
| Batch::pause | `get_scheduled_pause` | due-time sweep | no | timer | Billing |
| Batch::expire | `get_scheduled_expired`, `get_scheduled_expire` | due-time sweep | no | timer | Billing |
| Batch::consent | `get_scheduled_consent`, `get_scheduled_renewals` | due-time sweep | no | timer | Billing |
| Batch::capture | `Order_m::get_scheduled_capture` | due-time sweep | no | timer | Billing |
| Batch::auto_capture | `Transaction_m::get_scheduled_capture` | due-time sweep | no | timer, or the shipment event | Billing |
| Batch::responder | `Responder_m::get_scheduled` | due-time sweep | no | timer per notice | Billing (notices) |
| Batch::responder_event | `Responder_m::get_scheduled_events` | deliver outward (sweep) | no | outbox worker | Billing (notices) |
| Batch::partial_responder | `Partial_responder_m::get_scheduled` | due-time sweep | no | timer from the abandoned checkout | Billing (notices) |
| Batch::order_abandoned | `Order_m::order_load_abandoned` | due-time sweep | no | timer from the checkout | Billing |
| Batch::ship | fulfilment connections | deliver outward / poll | no | outbox to fulfilment; webhooks back | rETL |
| Batch::track | carrier connections | poll outside | no | carrier webhooks; cursor polling | rETL |
| Batch::delivery | carrier connections | poll outside | no | carrier webhooks | rETL |
| Batch::chargebacks | dispute connections | poll outside | no | processor and alert webhooks | Payments |
| Batch::fraud | company settings, fraud connections | poll outside | no | ask risk at the decision point (get risk) | ScriptGate |
| Batch::marketing | `get_scheduled_marketing_automation` | recompute on a clock (segment to list) | **no (measured: largest I/O writer)** | segments by event (FR-SEG-001 to 006) | Billing + rETL |
| Batch::alert | `Alert_m::get_alerts` | recompute on a clock | no | rule on events | Analytics |
| Batch::schedule (scheduled reports) | `Schedule_m::get_scheduled` | clock request (legitimate) reading production | partly | same clock, read the analytics store | Analytics |
| Batch::init_cache_reports | `Dashboard_m::load_dashboards` | recompute on a clock | no | incremental aggregates | Analytics |
| Batch::counter | report filters | recompute on a clock | no | incremental aggregates | Analytics |
| Batch::widget | widgets, report filters | recompute on a clock | no | incremental aggregates | Analytics |
| Batch::customer_calculation | merchant volume, routes | recompute on a clock | no | update on charge events | Billing |
| Batch::cache_merchants | merchant volume, routes | recompute on a clock | no | update on charge events (routing facts) | Payments |
| Batch::init_forecast | backfill, connections | recompute on a clock | no | from the schedule itself (timers are the forecast) | Analytics |
| Batch::init_backfill | `Collect_m::backfill_load` | poll outside (import) | no | one-off import job, cursor based | rETL |
| Batch::init_backfill_calculate | — | recompute on a clock | no | part of the import job | rETL |
| Batch::init_connection | connections | poll outside (sync in) | no | webhooks; cursor polling; write only changes | rETL |
| Batch::init_connection_push | connections | deliver outward | no | outbox | rETL |
| Batch::init_event_push | push events | deliver outward (sweep) | no | outbox | Billing (events) |
| Batch::init_event_push_type | backfill, connections | deliver outward (sweep) | no | outbox | Billing (events) |
| Batch::validate_connection | connections | poll outside (health) | no | check on failure, not on a clock | rETL |
| Batch::init_sublytics_tracking | campaigns, connections, merchants | provisioning on a clock | no | provision on the change event | Platform |
| Batch::init_warm_lambda | — | warmer | no | none needed | Platform |
| Batch::check_export | `Export_m::get_todo` | requested job polled | no | queue | Analytics |
| Batch::check_bulk_update | `Bulk_update_m::get_todo` | requested job polled | no | queue | Billing |
| Batch::init_etl, init_etl_new | cron activity | recompute on a clock (copy all rows) | no | change stream | Analytics |
| Batch::clean_api_log, move_api_log | cron activity | housekeeping | no | logs to low-cost storage at write time | Platform |
| Batch::delete_inactive_customer_cards | `get_cards_inactive` | housekeeping (does nothing, DEF-075) | no | expiry on the card record | Vault |
| Batch::check_inactive_users | `user_load_inactive` | housekeeping | no | expiry timer per user | Platform |
| Batch::refresh_tokens | — | housekeeping on a clock | no | refresh on use or on expiry timer | rETL |
| Batch::check_access, Batch::trigger, Trigger::index, Trigger::sns, Batch_php8::check_access | — | plumbing (cron fan-out over HTTP, per tenant) | no | scheduler and event bus | Platform |
| Batch_php8::facebook, Batch_php8::init_ad_spend | connections | poll outside (ad spend) | no | cursor polling, daily | rETL |
| Fpbatch::init_connection_v2, Fpbatch::direct_fetch, Webhookbatch::direct_fetch | connections | poll outside (sync in) | no | webhooks; cursor polling | rETL |
| Webhookbatch::init_connection_webhooks | — | webhook intake run as a batch | no | webhook handler on arrival | rETL |
| Appprocess::clean_log, job_check, backfill_check | cron activity, exports | housekeeping and job health | no | alarms on the scheduler's own metrics | Platform |
| Appprocess::refreshRedis | — | recompute on a clock | no | update on change | Platform |
| Appprocess::checkPendingAcmCerts | — | poll outside (certificates) | no | certificate events | Platform (Webdra) |
| Trigger::check_connection_missing_all, validate_connection_all, validate_connection_qbops, update_keys, cache_counts | connections, settings | poll and recompute on a clock | no | on change or on failure | rETL / Platform |

**Kong's catalog sync** is not a batch job of its own but runs inside the connection syncs above (`init_connection` family): measured 7.0M `offers_cycle` and 4.9M `offers` updates a week, and an `offers` lookup by `connection_id, connection_offer_id` reading about 870K rows per call (probable missing index). Replacement: compare and write only fields that changed; key the lookup.

## Measured, 2026-12-07 (Sublytics account, read-only)

Source: `_diag/process-cost.md` (Performance Insights by statement, all seven writers, one week; CloudWatch page-load logs for run frequency; EventBridge rules). Load shares are reliable; Performance Insights **call and row counts are not** (it recorded roughly one call in 10,000 to 100,000), so no ranking here uses them.

**How jobs start.** An EventBridge rule publishes to SNS (`vrio-jobs`, `vrio-jobs2`, `vrio-jobs-alert`), which calls `/trigger/sns`, which loads `/batch/<job>` once per merchant (107). Measured cadences: every minute (responder_event, init_backfill, init_etl, init_connection, init_cache_reports), every 3 minutes (check_export), every 5 minutes (marketing, partial_responder, cache_merchants, init_connection_push, init_event_push, init_sublytics_tracking, check_bulk_update, order_abandoned; init_event_push_type for 3 merchants), every 15 minutes (capture, auto_capture, ship, alert), hourly (process, pause, schedule, chargebacks). That is about **1,120,512 job page loads a day**, each opening a merchant database to look for work; most find none.

**The second scheduler (found 2026-12-07).** The jobs with disabled EventBridge rules (capture, auto_capture, ship, alert, process, pause, schedule, responder, responder_event, partial_responder, cache_merchants, init_event_push: 12 jobs) are started by `curl/8.3.0` POSTs to `master.vrio.com/trigger/sns/v3` at second :01 on a crontab pattern (1 a minute, 4 at each 5-minute mark, 8 at each quarter hour, 12 at the hour), from NAT `nat-0f168edc8220aaddb` (18.216.19.139). Two hosts sit only behind that NAT: `jump-server` (`i-082c63d0934082921`, t3a.micro, since November 2023) and `Prod-VRIO-Batch php8`; the jump server matches the code comment in `Trigger::sns` ("the jump server passes with the internal secret"). Not yet confirmed by reading its crontab (needs a shell; Vrio). The enabled rules reach the UI hosts through SNS (`vrio-jobs` to `/trigger/sns`, about 355 deliveries an hour, `numRetries` 0; the sampled delivery log shows socket timeouts). So billing's schedule lives in two places, one of them a hand-kept crontab on a small host outside the code, and a failed SNS delivery is not retried. Requirement for the new design: a job's schedule is part of its definition, versioned with the code, visible, retried and alarmed.

**Share of all database load, one week (top items):**

| Item | Share | Kind | Replacement |
|---|---:|---|---|
| List totals on screens and API (whole-table counts, `Fields::get_count_all_v4`, `SQL_CALC_FOUND_ROWS`) | 11.5% | request path | cursor paging; no full counts, or a count kept up to date on change |
| Shared lookups (small lookups repeated) | 8.8% | request path | fetch once per request in batches; cache slow-changing data |
| Revision writes (77 `*_revision` tables) | 6.8% | request path and jobs | one append-only event history |
| Generic record loaders (callers not separable) | 6.7% | everything | small functions with their own queries (P11) |
| Offer option lists (`Campaign_m::load_offers`) | 6.3% | request path | a catalog read model updated on catalog change |
| Batch::marketing | 6.2% | job | segments by event (FR-SEG-001 to 006) |
| Connection sync in | 5.8% | job | webhooks or "changes since"; write only changes |
| Batch::responder_event | 4.0% | job | outbox |
| Batch::ship | 3.3% | job | outbox to fulfilment |
| Event push | 2.5% | job | outbox |
| Renewals (process, auto_capture) | 0.3% | job | per-charge timer |
| Not attributed (below each writer's top 100) | 29.2% | | |

Batch jobs together are about a quarter of load; **request paths are most of it**, so principle 9 applies to every screen and API call, not only timed jobs. Capture examined 11.7B rows in the week to find a few thousand due captures (rows examined are under-counted, so this is a floor).

**Request paths added to the review:** list totals, shared lookups, revision writes, offer option lists, generic loaders. Each gets the same test: if nothing changed, a repeated request reads nothing new from the transactional database.

## Next

1. **Measure, rank by cost.** For each process, its statements' share of database load, rows examined and rows written (Performance Insights statement statistics, read-only, in an AWS session), and how often it runs (`cron_activity`, needs Vrio). Result: this table sorted by measured cost.
2. **Read in depth, top of the ranking first.** Confirm each "selects work by" and "writes" from the code, as was done for marketing.
3. **Requirements.** Each replacement gets a requirement with its "nothing changed, nothing runs" acceptance test (as FR-SEG-002).
4. **rETL.** The same table is the checklist for rETL's design: every sync it takes over must pass the test, or the cost moves rather than goes.
