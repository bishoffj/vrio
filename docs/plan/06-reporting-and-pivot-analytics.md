# Vrio CRM — Phase 1e: Reporting, As-Is and Target Pivot Analytics Architecture

Measured from code on 2026-12-02, repository `sublytics`, head `0a3a5a6db`.
Constraint from JB: **no GSI-style fixed access paths.** The SPA must let users pivot large data by one or many dimensions.

Sources read: `Batch::init_etl`, `Firebolt2.php` (`ingest`, `run_ingestion`, table definitions), `Rep.php` (`set_report_class`, `execute_query`, `format_results`), `controllers/Report.php`, the `columns` / `filters` / `reports` / `widgets` / `counters` schemas and a recent `columns` migration (`20260604000000_vegie_941.php`).

---

## 1. How reporting works today

### 1.1 Getting data into the analytics store

1. `Batch::init_etl` runs once per configured hour (`etl_hour`, at the tenant's `batch_minute`), guarded by the usual non-atomic `company.init_etl_process_running` flag.
2. It starts an **AWS Glue job defined outside this repo** (`etl_job_name`), passing the tenant database cluster and a partition key `firebolt_client_id + day + hour`. Glue exports the tenant database to S3 as Parquet, one folder per table.
3. On a later run, once Glue reports the job complete, `Firebolt2::ingest` starts the Firebolt ingest engine and, for every table, creates an external table over the S3 folder and runs `INSERT INTO <table> SELECT *, <partition> AS client_id`.
4. It validates row counts, switches the tenant's **active partition** setting to the new one, drops the old partition and deletes the S3 folder.

What this means:
- **Every run copies the whole tenant database**, so cost grows with total data size, not with what changed.
- **Freshness is hours**, set by `etl_hour`.
- Firebolt tables are shared across tenants, separated by the `client_id` partition value.
- Static AWS keys are written into the SQL text (`CREDENTIALS = ( AWS_KEY_ID = … AWS_SECRET_KEY = … )`).
- There are three ingest versions (`ingest`, `ingest_v2`, `ingest_v3`) across two libraries (`Firebolt`, `Firebolt2`, ~3,200 lines each), plus code that starts and stops Firebolt engines to control cost.

### 1.2 Which store answers a report (`Rep::set_report_class`)

A report runs on Firebolt only when **all** of these hold:
- the tenant has Firebolt configured;
- the report identifier is on a hard-coded allow-list;
- the date range is longer than 5 days (or it's a single-date report);
- no filter or grouping is on an order, customer or subscription ID;
- it isn't an alert run (or the range is over 31 days).

Exceptions: `_admin_transaction` always uses Firebolt, and one tenant is hard-coded (`malemd` → ad spend always on Firebolt). **Everything else queries the tenant's production MySQL.** A Firebolt error falls back to MySQL silently (`execute_query`). A third report class, `qb_rep_m`, also exists.

### 1.3 How a report is defined

| Piece       | Stored as                                                                                                         |
|-------------|-------------------------------------------------------------------------------------------------------------------|
| Measure     | A row in `columns`: `column_query` is a **raw SQL fragment** with table aliases and tenant settings baked in, e.g. `SUM((t1.transaction_price - t1.transaction_discount_total - t1.customer_balance_applied - IFNULL(t1.gift_card_applied,0)) + CASE WHEN company_setting_3 THEN t1.transaction_shipping ELSE 0 END …)`. Also `column_formula` and `column_formula_total` for derived values |
| Dimension   | A row in `filters`: `filter_group` is a SQL expression used for GROUP BY, with `filter_table` naming the join      |
| Report      | `reports` (+ `reports_columns`, `reports_filters`, date filters, quick filters): a model method name, a table, the default grouping, where-clauses |
| Grouping    | One `group` per request (the grouping parameter in `Rep`/`Fb_rep_m` signatures), plus date trends. **Corrected 2026-12-03:** the report builder lets merchants stack several dimensions in any order and drill down (JB, `/report/run/117/14`: merchant, BIN, ship country, processor response), apparently one grouping per drill level. The earlier reading "no multi-dimension pivot on the server" was wrong as a description of what merchants can do. Inventory: `docs/inventory/README.md`, report extraction |
| UI metadata | `libraries/config/Fields.php` (75k lines) and `Search.php`                                                         |
| Seeding     | Migrations: `columns` written by 289 migration functions, `filters` 209, `reports` 164 (doc 01)                    |

The same SQL fragments run on **MySQL and Firebolt**, which is why `format_results` has to guard against NaN and infinity values from Firebolt.

### 1.4 Dashboards, exports, schedules

- Counters and widgets are report queries with a stored filter and timeframe. Batch jobs (`init_cache_reports`, `counter`, `widget`) **pre-warm** them per tenant.
- `check_export` runs report queries for CSV export through the same path, writes to S3 and emails a link.
- `schedule` and `alert` run reports on a timer and send them by email, SMS or Google Drive.

---

## 2. What must not carry over

| # | Issue                                                                                    | Consequence                                                                                               |
|---|------------------------------------------------------------------------------------------|-----------------------------------------------------------------------------------------------------------|
| 1 | Full-snapshot ETL every run                                                              | Cost grows with database size; freshness in hours; the whole tenant is copied to change a few rows        |
| 2 | Most reports, and every fallback, run on the production database                          | Analytics load competes with checkout and billing                                                        |
| 3 | Measures and dimensions as raw SQL strings in rows, run on two dialects                   | Silent differences between engines; tenant settings inside SQL; every new metric is a migration           |
| 4 | Routing by allow-list and heuristics                                                     | Users can't tell which engine or freshness they're seeing; the same report can give different results     |
| 5 | One grouping dimension per server query                                                   | Not a real pivot; multi-dimension analysis means exports and spreadsheets                                 |
| 6 | Per-tenant cache-warming batch jobs                                                      | Cost and staleness; one more lock flag per tenant                                                         |
| 7 | Three ingest versions, two ~3,200-line libraries, engine start/stop management             | Maintenance cost; signs of cost pressure on an always-on engine                                           |
| 8 | Static AWS keys in SQL text; tenant hard-codes                                            | Credential exposure; behavior in code instead of configuration                                            |
| 9 | Reports read the OLTP tables directly (`transactions` types 1–9, zero-date sentinels)       | Every report re-derives meaning; metrics like MRR movement or churn can't be computed reliably            |

---

## 3. Target architecture

### 3.1 Principles

- **Analytics never touches the transactional database.** One path, one freshness, stated on screen.
- **Open storage format** (Parquet tables in Apache Iceberg on S3), so the query engine can be swapped without re-ingesting.
- **Metrics defined once, as versioned code**, compiled to whichever engine runs the query.
- **Incremental, not snapshot:** data flows as it changes.
- **Two-tier pivoting:** the server aggregates to the grain the user needs; the browser pivots that result interactively without a round trip.

### 3.2 Layers

```
OLTP (Postgres) + event log
      │  change data capture / outbox events  (minutes)
      ▼
Raw tables on S3 (Iceberg, partitioned by tenant and date)
      │  incremental transforms (SQL, versioned)
      ▼
Modeled facts + dimensions (Iceberg)
      │
      ▼
Semantic layer: metrics, dimensions, row-level security, pre-aggregations
      │                                   │
      ▼                                   ▼
Columnar query engine            Exports · schedules · alerts
      │  Arrow result (aggregated to the requested grain)
      ▼
SPA pivot in the browser (WebAssembly engine): re-pivot, sort, filter locally; drill-through goes back to the server
```

| Layer                | Content                                                                                                                                                                                                                                 |
|----------------------|-----------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------|
| Capture              | Change data capture from Postgres logical replication, plus the domain event log from docs 02–05. Lands in S3 within minutes                                                                                                            |
| Facts                | `fact_payment_attempt`, `fact_invoice_line`, `fact_ledger_entry` (charges, refunds, voids, chargebacks: one typed table, not types 1–9), `fact_subscription_event` (MRR movements: new, expansion, contraction, churn, reactivation), `fact_fulfillment`, `fact_usage`, `fact_visit` / attribution |
| Dimensions           | Account/customer, product/variant/price, plan version, campaign and attribution keys (doc 04 issue 9), merchant/gateway/route, card metadata (BIN, brand, funding — never card data), geography, date, plus tenant-defined custom attributes |
| Semantic layer       | Metrics (revenue, attempted revenue, approval rate, MRR, churn, LTV, cohorts, forecast), dimensions, joins, **row-level security** (tenant + the user's permission scopes, replacing the ~42 permission join tables used in queries), currency and time-zone handling, **pre-aggregations** for dashboards |
| Query engine         | Columnar, reading the Iceberg facts (options in §4)                                                                                                                                                                                     |
| SPA pivot            | Server returns Apache Arrow at the requested grain (e.g. day × campaign × product × merchant). The browser loads it into a WebAssembly pivot engine; adding or removing a dimension that's already in the result needs no server call. A dimension not in the result triggers a new server query |
| Dashboards           | Counters and widgets read semantic-layer pre-aggregations; no batch warming                                                                                                                                                             |
| Exports, schedules, alerts | The same semantic query, written to Parquet, CSV or XLSX on S3 with a signed link; schedules and alerts are durable timers on the workflow engine (doc 02)                                                                      |
| Multi-tenancy        | Shared tables partitioned by tenant; row-level security in the semantic layer; very large tenants can get their own partitions or compute                                                                                              |

### 3.3 What the "group" limit becomes

A pivot request names rows, columns, measures and filters. The semantic layer compiles it to one aggregation query at the needed grain. The browser then lets the user drag dimensions between rows and columns, collapse and expand, and filter, all locally, until they ask for a dimension or a level of detail the result doesn't contain.

---

## 4. Options

| Area                    | Option                                                                 | Decision                         | Reason                                                                                                                                                         |
|-------------------------|------------------------------------------------------------------------|----------------------------------|----------------------------------------------------------------------------------------------------------------------------------------------------------------|
| Storage                 | Iceberg/Parquet on S3                                                   | **Chosen**                       | Cheap, open, any engine can read it; keeps the engine choice reversible                                                                                         |
| Data movement           | Change data capture + events, incremental                              | **Chosen**                       | Minutes of freshness; cost follows change volume                                                                                                                 |
|                         | Keep nightly or hourly full snapshots (today)                           | Rejected                         | Issue 1                                                                                                                                                          |
| Metric definitions      | Semantic layer as code (Cube, dbt Semantic Layer/MetricFlow, or a small in-house layer) | **Chosen; product to pick** | One definition across engines, exports and the API; row-level security in one place. Cube is the leading candidate (open source, pre-aggregations, SQL and REST APIs) |
|                         | SQL fragments in database rows (today)                                   | Rejected                         | Issue 3                                                                                                                                                          |
| Query engine            | DuckDB on serverless compute (or MotherDuck) reading Iceberg            | **Leading, pending Phase 2 numbers** | Lowest cost at small-to-mid data per tenant; scales to zero; weak under many concurrent heavy queries                                                       |
|                         | ClickHouse (Cloud or self-run)                                          | Candidate                        | Best for high concurrency and large tenants; always-on cost                                                                                                     |
|                         | Firebolt (current)                                                      | Candidate                        | Already in use; include in the cost comparison on the same facts                                                                                                |
|                         | Athena                                                                  | Exports and ad hoc only          | Per-scan pricing and seconds of latency don't fit interactive pivots                                                                                             |
|                         | Druid / Pinot                                                           | Rejected                         | Built for very high-scale real-time; heavy to operate at this size                                                                                              |
|                         | Reporting on the transactional database or a replica (today's fallback) | Rejected                         | Issue 2                                                                                                                                                          |
|                         | GSI-style fixed access paths                                            | Rejected (JB)                    | Can't serve arbitrary pivots                                                                                                                                     |
| Browser pivot           | FINOS Perspective (WebAssembly, open source, Arrow-native, streaming updates) | **Leading**                 | Built for this; free                                                                                                                                              |
|                         | DuckDB-WASM + own pivot UI                                               | Candidate                        | Full SQL in the browser; more UI to build                                                                                                                        |
|                         | AG Grid Enterprise pivot                                                 | Candidate                        | Polished; commercial license; row-model limits at large sizes                                                                                                    |
| Dashboard caching       | Semantic-layer pre-aggregations                                          | **Chosen**                       | Replaces per-tenant warming jobs                                                                                                                                 |

The engine decision depends on two measured numbers: **data size per tenant** (rows in the fact tables) and **concurrent report queries at peak**. With those, run the same benchmark queries on DuckDB, ClickHouse and Firebolt over the same Iceberg facts.

---

## 5. How it connects to the earlier docs

- The facts come straight from the entities in docs 02–05: attempts, invoices and lines, ledger entries, subscription events, usage events, fulfillment orders.
- Subscription metrics (MRR movement, churn, cohorts) become reliable because subscription events are explicit (doc 04) rather than reconstructed from `transactions` rows.
- Revenue reporting separates discounts from credits (doc 05 §3.4).
- Schedules and alerts run on the same workflow engine as billing.

## 6. Open questions

1. Current Firebolt cost per month and engine hours; Glue cost per month.
2. Per tenant: total rows in `transactions`, `orders`, `orders_offer`, `visits`; peak concurrent report queries.
3. Which reports and dashboards are actually used (request logs or `api_logs`), so the semantic layer starts with the metrics that matter.
4. Whether tenants need SQL access or a BI connection (Tableau, Looker, Power BI) to their data. The semantic layer can expose that.

## 7. Next steps

- Integrations and connectors: the connector layer, outbound events and webhooks, imports from other billing platforms.
- Then tenancy, identity and access: the database-per-tenant model, the permission join tables and auth.
