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

Why, from the code (`libraries/auth/Permission.php`, `check()`): an index page needs level 2 for its module, read from the user's group column `<module>_permission_level_id`. These modules have such a column and JB's group is set below 2 for them. So they are per-group settings (Settings, Permissions, Groups), not a separate staff role or a tenant switch. They stay in the inventory from the code side; seeing them on screen needs a group with that level.

## Not found for this tenant ("404!" or "400!")

`/company/edit`, `/profile` (needs an ID or another entry route), `/store`, `/vx/orders`.

## Reading

Several hidden screens are the same records seen through another lens (`/transaction`, `/sale`, `/processing`, `/order_offer_cycle`, `/line_item` all list charge attempts or their lines). That points to one core concept with many saved views, which the rollup will test against the code.
