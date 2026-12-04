# Capability inventory of the old Vrio CRM

Purpose: show that every capability of the old Vrio CRM, in code and in its screens, is accounted for in the rebuild: kept, merged into a core concept, moved to another product, or dropped with a reason. This is the bar the reviewing team will hold the rebuild to.

## Sources

1. **Code (the complete list).** `sublytics` at `0a3a5a6db` (2026-11-18), read only. Newer code exists (the Vrio team fixed security findings 2 and 3 there) but is held until it passes their QA; when it lands, re-run `npm run inventory:extract -- <new commit>` and record what changed between the two. Measured 2026-12-03: 119 controllers, 1,397 public controller methods, 945 view files. Screens that appear only for some roles, tenants (`check_subdomain` branches) or feature flags are found here, not in the UI.
2. **`api.vrio.app` (second codebase, decided in scope 2026-12-03).** The REST API integrations call. In scope: configuration endpoints and the transaction payload contract; inbound payment endpoints are rows for Vrio Payments. Repository `vrio-api` connected read only on 2026-12-03 (checked out at `~/Projects/vrio-api`, commit `77bea66a4`). Measured callers so far: CommerceCloud's Vrio adapter, 22 calls (`commercecloud-catalog/backend/lambdas/vrio_connection`). Public reference: https://docs.vrio.com/reference/vrio-api-overview (version 1.0, `X-Api-Key`): about 130 endpoints in configuration, products, selling, customer service, fulfillment and analytics; request fields are documented per page, response schemas are not rendered (needed: the OpenAPI file from the repo). From the docs (2026-12-03): `POST /orders/{order_id}/process` takes raw card fields (`card_number`, `card_cvv`) and also routing and pricing overrides (`merchant_id`, `route_id`, `order_tax`, `shipping_profile_id`), so one request mixes Vrio Payments' and Vrio Config's concerns; `POST /orders` with `action` blank creates a partial order, which is the natural seam between creating (Config) and charging (Payments); the Payments Vault already works by token (`payment_method_id` 16 with `payment_token`); store credit already has a request-and-approve flow (an Approvals precedent). Production access through the AWS connector was refused at sign-in on 2026-12-03 (Okta); fallback is queries in `_diag/` run by someone with access.
3. **Screens (the user experience).** The demo admin at `preview.vrio.app`, signed in by JB, walked in the built-in browser. Read only: nothing is saved or deleted unless a screen can only be seen that way.

## Outputs to account for (decided 2026-12-03)

The bar is every output of the old system, not only its features (`docs/decisions.md`). Each source below is listed by the coverage checker; an item with no ledger row fails it.

| Output | Source in code or screens | State |
|---|---|---|
| Routable actions and screens | controllers (`generated/controller-methods.csv`) | Measured: 1,408 methods, 566 screens, 252 also API |
| Form fields | `Fields.php`, `fields/`, connection and gateway libraries | Measured: `fields.csv`, kind `form field` |
| List columns (Columns picker) | `Search_fields.php` and any record with `display` | Measured: 2,646 offered, 1,640 on at load |
| Search filters | `Search.php` | Measured: 533 live |
| Screens as users see them | demo admin, read only | 234 pages captured (`screens-capture.md`) |
| Report dimensions, metrics and saved reports | `libraries/report/Report_*.php`, dimension rows and changes in migrations, `/report/run` screens | Measured: 91 reports, 1,489 live metrics, 455 dimensions, 3,505 report-dimension links after migrations |
| Exports | `->export->export(...)` in controllers, report CSV and Google Sheets exports, background exports | Measured: 78 export calls in 74 controllers, 1,271 exported columns |
| API (legacy, `sublytics`) | 252 API methods in code, the legacy allowlist, `assets/swagger.json` | Measured: 267 endpoints; 124 in code, allowlist and spec; 141 allowed but undocumented; 3 reach their method through `config/routes.php` |
| API (`api.vrio.app`) | `vrio-api` repository (`template.yaml`, handlers, `schema_dereferences/`) | Measured: 161 routes, a proxy to the legacy API; 73 request and response schemas |
| Outbound events and webhooks | push events (`Push_event_m`, `Connect::store_push_event`), connectors' handlers, merchant webhooks (`Webhookv2`) | Measured: 36 event types, 63 producer sites, 47 consuming connectors, 25 types in merchant webhooks; postbacks measured (3 senders); connection push data with rETL |
| Customer notices | responder slots on campaigns, offers, offer cycles and reward profiles | Measured: 28 notice slots, 372 placeholders, 56 stock templates, Email and Text, 3 timed triggers |
| Staff alerts and tasks | `Alert`, `Task`, `Announcement`, `notification_methods` | Measured: alerts are report metrics against thresholds; delivery Email or Text only |
| Generated files | code and `composer.json` | Measured: no PDF or document generation; only CSV, Google Sheets and S3 export files and CSV import templates |
| Batch job effects | `Batch`, `Batch_php8`, `Fpbatch`, `Webhookbatch`, `Appprocess`, `Trigger` controllers | Measured: 63 job methods; outputs traced three calls deep; schedule outside the repository |
| Money movements | money columns (2019 schema dump plus migrations), transaction types, money actions | Measured: 161 money columns (23 floating point), 10 movement types, 20 money actions |
| Tenant-specific behaviour | `check_subdomain`, host flags (`IS_FLEXPAY`, `IS_QUICKBOX`), host comparisons, `IS_VRIO`, `ENVIRONMENT` | Measured: 1,826 gates; 504 branches name 62 merchants; 1,216 split the old and new interface |
| Competitor capabilities | Public docs and API references of Stripe Billing, Chargebee, Recurly, Zuora, Recharge, Sticky.io, Konnektive and others | To research: capabilities the old system lacks |

## Ledger (to be built, step 3)

One row per output above. Columns:

- where it was seen (code path or screen address) and kind;
- core concept (`core-concepts-draft.md`);
- disposition: keep, merge, move to another product, drop with reason; and how the rebuild meets or exceeds it;
- **public API operation** that delivers it, or "screen only" with a reason (API parity: required for keep and merge);
- rebuild phase;
- **migration:** data, configuration, callers, proof (each answered or "not applicable");
- **guardrails** (per concept): latency budget, cost driver, analytics events.

The coverage checker lists every source again and fails if any item has no row, if a keep or merge row has no API operation, or if a migration answer is blank. Its mutant deletes one row; the checker must report it.

## Code extraction (step 1)

`npm run inventory:extract -- <sublytics commit>` reads `../../sublytics` (read only) and writes `generated/`:

- `controller-methods.csv`: every public, routable controller method with its address; `screen` when it sets `$data->page` (with the page templates, both old and new UI), otherwise `action`; and its API verbs where the controller also serves it as an API.
- `fields.csv`: every field definition the old CRM declares as data (in `libraries/config/Fields.php`, `Search.php`, the `fields/` folder, connection libraries and controllers): kind, commented out, field, label, input type, required, admin only, editable, list-column flags, description. A value that is not a literal is recorded as the PHP expression written, for example `check_subdomain(['cliks'])` or `!$linked`. A blank means the key is absent (or an empty string).
- `summary.json`: counts. Every count except `fieldDefinitions` is of live definitions (not inside a comment).

**Kind** comes from the declaring file, not from the keys a record has: `search filter` (`Search.php`), `list column` (`fields/Search_fields.php`), `form field` (everything else). The keys cannot decide it: `default` and `display` appear on about 3,700 form records in `Fields.php`.

**List-column flags.** The Columns picker (`views/config/table.php`, `search.php`, `search_vrio_v2.php` and the per-entity `table.php` views) shows any record it is handed whose `display` is true, hides `admin_only` records from non-administrators, and ticks `default` at load. So a form field in `Fields.php` with `display` true is also a list column on that entity's list. Columns: `column_offered` (`display`), `column_default` (`default`), `export` (the export query, when it differs) and `query` (the list query).

**Commented out.** Definitions inside `/* */`, `//` or `#` comments are kept, marked `commented_out`, and read from the comment text, so the ledger can say "dead code, dropped" rather than omit them.

**Checks.** The extractor refuses to write if, in any file:

1. the parsed definition count differs from an independent count of `'field' =>`;
2. the parsed live count differs from the same count after an independent comment removal (one regular expression that matches strings and comments together, so `"image/*"` or `// 'accept' => "image/*"` do not open a comment);
3. the number of live definitions declaring `default`, `display` or `export` differs from an independent count of that key outside comments. `query` is not checked this way: the name is also used for HTTP parameters and Elasticsearch bodies outside field records (83 such uses in 70 files at `0a3a5a6db`).

The checks guard the parser's scanning and record boundaries. They share one assumption with it, PHP's comment and string syntax (heredocs are not handled), so they would not catch a misreading of PHP both make.

Tests and mutants (`test/inventory/parse-sublytics.test.ts`): wrappers that drop a definition, ignore comments, or lose a column key must each produce a mismatch. Four edits to the real parser were run against the tests on 2026-12-03 and each failed them: comments not marked, non-literal values dropped, nested keys read as the record's own, record start taken at the `'field'` key.

Rejected: one row per role (a form field row plus a list column row for the same record), because it doubles counts and breaks check 1; kind from keys present (see above); dropping commented-out definitions (the ledger should show them).

Second run, with list-column flags (2026-12-03, sublytics `0a3a5a6db`, measured in a scratch copy before JB's run): 7,058 definitions, of which 325 are commented out and 6,733 live (5,799 form fields, 401 list columns in 20 lists, 533 search filters); 1,895 distinct live field names; 448 live admin only. Columns: 2,646 live definitions offered in a picker (Fields.php 1,820, Search_fields.php 370, Shopify_app_fields.php 110, Checkout_fields.php 42, others 304), 1,640 offered and on at load, 53 offered on a condition, 97 with a conditional default, 14 with a tenant-specific default (all `cliks`, in Search_fields.php), 561 with an export query.

Check against the screen capture: Sales (`Search_fields::sale`) turns on 11 columns for every tenant and 2 more for every tenant but `cliks` (Shipment Date, Shipment Status). The capture of `/sale` on the demo saw exactly those 13 plus the row ID column. It offers 28 fixed columns plus one definition inside a loop that becomes Tracking 1 to 20.

Limits: a definition inside a loop is one row but several columns at runtime (82 live definitions have a computed field name); a `Fields.php` record offered as a column is shown only if a controller passes that function's fields to a list view, which the extractor does not trace (the screen capture and the coverage checker confirm it); 155 live definitions have no literal label; 524 live definitions declare no input type (none of them search filters).

First run (2026-12-03, sublytics `0a3a5a6db`, measured in a scratch copy before JB's run): 118 controllers, 1,408 routable methods (252 also served as API), 7,058 field definitions (independent count 7,058), 1,987 distinct field names, 464 marked admin only. Limits: 62 definitions have a computed field name, 95 have no literal label, 993 have no literal input type (mostly search filters); methods inside block comments may be listed. Superseded by the second run: the first run counted commented-out definitions as live, read `'tracking'.$i` as the literal `tracking`, and could credit a key written before `'field'` to the previous record.

## Report extraction (step 3, first output source)

The same `npm run inventory:extract` also writes:

- `reports.csv`: the 91 report definitions (`libraries/report/Report_*.php`): identifier, title, category, query model, tables, date field, active, dimensions declared and after migrations, live metrics, migrations that change the report.
- `report-metrics.csv`: every metric (`column_select`) with title, type, default, SQL expression and formula, commented out or not, and migrations that change it.
- `dimension-catalog.csv`: every dimension defined in migrations (`filter_url`): title, GROUP BY expression, table, where first and last defined, reports using it, migrations that change it.
- `report-dimensions.csv`: each report's dimensions in order after replaying migrations, marked `declared` or `added by migration`.

How a report's dimensions are worked out: the report file declares a list, then migrations add and remove dimensions through `Report_init::add_filter` and `delete_filter` (140 calls: 1,029 additions, 317 removals). The extractor replays them in migration order. It follows literal calls, literal arrays and arrays returned by a method; it counts what it cannot follow (1 call: a run-time copy of the Processing report's dimensions onto Dispute, `20220227000000_vrio_3319.php`).

Checks: per file, parsed metric and dimension-definition counts must equal independent counts of `'column_select' =>` and `'filter_url' =>` (all, and outside comments); each report file must have exactly one live report definition. Tests and mutants in `test/inventory/parse-reports.test.ts`; eight edits to the real parser were run against them on 2026-12-03 and each failed them (the first run of one left a gap, which a new fixture case closed).

Checked against the live demo (2026-12-03, report 117, `_stock_plc`, Profit and Loss by Sale/Capture Date): the picker offers 83 dimensions; the replay gives 85. All 83 match by title, allowing for tenant-renamed tracking labels (`<track>Tracking 1</track>` shown as "Sales Channel (tracking1)") and one later rename ("Is Prepaid" shown as "Is Prepaid Card"). The 2 extra, `_charge_offer` and `_charge_offer_name` ("Offers", "Offer Names"), are linked to the report but not offered in the picker; no migration deletes them; reason not yet found (possibly dimensions the screen cannot group by).

Measured (sublytics `0a3a5a6db`): 91 reports (56 active), 1,507 metric definitions (1,489 live, 1,474 distinct), 455 dimensions in the catalog, 3,505 report-dimension links after migrations (2,855 declared).

Findings and limits:
- 34 dimension IDs are referenced by reports (53 references) but defined nowhere in code: date families (`_omdate`… order modified, `_oocdate`…, `_sschdate`…), custom order fields (`of1`…, `of_fc1`…), item options (`option1`), `_oscrm_custom_key_xx` (a template), `_rlid`, `_is_renewal`, `_initial_campaign`, `_refund_offer_status`. Likely created per tenant or by hand in the database; to check live.
- Metrics and reports are changed after creation by migrations (`migrations_changing_it` counts migrations that mention the identifier and update or delete that table); the code shows how each was created, not always its current SQL. The live builder is the check.
- `Report_init::add_column` has an empty body: calls to it do nothing.
- Dimension labels can be renamed per tenant (`<track>` titles).

## Export extraction

`npm run inventory:extract` also writes `exports.csv`: one row per live `->export->export(...)` call in a controller: controller, method, line, export name, the field set it exports (a `Fields.php` function, or a `Search_fields.php` function when one is passed), how that set is derived, and how many columns it exports.

How an export chooses its columns (`libraries/config/Export.php`, `export()`): every field in the set whose `display` is true, every `admin_only` field, and any field shown on screen (`show_<field>`). `export_type` is forced to 1, so exports always include every offered column, not only those shown. Some sets are derived: `Fields::charge()` is `transaction()` minus 22 fields, `order_offer_cycle()` is `transaction()` minus 3, and `line_item()` returns the `Search_fields` list. The extractor resolves both forms one level deep. `Transaction::index` exports `charge` on Vrio-branded installs and `transaction` otherwise; the row records "charge or transaction" and counts the wider set.

Output formats, the same for every export: CSV download; Google Sheets (limited to about 10 million cells); large exports written as part files to S3 and listed for download on the Export screen (`Export::download`). Reports export their results as CSV or Google Sheets (`Report::run`), so a report's export is its metrics and chosen dimensions (see report extraction). Import screens also generate CSV templates (`Uploader`, `Importdata`); those are counted with imports.

Checks: per controller, parsed export calls must equal an independent count of `->export->export(` outside comments. Tests and mutants in `test/inventory/parse-exports.test.ts`; four edits to the real parser were run against them on 2026-12-03 and each failed them (one needed a sharper fixture first).

Measured (sublytics `0a3a5a6db`): 78 export calls in 74 controllers, 77 distinct field sets, every call resolved to a set, 1,271 exported columns of which 100 are admin only (exported to every user who can export; see `docs/security-findings.md`, defects).

## Legacy API extraction

`sublytics`' own `/api` is now the **legacy API**: `Api::index` refuses a request unless the subdomain is in `LEGACY_API_ALLOWED_SUBDOMAINS` (`config/constants.php`: 26, of which `crm`, `crm2`, `demo`, `preview` and `serverless` look like environments), the host is a Vrio or Sublytics domain, and the controller and method are in `$legacy_endpoints` (`controllers/Api.php`, with four aliases: `subscription` → `order_offer`, `partial_order` → `order`, `credit` → `charge`, `item_bundle` → `product`). It then forwards the request to the controller. The current API integrations use is the separate `api.vrio.app` service (Sources, item 2).

`npm run inventory:extract` also writes:

- `api-endpoints.csv`: every endpoint found in any of three places, the code's API methods (`add_api_method`), the legacy allowlist, and the published documentation (`assets/swagger.json`, Swagger 2.0, hand-maintained), with the verbs each allows.
- `api-spec-operations.csv`: the 126 documented operations with parameters (shared parameters resolved), request fields and response fields (through `allOf`, down to `data.<record>.<field>`).

Checks: parsed allowlist entries and documented operations must equal independent counts (265 and 126). Tests and mutants in `test/inventory/parse-api.test.ts`; five edits to the real parser were run against them on 2026-12-03 and each failed them.

Measured (sublytics `0a3a5a6db`): 267 endpoints; 255 reach an API method in code, 265 allowed, 126 documented; 124 in all three; 141 allowed but undocumented; every code API method is allowed. The legacy proxy forwards each call back to sublytics as a web request (`Api.php`), so `config/routes.php` applies: `order/doProcessPaypal`, `order/doProcessAfterpay` and `order/doProcessSezzle` all run `order/doProcess3ds` (`generated/api-endpoints.csv`, column `routed_to`). 10 allowed endpoints have no method in the code (stale entries): `chargeback/docancel`, `chargeback/doreship`, `order/doaddoffer`, `order/docancel`, `order/docanceloffer`, `order/doreactivate`, `order/doreactivateoffer`, `quantity_discount/related_discount`, `quantity_discount/validate_discount`, `transaction/doprocess3ds`. Each was read by hand: commented out (for example `Order.php` `doAddOffer`, `Transaction.php` `doProcess3ds`) or present only on another controller (`Order_offer`, `Shipment`, `Discount`); api.vrio.app forwards to none of them.

Routes (`generated/routes.csv`): 23 entries in `config/routes.php`, 3 settings, 16 exact, 4 patterns, every target present. Besides the three payment routes, four addresses are second names for screens: `subscription` shows `order_offer`, `partial_order` shows `order`, `credit` shows `charge`, `item_bundle` shows `product`. The ledger must carry both names. Matching ignores case (the code compares lower case throughout); CodeIgniter itself matches case-sensitively, which matters only for callers that change the case of a documented path. Correction, 2026-12-03: earlier runs did not read `routes.php` and reported `order/doProcessPaypal` as missing; Ryan McWilliams (Vrio) pointed to the file. The documented sign-in sends `user_id` and `user_password` on every request, in the query string for GET (security finding 4).

Request shapes of undocumented endpoints are not extracted yet: they follow the controller's search and validation field sets (already in `fields.csv`); a later pass can link each endpoint to its sets.

## Events and notices extraction

`npm run inventory:extract` also writes:

- `event-types.csv`: the 36 push event types (`Push_event_m` constants) with producer sites, consuming connectors, and whether merchants' own webhooks (`Webhookv2`) carry the type.
- `event-references.csv`: every use of an event type in controllers, libraries, models and core, classed **produce** (inside `connect->store_push_event(...)` or `push_event_m->add(...)`, or assigned to a variable that a producer call in the same function passes on, as in `Order_m`'s `switch` on status), **consume** (any reference inside a connector, `libraries/connection/`, whose code only reacts to events, including helpers such as `Webhookv2::allowed_campaign`), or **other**.
- `notice-slots.csv`: every notice slot a merchant configures (`*_responder_id` fields: which responder to send on which event), the records declaring it, uses in code, and SQL aliases resolved to the real slot (`campaigns.deliver_responder_id as campaign_deliver_responder_id`).

How events flow (from the code): a producer writes a `push_events` row; batch jobs per event type deliver it to every active connection whose connector handles it (doc 08). `Connect::store_push_event` skips all but three types for FlexPay installs (`IS_FLEXPAY`). No database triggers write events (none in migrations; the 2019 schema dump `mysql/vrio_latest.sql` has none).

Checks: per file, parsed producer calls must equal an independent count outside comments (51); every referenced event type must be defined. Tests and mutants in `test/inventory/parse-events.test.ts`; five edits to the real parser were run against them on 2026-12-03 and each failed them (one needed a new fixture case first). Not checked live: the demo session had expired.

Measured (sublytics `0a3a5a6db`): 36 event types, all produced somewhere; 249 references (63 produce, 178 consume, 8 other); 47 connectors consume events; merchants' own webhooks carry 25 types and not these 11: `ORDER_OFFER_UPDATED`, `SHIPMENT_UPDATED`, `CONNECTION_ERROR`, and item, offer, merchant and campaign created and updated. 28 notice slots, all declared and used; the same notice (refund, return, RMA, shipped, void) can be set on the campaign, the offer and the offer cycle, a layered override.

Still to map for these two sources: postbacks (URLs on offers, campaigns and cycles called during billing), connection push data (catalog and order sync), notice channels (email through SendGrid connections, SMS through Twilio), templates, and timed triggers (offer cycle: time of charge, days before, days after; abandoned-order schedules).

## Tenant branches extraction

`npm run inventory:extract` also writes:

- `tenant-branches.csv`: every place the code behaves differently for a merchant, an install, an environment or the interface, with file, function, line, kind, the names involved, whether negated, and the condition line. Kinds: **named merchant** (`check_subdomain([...])`; host flags `IS_FLEXPAY` and `IS_QUICKBOX`; literal `HTTP_HOST` comparisons), **interface** (`IS_VRIO`), **environment** (`ENVIRONMENT`, `IS_DEMO`, `IS_PROD_TESTING`), **domain** (`IS_VRIO_DOMAIN`, `IS_SUBLYTICS`). Migrations are excluded.
- `tenant-rollup.csv`: one row per name: merchant or environment, branches, files, functions, negated branches, and whether the name is also on the legacy API allowlist.

What decides each flag (`config/constants.php`, `core/MY_Controller.php`): `IS_VRIO` is the new-interface switch, true when the merchant's `vrio_ui` setting is on, **or the browser sends the cookie `IS_VRIO_UI`**, or the host is `crm.vrio.app`; so the old and new interfaces live side by side in 1,216 branches, and a client cookie chooses which runs (it also changes server behaviour, for example the field set `Transaction::index` exports). `IS_FLEXPAY` and `IS_QUICKBOX` are named merchants recognised by host. `IS_PROD_TESTING` can be turned on by a cookie but its only use is commented out (`libraries/Rep.php`, line 1604): dead. `check_subdomain` adds `crm` whenever `staging`, `staging2` or `demo` is passed (`helpers/app_helper.php`, line 449).

Environment names (everything else counts as a merchant until corrected): admin, crm, crm2, demo, demo2, developer, development, local, locald, preview, production, serverless, staging, staging2, testing. Hosts are mapped to their merchant (`connect.flexpay.io` → flexpay, `qbops.sublytics.com` → quickbox).

Checks: per file, parsed `check_subdomain` calls must equal an independent count outside comments (the function's own definition excluded). Tests and mutants in `test/inventory/parse-tenants.test.ts`; five edits to the real parser were run against them on 2026-12-03 and each failed them; a sixth survived because it disabled a guard that could never fire, which was then removed (output unchanged).

Measured (sublytics `0a3a5a6db`): 1,826 gates: 414 named merchant (208 `check_subdomain`, 124 `IS_FLEXPAY`, 79 `IS_QUICKBOX` and host comparisons, counted per name), 1,216 interface, 189 environment, 7 domain. 62 merchants are named in 504 branches; the most: flexpay 124, quickbox 79, fp 35, shakerspoon 20, paraiso 15, cliks 14, ftt 14, hemper 11. 10 of them are also on the legacy API allowlist. Two names resolve only at run time (`check_subdomain($allowed)` in `Search.php`, and `LEGACY_API_ALLOWED_SUBDOMAINS`).

Answered by JB (2026-12-03): `paraiso` and `parasio` were the same customer under a correct and a misspelled subdomain; the code names merchants by subdomain, so both were written in. 6 branches name both; 2 name only `parasio` (`Calculate.php` line 65, price calculation; `Rep_m.php` line 299, admin-only reporting), so they would not apply under `paraiso`. `fp` is a prospect needing a large data import; its 35 branches are special handling of import by API, and map to the migration toolkit and quiet import, not to a merchant feature. Rebuild rule: behaviour for a merchant is a setting or flow node on the merchant record, never a name in code.

Each branch becomes a ledger row: configuration (a setting or a flow node), or dropped with that merchant's agreement. That is decided in the ledger, partly by the business.

## Money extraction

`npm run inventory:extract` also writes:

- `money-columns.csv`: every money column, starting from the 2019 schema dump (`mysql/vrio_latest.sql`, 218 tables) and replaying every migration's `ADD`, `MODIFY` and new tables in order: table, column, final type, role (amount, or rate or percentage), floating point, nullable, default, whether a stored USD copy exists, and where it came from. A column in a field list belongs to every table created or altered from that list, including lists combined with `array_merge`.
- `movement-types.csv`: the 10 transaction types (Sale, Refund, Void, Chargeback, Alert, Auth, Capture, COD, Chargeback Reversal, Returned Check), with how often code assigns or filters on each and how often it compares (the code cannot tell writing a movement from filtering on it).
- `money-actions.csv`: the 20 controller actions that move money or change what is owed, whether each is also an API method, and a first-pass owner under the split (Vrio Payments executes at the gateway, Vrio Config decides and records; Vrio Config alone for record-only actions such as chargeback, alert, change price, apply balance, cash, credit).

Checks: per migration, column definitions plus casts plus report display types must equal an independent count of the words `DECIMAL`, `FLOAT` and `DOUBLE` outside comments (93 in all); no column may be left without a table. Tests and mutants in `test/inventory/parse-money.test.ts`; seven edits to the real parser were run against them on 2026-12-03 and each failed them. The tests found two real attribution bugs on the way, both fixed: a table named before an unrelated field list was taking its columns (26 columns had been under the wrong table, types unaffected), and a list shared by two tables was given only to the first.

### Measured against CommerceCloud's money contract (M1 to M7, `commercecloud-catalog/docs/BUILD-PLAN-22-money-and-price-scope.md`)

| Rule | Old Vrio CRM (sublytics `0a3a5a6db`) |
|---|---|
| M1: money is an integer in minor units plus an ISO 4217 code; the exponent belongs to the currency | Fails. 136 amount columns are `DECIMAL(10,2)`, which fixes two decimals for every currency (wrong for JPY, BHD). 23 money columns are floating point, including **`offers_cycle.offer_cycle_price` and `offer_cycle_shipping_price` (the price every renewal charges from, `FLOAT`)**, the merchants' fee settings and `company.merchant_mtd_revenue`; a 2021 migration fixed a sibling table (`offers_cycle_variations_price`) but not these. Transactions carry one `currency_id`; catalog prices carry none. |
| M2: a price is a scoped row, never a field on a product | Fails. Prices are fields on the offer cycle row (`offer_cycle_price`); per-variation prices were added as a side table. |
| M3: every price records whether it was typed or derived | Not present. |
| M4: an order records its currencies and the rate used; settlement filled in later | Partly. 25 amount columns keep a stored USD copy computed at write time (`transaction_total_usd` and others); no presentment versus settlement distinction. |
| M5: formatted values are never stored or used as data | Fails. 25 report formulas convert displayed amounts back to numbers (`(float)str_replace(['$', ','], '', ...)`), which only works for `$` currencies and goes through floating point. |
| M6: absent is not zero | Fails in places. 24 amount columns in the 2019 dump default to `'0.00'`; 12 are `NOT NULL` with no default. Defaults of columns added by migrations are not parsed yet. |
| M7: never sum or compare across currencies | Fails. 465 report metrics sum amount columns; none use the USD copies; nothing forces grouping by currency (Currency is an optional dimension), so a report covering two currencies adds them together. Whether a live merchant has mixed currencies needs production. |

Other findings: movement type 8, COD, is never referenced in the code (dead). The live column types need confirming in production (the floats could have been changed by hand).

## Batch jobs extraction

`npm run inventory:extract` also writes `batch-jobs.csv`: one row per public method of the job controllers (`Batch` 44, `Batch_php8` 3, `Fpbatch` 2, `Webhookbatch` 2, `Appprocess` 5, `Trigger` 7), with its lock flags (`*_running` on `company`), and the outputs it reaches within three calls: events produced, movement types assigned or filtered, notice slots used, and outside calls (HTTP, email, SMS, AWS), plus how many functions were reached and which direct calls could not be followed. Doc 01's traced table writes are not repeated here.

How jobs run: the schedule is **outside the repository**. Something calls `/batch/trigger/<job>`; `Batch::trigger` then posts to `https://<domain>/batch/<job>` for every domain in the parameter-store value `/admin/clients/domains` (only `staging.vrio.com` on staging), with a one-second timeout. That parameter is the authoritative list of live merchants.

How outputs are traced: calls of the form `$this->object->method(...)` (and `$this->_ci->object->method(...)`) are resolved to the library or model file of that name, and `$this->method(...)` to the same class; the walk is breadth first, each function once, three levels deep (doc 01's convention). Outputs come from the earlier extractions per function (event producers, movement types, notice slots) and from outside-call markers.

Checks: per controller, parsed job methods must equal an independent count. Tests and mutants in `test/inventory/parse-batch.test.ts`; ten edits to the real parser and the call walk were run against them on 2026-12-03 and each failed them.

Measured (sublytics `0a3a5a6db`): 63 jobs, 31 with a lock flag (29 distinct flags), 1,328 functions reached in all. Within three calls: 12 jobs produce events, 10 touch movement types, 5 use notice slots, 47 call outside the system. `process` alone reaches 163 functions: order, subscription, shipment and transaction events; Sale, Auth and Capture movements; about a dozen notice slots; HTTP and email. 15 jobs have no traced output (housekeeping: log cleanup, cache and counter refreshes, token refresh, backfills; their effects are table writes, doc 01). Direct calls not followed: the HTTP helper (`curl`) and the sign-in library (`ion_auth`).

Limits: three calls deep can miss outputs further down (`functions_reached` shows how far each job got); a call through a variable object is not followed; which jobs are scheduled, and how often, needs production (EventBridge rules or the app's `TRIGGER` log lines).

## Notices, postbacks, staff alerts and files extraction

`npm run inventory:extract` also writes:

- `notice-placeholders.csv`: every placeholder a notice template or postback URL can use (`{name}`), how it is replaced (as a `'{name}'` literal in code, or through a data key such as `'old_shipping_city' => ...` passed with the notice), the files that replace it, spelling group, whether the template editor offers it, how many of the 56 stock templates (`views/responder/stock/`) use it, and which postback senders replace it.
- `postbacks.csv`: the postback senders in `Sublyticsbilling`, the URL setting each reads, and how many placeholders each replaces.

How they work (from the code): a notice (responder) is Email or Text (`responder_type`), sent through the merchant's connection (SendGrid, Twilio), with sender, subject and a body holding placeholders; it is triggered by an event slot (`notice-slots.csv`) or by time (`Time Of Charge`, `Days Before Charge`, `Days After Charge`). A 2024 migration also stores the merge tags each trigger provides (`responder_trigger_merge_tags`). Postbacks call a merchant's URL during billing: POST, or GET when the URL starts with `[GET]`, one-second timeout, response code and text stored. Staff alerts compare a report metric with a threshold over a timeframe and notify chosen users; alerts, scheduled report deliveries and payment-router capacity alerts share `notification_methods`: Email and Text only.

Checks: per file, parsed placeholder literals must equal an independent count; parsed postback senders must equal an independent count; every placeholder a stock template uses must be replaced somewhere (none left). Tests and mutants in `test/inventory/parse-notices.test.ts`; six edits to the real parser were run against them on 2026-12-03 and each failed them.

Measured (sublytics `0a3a5a6db`): 372 placeholders (364 literals, 8 through data keys; 22 pairs differ only by underscores, such as `{billing_city}` and `{billingcity}`, kept for old templates); the template editor offers 27 of them; `{tracking1}` to `{tracking20}` are added in a loop for postbacks. 3 postback senders: `transaction_postback` (34 placeholders), `order_offer_postback` (11), and `order_postback`, which **sends the URL exactly as configured with no placeholders replaced**. No PDF, invoice or receipt document is generated anywhere; files are the CSV and Google Sheets exports, S3 part files and import templates.

**The code-based inventory is complete with this pass.** Still to add as sources: competitor capabilities, `api.vrio.app` (configuration endpoints and the payload contract), and the production answers; then the ledger.

## `api.vrio.app` extraction

`api.vrio.app` is a **proxy in front of the legacy API**, not a separate system (as JB said; confirmed in code): each Lambda handler maps a REST request to a `sublytics` controller URL (for example `GET /routes/{route_id}` to `/route/view/{id}`) and forwards it over HTTP to the merchant's `sublytics` domain (`lib/api.js`, `sublyticsRequest`). So behaviour is in `sublytics` (inventoried above); `api.vrio.app` defines the external contract: paths, JSON schemas, API keys and scopes, plus assets on S3, keys and logs in DynamoDB, and the Payments Vault call in the order flow (`lib/order.js`).

`npm run inventory:extract` reads `../vrio-api` (or `VRIO_API_ROOT`; skipped, with `present: false` in the summary, if absent) and writes:

- `vrio-api-endpoints.csv`: every route in `template.yaml` (method, path, Lambda function, handler), the legacy endpoints it forwards to, whether those are on the legacy allowlist and in the `sublytics` code, how exact the match is, and a proposed owner under the split (Vrio Payments for process, authorize, capture, complete, refund, void, card and payment-token routes; Vrio Config otherwise).
- `vrio-api-schemas.csv`: every field of the 73 dereferenced request and response schemas (`schema_dereferences/`), with type, required, and whether it is an amount.

How a route is matched to its forwarding: each `settings.url = "..."` assignment in the handler (and the `lib/` files it requires) takes its resource and method from the nearest enclosing `if` condition only; a route takes the assignments whose resource equals its path (**exact**), otherwise those under no resource condition in its handler (**handler-level**, for example `POST /orders`, which picks `doAdd`, `doAddAuth` or `doAddProcess` from an `action` field).

Checks: parsed routes must equal an independent count of `Type: Api` events (161); per file, parsed forwarding assignments must equal an independent count of `settings.url =`. Tests and mutants in `test/inventory/parse-vrio-api.test.ts`; ten edits to the real parser were run against them on 2026-12-03 and each failed them (three needed sharper fixtures first).

Measured (`vrio-api` `77bea66a4`, `sublytics` `0a3a5a6db`): 161 routes in 26 handlers; 77 matched exactly, 70 at handler level, 14 do not forward (sign-in, API keys, assets, custom domains, logging). Every forwarded endpoint is on the legacy allowlist, which is why the allowlist exists. Every forwarded endpoint reaches a method in `sublytics`. `POST /orders/{order_id}/complete` (the documented completion step for PayPal, Afterpay, Klarna and three-step 3DS) forwards to `order/doProcessPaypal`, which `config/routes.php` sends to `order/doProcess3ds`; earlier runs missed the routes file and reported it as missing. 12 routes are Vrio Payments, 149 Vrio Config. Payload amounts are decimal strings (1,163 amount fields across 77 names, such as `item_price`, `gift_card_balance`, `line_item_tax`), without a currency or exponent per amount (CommerceCloud M1). The 24 integer matches are all `total`, a record count in list responses, not money.

## Files

- `competitor-capabilities.md`: what Stripe Billing, Chargebee, Recurly, Zuora, Recharge, Sticky.io and Konnektive offer, by concept, with the old system's measured answer and a proposal per row (third ledger source).
- `screens-from-settings.md`: first-level screen map taken from the admin's menu and Settings page.
- `hidden-screens.md`: the 37 controllers with screens that no menu links, and what JB's user sees at each.
- `screens-capture.md`: what 234 list, add, edit and view pages show, compared with the code's field declarations (`generated/screens-captured.json`).
