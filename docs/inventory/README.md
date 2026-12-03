# Capability inventory of the old Vrio CRM

Purpose: show that every capability of the old Vrio CRM, in code and in its screens, is accounted for in the rebuild: kept, merged into a core concept, moved to another product, or dropped with a reason. This is the bar the reviewing team will hold the rebuild to.

## Sources

1. **Code (the complete list).** `sublytics` at `0a3a5a6db` (2026-11-18), read only. Measured 2026-12-03: 119 controllers, 1,397 public controller methods, 945 view files. Screens that appear only for some roles, tenants (`check_subdomain` branches) or feature flags are found here, not in the UI.
2. **Screens (the user experience).** The demo admin at `preview.vrio.app`, signed in by JB, walked in the built-in browser. Read only: nothing is saved or deleted unless a screen can only be seen that way.

## Outputs to account for (decided 2026-12-03)

The bar is every output of the old system, not only its features (`docs/decisions.md`). Each source below is listed by the coverage checker; an item with no ledger row fails it.

| Output | Source in code or screens | State |
|---|---|---|
| Routable actions and screens | controllers (`generated/controller-methods.csv`) | Measured: 1,408 methods, 566 screens, 252 also API |
| Form fields | `Fields.php`, `fields/`, connection and gateway libraries | Measured: `fields.csv`, kind `form field` |
| List columns (Columns picker) | `Search_fields.php` and any record with `display` | Measured: 2,646 offered, 1,640 on at load |
| Search filters | `Search.php` | Measured: 533 live |
| Screens as users see them | demo admin, read only | 234 pages captured (`screens-capture.md`) |
| Report dimensions, metrics and saved reports | Analytics module (`Rep.php`, report and column tables) and the `/report/run` screens | To measure |
| Exports | `Export` controller, export queries | Partly: 561 fields carry an export query |
| API responses | the 252 API methods: request and response shapes | To measure |
| Outbound events and webhooks | push events, postbacks, connection pushes (doc 08) | To measure per event |
| Customer notices | responders: triggers, channels, templates | To measure |
| Staff alerts and tasks | `Alert`, `Task`, `Announcement` | To measure |
| Generated files | receipts, invoices, export files, labels | To measure |
| Batch job effects | `Batch.php` (doc 01: 43 jobs) | Listed in doc 01; to map to rows |
| Money movements | charges, refunds, voids, chargebacks, credits, balances | To map from the money tables (doc 05) |
| Tenant-specific behaviour | `check_subdomain([...])` | Measured: 212 calls, 63 files, 71 subdomains |

## Ledger (to be built, step 3)

One row per output above. Columns:

- where it was seen (code path or screen address) and kind;
- core concept (`core-concepts-draft.md`);
- disposition: keep, merge, move to another product, drop with reason; and how the rebuild meets or exceeds it;
- **public API operation** that delivers it (API parity: required for keep and merge);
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

## Files

- `screens-from-settings.md`: first-level screen map taken from the admin's menu and Settings page.
- `hidden-screens.md`: the 37 controllers with screens that no menu links, and what JB's user sees at each.
- `screens-capture.md`: what 234 list, add, edit and view pages show, compared with the code's field declarations (`generated/screens-captured.json`).
