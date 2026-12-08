# Parity matrix: the catalogue beyond the offer (on paper)

**Status:** batches 1 to 4 drafted 2026-12-05; coverage complete (computed). 30 scenarios: 18 match, 6 intended change, 6 design gaps; 3 marked "to confirm" (PAR-CAT-030 added from the cross-checks). Verdicts not yet walked; decisions held until the whole review is done.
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
**At batch 3 (2026-12-05):** fields 431 of 604; types 4 of 4.
**At batch 4 (2026-12-05), complete:** fields 604 of 604; types 4 of 4.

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
| PAR-CAT-008 | Monthly linked items | intended change | confirmed on a running copy (2026-12-08): shipment item lists and exports show the month's item; to confirm (which outside connections read them) |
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
- **Given** an item linked to another item for a given month (one link per month, `item_link_date_exists`, `MY_Form_validation` 1392 to 1412). **When** that month comes. **Then** billing and shipment creation do not read the link, but the shipment item list and its export (`shipment_item/index`, an API method; export path `/shipment_item/`, `Batch.php` 3651) show the linked item's name, description, additional description and image in place of the bought item's (`Fields::shipment_item` 60646 to 60698; `Shipment_item_search_m` 169 to 172, by the month of the shipment's scheduled date), while the SKU and the shipment row keep the bought item: DEF-087. The link list is shown only on hosts `local`, `shakerspoon`, `demo`, `demo2` and `staging` (`Item.php` 525, 660). *To confirm:* which outside connections read the list or export. (Corrected 2026-12-08: this row first said nothing reads the link.)
- **New:** "this month's item" is a fulfilment or build-a-box rule (competitor addition, offers requirements).
- **Verdict:** intended change: if a merchant relies on it, it becomes a stated fulfilment rule; otherwise not migrated.
- **Run 2026-12-08** (`par_cat_008.py`): with no link the shipment item list showed item 1 "QA Shippable"; with item 1 linked to item 2 for the shipment's month it showed "QA Not Shippable" and its description, with SKU `qa_shippable_item`; `shipments_items` still held item 1. Row corrected; DEF-087 new.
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

## Batch 3: upsell, reward, tax and shipping profiles

| ID | Scenario | Verdict | Confidence |
|---|---|---|---|
| PAR-CAT-019 | Upsell profiles | match | read from code (PAR-OFF-078) |
| PAR-CAT-020 | Referral programmes: links, the referred customer's discount, tiers and rewards | design gap | confirmed on a running copy (2026-12-08): renewals add nothing; refunds and chargebacks keep the action |
| PAR-CAT-021 | Reward claims and the actions behind them | match | read from the field definitions |
| PAR-CAT-022 | Tax profiles: a rate per country and state | intended change | read from code (PAR-PAY-038) |
| PAR-CAT-023 | Shipping profiles: price or weight tiers, countries, carrier | design gap | read from code (PAR-OFF-041, 042) |

### PAR-CAT-019 Upsell profiles
- **Given** an upsell profile: an ordered list of upsell offers, each active or not. **When** an offer using it is sold. **Then** its upsells are offered in that order (PAR-OFF-078); the screen shows the upsells placed with an order.
- **New:** FR-OFF-050.
- **Verdict:** match.
- **Covers:** upsell place_order_upsells; upsell_profile upsell_profile_id, upsell_profile_name, upsell_profile_description, upsell_profile_active, upsell_profile_notes, created_by, modified_by, date_created, date_modified; upsell_profile_cycle upsell_profile_cycle_id, upsell_profile_id, upsell_profile_cycle_weight, upsell_offer_id, upsell_profile_cycle_active, created_by, modified_by, date_created, date_modified.

### PAR-CAT-020 Referral programmes: links, the referred customer's discount, tiers and rewards
- **Given** a referral reward profile (type "referral link") with a URL, offers and items it applies to, a discount for the referred customer, tiers with thresholds, notices, and "one per customer". **When** a referred customer buys and the referrer reaches a threshold. **Then** ?
- **Old:** a referred checkout with the referrer's token gets the profile's discount (`RewardUtil::check_order_reward_profile_discount` 135, `apply_reward_profile_discount` 189). After every approved sale or capture on the order (`process` 4704 to 4710), `apply_order_reward_profile` (202 onward) records an action for the referrer when the token belongs to another customer, the referred customer has no other order with that token, and the order holds a qualifying offer and item; the referrer gets a progress notice. When the referrer's unclaimed actions reach the next tier's threshold, a claim is created (`check_reward_claim`); claiming gives the tier's reward: a free order of an offer, item or variation, a discount code, or a free shipment (`claim_reward` 522 onward). After the last tier the programme starts again unless "one per customer". Staff can send a referral invitation by email (`send_referral` 684). *To confirm:* whether renewals add actions, and whether a refunded or charged-back referred order removes one.
- **New:** rewards to balance are in offers (FR-OFF-047); referral programmes are not mentioned in docs 04, 05 or 10.
- **Verdict:** design gap: where referral programmes live (Vrio Billing, Webdra or rETL) is not decided. If in Billing: an action is earned once per referred customer's first approved order, reversed on refund or chargeback within a stated window, and every reward is a ledger entry or an order with a reason.
- **Run 2026-12-08** (`par_cat_020.py`): the referred customer's first order added one action for the referrer, the referrer's own order with their token none; the referred subscription's renewal (approved) added none; a second order by the same customer with the token added none; a full refund of the first charge and a full chargeback of another referred customer's order each left the action in place. As read: an action is earned once per referred order and never reversed (the design reverses it within a stated window, FR-CAT-008).
- **Covers:** reward_profile reward_profile_id, reward_profile_name, reward_profile_type_id, reward_profile_url, reward_profile_responder_id, reward_profile_progress_responder_id, reward_profile_discount_id, reward_profiles_offers, reward_profiles_items, reward_profile_one_per_customer, reward_profile_active, reward_profile_notes, created_by, modified_by, date_created, date_modified; reward_profile_cycle reward_profile_cycle_id, reward_profile_id, reward_profile_cycle_threshold, reward_profile_cycle_type_id, reward_profile_cycle_responder_id, reward_offer_id, item_id, items_option_variation_id, reward_discount_id, reward_profile_cycle_active, created_by, modified_by, date_created, date_modified; reward_profile_referral campaign_id, reward_profile_customer_token_id, name, email.

### PAR-CAT-021 Reward claims and the actions behind them
- **Given** a referrer. **When** actions and claims build up. **Then** each action (who, email, type, status, completion, claim it went to) and each claim (subscription, reward type, claimed or not, when) is listed.
- **New:** records of the programme, wherever it lives (PAR-CAT-020).
- **Verdict:** match.
- **Covers:** reward_profile_action reward_profile_action_id, date_created, reward_profile_action_name, reward_profile_action_email, reward_profile_action_type, reward_profile_action_status, date_complete, reward_profile_claim_id; reward_profile_claim reward_profile_claim_id, order_offer_id, reward_profile_cycle_type_id, reward_profile_cycle_type_name, date_created, claimed, date_claimed.

### PAR-CAT-022 Tax profiles: a rate per country and state
- **Given** a campaign with a tax profile listing rates by country and state. **When** tax is worked out. **Then** the rate for the shipping state is used, but only after a caller-supplied amount, an outside tax connection and a merchant account rate (`calculate_tax` 12337 to 12395; PAR-ORD-007, PAR-PAY-038).
- **New:** tax is part of the price calculation, by what is sold, to whom and where (FR-PAY-024).
- **Verdict:** intended change: rates by region stay as data; precedence becomes: tax service, else rate tables; never the merchant account.
- **Covers:** tax_profile tax_profile_id, tax_profile_name, tax_profile_active, tax_profile_notes, created_by, modified_by, date_created, date_modified; tax_profile_record tax_profile_record_id, tax_profile_id, country_code, state_code, tax_rate, created_by, modified_by, date_created, date_modified.

### PAR-CAT-023 Shipping profiles: price or weight tiers, countries, carrier
- **Given** a shipping profile with a carrier, code, countries, an optional fulfilment connection, and tiers by order total or by weight (minimum, range, price). **When** shipping is priced. **Then** ?
- **Old:** an outside connection on the profile, or a branch written for the tenant `shakerspoon.sublytics`, can price it first (`calculate_custom_shipping` 6494 onward, tenant branch at 6692; DEF-058); otherwise the price tier for the order total and the weight tier for the order weight (ounces divided by 16) are looked up, and the price tier wins if both match (`calculate_shipping` 6771 to 6830). A caller may post `order_shipping`, which replaces the tier's price. If no tier matches, shipping is 0.00 with "No Range Found" (6817 to 6822), so an order outside the configured ranges ships free (DEF-065). Renewals use PAR-OFF-041, 042.
- **New:** one shipping-rate table (FR-OFF-030).
- **Verdict:** design gap: no tier is an error, not free shipping; a caller-supplied shipping price needs the same permission as supplied tax (PAR-ORD-007).
- **Covers:** shipping_profile shipping_profile_id, shipping_profile_name, shipping_profile_code, carrier_id, connection_id, shipping_profile_countries, shipping_profile_active, shipping_profile_notes, created_by, modified_by, date_created, date_modified; shipping_profile_config shipping_profile_config_id, shipping_profile_id, shipping_profile_config_type_id, shipping_profile_config_min, shipping_profile_config_range, shipping_profile_config_price, created_by, modified_by, date_created, date_modified; DEF-058, DEF-065.

## Batch 4: offer setup screens and date rules

The offer, offer edit and offer cycle forms are counted in offers and billing; these are the other screens that set the same things, and the date-rule records the steps point to.

| ID | Scenario | Verdict | Confidence |
|---|---|---|---|
| PAR-CAT-024 | Creating an offer with the wizard | match | read from the field definitions (PAR-OFF-089) |
| PAR-CAT-025 | Item-specific and variation prices on an offer | match | read from the field definitions (PAR-OFF-031, 032) |
| PAR-CAT-026 | The offers a subscription may be swapped to | match | read from the field definitions (PAR-OFF-052) |
| PAR-CAT-027 | Upsell settings and store content on an offer | match | read from the field definitions (PAR-OFF-078, 079) |
| PAR-CAT-028 | Offer categories | match | read from the field definitions |
| PAR-CAT-029 | Date rules: named rules for charge, shipping and reporting dates | match | read from code (PAR-OFF-017 to 026, 082) |
| PAR-CAT-030 | Deleting items and item categories | design gap | confirmed on a running copy (2026-12-08): a waiting renewal still charges and ships a line with no item; the delete cascades |

### PAR-CAT-024 Creating an offer with the wizard
- **Given** the offer wizard (one-time, quick recurring or advanced setup). **When** staff create an offer. **Then** the same settings as the offer and step forms are set in one pass (product type, item, price, frequency, shipping, cutoffs, prepaid shipments, rewards, gift card amount, notices, dunning, return profile, gifting, one per customer or card, pause, skip, frequency change, upsells, price floor, trigger, postbacks), with a 12-month preview; each setting behaves as its offers and billing row (quick setup PAR-OFF-089).
- **New:** quick setup and the preview (FR-OFF-056; the merchant simulation).
- **Verdict:** match.
- **Covers:** offer_add_wizard wizard_type, offer_active, offer_cycle_product_type_id, product_id, item_id, offer_cycle_reward_type_id, offer_cycle_reward_flat_rate, offer_cycle_reward_percentage, offer_cycle_reward_expiration, offer_cycle_gift_card_total, offer_cycle_gift_card_expiration, offer_name, offer_title, offer_description, connection_id, offer_code, offer_image_file, offer_image, offer_type_id, one_time_offer_price, recurring_quick_setup, recurring_offer_price, charge_timeframe_id, timeframe_frequency, charge_ship_cutoff, shipping_cutoff_timeframe_next, offer_cycle_multiple_shipments, offer_cycle_multiple_shipments_count, shipping_timeframe_id, fulfillment_delay, preview_offer_result, recurring_advanced_setup, advanced_offer, campaign_id, offer_terms, dunning_id, responder_id, refund_responder_id, void_responder_id, cancel_responder_id, reactivate_responder_id, pause_responder_id, unpause_responder_id, expired_responder_id, expired_reminder_responder_id, shipped_responder_id, rma_responder_id, return_responder_id, decline_responder_id, offer_cycle_shipping_price, return_profile_id, offer_giftable, gift_responder_id, offer_one_per_customer, offer_one_per_customer_period, offer_one_per_card, offer_global, offer_cycle_skippable, offer_pause, offer_add_shipment, offer_frequency_editable, offers_timeframes, quantity_discount_id, offer_cycle_price_minimum, offer_cycle_trigger_type_id, transaction_postback_url, offer_cancel_postback_url, offer_reactivate_postback_url, offer_upsell, offer_upsell_global, offer_upsell_quantity_discount_id, offer_upsell_title, offer_upsell_description, offer_upsell_image_file, offer_upsell_image, upsell_profile_id, offers_upsells, post_upsell_profile_id, offers_post_upsells, recurring_upsell_profile_id, offers_recurring_upsells.

### PAR-CAT-025 Item-specific and variation prices on an offer
- **Given** an offer selling several items, each with its own price, and variations with their own prices on that offer. **When** an item or variation is chosen. **Then** the offer's price for it applies (PAR-OFF-031, 032); the item wizard sets an item's price on an offer and its campaigns.
- **New:** prices as scoped rows (FR-OFF-022; data rules M1 to M7).
- **Verdict:** match.
- **Covers:** offer_item offer_item_id, offer_id, item_id, item_name, offer_item_price, offers_items_variations_price, created_by, modified_by, date_created, date_modified; offer_item_wizard offer_id, offer_item_price, campaigns, item_id.

### PAR-CAT-026 The offers a subscription may be swapped to
- **Given** an offer with swap targets, each with a type and description. **When** a customer or staff swap. **Then** only those targets are offered (PAR-OFF-052; decision D9 held).
- **New:** FR-OFF-033.
- **Verdict:** match.
- **Covers:** offer_swap offer_swap_id, offer_id, swap_offer_id, swap_offer_type_id, swap_offer_description, created_by, modified_by, date_created, date_modified.

### PAR-CAT-027 Upsell settings and store content on an offer
- **Given** an offer marked as an upsell (global or not, title, description, image, quantity discount, priced from its parent) with in-cart, post-purchase and recurring upsell profiles, and store content (HTML body, URL, terms). **When** sold. **Then** as PAR-OFF-078, 079; the content is shown by the store (decision D18 held).
- **New:** FR-OFF-050, FR-OFF-057.
- **Verdict:** match.
- **Covers:** offer_upsell offer_id, offer_upsell, offer_upsell_global, offer_upsell_quantity_discount_id, offer_upsell_title, offer_upsell_description, offer_upsell_image_img, offer_upsell_image_file, offer_upsell_image, offer_upsell_parent_price, upsell_profile_id, offers_upsells, post_upsell_profile_id, offers_post_upsells, recurring_upsell_profile_id, offers_recurring_upsells, offer_body_html, offer_url, offer_terms.

### PAR-CAT-028 Offer categories
- **Given** offer categories. **When** offers are filed under them. **Then** they group offers in lists, reports and stores.
- **New:** labels on catalogue records.
- **Verdict:** match.
- **Covers:** offer_category offer_category_id, offer_category_name, offer_category_notes, created_by, modified_by, date_created, date_modified.

### PAR-CAT-029 Date rules: named rules for charge, shipping and reporting dates
- **Given** a date rule: a name, a start expression (a number of days, weeks or months, or a day of the week, month, quarter or year with an operator such as "first", "last" or "next") and an optional end expression, marked as a frequency or not, and "stock" rules shipped with the platform for every tenant (`libraries/customization/timeframe/`). **When** a step, dunning step, cap, cutoff or report uses it. **Then** dates are worked out by `set_timeframe` as traced in PAR-OFF-017 to 026 (with DEF-014 on month ends); frequencies are the rules offered to customers (PAR-OFF-082); the same rules define report periods.
- **New:** one date-rule component with a preview (FR-OFF-011).
- **Verdict:** match.
- **Covers:** timeframe timeframe_id, company_id, timeframe_name, timeframe_type, timeframe_value, timeframe_operator, timeframe_number, timeframe_operator_value, timeframe_weekday_day, timeframe_weekday_operator, timeframe_monthday_day, timeframe_monthday_operator, timeframe_monthday_operator_value, timeframe_quarter_day, timeframe_quarter_operator, timeframe_year_day, timeframe_year_operator, timeframe_value_end, timeframe_operator_end, timeframe_number_end, timeframe_operator_value_end, timeframe_weekday_day_end, timeframe_weekday_operator_end, timeframe_monthday_day_end, timeframe_monthday_operator_end, timeframe_monthday_operator_value_end, timeframe_quarter_day_end, timeframe_quarter_operator_end, timeframe_year_day_end, timeframe_year_operator_end, timeframe_stock, timeframe_frequency, created_by, modified_by, date_created, date_modified; timeframe_frequency timeframe_id, timeframe_frequency, computed, created_by, modified_by, date_created, date_modified.

### PAR-CAT-030 Deleting items and item categories
- **Given** an item used by offer steps, subscriptions, charges and shipments, or an item category. **When** staff delete it (`Item::doDelete`, `Item_category::doDelete`; API `item/doDelete`, `item_category/doDelete`, which validate no form; added from the cross-checks). **Then** the row is deleted outright with no check of what uses it, and the item's image is removed from storage (`Item_m::delete`, `Item_category_m::delete`). Offer steps and charges join items optionally (`Offer_m` 271, `Transaction_m` 86), so renewals keep running with no item details. The database then removes the item from everything else: `offers_cycle.item_id` is set to NULL on every step that named it (ON DELETE SET NULL, `docker/mysql/vrio_latest.sql` 4170), and the item's rows in bundles, discount items, campaign items, offer items, swaps, tags, cost history, routing by item, referral items and item links are deleted (ON DELETE CASCADE; migrations vrio_2448, vrio_2692, vegie_331, vegie_799, vrio_1100, vrio_2353, vrio_2978, vrio_4140), some with their own child rows: DEF-076. Items in a deleted category keep its ID.
- **New:** an item in use is retired, not deleted (as offers, PAR-OFF-083); deleting is refused while anything uses it.
- **Verdict:** design gap.
- **Run 2026-12-08** (`par_cat_030.py`): the offer 20 renewal sells item 2. After `item/doDelete` on item 2 (answered "Item successfully deleted"), the second subscription's waiting renewal was charged 15.00 (control 15.00) with `item_id` 2 pointing at no row, and the subscription stayed active. Item 2 is not shippable; a second run (`par_cat_030b.py`, item 1 on step 2, item 1 deleted) charged the waiting renewal 15.00 and created a pending shipment whose line names item 1 with no name or SKU (control: "QA Shippable"). The script put back only the items row; the cascades above changed the local copy (`check_item_delete_damage.py`). DEF-076 confirmed and widened.
- **Covers:** deleting items (cross-checks ledger: API endpoints).
