# Screen capture of the demo admin (2026-12-03)

**How:** in the built-in browser, signed in as JB (user 4, administrators group), a script requested the list, add, edit and view page of 80 controllers (every controller with such screens except the operator-only and absent ones in `hidden-screens.md`). For edit and view it used the first record in that controller's list. Page loads only: no form submitted, no action button pressed, nothing named delete, reprocess, refund, toggle or verify requested. For each page it recorded HTTP status, heading, section titles, visible form fields (by field name), the number of hidden inputs, buttons and table columns. Output: `generated/screens-captured.json` (234 pages). The browser tool redacted one test card number in a section title on its way out; no card number is stored.

**This step is not reproducible by script from JB's machine** (it needs the signed-in browser). The code-side lists are.

## Results

| | Count |
|---|---|
| Pages requested | 234 |
| Rendered (HTTP 200) | 211 |
| No record to open (edit or view skipped) | 15 |
| Server errors (HTTP 500) | 6: `/alert/add`, `/counter/add`, `/report/add`, `/schedule/add`, `/widget/add`, `/route/view/3` |
| Accepted but empty (HTTP 202) | 2: `/customer_balance`, `/partial_responder` |
| Sent elsewhere | `/analytics/add` and `/analytics/edit/275` to the permission page; `/announcement/view/2023` to the error page; `/image/add` back to an offer; `/order/add` to customer search |

## Fields: screens against code

- **795** distinct field names appear on the captured screens. **726** of them are declared as data in the code (`fields.csv`); **47** are built directly in page templates (for example `item_additional_details_1` to `_5`, `otracking1` to `otracking20`, `mfa_email`).
- The code declares **1,987** distinct field names. About **1,260** never appeared on any captured screen. Reasons to sort out in the ledger: fields that appear only for some record types (a gateway's variables, an offer type), search and API-only fields, wizard steps, and fields the team removed from the screens but kept in code (as on the offer edit screen: `offer_archive`, `refund_responder_id`, `void_responder_id`, `campaign_id`, `connection_id` are declared but not shown).
- Of 194 field names marked admin-only in code, 68 appeared for this administrator.

## Product defects seen (not security)

The six HTTP 500 pages are add screens for alerts, counters, reports, schedules and widgets, and the view screen of payment router 3. They fail on page load, before anything is saved. Worth passing to the team as ordinary bugs; they also mean those add flows cannot be walked on screen and are inventoried from code.
