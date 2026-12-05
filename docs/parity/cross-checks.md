# Cross-checks: the parity review against the old system's inventories

**Status:** done 2026-12-05. Checked by `tools/parity_crosscheck.py` (writes `docs/parity/cross-checks.csv`); every guard proved by a mutant in a scratch copy.
**Question:** did the domain reviews miss anything the old system has? The domain matrices were built from forms chosen per domain. This check starts from the other side, from everything in the inventories (`docs/inventory/generated/`), and requires each item to land somewhere: traced in a row, or out of Billing with its owner.

## Results

| Ledger | Items | Traced or counted | Out, with owner | Found missing, now added |
|---|---|---|---|---|
| Forms (`fields.csv`, live forms) | 352 | 261 counted field by field in 12 domain tools; 26 traced at form level | 65 | 6 forms (see below) |
| Batch jobs (`batch-jobs.csv`) | 63 | 46 | 17 | 0 rows; 2 jobs found to do nothing |
| API state-changing endpoints (`api-endpoints.csv`, methods starting "do") | 129 | 104 through the forms they validate; 13 traced in rows | 4 (storefront cart, reorder link, staff users) | 2 endpoints led to new rows |
| Money actions (`money-actions.csv`) | 20 | 20 | 0 | 0 |

8 further "do" endpoints are on the legacy allow-list but not routable in the code (for example `order/doCancel`, `chargeback/doReship`); they cannot be called and are listed in the CSV.

**Forms out of Billing (65):** storefront and checkout, Webdra (38); tenancy, staff users, roles and onboarding, Workspace (12); card and bank data entry, Vrio Vault (6); ads, traffic and attribution, ScriptGate (3); platform logs and job activity (2); helper forms with no stored field (3); the screen action that copies a campaign, discount or item (1).

## What the cross-check found missing, and where it went

| Found | Where it was missing | Added |
|---|---|---|
| Counters (`counter`, 21 fields) and scheduled report deliveries (`schedule`, 30 fields) | in no domain's count | reporting: counter fields in PAR-REP-005; new PAR-REP-011; reporting denominator 249 → 300 fields |
| The tenant record and its settings (`company`, `company_edit`, 52 fields), several of which change discounts, tax, refunds and reports | in no domain's count | new matrix `tenant-settings.md` (PAR-TEN-001 to 008) and requirements FR-TEN-001 to 007; DEF-072, 073, 074 |
| Bulk updates (`bulk_update`, `bulk_update_record`): nine bulk actions | in no domain | PAR-ORD-058, FR-ORD-018; DEF-071; DEF-069 widened |
| Merging customers (bulk update type 8) | in no domain | PAR-CUS-012, FR-CUS-012 |
| Testing a route (`route_test`) | no row | PAR-PAY-060, FR-PAY-033 |
| Deleting items and item categories (API endpoints with no form) | no row | PAR-CAT-030, FR-CAT-014; DEF-076 |
| The inactive-card clean-up job | — | DEF-075 (reports deletions, deletes nothing) |
| The fraud job | — | does nothing (its one call is commented out); out |

## How the tool decides

1. **Forms.** A form is "counted" when a domain coverage tool counts every field of it (offers, payments, orders, catalogue, campaigns, notices, integrations, fulfilment, customer, reporting, tenant settings); "traced" when `FORM_TRACE` names the rows that trace its behaviour (used for reason lists, payment method lists, the route log and similar, where a field-by-field count adds nothing); "out" when `FORM_OUT` names the owner. Exactly one, or the tool stops. Alerts are counted by notices but every field there is listed out to reporting, so they count once, in reporting.
2. **Batch jobs.** Each job names the rows that trace it, or why it is out.
3. **API.** For each routable "do" endpoint the tool reads the old controller and finds the forms it validates; any placed form is enough. Endpoints that validate no form must be named with their rows.
4. **Money actions.** Each names the rows that trace it.
5. **Guards (each proved by a mutant):** a form placed zero or two times; a row ID that does not exist; a listed form that is not live; a job not placed; a listed job not in the inventory; an endpoint with no placed form and no rows; a money action not traced.

Run from the repository root: `python3 tools/parity_crosscheck.py` (it reads `~/sublytics/application/controllers`, or a folder given as the first argument).
