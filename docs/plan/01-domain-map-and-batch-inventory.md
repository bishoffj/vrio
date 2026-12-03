# Vrio CRM (sublytics) — Phase 1: Domain Map and Batch Job Inventory

Measured from code on 2026-12-02, repository `sublytics`, branch `main`, head `0a3a5a6db`.
Phase 1 of the rebuild plan: group the data into capabilities, inventory the time-based work, and record what the rebuild must not inherit.

---

## How this was measured (and its limits)

| Step                     | Method                                                                                                                      | Check                                                                |
|--------------------------|-----------------------------------------------------------------------------------------------------------------------------|---------------------------------------------------------------------|
| Table list               | Union of `CREATE TABLE` in `mysql/vrio_latest.sql` (217) and tables created in `application/migrations/` (221, 685 files)    | No migration drops a table in `up()`                                 |
| Who reads/writes a table | Scanned all 10,367 PHP functions under `application/` (excluding `third_party`) for query-builder calls and raw SQL         | `orders` writers = only `Order_m` (7 functions); a fake table name → 0 hits |
| Batch job reach          | From each `Batch.php` method, followed `$this->x->method()` calls 3 levels deep into models and libraries                    | Same scanner                                                         |
| Domain grouping          | Name-stem rules plus a few explicit overrides                                                                               | All 436 tables assigned; an injected fake table is reported unassigned |

**Read the counts as lower bounds.**
- Integration drivers are loaded dynamically through `Connect`, so writes inside drivers (e.g. what `ship` writes via fulfillment connectors) are not traced.
- SQL built from string fragments is missed.
- Raw-SQL matching gives some false reads, e.g. "from here" in a comment.
- Three tables appear in code but in neither the seed nor the migrations: `clicks`, `ad_cost_type`, `items_receiver`.

---

## Headline findings

1. **The schema is ~436 tables, not 217.** The seed file is the 2019 base schema. 685 migrations added another ~219, overlapping the seed on only 2 tables. The local reset runs migrations on top of the seed, so local databases do get the full set; reading the seed alone undercounts by half. 423 of the 436 are referenced in code. Unreferenced: `ci_sessions`, `cities`, `districts`, `processors`, `users_device`, `login_attempts`, `test_table`, `tasks_revision`, `campaigns_tracking_pixels_revision`, `shipping_profiles_config_revision`, `orders_offer_items_options_values` (+ its revision table).
2. **One database per tenant.** `application/config/database.php` maps the `Host` header via `/admin/clients/mappings/<host>` to a subdomain, then to database `vrio-<subdomain>`, with read and write endpoints from that client's `/db` parameter. Every job loads `company_id(1)`. Whether tenants share an Aurora cluster can't be told from code; each client's endpoint is a parameter. Per-client KMS aliases (`vrio/{clientname}`) fit the same model.
3. **The time-based engine is an HTTP fan-out from cron.**
   - Chain: an outside source (CLI cron, or an SNS message to `Trigger::sns`) calls `Trigger::batch(job)`.
   - That POSTs `https://<every client domain>/batch/<job>` with a **1-second timeout** and discards the response.
   - Each client's web server then runs the job inside the HTTP request: `set_time_limit(0)`, `max_execution_time 7200`, `memory_limit -1`.
   - `batch_multiple` hardcodes 4 client domains and 13 shards.
   - The schedule itself (which job when) is **not in this repository**.
4. **Locking is non-atomic flags on `company`.** 24 flag names appear literally (`batch_process_running`, `ship_process_running`, …), plus 12 `event_push_type_N_process_running` flags built at runtime. `check_status` reads a flag, then the job sets it later: check-then-set, so overlapping runs are possible. A crash leaves the flag at 1 and that job stops for that tenant. For 19 of the 24 literal flags, the only signal is an email to `sublytics-notifications@vrio.com`. Five (ship, connection, connection_push, data_push, cache) and all 12 event-push flags skip the email, so they stall with no signal at all.
5. **A future rebill is a pre-created row in `transactions`.**
   - `Transaction_m::get_scheduled` selects `date_scheduled <= NOW()` with zero-date sentinels for state (`date_complete`, `date_cancelled`, `date_skip` = `'0000-00-00 00:00:00'`).
   - It joins 6 tables, filters on hard-coded IDs (`connection_type_id = 18`, `payment_method_id NOT IN (2,5)`, `transaction_type_id IN (1,6,7)`), and has no row limit (`limit(500)` is commented out).
   - `Batch::process` loads the whole set into memory and calls `Sublyticsbilling::process` once per row, one at a time.
   - **The ledger and the schedule share one table.**
6. **Configuration ships as migrations.** These counts are migration functions that write each table: `columns` 289, `connection_type` 222, `filters` 209, `reports` 164, `gateways` 113, `gateway_payment_methods` 106, `gateway_response_code` 96, `connection_type_filters` 81. A new integration, gateway or report column means writing a migration. 37 tables are written by 5 or more migrations.
7. **Row-level permissions are ~42 join tables.** `users_*` and `groups_*` exist per entity type (campaigns, offers, merchants, tracking, connections, reports, widgets, …). `Order_m`'s constructor loads six permission sets for the logged-in user and adds them to every query.
8. **Audit history is table-per-entity.** There are 77 `*_revision` tables.
9. **Reporting already runs off MySQL.** It goes S3 → Glue (`init_etl`, `Awsglue`) → Firebolt (`Firebolt2`, `Fb_rep_m`), configured by a 75k-line field file (`libraries/config/Fields.php`). Dashboards are pre-warmed by batch (`init_cache_reports`, `counter`, `widget`).

---

## Domain map

| Domain                                    | Tables | Revision | Core tables                                                                                  | Notes                                                                                              |
|-------------------------------------------|--------|----------|----------------------------------------------------------------------------------------------|----------------------------------------------------------------------------------------------------|
| Payment orchestration (rules, routing, retry) | 66     | 13       | `transactions`, `routes`, `routes_merchant`, `merchants`, `merchants_groups`, `rulesets`, `rules`, `bin_profiles`, `dunnings`, `gateways` | Card tables (`customers_card*`) placed here; the vault itself is the other project's               |
| Order & subscription lifecycle            | 28     | 6        | `orders`, `orders_offer`, `orders_offer_items`, `orders_reward`, `gift_cards`                 | `orders_offer` holds the subscription; cycles come from `offers_cycle`                             |
| Customer                                  | 5      | 1        | `customers`, `customers_address`                                                             | Small because cards moved to payment                                                               |
| Catalog & pricing                         | 82     | 25       | `items`, `products`, `offers`, `offers_cycle`, `discounts`, `upsell_profiles`, `reward_profiles`, `tax_profiles` | Largest domain; a third is revision tables                                                 |
| Storefront & acquisition                  | 55     | 9        | `campaigns`, `campaigns_pages*`, `campaigns_offers`, `trackers`, `visits`, `ads_spend`        | A hosted funnel/site builder plus attribution                                                      |
| Fulfillment & shipping                    | 26     | 4        | `shipments`, `shipments_items`, `shipping_profiles`, `fulfillment_routers`, `carriers`        | Includes geo reference tables                                                                      |
| Engagement (responders, alerts, tasks)    | 25     | 6        | `responders`, `responders_events`, `partial_responders`, `alerts`, `tasks`                    | Triggered messaging (SendGrid, Twilio)                                                             |
| Integrations & data exchange              | 46     | 2        | `connections`, `connection_type`, `push_events`, `webhooks`, `connections_push_data`, `exports`, `bulk_updates` | Three outbound mechanisms: push events, postbacks, connection push                           |
| Reporting & analytics                     | 44     | 7        | `reports`, `columns`, `filters`, `dashboards`, `widgets`, `counters`, `schedules`, `timeframes` | Report definitions are data seeded by migrations                                                  |
| Tenancy, identity & access                | 57     | 4        | `company`, `settings`, `users`, `groups`, `teams`, ~42 permission join tables                 | `company` doubles as the batch lock table                                                          |
| Operations                                | 2      | 0        | `cron_activity`, `test_table`                                                                |                                                                                                    |
| **Total**                                 | **436**| **77**   |                                                                                              |                                                                                                    |

---

## Batch job inventory (`application/controllers/Batch.php`)

Writes exclude `company` (written by almost every job as its lock flag). Reads = number of distinct tables read, traced 3 levels deep.

| Job                              | Writes (traced)                                                              | Reads | Main collaborators                                                                       |
|----------------------------------|------------------------------------------------------------------------------|-------|------------------------------------------------------------------------------------------|
| `trigger`                        | —                                                                            | 0     | Curl, Keystore, Ssm (fan-out to all client domains)                                      |
| `process`                        | transactions, orders, orders_reward, customers_card_merchant_token           | 39    | Sublyticsbilling, Transaction_m, Offer_m, Order_m, Responder_m, Push_event_m, RewardUtil |
| `pause`                          | orders, transactions, shipments, push_events                                 | 20    | Sublyticsbilling, Order_m, Shipment_m                                                    |
| `expire`                         | orders_offer, push_events                                                    | 25    | Sublyticsbilling, Order_offer_m, Responder_m                                             |
| `consent`                        | —                                                                            | 14    | Merchant_m, Transaction_m                                                                |
| `capture`                        | orders, push_events                                                          | 6     | Connect, Order_m                                                                         |
| `auto_capture`                   | —                                                                            | 8     | Transaction_m                                                                            |
| `responder_event`                | responders_events                                                            | 26    | Responder_m, Sublyticsbilling (plus SendGrid, Twilio)                                    |
| `responder`                      | orders, transactions                                                         | 25    | Responder_m, Sublyticsbilling                                                            |
| `partial_responder`              | —                                                                            | 27    | Partial_responder_m, Responder_m                                                         |
| `order_abandoned`                | orders, push_events                                                          | 16    | Connect, Order_m                                                                         |
| `ship`                           | — (writes inside fulfillment drivers not traced)                             | 22    | Ship, Shipment_m, Qbops                                                                  |
| `track`                          | —                                                                            | 4     | Ship                                                                                     |
| `delivery`                       | —                                                                            | 3     | Ship, Shipment_m                                                                         |
| `chargebacks`                    | —                                                                            | 5     | Chargeback_m, Sublyticsbilling                                                           |
| `fraud`                          | —                                                                            | 14    | Order_m, Sublyticsbilling                                                                |
| `clean_api_log`                  | api_logs                                                                     | 4     | Api_log_m                                                                                |
| `move_api_log`                   | (dynamic table)                                                              | 0     | Api_log_m                                                                                |
| `delete_inactive_customer_cards` | customers_card                                                               | 4     | Customer_m                                                                               |
| `check_inactive_users`           | users                                                                        | 2     | User_m                                                                                   |
| `marketing`                      | —                                                                            | 1     | Connection_marketing_m                                                                   |
| `alert`                          | alerts_events, alerts_events_users, alerts_events_users_methods              | 11    | Alert_m, Report_m                                                                        |
| `schedule`                       | —                                                                            | 11    | Schedule_m, Report_m (email, Google Drive)                                               |
| `init_cache_reports`             | —                                                                            | 12    | Dashboard_m, Permission                                                                  |
| `counter`                        | —                                                                            | 3     | Counter_m, Report_m                                                                      |
| `widget`                         | —                                                                            | 7     | Widget_m, Dashboard_m, Report_m                                                          |
| `init_backfill`                  | connections, connections_backfill                                            | 5     | Collect_m, Connect, InternalSalesforce                                                   |
| `init_connection_push`           | —                                                                            | 4     | Connection_m                                                                             |
| `init_connection`                | orders_offer_status, orders_offer_revision                                   | 9     | Calculate, Calculate_m                                                                   |
| `init_event_push`                | push_events                                                                  | 6     | Push_event_m, Connect                                                                    |
| `init_event_push_type`           | push_events                                                                  | 6     | Push_event_m, Connect                                                                    |
| `init_forecast`                  | transactions_forecast                                                        | 11    | Forecast, Forecast_m                                                                     |
| `init_backfill_calculate`        | —                                                                            | 3     |                                                                                          |
| `validate_connection`            | connections_backfill                                                         | 5     | Collect_m, Connect                                                                       |
| `init_sublytics_tracking`        | campaigns, connections, merchants                                            | 7     | Route53, Certificate, Api_gateway, Dynamo_db, Paypalppcp                                 |
| `init_warm_lambda`               | —                                                                            | 0     | Curl                                                                                     |
| `customer_calculation`           | customers                                                                    | 3     | Customer_m, Report_m                                                                     |
| `cache_merchants`                | merchants, routes_merchant                                                   | 10    | Merchant_m, Route_m                                                                      |
| `check_export`                   | exports, exports_files                                                       | 33    | Export, Fields, Search, S3                                                               |
| `check_bulk_update`              | bulk_updates, bulk_updates_records, orders, orders_offer, transactions, push_events | 22 | Bulk_update_m, Sublyticsbilling                                                         |
| `init_etl`                       | cron_activity                                                                | 4     | Awsglue, Rep_validate                                                                    |
| `init_etl_new`                   | —                                                                            | 4     |                                                                                          |
| `refresh_tokens`                 | —                                                                            | 0     |                                                                                          |

Lock flags used by `check_status`: `auto_capture_process_running`, `batch_process_running`, `bulk_update_process_running`, `cache_merchants_running`, `cache_process_running`, `capture_process_running`, `cb_process_running`, `connection_process_running`, `connection_push_process_running`, `consent_responder_process_running`, `data_push_process_running`, `delivery_process_running`, `expire_process_running`, `export_process_running`, `forecast_process_running`, `fraud_process_running`, `init_etl_process_running`, `order_abandoned_process_running`, `partial_responder_process_running`, `pause_process_running`, `responder_event_process_running`, `responder_process_running`, `ship_process_running`, `track_process_running`.

### What the jobs reduce to

The 43 jobs collapse into five patterns. The rebuild needs these five, not 43 endpoints:

| Pattern                                   | Jobs                                                                                       | Better primitive                                                                  |
|-------------------------------------------|--------------------------------------------------------------------------------------------|-----------------------------------------------------------------------------------|
| Due-time action on one entity             | process, pause, expire, consent, capture, auto_capture, responder, partial_responder, order_abandoned | Per-entity scheduled event into a durable workflow (no table sweep)              |
| Poll an outside system                    | ship, track, delivery, chargebacks, fraud, marketing, init_connection, init_backfill, validate_connection | Webhooks where the provider has them; otherwise one generic poller with checkpoints |
| Deliver state changes outward             | init_event_push, init_event_push_type, init_connection_push, responder_event, alert        | One event log plus a delivery worker with retries and a dead-letter queue          |
| Precompute for reporting                  | init_cache_reports, counter, widget, customer_calculation, init_forecast, init_etl, schedule, check_export | Change-data stream into the analytics store; no per-tenant cache warming         |
| Housekeeping                              | clean_api_log, move_api_log, delete_inactive_customer_cards, check_inactive_users, refresh_tokens, cache_merchants, init_warm_lambda | Storage lifecycle and TTL rules; most of these disappear                          |

---

## Must not inherit (each one measured above)

| # | Weakness                                                         | Evidence                                                    | Cost it creates                                                    |
|---|------------------------------------------------------------------|-------------------------------------------------------------|--------------------------------------------------------------------|
| 1 | Batch work runs inside web requests on the app servers           | `Trigger::batch` 1-second fire-and-forget; 7200s jobs         | App servers sized for batch peaks; no retry, no visibility         |
| 2 | Non-atomic lock flags; a crash stalls the job silently           | `check_status` read-then-set on `company.*_running`         | Missed rebills; manual flag resets                                 |
| 3 | Sweep-the-table scheduling                                       | `get_scheduled`: unbounded 6-table join every run           | Cost grows with table size, not with work due                      |
| 4 | Ledger and schedule in one table, state as zero-date sentinels   | `transactions.date_complete = '0000-00-00…'`                | Every query re-derives state; ambiguous history                    |
| 5 | Sequential in-memory processing per tenant                       | `foreach` over the full result, `memory_limit -1`           | Run time grows with volume; one bad row can stop the run           |
| 6 | Hard-coded IDs in business logic                                 | `connection_type_id = 18`, `payment_method_id NOT IN (2,5)` | Meaning lives in migrations and memory                             |
| 7 | Configuration catalogs shipped as migrations                     | `columns` 289, `connection_type` 222 migration writes       | Every integration or report column is a deploy                     |
| 8 | A database per tenant                                            | `vrio-<subdomain>`, `company_id(1)`                         | N copies of 436 tables, N migration runs, N cron fan-outs          |
| 9 | Permissions as ~42 per-entity join tables                        | `users_*`, `groups_*`; `Order_m` constructor                | Every new entity type needs two tables plus query wiring           |
| 10| Audit history as 77 copied tables                                | `*_revision`                                                | Schema doubles; no single timeline per entity                      |

---

## Open questions (need production access, read-only)

1. Where is the job schedule defined: the CLI crontab host, SNS publishers, EventBridge? Which job runs how often?
2. How many tenants, and do they share an Aurora cluster or each have one?
3. Row counts and growth for `transactions`, `orders`, `orders_offer`, `push_events`, `api_logs`, `visits`.
4. `process` run time per tenant, and how often `*_running` flags were found stuck (`cron_activity` has start and complete times).
5. Monthly cost by component: EC2, Aurora, Firebolt, Glue, S3.

---

## Next steps

- **Payment orchestration deep dive:** read `Sublyticsbilling::process` and the route/ruleset/BIN path end to end, and write the outcome contract (request → rules → route → response → retry → terminal state).
- **Time engine design:** replace the five patterns above with a scheduler plus a durable workflow.
- **Phase 2 measurements:** answer the open questions above.

## Appendix — every table by domain

### Payment orchestration (rules, routing, retry) — 66 tables (13 revision)
`auto_capture_trigger`, `bin_profiles`, `bin_profiles_bin`, `card_type`, `cc_bin_type`, `chargebacks`, `currency`, `currency_rates`, `customers_card`, `customers_card_merchant_token`, `customers_card_network_token`, `dunning_cycle_trigger_type`, `dunnings`, `dunnings_codes`, `dunnings_cycle`, `fee_type`, `gateway_payment_methods`, `gateway_response_avs`, `gateway_response_code`, `gateway_response_cvv`, `gateways`, `merchant_3ds_providers`, `merchant_group_fallback_type`, `merchants`, `merchants_card_type`, `merchants_category`, `merchants_currency`, `merchants_groups`, `merchants_groups_merchants`, `merchants_payment_methods`, `merchants_responses_codes`, `merchants_responses_codes_users`, `payment_method`, `payment_type`, `payments`, `processors`, `reserve_type`, `route_reattempt_restriction_type`, `route_type`, `routes`, `routes_alert_methods`, `routes_alert_users`, `routes_log`, `routes_merchant`, `routes_merchants_items`, `rules`, `rules_definitions`, `rulesets`, `test_cards`, `transaction_type`, `transactions`, `transactions_consent`, `transactions_offer_refund`
Revision tables for: bin_profiles, cc_bin_type, currency_rates, dunnings, dunnings_cycle, gateways, merchants, merchants_category, merchants_groups, routes, routes_merchant, test_cards, transactions

### Order & subscription lifecycle — 28 tables (6 revision)
`cancel_type`, `gift_cards`, `orders`, `orders_3ds`, `orders_fraud`, `orders_fraud_rules`, `orders_gift_card`, `orders_offer`, `orders_offer_items`, `orders_offer_items_options`, `orders_offer_items_options_values`, `orders_offer_status`, `orders_revision_source`, `orders_revision_type`, `orders_reward`, `orders_tags`, `orders_tracking`, `return_action_type`, `return_profiles`, `rma_status`, `skip_type`, `status_type`
Revision tables for: gift_cards, orders, orders_offer, orders_offer_items_options, orders_offer_items_options_values, return_profiles

### Customer — 5 tables (1 revision)
`customers`, `customers_address`, `customers_address_fix`, `customers_tags`
Revision tables for: customers

### Catalog & pricing — 82 tables (25 revision)
`discount_application_type`, `discount_cycle_type`, `discount_type`, `discounts`, `discounts_category`, `discounts_cycle`, `discounts_items`, `discounts_offers`, `discounts_related`, `images`, `items`, `items_category`, `items_category_tags`, `items_cost_history`, `items_links`, `items_options`, `items_options_values`, `items_options_variations`, `items_swaps`, `items_tags`, `offer_cycle_product_type`, `offer_cycle_reward_type`, `offer_cycle_trigger_type`, `offer_type`, `offers`, `offers_category`, `offers_cycle`, `offers_cycle_variations_price`, `offers_items`, `offers_items_variations_price`, `offers_post_upsells`, `offers_recurring_upsells`, `offers_swaps`, `offers_timeframes`, `offers_upsells`, `products`, `products_item`, `promotional_profiles`, `promotional_profiles_offers`, `quantity_discount_cycle_type`, `quantity_discounts`, `quantity_discounts_cycle`, `reward_profile_cycle_type`, `reward_profile_type`, `reward_profiles`, `reward_profiles_actions`, `reward_profiles_claims`, `reward_profiles_customer_tokens`, `reward_profiles_cycle`, `reward_profiles_items`, `reward_profiles_offers`, `swap_offer_type`, `tags`, `tax_profiles`, `tax_profiles_record`, `upsell_profiles`, `upsell_profiles_cycle`
Revision tables for: discounts, discounts_category, discounts_cycle, items, items_category, items_cost_history, items_links, items_options, items_options_values, items_swaps, offers, offers_category, offers_cycle, offers_swaps, products, products_item, promotional_profiles, quantity_discounts, quantity_discounts_cycle, reward_profiles, reward_profiles_cycle, tags, tax_profiles, upsell_profiles, upsell_profiles_cycle

### Storefront & acquisition — 55 tables (9 revision)
`ads`, `ads_campaigns`, `ads_discounts`, `ads_groups`, `ads_spend`, `campaign_checkout_type`, `campaign_menu_item_type`, `campaign_tracking_pixel_type`, `campaigns`, `campaigns_category`, `campaigns_collections`, `campaigns_collections_items`, `campaigns_countries`, `campaigns_items`, `campaigns_items_linked_items`, `campaigns_items_offers`, `campaigns_items_related_items`, `campaigns_items_templates`, `campaigns_menu_items`, `campaigns_menus`, `campaigns_offers`, `campaigns_pages`, `campaigns_pages_properties`, `campaigns_pages_sections`, `campaigns_pages_templates`, `campaigns_payment_method`, `campaigns_redirects`, `campaigns_reviews`, `campaigns_reward_profiles`, `campaigns_shipping_profiles`, `campaigns_states`, `campaigns_terms_offers`, `campaigns_terms_optional_offers`, `campaigns_tracking_offers`, `campaigns_tracking_pixels`, `fonts`, `pages`, `redirects`, `redirects_parameters`, `shopify_shops`, `tracker_cost_type`, `trackers`, `trackers_parameters`, `tracking`, `visits`, `visits_parameters`
Revision tables for: campaigns, campaigns_category, campaigns_collections, campaigns_menu_items, campaigns_menus, campaigns_pages, campaigns_redirects, campaigns_tracking_pixels, trackers

### Fulfillment & shipping — 26 tables (4 revision)
`carriers`, `cities`, `countries`, `districts`, `fulfillment_routers`, `fulfillment_routers_record`, `shipment_history_category`, `shipment_history_status`, `shipment_parent_type`, `shipment_status`, `shipments`, `shipments_activity`, `shipments_history`, `shipments_items`, `shipments_labels`, `shipping_profile_config_type`, `shipping_profiles`, `shipping_profiles_config`, `shipping_profiles_countries`, `shipping_reship_type`, `shipping_type`, `states`
Revision tables for: fulfillment_routers, shipments, shipping_profiles, shipping_profiles_config

### Engagement (responders, alerts, tasks) — 25 tables (6 revision)
`alerts`, `alerts_events`, `alerts_events_users`, `alerts_events_users_methods`, `alerts_methods`, `alerts_users`, `alerts_where`, `notification_methods`, `partial_responders`, `partial_responders_cycle`, `responder_source`, `responder_trigger`, `responder_trigger_type`, `responder_type`, `responders`, `responders_events`, `responders_events_actions`, `tasks`, `tasks_assignments`
Revision tables for: alerts, alerts_events, partial_responders, partial_responders_cycle, responders, tasks

### Integrations & data exchange — 46 tables (2 revision)
`api_logs`, `api_validation_codes`, `bulk_update_type`, `bulk_updates`, `bulk_updates_records`, `connection_push_data_requests`, `connection_push_data_status`, `connection_type`, `connection_type_category`, `connection_type_filters`, `connections`, `connections_backfill`, `connections_campaigns`, `connections_cart`, `connections_cart_links`, `connections_connections`, `connections_items`, `connections_marketing_actions`, `connections_marketing_actions_customers`, `connections_marketing_automations`, `connections_marketing_lists`, `connections_marketing_lists_customers`, `connections_merchants`, `connections_offer_map`, `connections_offer_map_config`, `connections_offers`, `connections_offers_map`, `connections_parameters`, `connections_push_data`, `connections_push_data_item_offers`, `connections_report_parameters`, `connections_responder_type`, `connections_transactions`, `connections_webhook`, `exports`, `exports_files`, `order_offer_postbacks`, `order_postbacks`, `parameters`, `push_event_logs`, `push_event_type`, `push_events`, `transaction_postbacks`, `webhooks`
Revision tables for: connections, connections_offer_map

### Reporting & analytics — 44 tables (7 revision)
`analytics`, `analytics_category`, `analytics_columns`, `cohorts`, `columns`, `counters`, `counters_where`, `dashboards`, `dashboards_cohorts`, `dashboards_counters`, `dashboards_users`, `dashboards_widgets`, `date_filters`, `filter_category`, `filters`, `graph_type`, `reports`, `reports_category`, `reports_columns`, `reports_date_filters`, `reports_filters`, `reports_quick_filters`, `reports_timeframes`, `reports_users`, `reports_where`, `schedules`, `schedules_columns`, `schedules_methods`, `schedules_users`, `schedules_where`, `timeframes`, `transactions_charge_clv`, `transactions_forecast`, `widgets`, `widgets_columns`, `widgets_columns_targets`, `widgets_where`
Revision tables for: cohorts, counters, dashboards, reports, reports_category, schedules, widgets

### Tenancy, identity & access — 57 tables (4 revision)
`ci_sessions`, `company`, `groups`, `groups_alerts`, `groups_campaigns`, `groups_cohorts`, `groups_connection_types`, `groups_connections`, `groups_counters`, `groups_customer_campaigns`, `groups_customer_tracking`, `groups_dashboards`, `groups_groups`, `groups_merchants`, `groups_offers`, `groups_reports`, `groups_rulesets`, `groups_schedules`, `groups_teams`, `groups_tracking`, `groups_users`, `groups_users_access`, `groups_view_as_groups`, `groups_widgets`, `identity_providers`, `login_attempts`, `permission_level`, `portal_type`, `pronouns`, `settings`, `teams`, `teams_users`, `users`, `users_alerts`, `users_campaigns`, `users_cohorts`, `users_connection_types`, `users_connections`, `users_counters`, `users_customer_campaigns`, `users_customer_tracking`, `users_device`, `users_groups`, `users_identity_providers`, `users_merchants`, `users_offers`, `users_rulesets`, `users_schedules`, `users_teams`, `users_tracking`, `users_users`, `users_view_as_groups`, `users_widgets`
Revision tables for: company, groups, teams, users

### Operations — 2 tables
`cron_activity`, `test_table`
