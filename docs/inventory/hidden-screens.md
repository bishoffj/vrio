# Screens the code serves that the menus do not link

Measured 2026-12-03. Code: `generated/controller-methods.csv` (sublytics `0a3a5a6db`) has 98 controllers with screen methods (methods that set `$data->page`); 61 are reached from the admin menu and Settings page (`screens-from-settings.md`), 37 are not. Each of the 37 controllers' index page was fetched once as JB's demo user (read only, GET, nothing named delete, reprocess, toggle or verify).

## Open for JB's user, no menu link (20)

| Address | Page heading | List columns (as shown) |
|---|---|---|
| `/announcement` | Announcement | ID, Date, Name, Description |
| `/bulk_update` | Bulk Update | ID, Created by, Type, Records, Result, Date created, Start date |
| `/chargeback` | (loads by script) | ID, Connection, Merchant, Connection Chargeback ID, Chargeback Order ID, CRM Transaction ID, Chargeback Total, Date Posted, Date Transaction |
| `/launchpad` | (old "Sublytics" title) | none |
| `/line_item` | Line Item | ID, Line Item ID, Customer, Transaction Status, Transaction Date, Item Name, Offer Name, Offer Quantity, Offer Status, Is Upsell, Discount Code, Cycle |
| `/marketing_action` | Marketing Action | ID, Action Type, Marketing list, Successful, Automation ID, Customers, Created by, Created On |
| `/metric` | Metric | ID, Name, Report, Details |
| `/order_offer_cycle` | Order Offer Cycle | ID, Customer, Offer, Offer Status, Type, Cycle, Attempt, Result, Merchant ID, Total, Date Scheduled, Date Complete |
| `/processing` | Activity | ID, Transaction Date, Customer, Order ID, Status, Total, Item, Shipment Date, Shipment Status, Next Scheduled Date |
| `/push_event` | Event | ID, Event Type, Customer ID, Email, Pushed, Created Date |
| `/push_event_log` | Event Log | ID, Push Event ID, Connection Name, Event, Response Code, Request Date, Response Date |
| `/sale` | Sale | ID, Sale ID, Customer, Order ID, Status, Merchant Name, Cycle, Attempt, Total, Line Items, Next Scheduled Date, Shipment Date |
| `/search` | Search | none |
| `/shopify_shop` | Shopify Shop | ID, Shopify Store url |
| `/task` | (loads by script) | ID, Identifier, Name, Description, Template file, Priority, Pinned, Level of importance |
| `/team` | Team | ID, Name |
| `/tracker` | (loads by script) | ID, Tracker Name, Status |
| `/transaction` | Transaction | Transaction ID, Customer, Type, Cycle, Attempt, Result, Merchant ID, Gateway Response Description, Total, Date Scheduled, Date Complete |
| `/visit` | Visit | ID |
| `/block_rule` | Blocked Value | ID, Field, Match, Value, Last Hit, Test Mode, Status (linked from Settings, Search tab, but served by a controller named differently) |

## Refused for JB's user (permission page "403!")

`/analytics_category`, `/connection_push_data`, `/cron_activity`, `/customization/theme`, `/importdata/updates`, `/legacy`, `/reward_profile`, `/uploader`. `/shopify_app` answers HTTP 403 from the server itself.

Why, from the code (corrected 2026-12-03 after reading each controller): seven of them refuse anyone who is not an administrator, in their own constructor (`if(!$this->ion_auth->is_admin()) show_error(..., 403)`): `Analytics_category`, `Connection_push_data`, `Cron_activity`, `Customization`, `Importdata` (except its `updates` pages), `Legacy`, `Uploader`. `Reward_profile` has no such gate; it is refused by the group's `reward_profile_permission_level_id` (added in migration `20211003000000_vrio_2353.php`). The permission level check itself (`Permission::check`) has no administrator bypass, so an administrator still needs group levels for level-gated modules. Measured after JB signed in again as an administrator (12:17 MT): the users list shows the session is user 4 (Jonathan Bishoff, group `admin`, id 1, the administrators group), the same user as the first session. All eight still refuse. `Ion_auth::is_admin()` (line 641) returns false whenever the session has a selected permission group or a "view as" user, so a member of the administrators group can still fail it. Decision: these seven are operator tools (cron activity, outbound push data, legacy pages, uploader, data import, theme, analytics categories); they are inventoried from the code and not chased further on screen. Reward Profiles is inventoried from the code too.

## Not found for this tenant ("404!" or "400!")

`/company/edit`, `/profile` (needs an ID or another entry route), `/store`, `/vx/orders`.

## Reading

Several hidden screens are the same records seen through another lens (`/transaction`, `/sale`, `/processing`, `/order_offer_cycle`, `/line_item` all list charge attempts or their lines). That points to one core concept with many saved views, which the rollup will test against the code.
