# Requirements: tenant settings

**Status:** draft 1, 2026-12-05. From `docs/parity/tenant-settings.md` (8 scenarios), found by the forms cross-check. Decisions held until the whole review is done.
**Scope:** the settings on the tenant record that change billing, tax, refunds and reporting, and the job locks kept there. The tenant itself, users and permissions are Workspace's (doc 10).
**For:** Vrio's AI framework. Business and functional requirements only.
**Cross-cutting rules:** `foundations.md` (FR-FND-001 to 015: actions, rules, automations, the delivery-to-payment chain, money, small functions, events, one public API, tenancy, principles 3, 4, 6, 8 and 9) applies here and is not repeated.

## Decisions for JB

| # | Question | Today | Proposed | What the choice changes | Entries |
|---|---|---|---|---|---|
| T1 | Refunding a charge that already has a chargeback or alert | depends on a tenant switch: skipped silently with a note, or allowed | **Decided 2026-12-07 (Claude, delegated by JB; principle 3):** refused with the reason; a user with the refund-override permission can still refund, recorded | double losses on disputed charges, and staff knowing what happened | FR-TEN-003 |
| T2 | Tenants with "Always Store Discount" on | codes work on any offer | **Decided 2026-12-07 (Claude, delegated by JB; principles 2 and 7):** at migration, list each such tenant's codes with the offers they were used on; the tenant confirms where each code is valid | revenue on those tenants after the move | FR-TEN-002, 007 |

## FR-TEN-001 Tenant keys
**Business need:** every record belongs to exactly one merchant organisation.
**The system must:** key every Billing record on Workspace's organisation and sub-organisation IDs; take the tenant's name, contact and status from Workspace.
**Today:** one database per tenant with the tenant as row 1.
**Acceptance:**
- Given two tenants, when one's staff list subscriptions, then no record of the other appears.
**Covers:** PAR-TEN-001, 006.

## FR-TEN-002 Discount behaviour is set on the discount
**Business need:** a merchant can tell from a discount what it does.
**The system must:** hold on each discount, not on the tenant: whether it is stored on a subscription without being applied, what quantity a quantity discount counts, and where a code is valid (offers, items, channels).
**Today:** one tenant switch changes all four, and turns off the offer check on codes (DEF-072).
**Acceptance:**
- Given a code valid only for offer A, when it is entered on offer B, then it is refused on every tenant.
**Covers:** PAR-TEN-002; DEF-072.

## FR-TEN-003 Refunds and disputes
**Business need:** merchants do not refund money a bank has already taken back, and staff see why.
**The system must:** refuse a refund on a charge with an open chargeback or a processed alert, with the reason, unless overridden by permission (T1); record one alert per provider case.
**Today:** a tenant switch decides; when on, the refund is skipped with only a note.
**Acceptance:**
- Given a charge with a chargeback, when staff refund it without the override, then the refund is refused with "charge disputed".
**Covers:** PAR-TEN-004.

## FR-TEN-004 Tax base and reporting variants
**Business need:** tax and revenue figures follow the merchant's rules.
**The system must:** hold whether shipping is taxable on the tax profile per jurisdiction; offer revenue metrics with and without shipping and tax, and a reporting currency, as metric variants.
**Today:** tenant switches.
**Acceptance:**
- Given a jurisdiction where shipping is taxable, when an order with 10.00 shipping is taxed, then the 10.00 is in the taxable amount sent to the tax service.
**Covers:** PAR-TEN-003, 005.

## FR-TEN-005 Scheduled jobs
**Business need:** renewals, capture, shipping and notices run on time, and a failed run is noticed and recovered without someone editing data.
**The system must:** run each job on a scheduler with a lease that expires, steps that are safe to repeat, and an alarm when a run is missed or fails; show each tenant's job state to operations, not as editable tenant settings.
**Today:** "running" flags on the tenant record that stay set after a crash; while set, every run answers 200, does nothing and leaves no job record (DEF-074, run 2026-12-08).
**Reporting:** missed, late and failed runs per job and tenant, and due work older than its due time.
**Built as (FR-FND-003):** due work is found by its due time, never by scanning tenants (FR-FND-003, FR-FND-015); the few maintenance tasks that remain run on a scheduler with an expiring lease, steps safe to repeat, and an alarm when a run is missed or fails.
**Acceptance:**
- Given a maintenance task with nothing to do, when it runs, then it reads only its own due-work index and writes nothing.
- Given a renewal run that dies half way, when the next run is due, then it starts, finishes the remaining renewals without charging any twice, and an alarm records the failure.
**Covers:** PAR-TEN-008; DEF-074.

## FR-TEN-006 Settings not carried
"Campaign Tracking Pixel Percentage" and "Status" are not carried (DEF-073).
**Covers:** PAR-TEN-007; DEF-073.

## FR-TEN-007 Migration
As FR-OFF-059 for these scenarios; each tenant's switches mapped to the discount, tax profile, metric and refund rules above, with the list for "Always Store Discount" (T2).
**Covers:** all rows of the tenant settings matrix.
