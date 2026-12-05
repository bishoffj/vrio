# Parity matrix: the catalogue beyond the offer (on paper)

**Status:** batches 1 (items, products and options) and 2 (discounts and promotions) drafted 2026-12-05.
**Old system read at:** `sublytics` `0a3a5a6db`. Every old result is re-read from code.
**New design compared:** doc 05 (catalogue and commercial model), doc 14 (offers), `docs/requirements/offers-and-billing.md`.
**Row shape:** as `offers-and-billing.md`; rows are `PAR-CAT-NNN`. In Covers lines a field is written after its form's function name.

## Coverage

**Denominator (decided by Claude 2026-12-05; `docs/decisions.md`):** the live form fields of 50 catalogue forms, 604 fields counted per form, plus four type values (discount applied at offer or cart level; quantity discount as percentage or flat rate).

| Batch | Forms | Fields |
|---|---|---|
| 1. Items, products and options | 23 | 244 |
| 2. Discounts, codes, quantity discounts and promotions | 7 | 80 |
| 3. Upsell, reward, tax and shipping profiles | 12 | 107 |
| 4. Offer setup screens and date rules not counted in offers | 8 | 173 |

**Not here:** the offer, offer edit and offer cycle forms (offers and billing); campaign forms (storefront and campaign settings); analytics and report categories (reporting); connection item mappings (integrations).

**Tools:** `tools/parity_matrix_csv.py catalogue`, then `tools/parity_coverage_catalogue.py`. Guards proved: a field not on its form stops it (caught a real slip in batch 1, `item offers`); a type mapped to a missing row stops it; a form dropped from the denominator stops it (mutants in a scratch copy).

**At batch 1 (2026-12-05):** fields 244 of 604; types 0 of 4.
**At batch 2 (2026-12-05):** fields 324 of 604; types 4 of 4.

## Batch 1: items, products and options

Screens and API methods in `controllers/Item.php` and `Product.php`.

| ID | Scenario | Verdict | Confidence |
|---|---|---|---|
| PAR-CAT-001 | What an item is | match | read from the field definitions |
| PAR-CAT-002 | Stock: the count, the out-of-stock block and when stock goes down | design gap | read from code |
| PAR-CAT-003 | Options and variations with their own SKU, price, stock, cost and weight | match | read from code (PAR-OFF-022) |
| PAR-CAT-004 | Cost history | intended change | read from the field definitions |
| PAR-CAT-005 | Store-front content on an item | intended change | read from the field definitions |
| PAR-CAT-006 | Products: a bundle of items | match | read from the field definitions (PAR-OFF-060) |
| PAR-CAT-007 | Swap choices on an item | match | read from code (PAR-OFF-053) |
| PAR-CAT-008 | Monthly linked items | intended change | read from code; to confirm (any reader) |
| PAR-CAT-009 | Item routing and fulfilment mappings on an item | match | read from the field definitions (PAR-OFF-064) |
| PAR-CAT-010 | Creating an item with its offers in one step | match | read from the field definitions |
| PAR-CAT-011 | Which offers and campaigns an item is in | match | read from the field definitions |
| PAR-CAT-012 | Images and tags | intended change | read from the field definitions |

### PAR-CAT-001 What an item is
- **Given** an item. **When** it is sold. **Then** it carries its name, SKU, UPC, price, list price (MSRP), cost, weight, whether it ships, a tax code for the tax service, whether it is active, a default offer and notes; revisions link to the original.
- **New:** catalogue item with prices as scoped rows (doc 05; data rules M1 to M7).
- **Verdict:** match.
- **Covers:** item item_id, original_item_id, item_name, item_price, item_msrp, item_cost, item_sku, item_upc, item_weight, item_shippable, item_tax_code, item_active, default_offer_id, item_notes, created_by, modified_by, date_created, date_modified, computed; item_edit item_id, item_name, default_offer_id, item_upc, item_sku, item_cost, item_shippable, item_weight, item_tax_code, item_active, item_notes, computed.

### PAR-CAT-002 Stock: the count, the out-of-stock block and when stock goes down
- **Given** an item with a stock count and "block when out of stock". **When** orders and renewals run. **Then** ?
- **Old:** a new order is refused when the quantity asked, added up across the order's lines in that request, would take the item or variation below zero and the block is on (`offer_item_out_of_stock`, `MY_Form_validation` 2161 to 2215); nothing is reserved, so two checkouts at once can both pass. Stock goes down when a charge is approved, not for test orders (`_process_result` 5248 to 5251, `update_transaction_item_quantity` 13753), and when staff add items to a shipment by hand (`_shipment_item` with update, 7787 to 7818). Renewals are never checked against stock, so they can take it below zero with the block on.
- **New:** not stated.
- **Verdict:** design gap. **Fix:** stock is reserved when an order or renewal is confirmed and released if it fails; the block states whether it applies to renewals (hold the renewal, or charge and back-order); prepaid and bundle quantities count per shipped unit; stock changes are recorded with their cause.
- **Covers:** item item_quantity, out_of_stock_block; item_edit item_quantity, out_of_stock_block.

### PAR-CAT-003 Options and variations with their own SKU, price, stock, cost and weight
- **Given** an item with options (for example size and colour) and their values. **When** a variation is chosen. **Then** the variation's own key, name, SKU, UPC, price, list price, cost, weight, stock and image apply (variation price in pricing, PAR-OFF-022; stock as PAR-CAT-002).
- **New:** variants in the catalogue (doc 05).
- **Verdict:** match.
- **Covers:** item_option item_option_id, item_id, item_option_name, items_options_values, created_by, modified_by, date_created, date_modified; item_option_value item_option_value_id, item_option_id, item_option_value_name, created_by, modified_by, date_created, date_modified; items_option_variation items_option_variation_id, items_option_variation_key, items_option_variation_name, items_option_variation_quantity, items_option_variation_sku, items_option_variation_price, items_option_variation_msrp, items_option_variation_cost, items_option_variation_weight, items_option_variation_upc, items_option_variation_image, items_option_variation_image_button; items_option_variation_image items_option_variation_id, items_option_variation_image_img, items_option_variation_image_file, items_option_variation_image.

### PAR-CAT-004 Cost history
- **Given** an item or variation whose cost changes. **When** staff record the new cost with an effective date. **Then** each cost is kept with its date and note, for margin reports.
- **New:** reporting (doc 06).
- **Verdict:** intended change: cost history is reporting data keyed to the catalogue.
- **Covers:** item_cost_history item_cost_history_id, item_id, items_option_variation_id, item_cost, effective_date, notes, created_by, modified_by, date_created, date_modified.

### PAR-CAT-005 Store-front content on an item
- **Given** an item. **When** shown in a store. **Then** its description, extra description, ingredients, video, sales page link, slug, image, category and tags are used; perishable and turnaround time feed fulfilment.
- **New:** content belongs to Webdra; the offer may keep store content (decision D18 held); perishable and turnaround are fulfilment attributes.
- **Verdict:** intended change.
- **Covers:** item item_category_id, item_category, item_description, item_image_img, item_image_file, item_image, item_tags, item_turnaround_time, item_additional_description, item_ingredients, item_video, item_sales_page, item_perishable, item_slug; item_edit item_image, item_category_id, item_category, item_description, item_additional_description, item_ingredients, item_video, item_perishable, item_turnaround_time, item_tags; item_category item_category_id, item_category_name, item_category_slug, item_category_description, item_category_image_img, item_category_image_file, item_category_image, item_category_thumbnail_img, item_category_thumbnail_file, item_category_thumbnail, item_category_tags, item_category_notes, created_by, modified_by, date_created, date_modified; item_category_edit item_category_id, item_category_name, item_category_description, item_category_image, item_category_thumbnail, item_category_tags, item_category_notes.

### PAR-CAT-006 Products: a bundle of items
- **Given** a product made of items with quantities, a tax code and an active flag. **When** an offer step sells the product. **Then** the product's items ship in those quantities (product types, PAR-OFF-060).
- **New:** bundles in the catalogue (doc 05).
- **Verdict:** match. Requirement: stock and cost of a bundle come from its items.
- **Covers:** product product_id, product_name, product_items, product_items_quantity, product_tax_code, product_active, product_notes, created_by, modified_by, date_created, date_modified; product_edit product_id, product_name, product_tax_code, product_active, product_notes; product_item product_item_id, product_id, item_id, item_name, quantity, product_item_active, created_by, modified_by, date_created, date_modified.

### PAR-CAT-007 Swap choices on an item
- **Given** an item with swap choices (other items, by type, with name, image and description). **When** a customer or staff swap the item on a subscription. **Then** only those choices are offered (PAR-OFF-053).
- **New:** FR-OFF-034.
- **Verdict:** match.
- **Covers:** item_swap item_swap_id, item_id, swap_item_id, swap_item_name, swap_item_image, swap_item_type_id, swap_item_description, created_by, modified_by, date_created, date_modified.

### PAR-CAT-008 Monthly linked items
- **Given** an item linked to another item for a given month (one link per month, `item_link_date_exists`, `MY_Form_validation` 1392 to 1412). **When** that month comes. **Then** no billing or shipping code reads the link; the list is shown only on hosts `local`, `shakerspoon`, `demo`, `demo2` and `staging` (`Item.php` 525, 660). *To confirm:* whether a storefront, export or fulfilment connection reads it.
- **New:** "this month's item" is a fulfilment or build-a-box rule (competitor addition, offers requirements).
- **Verdict:** intended change: if a merchant relies on it, it becomes a stated fulfilment rule; otherwise not migrated.
- **Covers:** item_link item_link_id, item_id, link_item_id, link_item_name, item_link_date, created_by, modified_by, date_created, date_modified.

### PAR-CAT-009 Item routing and fulfilment mappings on an item
- **Given** an item with a route item and a fulfilment connection mapping. **When** it ships. **Then** the route item decides which item ships on some routes (PAR-OFF-064), and the connection and push-data mapping tell the fulfilment service what to send (integrations).
- **New:** fulfilment release and integrations domains.
- **Verdict:** match.
- **Covers:** item route_item_id, connection_id, connections_push_data_id; item_edit route_item_id, connection_id.

### PAR-CAT-010 Creating an item with its offers in one step
- **Given** the item wizard. **When** staff create an item with prices, stock and shipping, and choose offers or a dedicated offer. **Then** the item and its offers are created together.
- **New:** a quick-setup action (FR-OFF-056).
- **Verdict:** match.
- **Covers:** item_add_wizard wizard_type, item_active, item_id, item_name, item_category_id, item_category, item_tags, item_description, item_image_file, item_image, item_price, item_msrp, item_cost, offers, dedicated_offer, connection_id, item_shippable, item_sku, item_weight, item_upc, item_quantity, out_of_stock_block, item_turnaround_time.

### PAR-CAT-011 Which offers and campaigns an item is in
- **Given** an item. **When** staff view or add its offers and campaigns. **Then** the offers using it (with price, steps, type, gift and default flags) and the campaigns selling it are listed, and offers can be added.
- **New:** catalogue views over offers and sales channels.
- **Verdict:** match.
- **Covers:** item_offer connection_offer_id, offer_id, offer_name, offer_title, offer_code, offer_description, offer_type, offer_type_id, charge_timeframe_name, connection_name, campaigns, offer_cycle_price, initial_offer_cycle_price, offer_cycle_cycles, offer_image, offer_giftable, offer_gift_responder_type, offer_gift_responder_type_id, offer_default, offer_dynamic; item_offers_add item_id, items_offers; item_campaign campaign_item_id, item_id, campaign_id, offer_id; item_campaign_offer offer_id, offer_name, offer_cycle_cycles, offer_cycle_price, campaigns.

### PAR-CAT-012 Images and tags
- **Given** images and tags. **When** staff manage them. **Then** images are stored by URL and attached to records; tags have a name, slug, type, image and a hide flag, and can be replaced in bulk by slug.
- **New:** content (Webdra) and labels (doc 05).
- **Verdict:** intended change.
- **Covers:** image image_id, image_url; image_edit image_object, image_object_id, images, image; tag tag_id, tag_name, tag_slug, tag_type, tag_hide, tag_image_img, tag_image_file, tag_image, tag_notes; replace_tags tag_slug.

## Batch 2: discounts, codes, quantity discounts and promotions

How discounts are applied to a charge is traced in offers and billing (PAR-OFF-033 to 040, 043); these rows cover the records and their validity rules.

| ID | Scenario | Verdict | Confidence |
|---|---|---|---|
| PAR-CAT-013 | When a discount code is valid | design gap | read from code |
| PAR-CAT-014 | A code's value per charge, and offer-level or cart-level codes | match | read from code (PAR-OFF-036, 037, 043) |
| PAR-CAT-015 | Related codes suggested for other offers | intended change | read from code |
| PAR-CAT-016 | Discount categories | match | read from the field definitions |
| PAR-CAT-017 | Quantity discounts, and restricting quantities to the tiers | design gap | read from code (PAR-OFF-038) |
| PAR-CAT-018 | Promotional profiles | match | read from code (PAR-OFF-034) |

### PAR-CAT-013 When a discount code is valid
- **Given** a discount code. **When** it is entered for an offer. **Then** ?
- **Old:** refused when: the offer is inactive, has no active steps or excludes discounts; the code does not exist for that offer or item (a "global" code works on every offer); it is inactive or past its expiry date and time; it is limited to items and no item is known; its usage limit is reached, counted as lines already ordered with it; or it is "one per customer" and this customer record has used it (`valid_discount_code` 5938 to 6010). The usage count is read, not reserved, so checkouts at the same moment can pass the limit together; "one per customer" goes by customer record only, so the same person under a new record passes.
- **New:** discount codes in the catalogue (doc 05); eligibility (FR-OFF-051 for offers).
- **Verdict:** design gap. **Fix:** a code's uses are counted with a reservation at confirmation; "one per customer" states how a customer is recognised (record, email, card fingerprint, as FR-OFF-052 for offers); every refusal returns a reason code.
- **Covers:** discount discount_id, discount_name, discount_code, discount_description, discount_active, discount_global, discounts_offers, discounts_items, discount_expiration_date, discount_one_per_customer, discount_usage_limit, discount_notes, created_by, modified_by, date_created, date_modified.

### PAR-CAT-014 A code's value per charge, and offer-level or cart-level codes
- **Given** a code with steps per charge number (percentage or flat amount, last step final, each active), applied at offer or cart level, possibly shipping only. **When** charges are priced. **Then** as PAR-OFF-036 (across charges), PAR-OFF-037 (cart-level split, DEF-011) and PAR-OFF-043 (shipping only).
- **New:** FR-OFF-025, FR-OFF-029.
- **Verdict:** match.
- **Covers:** discount discount_type_id, discount_application_type_id, shipping_only; discount_cycle discount_cycle_id, discount_id, discount_cycle_weight, discount_cycle_type_id, discount_cycle_percentage, discount_cycle_flat_rate, discount_cycle_final, discount_cycle_active, created_by, modified_by, date_created, date_modified; types "Discount applied at offer level", "Discount applied at cart level".

### PAR-CAT-015 Related codes suggested for other offers
- **Given** a code with related codes. **When** a storefront asks for related codes for an offer (`Discount::related_discount` 1639). **Then** the related codes valid on that offer are returned, for cross-sell.
- **New:** a storefront feature (Webdra), reading the catalogue.
- **Verdict:** intended change.
- **Covers:** discount discounts_related_discounts.

### PAR-CAT-016 Discount categories
- **Given** discount categories. **When** staff file codes under them. **Then** codes are grouped for lists and reports.
- **New:** labels on catalogue records.
- **Verdict:** match.
- **Covers:** discount discount_category_id, discount_category; discount_category discount_category_id, discount_category_name, discount_category_notes, created_by, modified_by, date_created, date_modified; discount_category_edit discount_category_id, discount_category_name, discount_category_notes.

### PAR-CAT-017 Quantity discounts, and restricting quantities to the tiers
- **Given** a quantity discount profile with tiers (percentage or flat per quantity) and "restrict quantities to the tiers". **When** a customer buys a quantity outside the tiers. **Then** the discount follows PAR-OFF-038; the restriction is applied only by the hosted cart and the Builder.io connection (`CartUtil.php` 2737; `Options.php` 2669; `Builderio.php` 1051), not by the order API, which accepts any quantity (DEF-064).
- **New:** FR-OFF-026.
- **Verdict:** design gap: every policy shown is enforced by the API (as DEF-043).
- **Covers:** quantity_discount quantity_discount_id, quantity_discount_name, quantity_discount_description, quantity_discount_restrict, quantity_discount_active, quantity_discount_notes, created_by, modified_by, date_created, date_modified; quantity_discount_cycle quantity_discount_cycle_id, quantity_discount_id, quantity_discount_cycle_weight, quantity_discount_cycle_type_id, quantity_discount_cycle_percentage, quantity_discount_cycle_flat_rate, quantity_discount_cycle_name, quantity_discount_cycle_active, created_by, modified_by, date_created, date_modified; types "Quantity discount: percentage", "Quantity discount: flat rate"; DEF-064.

### PAR-CAT-018 Promotional profiles
- **Given** a promotional profile (percentage or amount, start and end dates, offers, active). **When** an offer in it is priced between the dates. **Then** the promotional amount comes off automatically (`Promotional_profile_m::promotional_profile_load_active` 73 onward; `Sublyticsbilling.php` 7745 to 7765), before other discounts and without checking the price floor (PAR-OFF-034).
- **New:** FR-OFF-023, FR-OFF-024.
- **Verdict:** match.
- **Covers:** promotional_profile promotional_profile_id, promotional_profile_name, promotional_profile_description, promotional_profile_value_type_id, promotional_profile_value, promotional_profile_start, promotional_profile_end, promotional_profiles_offers, promotional_profile_active, promotional_profile_notes, created_by, modified_by, date_created, date_modified.
