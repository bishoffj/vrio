# Build-a-box: how three Shopify subscription apps do it

**Date:** 2026-12-08. **For:** doc 18 §3.6 (JB: needed, Phase 2; research two or three Shopify box apps before the requirement). **Method and limits:** the vendors' own help centres and blogs, read 2026-12-08 (sources at the end); vendors' claims, not tested behaviour. Where a page did not say, this note says "not stated".

## 1. What each app offers

| | Recharge (Bundles) | Skio (Build-a-Box) | Appstle (Build-a-Box) |
|---|---|---|---|
| Box kinds | Preset (merchant picks, same for all); customizable at a fixed price; customizable priced by contents | Static: preset or customizable, fixed price per size; Dynamic: priced by contents, discount tiers by quantity or by amount; Sectioned: several dynamic boxes as sections of one subscription | Fixed price (parent product, customer picks from a range); dynamic price (sum of items, tiered discounts) |
| Rules | Eligible products by collection; min, optional max, optional max per product; several versions (sizes or tiers), each with its own price, rules and products | Eligible products or categories; sizes each with quantity and price; min and max quantity or value; sections each to be filled | Min and max product count; minimum order amount; discount percentage by count |
| Customer changes | Edit contents for upcoming orders in the portal, within the rules | Customizable and dynamic: edit before each shipment, within the rules; preset: cannot edit, can remove the box | Edit in the portal (details not stated) |
| No choice made | Merchant chooses: send a default selection (recommended), or send nothing, in which case the customer may still be charged tax and shipping | Selection repeats (static); not stated for dynamic | Not stated |
| Out of stock | Filter the pool to in-stock items; customer prompted to update; merchant bulk-swaps or bulk-deletes an item across subscriptions (up to 25,000 swaps per update) | Dynamic box syncs inventory through Shopify (vendor claim); static: not stated | Not stated |
| On the order | Contents as separate order lines (fixed price); contents added automatically and not edited afterwards (dynamic) | Parent line at the full box price, one child line per product at $0 | Not stated |
| Changing a live box | Preset: change applies to all future renewals; customizable: edits need a swap to a modified bundle | Boxes with active subscribers are locked; duplicate to change; a price change asks "all subscriptions or new only" and notifies existing subscribers | Not stated |
| Staff | Edit a subscriber's contents; bulk swap by CSV | View and edit a subscriber's box; add one-time items beside the box | API to create boxes |

## 2. What this means for Vrio Billing

1. **Four shapes cover the market:** preset (already Vrio's fixed bundle, FR-CAT-001), choose-N at a fixed price, priced by contents with tiered discounts, and sectioned (each section its own pool and limits). All four are rules on one box definition, not four features.
2. **"No choice made" must never charge for an empty box.** Recharge's "send nothing" can still charge tax and shipping (principle 2: correctness is not a setting). The safe defaults are the previous selection, or the merchant's default selection for the first cycle.
3. **Item lines at $0 break returns.** Skio's parent line at full price with $0 children means a returned item has no price to refund. Vrio's delivery-to-payment chain (FR-FND-005) needs each chosen item as an invoice line carrying its share of the box price; for a fixed-price box the price is allocated across the items by a stated rule (largest remainder, money contract addition 2). This is where Vrio can be ahead.
4. **Changing a live box is versioning.** Skio locks a box and makes the merchant duplicate it; Recharge pushes preset changes to every renewal. Vrio's principle 4 already answers it: a change is a new version; subscribers stay on theirs unless moved, with notice (FR-OFF-054).
5. **Out of stock is per item, then the box is re-checked.** The item's out-of-stock policy (FR-CAT-015, now with "substitute") applies to each chosen item; the box must still meet its rules afterwards, or the customer is asked to choose before the charge. Merchant-wide swaps of one item for another are a bulk staff action with notice (Recharge's bulk swap, done in Vrio through the API).
6. **A cut-off.** All three let customers edit "before the next order"; none of the pages read states a cut-off. A change must stop being accepted some stated time before the charge so the charge, stock and shipment agree.

## Sources

- Recharge: https://support.getrecharge.com/hc/en-us/articles/24243857137687-How-to-create-a-fixed-price-customizable-bundle, https://support.getrecharge.com/hc/en-us/articles/11808240171287-Dynamically-priced-customizable-bundles, https://support.getrecharge.com/hc/en-us/articles/6976348401559-Getting-started-with-Bundles, https://support.getrecharge.com/hc/en-us/articles/7899622621591-Manage-customer-bundle-contents-with-bulk-swaps, https://support.getrecharge.com/hc/en-us/articles/6978928485911-Managing-existing-Bundles-in-Recharge
- Skio: https://help.skio.com/docs/static-build-a-box-setup-guide, https://help.skio.com/docs/is-skio-compatible-with-shopify-bundles, https://help.skio.com/hc/en-us/articles/17739784884635, https://help.skio.com/docs/understanding-build-a-box, https://help.skio.com/docs/features.md
- Appstle: https://intercom.help/appstle/en/articles/9709575-build-a-box-types, https://apps.shopify.com/subscriptions-by-appstle, https://developers.appstle.com/subscription-admin-api/build-a-box-&-bundles/create-a-new-build-a-box-subscription-bundle
