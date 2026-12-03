# Capability inventory of the old Vrio CRM

Purpose: show that every capability of the old Vrio CRM, in code and in its screens, is accounted for in the rebuild: kept, merged into a core concept, moved to another product, or dropped with a reason. This is the bar the reviewing team will hold the rebuild to.

## Sources

1. **Code (the complete list).** `sublytics` at `0a3a5a6db` (2026-11-18), read only. Measured 2026-12-03: 119 controllers, 1,397 public controller methods, 945 view files. Screens that appear only for some roles, tenants (`check_subdomain` branches) or feature flags are found here, not in the UI.
2. **Screens (the user experience).** The demo admin at `preview.vrio.app`, signed in by JB, walked in the built-in browser. Read only: nothing is saved or deleted unless a screen can only be seen that way.

## Ledger (to be built)

One row per observed capability: where it was seen (code path or screen address), kind, core concept, disposition (keep, merge, move to another product, drop with reason), rebuild phase.

A coverage checker lists both sources again and fails if any item has no ledger row. Its mutant deletes one row; the checker must report it.

## Files

- `screens-from-settings.md`: first-level screen map taken from the admin's menu and Settings page.
