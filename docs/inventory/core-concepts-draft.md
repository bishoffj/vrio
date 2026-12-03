# Core concepts: draft for JB's review

Status: draft, 2026-12-03. Not yet agreed. The ledger (step 3) is filled only after JB agrees the concepts.

Revised the same day after discussion with JB (recorded in `docs/decisions.md`): the storefront is dropped, not moved; Campaign splits and its billing half becomes the **sales channel**; decisions become nodes in a flow builder; migration, guardrails and API parity are ledger columns; pivot analytics is its own module. The tables below carry those changes. Counts for Campaign are the whole controller and will be split row by row in the ledger.

Purpose: reduce the old Vrio CRM's many features to a few ideas, so every inventory item can be given a concept and a disposition (keep, merge, move to another product, drop with reason).

## How this was measured (and its limits)

- Every one of the 118 controllers is placed in exactly one concept below (checked by script: none missing, none twice). Counts of methods, screens and API methods come from `generated/controller-methods.csv`.
- Placement started from the tables each controller and its own models reference, scored against the table-to-domain map in `docs/plan/01` (359 named tables), then was read and adjusted by hand. The scores are a hint, not the decision.
- Field counts are live definitions from `generated/fields.csv`, attached to a controller by function name (exact, then longest name prefix, then 13 placed by hand). 57 definitions in 22 functions (under 1%) are not yet attached; the ledger places each one. Prefix matching can misplace a sub-record (for example a customer page's transactions tab counts under Account, not Money).
- The target names are the parts in `docs/plan/11` section 4 and the boundaries in `docs/plan/10`.

## The pattern behind the features (measured)

- 577 of the 1,408 routable methods (41%) are the same handful of record actions repeated for each record type: list, count, view, add, edit, delete, copy, options, export, history.
- 8 controllers (78 methods) are one idea, labels: `Item_category`, `Offer_category`, `Discount_category`, `Merchant_category`, `Report_category`, `Campaign_category`, `Analytics_category`, `Tag`.
- 7 controllers (112 methods) are one idea, a named rule set a merchant edits: `Bin_profile`, `Promotional_profile`, `Return_profile`, `Reward_profile`, `Shipping_profile`, `Tax_profile`, `Upsell_profile`.
- 77 revision tables, per-record history methods and three log screens are one idea, the logbook.

So the rebuild needs a small number of business concepts plus four shared mechanisms (record actions, labels, rules as data, the logbook) built once.

## Concepts Vrio Billing keeps

| Concept | The one idea | Old controllers | Methods | Screens | API | Live fields | Columns offered | Target part |
|---|---|---|---|---|---|---|---|---|
| Catalog | What is sold | Item, Item_category, Product, Image, Tag, Tax_profile | 127 | 67 | 19 | 281 | 138 | Catalog |
| Offer | The blueprint of what happens after purchase | Offer, Offer_category, Upsell_profile, Reward_profile, Return_profile, Cancel_type, Skip_type | 121 | 63 | 18 | 403 | 128 | Catalog (Offer) |
| Adjustments | Changes to a price: discounts, quantity breaks, promotions | Discount, Discount_category, Quantity_discount, Promotional_profile | 64 | 34 | 12 | 96 | 64 | Catalog (adjustment rules) |
| Quote and checkout | A priced, validated basket that can be charged | Cart, Util, Store | 49 | 7 | 12 | 80 | 43 | Binding quotes and checkout API |
| Account | Who buys, how they pay, how they sign in to self-service | Customer, Customer_account, Profile, Payment, Marketing_list | 75 | 29 | 31 | 470 | 280 | Accounts |
| Agreement | The deal: one-time order or subscription, its state and next date | Order, Order_offer, Order_revision, Order_reward, Vx | 81 | 25 | 43 | 575 | 207 | Agreements |
| Money | What is owed and paid: charges, refunds, chargebacks, balances, gift cards | Transaction, Sale, Charge, Line_item, Chargeback, Customer_balance, Gift_card, Processing | 73 | 24 | 33 | 700 | 452 | Money |
| Payment attempts and routing | Request, eligibility, route, response, retry until it ends | Route, Route_log, Merchant, Merchant_group, Merchant_category, Bin_profile, Ruleset, Dunning, Order_offer_cycle | 109 | 54 | 13 | 250 | 131 | Payments |
| Fulfillment release | When something may ship, announced as an event | Shipment, Shipment_item, Shipping_profile, Shipping_reship_type, Fulfillment_router | 75 | 30 | 24 | 259 | 108 | Fulfillment release |
| Notices | What the customer must be told, and when | Responder, Partial_responder | 35 | 18 | 2 | 68 | 41 | Notices |
| Events and webhooks | Everything that happened, delivered out; events received in | Push_event, Push_event_log, Webhook, Webhookbatch, Post | 34 | 4 | 1 | 55 | 27 | Events and webhooks |
| Insights | Lists, filters, columns, exports, reports, dashboards | Report, Report_category, Dashboard, Widget, Counter, Cohort, Metric, Analytics, Analytics_category, Schedule, Timeframe, Load, Export, Search | 127 | 57 | 8 | 322 | 130 | Insights, operational search |
| Timers and jobs | Do this at a time, or when that happens | Batch, Batch_php8, Fpbatch, Appprocess, Cron_activity, Trigger | 64 | 2 | 0 | 15 | 8 | Engine: keeps time |
| Logbook | A permanent record of what happened and who did it | Apilog (plus every revision table and history method) | 3 | 2 | 0 | 27 | 19 | Engine: remembers |
| Bulk change and import | Change many records at once; bring in history without side effects | Bulk_update, Importdata, Uploader | 39 | 14 | 5 | 19 | 11 | Engine: quiet import, approvals |
| Staff alerts and tasks | Tell staff something needs attention | Alert, Alert_event, Announcement, Task, Launchpad, Notify | 31 | 14 | 0 | 83 | 44 | See decision 3 |
| Configuration and API surface | Settings and the public API entry points | Settings, Api | 11 | 1 | 0 | 1 | 0 | Configuration API, public API |
| Sales channel | The context a checkout runs in: its settings, and the flow that holds its decisions | billing half of Campaign (57 of the 107 main-form settings) | see Campaign below | | | | | New concept (decisions 2026-12-03) |

## Moved to another product or dropped

| Disposition | Old controllers | Methods | Screens | API | Live fields | Columns offered | Reason (doc 10 unless stated) |
|---|---|---|---|---|---|---|---|
| Split | Campaign, Campaign_category | 107 | 49 | 19 | 461 | 158 | Billing settings → Sales channel; attribution → ScriptGate; storefront (pages, menus, templates, collections, redirects, reviews, themes, custom code) → **drop**, Webdra replaces the storefront and nothing is carried |
| Move: ScriptGate | Tracker, Visit, Pixel, Marketing_action | 13 | 7 | 0 | 55 | 29 | Attribution and ad networks; Vrio carries attribution keys |
| Move: rETL | Connection, Connection_push_data, Gorgias_app, Marketing_automation | 61 | 22 | 2 | 1,708 | 394 | Non-PCI third-party integrations; Vrio offers events out and API in. A quarter of all live field definitions are connector settings |
| Move: Workspace | Auth, User, Group, Team, Company, Customization, Wellknown | 62 | 24 | 4 | 235 | 93 | Sign-in, users, permissions, organizations, look |
| Move: Vrio Vault | Gateway, Test_cards | 13 | 7 | 5 | 351 | 12 | Gateways and card data are the vault's; most fields are gateway credential settings |
| Decide | Shopify_app, Shopify_app_main, Shopify_shop | 20 | 10 | 1 | 162 | 121 | Decision 1 |
| Drop: platform plumbing | Err, Health, Migrate, Worm | 8 | 0 | 0 | 0 | 0 | Error pages, health check, migration runner: replaced by the new platform's own |
| Drop: tenant-specific one-offs | Legacy | 6 | 2 | 0 | 0 | 0 | Upload screens written for two named tenants (`healthyhabits`, `tungstenrev`); the import mechanism covers the need |

Totals: 118 controllers, 1,408 methods, 566 screens, 252 API methods, 6,676 of 6,733 live field definitions attached.

## Decisions needed from JB

Still open after the 2026-12-03 discussion; also open: fixed backbone or free canvas for the flow builder, and the name "sales channel".

1. **Shopify app channel.** The old CRM runs as a Shopify app (subscriptions for Shopify stores; 20 methods, 162 fields). Options: keep as a sales channel adapter on Vrio's API; move to rETL as a connector; drop. Proposed: a sales channel adapter built on the public API, after Phase 0, because it is a source of agreements rather than a third-party sync.
2. **Abandoned-order reminders (`Partial_responder`).** These fire before any agreement exists. Options: Webdra (it owns the basket); Notices in Vrio. Proposed: Webdra, with Vrio emitting a quote-expired event.
3. **Staff alerts, tasks and announcements.** Notifications to merchant staff, not customers. Options: Workspace (shared by every product); Vrio. Proposed: Workspace, with Vrio publishing the events that raise them.
4. **Fulfillment router.** Rules that pick which warehouse or 3PL ships. Options: Vrio's release policy carries the choice; rETL decides. Proposed: Vrio decides when to release and may carry a merchant-chosen destination; rETL delivers it.
5. **Shopper sign-in (`Customer_account`: password, two-factor, magic link, OAuth).** Doc 11 puts shopper access under Accounts. Options: Vrio runs shopper sign-in; Workspace's identity service runs it for Vrio. Proposed: Workspace's identity service authenticates; Vrio Accounts holds what the shopper may see and do.

## Next

After JB's review: fix the concept list and decisions, record them in `docs/decisions.md` with rejected options, then build the ledger and coverage checker (step 3) with these concepts as its vocabulary.
