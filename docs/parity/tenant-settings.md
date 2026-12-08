# Parity matrix: tenant settings (on paper)

**Status:** batch 1 drafted 2026-12-05, from the forms cross-check (`docs/parity/cross-checks.md`), which found the tenant record and its settings in no domain; coverage complete (computed). 8 scenarios: 3 match, 2 intended change, 3 design gaps; 2 marked "to confirm".
**Old system read at:** `sublytics` `0a3a5a6db`.
**Row shape:** as `offers-and-billing.md`; rows are `PAR-TEN-NNN`; in Covers lines a field is written after its form's function name. Doc 10: tenancy, users and permissions are Workspace's; Billing keys every record on the tenant (`orgId`, `subOrgId`). Several settings on the tenant record change billing, tax and reporting behaviour, so they are traced here.

## Coverage

**Denominator (decided by Claude 2026-12-05; `docs/decisions.md`):** every live field of the 2 tenant forms (`company`, `company_edit`): 52 fields counted per form, all traced in rows (`tools/parity_coverage_tenant.py`).
**Tools:** `tools/parity_matrix_csv.py tenant-settings`, then `tools/parity_coverage_tenant.py` (same five guards as the notices tool, proved by mutants in a scratch copy).

## Batch 1: tenant settings

| ID | Scenario | Verdict | Confidence |
|---|---|---|---|
| PAR-TEN-001 | The tenant record | match | read from code |
| PAR-TEN-002 | "Always Store Discount" | design gap | confirmed on a running copy (2026-12-08) |
| PAR-TEN-003 | Shipping in the tax base | match | read from code |
| PAR-TEN-004 | Refunds on charges that already have a dispute or alert | intended change | read from code |
| PAR-TEN-005 | Revenue, shipping, tax and currency in reports | match | read from code |
| PAR-TEN-006 | Multi-tenant permissions | intended change | read from code |
| PAR-TEN-007 | Settings nothing reads | design gap | read from code |
| PAR-TEN-008 | Job locks kept on the tenant record | design gap | confirmed on a running copy (2026-12-08); to confirm (operations runbook for stale locks) |

### PAR-TEN-001 The tenant record
- **Given** a tenant: name, contact, contact email, active, notes. **Then** it identifies the tenant on screens and in the job notices; each tenant has its own database, with this record as row 1 (`company_m->company_id(1)` throughout).
- **New:** Workspace holds the organisation; Billing keys on its IDs (doc 10).
- **Verdict:** match.
- **Covers:** company company_id, company_name, company_contact, company_contact_email, company_active, company_notes, created_by, modified_by, date_created, date_modified; company_edit company_id, company_name, company_contact, company_contact_email, company_active, company_notes, created_by, modified_by, date_created, date_modified.

### PAR-TEN-002 "Always Store Discount"
- **Given** the tenant setting "Always Store Discount" (`company_setting_1`). **When** it is on. **Then** four things change: a discount code is stored on the subscription even when it is not applied (`Sublyticsbilling.php` 2609); quantity discounts count the subscription's own quantity instead of the cart's (7281); a step for product type 4 or with an overridden price stores the discount without applying it (7719); and discount codes are looked up without the offer and item restrictions and without the active offer and item checks (`Discount_m::discount_offer_by_code` 592 to 623), so a code limited to one offer is found for any offer: DEF-072 (*to confirm* that no later check refuses it).
- **New:** each of these is its own explicit rule on the discount (store versus apply; quantity basis; where a code is valid), never one tenant switch.
- **Verdict:** design gap.
- **Run 2026-12-08** (`par_ten_002.py`): a code limited to offer 1 was refused on offer 20 with the setting off and applied (2.00) with it on. DEF-072 confirmed.
- **Covers:** company_edit company_setting_1.

### PAR-TEN-003 Shipping in the tax base
- **Given** "Include Shipping in Tax calculation" (`company_setting_6`). **When** tax is calculated. **Then** shipping is added to the taxable amount for the built-in rates (`Sublyticsbilling.php` 12354) and sent as taxable to TaxJar and Avalara (`Taxjar.php` 255).
- **New:** a tax profile setting per jurisdiction (PAR-CAT-022), passed to the tax service through rETL.
- **Verdict:** match.
- **Covers:** company company_setting_6; company_edit company_setting_6.

### PAR-TEN-004 Refunds on charges that already have a dispute or alert
- **Given** "Alert Management" (`company_setting_8`). **When** it is on and staff refund a charge that already has a chargeback or alert record. **Then** the refund is skipped, the amount set to zero and a note added ("Refund was bypassed because transaction already had a dispute", `Sublyticsbilling.php` 10524 onward); and a second alert can be recorded on the same charge (`transaction_can_alert`, `MY_Form_validation.php` 5399). When it is off, a second alert is refused and refunds go ahead.
- **New:** refunding a disputed charge is refused with a stated reason (PAR-PAY-048, 056); alerts are recorded once per provider case.
- **Verdict:** intended change.
- **Covers:** company company_setting_8; company_edit company_setting_8.

### PAR-TEN-005 Revenue, shipping, tax and currency in reports
- **Given** "Include Shipping in Revenue", "Include Tax in Revenue" and "Show Reports in USD" (`company_setting_3`, `4`, `5`). **Then** stock report columns add or leave out shipping and tax (for example `Report_stock_refund.php` 251 onward) and show USD copies of amounts.
- **New:** metric definitions with explicit variants (gross, net of shipping, net of tax) and a reporting currency per tenant (PAR-REP-001).
- **Verdict:** match.
- **Covers:** company company_setting_3, company_setting_4, company_setting_5; company_edit company_setting_3, company_setting_4, company_setting_5.

### PAR-TEN-006 Multi-tenant permissions
- **Given** "Multi-Tenant Setup" (`company_setting_7`). **Then** permissions are checked per campaign and connection for users restricted to some of them (`Permission.php` 74).
- **New:** Workspace sub-organisations and roles (doc 10).
- **Verdict:** intended change.
- **Covers:** company_edit company_setting_7.

### PAR-TEN-007 Settings nothing reads
- **Given** "Campaign Tracking Pixel Percentage" (`company_setting_2`) and "Status" (`company_setting_9`). **Then** no code reads either; they appear only in migrations and the form: DEF-073.
- **New:** not carried.
- **Verdict:** design gap.
- **Covers:** company_edit company_setting_2, company_setting_9.

### PAR-TEN-008 Job locks kept on the tenant record
- **Given** a "running" flag per batch job on the tenant record (18 on the screen, and more in the code: renewals, expire, consent, capture, notices, abandoned checkouts, ship, track, delivery, chargebacks, connections, pushes, forecast, ETL, merchant cache). **When** a job starts. **Then** it sets its flag and clears it at the end; while the flag is set the job does not run and Vrio's notifications address is emailed each time (`Batch::check_status`). Nothing clears a flag left by a job that stopped part way except staff editing the tenant record (only connection fetch flags are reset by `Appprocess.php` 518), so a crashed renewal run stops renewals until someone notices: DEF-074 (*to confirm* the operations runbook).
- **New:** jobs run on a scheduler with leases that expire, idempotent steps and an alarm on a missed run.
- **Verdict:** design gap.
- **Run 2026-12-08** (`par_ten_008.py`): with `batch_process_running` set, two renewal runs answered HTTP 200, charged nothing, left the flag set and wrote no `cron_activity` row (the skipped runs leave no record in the job log); once the flag was cleared one run charged the same renewal and cleared the flag. DEF-074 confirmed locally; whether operations has a runbook is for Drew.
- **Covers:** company_edit batch_process_running, ship_process_running, responder_process_running, responder_event_process_running, partial_responder_process_running, order_abandoned_process_running, track_process_running, cb_process_running, delivery_process_running, connection_process_running, consent_responder_process_running, capture_process_running, expire_process_running, cache_merchants_running, connection_push_process_running, data_push_process_running, forecast_process_running, init_etl_process_running.
