# Parity matrix: reporting (on paper)

**Status:** batch 1 drafted 2026-12-05; counters and scheduled reports added from the cross-checks the same day; coverage complete (computed). 11 scenarios: 6 match, 3 intended change, 2 design gaps; 3 marked "to confirm".
**Old system read at:** `sublytics` `0a3a5a6db`.
**Row shape:** as `offers-and-billing.md`; rows are `PAR-REP-NNN`; in Covers lines a field is written after its form's function name. How reporting works today and the target (pivot analytics on an open store, metrics defined once) are in doc 06; this matrix checks every reporting setting against it so nothing a merchant relies on is lost. Report threshold alerts came here from notices (PAR-NOT, listed out there) and rulesets from payments.

## Coverage

**Denominator (decided by Claude 2026-12-05; `docs/decisions.md`):** every live field of the 24 reporting forms (reports, their categories, descriptions and metrics; rulesets; alerts and alert events; dashboards, widgets, counters and targets; exports; the saved analyses library; cohorts; merchant and campaign categories; counters; scheduled report deliveries): 300 fields counted per form, all traced in rows. Counters and scheduled reports were added after the forms cross-check found them in no domain (`docs/parity/cross-checks.md`) (`tools/parity_coverage_reporting.py`).
**Tools:** `tools/parity_matrix_csv.py reporting`, then `tools/parity_coverage_reporting.py` (same five guards as the notices tool, proved by mutants in a scratch copy).

## Batch 1: reporting

| ID | Scenario | Verdict | Confidence |
|---|---|---|---|
| PAR-REP-001 | Reports: definition, columns, filters, timeframes, and which engine answers | intended change | read from code (doc 06) |
| PAR-REP-002 | Report settings that are used as code | design gap | confirmed on a running copy (2026-12-08): the edit form saves a posted hint, which reaches the SQL |
| PAR-REP-003 | Rulesets: saved rule groups | match | read from code |
| PAR-REP-004 | Report threshold alerts | match | read from code |
| PAR-REP-005 | Dashboards, widgets, counters and targets | intended change | read from code (doc 06) |
| PAR-REP-006 | Exports | intended change | read from code |
| PAR-REP-007 | The saved analyses library | match | read from code |
| PAR-REP-008 | Cohorts and marketing lists | design gap | read from code; to confirm (consent in the marketing tool) |
| PAR-REP-009 | Merchant and campaign categories | match | read from code |
| PAR-REP-010 | Who may see which report data | match (with finding 3 fixed) | confirmed on a running copy of 0a3a5a6db (2026-12-08); to confirm (the fix in newer code) |
| PAR-REP-011 | Scheduled report deliveries | match | read from code |

### PAR-REP-001 Reports: definition, columns, filters, timeframes, and which engine answers
- **Given** a report: title, category, description, parent, the columns offered and shown and their order, the default grouping filter and the filters offered, quick filters, timeframes offered and the default, totals, a customer link, real-time or not, stock (platform-provided, editable only by administrators) or the tenant's own. **When** it is run. **Then** it is answered by the live database, or by the warehouse (Firebolt, loaded by ETL) for listed stock reports over more than five days without customer or order filters; one tenant always uses the warehouse for ad spend (`Rep::set_report_class` 1600 to 1680; DEF-058, widened). Metrics are column definitions with a tip and description.
- **New:** doc 06: one analytics store fed incrementally, metrics defined once as versioned code, pivot on any dimensions, freshness stated on screen; stock reports become shipped metric sets.
- **Verdict:** intended change.
- **Covers:** report report_id, report_parent_id, report_custom_filters, report_item_options, report_additional_data, report_real_time, report_date_title, show_total, report_title, category_id, report_category, timeframe_id, timeframe, report_description, reports_show_columns, reports_columns, column_id, column_order, filter_id, reports_filters, reports_timeframes, report_stock, report_quick_filters, report_customer_link, report_active, created_by, modified_by, date_created, date_modified; report_category reports_category_id, reports_category_name, reports_category_description, reports_category_notes, reports_category_stock, created_by, modified_by, date_created, date_modified; report_description report_id, report_description; metric report_column_id, column_id, column_title, report_id, report_title, column_tip, column_description.

### PAR-REP-002 Report settings that are used as code
- **Given** a report's model, class, tables, where clause, date filter fields, index hints and date title replacement. **When** a user who may edit the report (an administrator, or the creator of a non-stock report with edit rights, `Permission::check_stock`) saves it. **Then** the model, tables, where clause and date filters are pinned to the stored values (`Report::pin_structural_fields`, added 2026-10-20); the index hints are not pinned and are written into the SQL as posted (`Rep_m::check_index` 2470 to 2473): security finding 9 (provisional). The class can only choose between existing report models.
- **New:** doc 06 §2 item 3: no SQL in data; metrics and dimensions are code, reviewed and versioned.
- **Verdict:** design gap.
- **Run 2026-12-08** (`par_rep_002.py`): report 15 (payment router requests). A stored hint `PRIMARY` appeared as `FROM routes_log rl1 FORCE INDEX(PRIMARY)`; the stored value `PRIMARY) JOIN (SELECT 1 parity_probe) pp ON (1` ran as `FORCE INDEX(PRIMARY) JOIN (SELECT 1 parity_probe) pp ON (1)` and the report returned its 2 rows as normal (read from MySQL's general log). The column holds 50 characters (migration subcrm_111). Security finding 9 confirmed for a stored value; saving it through the staff edit screen (not an API method) goes to the staff browser session.
- **Edit form, 2026-12-08** (staff screen in the built-in browser, `report/edit/15`): the form carries `report_force_index` and `report_ignore_index` as hidden fields. Saving it unchanged kept the hint empty (control). Changing the hidden hint to `PRIMARY) JOIN (SELECT 1 parity_probe) pp ON (1` and the hidden model to `get_orders`, then saving, stored the hint as posted and kept the model `get_route_log` (pinned). The hint was saved back to empty through the same form afterwards.
- **Covers:** report report_model, report_class, report_table, report_where, report_force_index, report_ignore_index, report_date_helper, report_date_replace, report_date_filter, reports_date_filters.

### PAR-REP-003 Rulesets: saved rule groups
- **Given** a ruleset: a name and a saved group of rules over report fields ("advanced search"). **When** chosen on a report, alert, widget or saved analysis. **Then** the report is filtered by it; a report can lock its ruleset so users cannot change it.
- **New:** saved segments in the pivot tool, usable by reports, alerts and cohorts.
- **Verdict:** match.
- **Covers:** ruleset ruleset_id, name, created_by, modified_by, date_created, date_modified; get_ruleset_filters computed; report ruleset_id, ruleset_lock.

### PAR-REP-004 Report threshold alerts
- **Given** an alert: a report, a column, above or below a threshold, an optional minimum on another column, a timeframe, a filter and ruleset, the users and methods (email and others) to tell, and the hour from which it runs. **When** the hourly alert run reaches that hour (`Batch::alert` 1594; `Alert_m::get_alerts`). **Then** each grouped row crossing the threshold is reported once per row per timeframe to each user by each method, and recorded as an alert event with its message, users and completion. Stock alerts are platform-provided.
- **New:** alerts on metrics in the analytics store, same shape.
- **Verdict:** match.
- **Covers:** alert alert_id, alert_name, report_id, company_id, alert_additional_data, column_id, alert_operator, alert_threshold, timeframe_id, timeframe, filter_id, alerts_users, ruleset_id, alerts_methods, alert_hour, alert_minumum, alert_minimum_column_id, alert_stock, alert_active, alert_description, alert_notes, created_by, modified_by, date_created, date_modified; alert_event alert_event_id, alert_name, alert_event_row_name, alert_event_message, alert_event_users, date_complete, alert_event_notes, date_created, date_modified.

### PAR-REP-005 Dashboards, widgets, counters and targets
- **Given** dashboards holding widgets (a report, columns, filter, ruleset, timeframe, graph type, trend, limit), counters (one figure from a report column, with its filter, ruleset and timeframe) and cohorts, with target values per widget column. **When** a dashboard is opened. **Then** widgets and counters are served from caches the batch fills per tenant (`Batch::counter` 2180, `widget` 2241, `init_cache_reports` 2064).
- **New:** doc 06: dashboards query the analytics store directly; no per-tenant cache-warming jobs.
- **Verdict:** intended change.
- **Covers:** dashboard dashboard_id, company_id, dashboard_name, dashboard_description, dashboards_counters, dashboards_widgets, dashboards_cohorts, dashboard_stock, dashboard_active, dashboard_notes, created_by, modified_by, date_created, date_modified; widget widget_id, company_id, widget_additional_data, widget_name, report_id, widget_description, date_operator, timeframe_id, timeframe, widget_date_filter, filter_id, ruleset_id, graph_type_id, trend_type, widgets_columns, column_id, column_order, widget_limit, widget_stock, dashboards_widgets, widget_active, widget_notes, created_by, modified_by, date_created, date_modified; widget_column_target widget_column_target_id, widget_column_target_name, widget_column_id, widget_column_value, created_by, modified_by, date_created, date_modified; widget_dashboard widget_id, dashboards_widgets, created_by, modified_by, date_created, date_modified; counter_dashboard counter_id, dashboards_counters, created_by, modified_by, date_created, date_modified; counter counter_id, report_id, company_id, counter_additional_data, counter_name, counter_description, date_operator, timeframe_id, timeframe, counter_date_filter, column_id, filter_id, ruleset_id, dashboards_counters, counter_stock, counter_active, counter_notes, created_by, modified_by, date_created, date_modified.

### PAR-REP-006 Exports
- **Given** a report export. **When** requested. **Then** it runs in the background (instance and process recorded), the file goes to S3 and is deleted after 30 days (`Batch::check_export` 3440). Exports include administrator-only columns for every user (`security-findings.md`, "Defects found alongside").
- **New:** exports from the analytics store with the same column permissions as the screen; retention a tenant setting.
- **Verdict:** intended change.
- **Covers:** export export_id, export_name, export_path, export_post, date_created, date_start, date_complete, created_by, modified_by, export_s3, instance_id, pid.

### PAR-REP-007 The saved analyses library
- **Given** saved analyses (a report with timeframe, filter, ruleset and columns, a title and description) in weighted categories, and a searchable list of them with links. **When** a user browses or searches. **Then** they open the report as saved.
- **New:** saved pivot views in folders.
- **Verdict:** match.
- **Covers:** analytics analytics_id, report_id, analytics_title, analytics_description, analytics_category_id, timeframe_id, filter_id, ruleset_id, analytics_columns, analytics_weight; analytics_category analytics_category_id, analytics_category_name, analytics_category_description, analytics_category_weight; category analytics_category_id, analytics_category_name, analytics_category_description, analytics_category_weight; analytics_search analytics_id, analytics_title, analytics_description, analytics_category_id, analytics_weight, analytics_url, analytics_url_data.

### PAR-REP-008 Cohorts and marketing lists
- **Given** a cohort: a saved customer list from a report (its URL, limit and order), shown on dashboards, optionally pushed to a marketing list on a schedule, removing customers who have left it. **When** the schedule runs. **Then** the list is synced through the marketing connection (`Marketing.php` 314, 470 to 479; PAR-INT-010). Customers are added whatever their opt-in (the flag is read nowhere, DEF-066, PAR-CUS-002); *to confirm* whether the marketing tools check consent themselves.
- **New:** segments from the analytics store published as events to rETL; consent travels with each customer.
- **Verdict:** design gap.
- **Covers:** cohort cohort_id, cohort_type, cohort_name, cohort_url, add_to_dashboard, cohort_limit, cohort_order_by, cohort_sort, dashboards_cohorts, add_to_marketing_list, marketing_connection_id, connections_marketing_list_id, connection_marketing_list, automate, frequency, frequency_weekday, frequency_monthday, frequency_hour, delete_customers, cohort_notes, created_by, modified_by, date_created, date_modified; cohort_edit cohort_id, cohort_type, cohort_name, cohort_url, add_to_dashboard, cohort_limit, cohort_order_by, cohort_sort, dashboards_cohorts, cohort_notes, created_by, modified_by, date_created, date_modified.

### PAR-REP-009 Merchant and campaign categories
- **Given** categories for merchant accounts (primary and secondary) and campaigns. **Then** they group and filter reports and lists; no billing or routing decision reads them (searched `Routing.php` and `Sublyticsbilling.php`; `Route_m` only shows them).
- **New:** dimensions in the analytics store; tags on merchant accounts and channels.
- **Verdict:** match.
- **Covers:** merchant_category merchant_category_id, merchant_category_name, merchant_category_notes, created_by, modified_by, date_created, date_modified; campaign_category campaign_category_id, campaign_category_name, campaign_category_notes, created_by, modified_by, date_created, date_modified.

### PAR-REP-010 Who may see which report data
- **Given** users restricted to some campaigns. **When** they run a report. **Then** the data scope is taken from the request, so they can read unrestricted data in the snapshot reviewed (security finding 3; relayed 2026-12-03, the Vrio team reports it fixed in newer code; *to confirm*).
- **New:** data scope enforced by the analytics service from the user's grants, never from the request.
- **Verdict:** match (with finding 3 fixed).
- **Run 2026-12-08** (`par_rep_010.py`, snapshot 0a3a5a6db): report 29 (cancellations by campaign). User 2 unrestricted: 1 row (campaign 1, 24 cancellations); restricted to campaign 2 (no orders) through `users_campaigns`: 0 rows; restricted, posting `export=1&export_user_id=1` to `report/data`: the same row as unrestricted. Security finding 3 confirmed on this snapshot. Restrictions come from a "view as" group in the signed-in session when one is set (`Ion_auth::get_group_id` 614, `Permission::campaign` 643), so the swap gets round restrictions held on users, not those of a group the session is viewing as.
- **Covers:** data scope per user (no form).

### PAR-REP-011 Scheduled report deliveries
- **Given** a schedule: a report with timeframe, filter, ruleset, columns and sort, graph and trend, the users and methods to send to, daily, weekly or monthly at an hour, and whether to attach a CSV or save to Google Drive. **When** the schedule run reaches it (`Batch::schedule` 1813 onward). **Then** each user is sent the report by each method, with the CSV link or Drive file when set.
- **New:** scheduled deliveries of saved views from the analytics store, through the notice channels; Drive as an rETL destination.
- **Verdict:** match.
- **Covers:** schedule schedule_id, schedule_name, report_id, company_id, schedule_additional_data, timeframe_id, timeframe, filter_id, schedules_columns, schedule_sort_column_id, schedule_sort_column_order, schedules_users, schedules_methods, ruleset_id, graph_type_id, trend_type, schedule_frequency, schedule_frequency_weekday, schedule_frequency_monthday, schedule_frequency_hour, include_csv, google_drive, schedule_stock, schedule_active, schedule_description, schedule_notes, created_by, modified_by, date_created, date_modified.
