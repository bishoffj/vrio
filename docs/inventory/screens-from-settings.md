# First-level screen map (from the admin's menu and Settings page)

Captured 2026-12-03 from `preview.vrio.app`, signed in as JB. Links read from the page, not typed. This is the starting list for the walkthrough, not the complete list: controllers with no link here (for example `Marketing_automation`, `Reward_profile`, `Chargeback`, `Customer_account`, `Shopify_app`, `Gorgias_app`, `Launchpad`, `Store`, `Sale`, `Pixel`, `Task`) are found from the code.

## Main menu

| Screen | Address |
|---|---|
| Dashboards: Default, KPI, Standard Dash | `/load/dashboard/8`, `/load/dashboard/9`, `/load/dashboard/10` |
| Analytics | `/analytics` |
| Customer search | `/customer` |
| Place order | `/order/place` |
| Merchants, Campaigns, Offers, Items | `/merchant`, `/campaign`, `/offer`, `/item` |
| Alert events | `/alert_event/` |
| Exports | `/export` |
| Settings | `/settings` |

## Settings, Configuration tab

| Section | Screens |
|---|---|
| Sales channel configuration | Items `/item`, Item Bundles `/item_bundle`, Offers `/offer`, Campaigns `/campaign`, Upsell Profiles `/upsell_profile` |
| Payment configuration | Merchants `/merchant`, Gateways `/gateway`, Gift Cards `/gift_card`, Test Cards `/test_cards` |
| Payment workflows | Payment Routers `/route`, Merchant Groups `/merchant_group`, Tax Profiles `/tax_profile`, Bin Profiles `/bin_profile`, Dunning Profiles `/dunning` |
| Shipment workflows | Shipping Profiles `/shipping_profile`, Fulfillment Routers `/fulfillment_router`, Return Profiles `/return_profile` |
| Communication | Responders `/responder`, Partial Responders `/partial_responder` |
| Promotions | Discount Codes `/discount`, Promotional Profiles `/promotional_profile`, Quantity Discounts `/quantity_discount` |
| Reporting labels | Tags `/tag`, Item, Offer, Discount, Report, Campaign and Merchant Categories (`/item_category`, `/offer_category`, `/discount_category`, `/report_category`, `/campaign_category`, `/merchant_category`), Cancel Types `/cancel_type`, Order Tracking Names (no link found), Shipment Skip Types `/skip_type`, Shipment Reship Types `/shipping_reship_type` |
| Connections | View all `/connection`, Add new `/connection/showall` |

## Settings, Permissions tab

Users `/user`, Groups `/group`

## Settings, Customization tab

Alerts `/alert`, Schedules `/schedule`, Reports `/report`, Rulesets `/ruleset`, Timeframes `/timeframe`, Dashboards `/dashboard`, Widgets `/widget`, Counters `/counter`, Cohorts `/cohort`

## Settings, Search tab

Orders `/order`, Transactions `/charge`, Order Offers `/order_offer`, Shipments `/shipment`, Shipment Items `/shipment_item`, Order Revisions `/order_revision`, Carts `/cart`, Customer Balance `/customer_balance`, Pending Refunds `/charge?transaction_type=2&transaction_status=3`, Rewards `/order_reward`, API Logs `/apilog`, Payment Route Logs `/route_log`, Blocked Values `/block_rule`
