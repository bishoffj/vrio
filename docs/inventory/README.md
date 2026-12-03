# Capability inventory of the old Vrio CRM

Purpose: show that every capability of the old Vrio CRM, in code and in its screens, is accounted for in the rebuild: kept, merged into a core concept, moved to another product, or dropped with a reason. This is the bar the reviewing team will hold the rebuild to.

## Sources

1. **Code (the complete list).** `sublytics` at `0a3a5a6db` (2026-11-18), read only. Measured 2026-12-03: 119 controllers, 1,397 public controller methods, 945 view files. Screens that appear only for some roles, tenants (`check_subdomain` branches) or feature flags are found here, not in the UI.
2. **Screens (the user experience).** The demo admin at `preview.vrio.app`, signed in by JB, walked in the built-in browser. Read only: nothing is saved or deleted unless a screen can only be seen that way.

## Ledger (to be built)

One row per observed capability: where it was seen (code path or screen address), kind, core concept, disposition (keep, merge, move to another product, drop with reason), rebuild phase.

A coverage checker lists both sources again and fails if any item has no ledger row. Its mutant deletes one row; the checker must report it.

## Code extraction (step 1)

`npm run inventory:extract -- <sublytics commit>` reads `../../sublytics` (read only) and writes `generated/`:

- `controller-methods.csv`: every public, routable controller method with its address; `screen` when it sets `$data->page` (with the page templates, both old and new UI), otherwise `action`; and its API verbs where the controller also serves it as an API.
- `fields.csv`: every field definition the old CRM declares as data (in `libraries/config/Fields.php`, `Search.php`, the `fields/` folder, connection libraries and controllers): field, label, input type, required, admin only, editable, description.
- `summary.json`: counts.

The extractor refuses to write if any file's parsed field count differs from an independent count of `'field' =>` in that file. Its test hands it a parser that drops one definition and checks the mismatch is caught.

First run (2026-12-03, sublytics `0a3a5a6db`, measured in a scratch copy before JB's run): 118 controllers, 1,408 routable methods (252 also served as API), 7,058 field definitions (independent count 7,058), 1,987 distinct field names, 464 marked admin only. Limits: 62 definitions have a computed field name, 95 have no literal label, 993 have no literal input type (mostly search filters); methods inside block comments may be listed.

## Files

- `screens-from-settings.md`: first-level screen map taken from the admin's menu and Settings page.
- `hidden-screens.md`: the 37 controllers with screens that no menu links, and what JB's user sees at each.
- `screens-capture.md`: what 234 list, add, edit and view pages show, compared with the code's field declarations (`generated/screens-captured.json`).
