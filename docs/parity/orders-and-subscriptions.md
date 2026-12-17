# Parity matrix: orders and the subscription lifecycle beyond offers (on paper)

**Status:** batches 1 to 5 drafted 2026-12-05; coverage complete (computed). 59 scenarios: 39 match, 11 intended change, 9 design gaps; 7 marked "to confirm" (PAR-ORD-058 added from the cross-checks; PAR-ORD-059 added 2026-12-09 from the Sale runs). Verdicts not yet walked; decisions they raise are held until the whole review is done.
**Old system read at:** `sublytics` `0a3a5a6db`. Every old result is re-read from code, not taken from earlier documents.
**New design compared:** doc 04 (subscription lifecycle), doc 05 (catalogue and commercial model: invoices, ledger, credits), doc 11, and the offers and payments requirements (`docs/requirements/`).
**Row shape:** as `offers-and-billing.md` (Given, When, Old, New, Verdict, Covers; verdict match, intended change or design gap; confidence read from code or to confirm). Rows are `PAR-ORD-NNN`.

## Coverage

**Denominator (decided by Claude 2026-12-05; `docs/decisions.md`):** the live form fields of the order, transaction, subscription-action, gift card, customer balance and reward-ledger forms in `inventory/generated/fields.csv`: 89 forms, 775 fields (counted per form). Grouped for batches:

| Batch | Forms | Fields |
|---|---|---|
| 1. Placing an order (staff and API) | 15 (`order_place`, `order_process`, `order_auth`, `order_capture`, carts, discount codes, gift cards on the order, upsells, shipping) | 86 |
| 2. The order record and its edits | 14 (`order`, `order_edit`, `order_update`, addresses, details, notes, archive, revision, browser details, fraud record, refund) | 200 |
| 3. Subscription action forms | 21 (`order_offer_*`: activate, cancel, pause, swap, frequency, quantity, gift, upsell, revision and others) | 106 |
| 4. The transaction record and its actions | 29 (`transaction`, `transaction_*`) | 337 |
| 5. Gift cards, customer balance and the reward ledger | 10 | 46 |

**Tools:** `tools/parity_matrix_csv.py orders-and-subscriptions`, then `tools/parity_coverage_orders.py`. Guards proved by mutants in a scratch copy: a misspelt field in a Covers line stops it; a status mapped to a row that does not exist stops it; a change in the denominator (a form added or dropped) stops it.

**At batch 1 (2026-12-05):** fields 86 of 775 (all of batch 1's); statuses 0 of 10.
**At batch 2 (2026-12-05):** fields 286 of 775 (all of batches 1 and 2); statuses 5 of 10 (Partial, Declined, Rejected, Removed, Archive).
**At batch 3 (2026-12-05):** fields 392 of 775 (all of batches 1 to 3); statuses 10 of 10.
**At batch 4 (2026-12-05):** fields 729 of 775 (all of batches 1 to 4); statuses 10 of 10.
**At batch 5 (2026-12-05), complete:** fields 775 of 775; statuses 10 of 10.

**Already counted elsewhere, not here:** the subscription record (`order_offer`, offers and billing), the 3DS record and staff retry (payments). **Moved to other domains:** shipments and returns (fulfilment), reward profiles (catalogue), postbacks on orders, subscriptions and transactions (integrations). Behaviours already traced in other matrices are cited, not re-traced: a form field counts as covered when a row here names it, even if the row points to a PAR-OFF or PAR-PAY row for the behaviour.

## Batch 1: placing an order

Staff "Place order" and the API both run `Order::doAddProcess` (`controllers/Order.php` 651 onward) into `Sublyticsbilling::create_attempt_order` (865 to 1015), then `process_order` (1069 onward, traced in PAR-PAY-001 and 041 to 045). In Covers lines below, a field is written after its form's function name.

| ID | Scenario | Verdict | Confidence |
|---|---|---|---|
| PAR-ORD-001 | Who the customer is, and customers refused outright | match | read from code |
| PAR-ORD-002 | Billing and shipping addresses at checkout | match | read from code |
| PAR-ORD-003 | A repeat checkout attempt reuses the unpaid order | design gap | read from code |
| PAR-ORD-004 | Customer balance, gift cards and discount codes applied at checkout | match | read from code |
| PAR-ORD-005 | Authorise now, add upsells, capture later | design gap | read from code |
| PAR-ORD-006 | 3DS results and redirects passed with the order | match | read from code; to confirm (`order_3ds_auth_cycle` unused) |
| PAR-ORD-007 | A tax amount supplied by the caller | design gap | confirmed on a running copy |
| PAR-ORD-008 | Test orders | match | read from code |
| PAR-ORD-009 | Carts, cart links and the order total shown while placing | intended change | read from the field definitions |
| PAR-ORD-010 | Shipping profile chosen for the order | match | confirmed on a running copy (2026-12-07, earlier runs) |
| PAR-ORD-011 | Staff add offers to an existing order | match | confirmed on a running copy (2026-12-08): placed orders refused |
| PAR-ORD-012 | Checkout behaviour that depends on the host | design gap | read from code |

### PAR-ORD-001 Who the customer is, and customers refused outright
- **Given** an order placed with a customer ID, or with email, phone, name, birthday and gender. **When** it is placed. **Then** ?
- **Old:** an existing customer is used when the ID is given; otherwise one is found or created from the posted details (`_customer_id`). A customer flagged fraud or blacklisted is refused before anything else ("Customer is flagged as ..."). A posted IP address replaces the customer's stored one; a session ID and referral token are kept on the order (`_order_id` 1913 onward, 2073); the referral token can give a reward-profile discount (2547 to 2548).
- **New:** customer and agreement records (doc 04, 05); risk verdicts from ScriptGate.
- **Verdict:** match. Requirement: a refused customer gets a stated reason code; referral attribution is kept on the order and in events.
- **Covers:** order_place customer_id, email, phone, birthday, gender, ip_address, session_id, referral_token, csrf_key, csrf_val, button, redirect_url, computed.

### PAR-ORD-002 Billing and shipping addresses at checkout
- **Given** an order with a billing address, a shipping address, or "shipping same as billing". **When** it is placed. **Then** shipping defaults to billing; billing is taken from shipping when "same" is set and only shipping was given; the shipping address is checked against the campaign's address rules (`valid_address`) and the required address fields (`order_address_fields_required`); a failure refuses the order with the reason (`create_attempt_order` 897 to 925, 955 to 960).
- **New:** addresses on the customer and the agreement (doc 04).
- **Verdict:** match.
- **Covers:** order_place customers_address_billing_id, customers_address_shipping_id, shipping_same, bill_fname, bill_lname, bill_organization, bill_country, bill_state, bill_address1, bill_address2, bill_city, bill_zipcode, ship_fname, ship_lname, ship_organization, ship_country, ship_state, ship_address1, ship_address2, ship_city, ship_zipcode.

### PAR-ORD-003 A repeat checkout attempt reuses the unpaid order
- **Given** a customer whose checkout failed. **When** they try again. **Then** ?
- **Old:** an unpaid order is reused when the order ID is posted, or when the same customer, campaign and cart token placed an order with the same offers, items, options and quantities in the last 12 hours (`_order_id` 1913 to 1975); attempts then count against the route's maximum attempts per order (PAR-PAY-014). A different cart within 12 hours makes a new order.
- **New:** a checkout is an obligation with attempts (doc 02 §4.1); not stated how a retry by the customer is matched.
- **Verdict:** design gap. **Fix:** a checkout carries an idempotency key from the caller (the cart); a retry with the same key is another attempt on the same obligation, so attempt limits and reports count it once; the 12-hour match is only the fallback for callers without a key.
- **Covers:** order_place offers; order_place_order order_id; order_process order_id, offers.

### PAR-ORD-004 Customer balance, gift cards and discount codes applied at checkout
- **Given** a checkout applying customer balance, gift cards or a discount code. **When** placed. **Then** the balance and each gift card are validated before the order is created and the order is refused with the reason if one fails (`create_attempt_order` 875 to 895); they are then applied during pricing (offers and billing: PAR-OFF-044 to 047, discount codes PAR-OFF-031 onward).
- **New:** credits and gift cards as ledger entries (doc 05); pricing as in FR-OFF-020.
- **Verdict:** match.
- **Covers:** order_gift_card gift_card_code, gift_card_apply, div; order_discount_code order_discount_code, div.

### PAR-ORD-005 Authorise now, add upsells, capture later
- **Given** a checkout from Vrio's hosted checkout with post-purchase upsells, or a campaign set to capture later. **When** placed. **Then** ?
- **Old:** the first charge becomes an authorisation; if the order has no capture date, one is set from the campaign's abandoned-order delay (`create_attempt_order` 975 to 1003); upsells accepted afterwards join the order; the `capture` job captures on that date (PAR-PAY-050). Staff can authorise with a shipping profile and capture date (`doAuth` 799, `doAddAuth` 943) and capture by payment method (`doCapture` 889).
- **New:** not stated (PAR-PAY-050's capture policy covers when; not how upsells join an authorised order).
- **Verdict:** design gap. **Fix:** an order may stay open for additions until a stated time; additions are priced and added to the same obligation; one capture covers all, within the authorisation's validity, or a new authorisation is taken for the difference.
- **Covers:** order_auth order_id, shipping_profile_id, date_auto_capture, redirect_url, order_tax, order_3ds_auth_cycle, order_cardholder_auth, order_eci, order_cavv, order_xid; order_capture order_id, payment_method_id; order_upsell order_id, upsell_type; order_upsell_cart place_order_upsells.

### PAR-ORD-006 3DS results and redirects passed with the order
- **Given** an order placed with 3DS results from the storefront (cardholder authentication, ECI, CAVV, XID) or needing a 3DS redirect. **When** placed. **Then** the results are stored on the order's 3DS record and used by routing (PAR-PAY-020); the redirect URL brings the customer back after a challenge; `doProcess3ds` completes a challenged order with its token (`Order.php` 516). `order_3ds_auth_cycle` is posted but every line that reads it is commented out. *To confirm:* whether any caller relies on it.
- **New:** 3DS policy (FR-PAY-016).
- **Verdict:** match.
- **Covers:** order_place order_3ds_auth_cycle, order_cardholder_auth, order_eci, order_cavv, order_xid; order_process redirect_url, order_3ds_auth_cycle, order_cardholder_auth, order_eci, order_cavv, order_xid, computed; order_process_3ds order_id, transaction_token, auth.

### PAR-ORD-007 A tax amount supplied by the caller
- **Given** a checkout posting a tax amount. **When** tax is worked out. **Then** the posted amount is used as is, ahead of any tax connection, merchant account rate or tax profile (`calculate_tax` 12337 to 12344); a negative amount becomes 0.
- **New:** tax is part of the price calculation (FR-OFF-020, FR-PAY-024).
- **Verdict:** design gap: a storefront that works out its own tax (Webdra) needs this, but today any caller can set any tax. **Fix:** a caller may supply tax only with that permission on its key; the amount is recorded as supplied, with its source, and shown in the price steps.
- **Run 2026-12-07 on a running copy** (`par_pricing_g7.py`): `order_tax` 3.33 posted with a 10% profile in force: charge 1 tax 3.33; the renewal was taxed fresh from the profile (2.50), so the posted amount does not carry.
- **Covers:** order_place order_tax; order_process order_tax.

### PAR-ORD-008 Test orders
- **Given** an order posted as a test, or paid with a test card (three fixed numbers or the tenant's test card list). **When** placed. **Then** the order is marked test (`_order_id` 1987, 2064; `test_card` 12082 to 12088); test cards can bypass routing rules (`test_card_bypass_rules`).
- **New:** test mode per tenant (doc 07, test clocks listed as a competitor addition).
- **Verdict:** match. Requirement: test orders never reach a live provider, never count toward caps or reports, and are visibly marked.
- **Covers:** order_place is_test.

### PAR-ORD-009 Carts, cart links and the order total shown while placing
- **Given** staff building a cart or a cart link for a campaign. **When** they place the order. **Then** the screen shows the running total and upsells; a generated cart link carries the offers and whether the customer may edit them (`generate_cart` 2819, `generate_campaign_link` 2867).
- **New:** the storefront is Webdra's (doc 10); Vrio Billing quotes prices (binding quotes, doc 10 §1).
- **Verdict:** intended change: Vrio Billing provides a quote and a checkout link; the cart screen is Webdra's or the Workspace admin's.
- **Covers:** order_cart place_order_total; cart place_order_total; order_generate_cart csrf_key, csrf_val, offers, editable.

### PAR-ORD-010 Shipping profile chosen for the order
- **Given** staff choose a shipping profile when placing or authorising. **When** the order is priced. **Then** that profile's rates apply to the order (offers and billing: PAR-OFF-042, FR-OFF-030). *To confirm:* whether it also applies to renewals.
- **New:** one shipping-rate table (FR-OFF-030).
- **Verdict:** match.
- **Answered 2026-12-08 from earlier runs:** renewals use the order's shipping profile only when the campaign's "recurring shipping profile" flag is on and the product type is 1, 2 or 5 (`_campaign_shipping` 3393 to 3437): with the flag on, renewals were priced from the order's profile (`par_pricing_g6.py`); with it off, they carried the step's shipping (`par_off_041.py`, DEF-025).
- **Covers:** order_shipping shipping_profile_id.

### PAR-ORD-011 Staff add offers to an existing order
- **Given** an existing order. **When** staff add offers with a note (`order_offers` form). **Then** the offers are added to that order and processed. *To confirm:* whether added offers are charged separately or with the order's next charge.
- **New:** an agreement can gain lines (doc 04).
- **Verdict:** match.
- **Run 2026-12-08** (`par_ord_011.py`): `order_offer/doAdd` on a placed order was refused, "Order is already complete" (`order_already_completed`): the form's order field carries the rule `partial_order` (`Fields::order_offers`, from 50467), so offers can be added only to an order not yet placed, and are charged with it. `Order::doAddOffer` is commented out (2215); `add_order_offer_offers`, which adds to a running subscription, creates no charge despite answering "Offer successfully added to next charge" (read from code, no caller traced). Nothing in the old system adds a line to a running subscription's next charge.
- **Covers:** order_offers order_id, offers, order_notes.

### PAR-ORD-012 Checkout behaviour that depends on the host
- **Given** an order placed on (a) host `malemd` naming an inactive merchant account with a fallback; (b) a host other than `local`, `crm`, `lxcrm` and `srcrm`. **When** placed through the API. **Then** (a) the merchant account is swapped to its fallback before validation (`doAddProcess` 655 to 665), on that host only; (b) the response keeps gateway request and response texts, codes and merchant details even for users whose permissions should hide them, because the redaction runs only on those four hosts (`redact_charge_response`) (DEF-061).
- **New:** no behaviour depends on the host.
- **Verdict:** design gap: the fallback becomes the routing rule of FR-PAY-006 for everyone; responses are filtered by the caller's permissions everywhere.
- **Covers:** DEF-061.

## Batch 2: the order record and its edits

Screens and API methods in `controllers/Order.php`; library methods in `Sublyticsbilling.php`.

| ID | Scenario | Verdict | Confidence |
|---|---|---|---|
| PAR-ORD-013 | What an order records, and the dates of its life | match | read from code |
| PAR-ORD-014 | Contact details and marketing consent taken with the order | match | read from code |
| PAR-ORD-015 | Staff edit a placed order: addresses, card, discount, shipping profile, capture date | match | read from code |
| PAR-ORD-016 | Updating an order before it is placed | match | confirmed on a running copy (2026-12-08) |
| PAR-ORD-017 | Archive and unarchive | match | read from code |
| PAR-ORD-018 | Notes and the order's revision history | match | read from the field definitions |
| PAR-ORD-019 | Browser details kept for 3DS | match | read from the field definitions |
| PAR-ORD-020 | The fraud check record | intended change | read from the field definitions |
| PAR-ORD-021 | Refund from the order screen | match | read from the field definitions |
| PAR-ORD-022 | Pixels fired for the order | intended change | read from code |
| PAR-ORD-023 | Line statuses set while an order is placed: Partial, Declined, Rejected, Removed | match | read from code |
| PAR-ORD-024 | The cart behind an order | intended change | read from the field definitions |

### PAR-ORD-013 What an order records, and the dates of its life
- **Given** an order. **When** it moves from created to authorised, ordered and captured. **Then** it records its customer, campaign, outside platform connection and IDs, addresses, payment card, merchant account, test flag, cart token and initial total, and the dates it was created, authorised, ordered (first approved charge), due for capture and captured. The first approved sale or capture marks it Complete, sets the ordered date and creates the customer's portal login if they have none (`process` 4500 to 4525).
- **New:** order and agreement records with events per change (doc 04).
- **Verdict:** match.
- **Covers:** order order_id, connection_order_id, connection_id, customer_id, connection_customer_id, customer_name, campaign_id, campaign_name, offers, item_sku, upsell, merchant_id, customers_address_billing_id, customers_address_shipping_id, customer_card_id, order_initial_total, customer_user_id, created_by, modified_by, date_created, date_authorized, date_auto_capture, date_ordered, date_capture, date_modified, ip_address, session_id, is_test, status_type_id, cart_token, computed.

### PAR-ORD-014 Contact details and marketing consent taken with the order
- **Given** an order with email, phone, names, birthday, gender, addresses and the "offers opt in" box. **When** placed. **Then** they are written to the customer; the opt-in box is stored inverted as `optout` (box empty means opted out, `_customer_id` 1425 to 1463); a code comment notes a change of the box after the order is created is not handled.
- **New:** customer record; consent records with when and how they were given (doc 08 consent export).
- **Verdict:** match. Requirement: marketing consent is recorded with its source and time, and can change after the order.
- **Covers:** order email, first_name, last_name, optout, birthday, gender, phone, bill_fname, bill_lname, bill_organization, bill_country, bill_state, bill_address1, bill_address2, bill_city, bill_zipcode, shipping_same, ship_fname, ship_lname, ship_organization, ship_country, ship_state, ship_address1, ship_address2, ship_city, ship_zipcode; order_address phone, customers_address_billing_id, customers_address_shipping_id, bill_fname, bill_lname, bill_organization, bill_country, bill_state, bill_address1, bill_address2, bill_city, bill_zipcode, shipping_same, ship_fname, ship_lname, ship_organization, ship_country, ship_state, ship_address1, ship_address2, ship_city, ship_zipcode.

### PAR-ORD-015 Staff edit a placed order: addresses, card, discount, shipping profile, capture date
- **Given** a placed order. **When** staff change its addresses, card, order discount, shipping profile, test flag or capture date (`doEdit` 1426, address-only and discount-only screens). **Then** the order is saved; if the order discount or shipping profile changed, every waiting charge's shipping and discounts are worked out again (`apply_order_discount_address_update` 1296 onward). That recalculation passes `['success' => $t->transaction_attempt = 1]` (1329), the same assignment as DEF-026, so a waiting retry loses its dunning discount.
- **New:** an agreement change is a recorded change that reprices waiting invoices by the same price calculation (FR-OFF-020).
- **Verdict:** match on intent; DEF-026 widened to this path.
- **Covers:** order_edit order_id, order_discount, shipping_profile_id, date_auto_capture, customers_address_billing_id, customers_address_shipping_id, customer_card_id, is_test, create_cart, order_notes, created_by, modified_by, date_created, date_modified, computed; order_edit_address order_id, order_address_only, button, customers_address_billing_id, customers_address_shipping_id, order_notes; order_edit_discount order_id, order_discount_only, order_discount, order_notes; order order_discount, order_notes; DEF-026.

### PAR-ORD-016 Updating an order before it is placed
- **Given** an unplaced order (a checkout in progress). **When** the caller updates its contact details, addresses, card, discount code or order discount (`doUpdate` 1512, `update_order`). **Then** the order is updated; if it is already placed, the discount and shipping changes go through PAR-ORD-015's recalculation. *To confirm:* what `update_order` refuses.
- **New:** a quote or checkout can be changed until it is confirmed (doc 10 §1).
- **Verdict:** match.
- **Run 2026-12-08** (`par_ord_016.py`): on an unplaced order, changing the email to one another customer uses moved the order and its billing address to that customer. On a placed order, every update through the legacy API was refused, including the fields `partial_order_update` allows (test flag, order discount): the check counts every posted key, and the legacy API posts `user_id` and `user_password`, so the refusal reads "cannot be edited once the order is complete: user_id, user_password". The allowed list works only from the screen (not run).
- **Covers:** order_update order_id, email, optout, phone, bill_fname, bill_lname, bill_organization, bill_country, bill_state, bill_address1, bill_address2, bill_city, bill_zipcode, shipping_same, ship_fname, ship_lname, ship_organization, ship_country, ship_state, ship_address1, ship_address2, ship_city, ship_zipcode, ip_address, session_id, is_test, discount_code, order_discount, date_auto_capture, customers_address_billing_id, customers_address_shipping_id, customer_card_id, create_cart, order_notes, computed.

### PAR-ORD-017 Archive and unarchive
- **Given** an order. **When** staff archive it, then unarchive it. **Then** archive sets status Archive (`doArchive` 1887 onward); unarchive restores the last status before Archive (1980), allowed only on an archived order and with edit level 3 (`MY_Form_validation` 3339 to 3349). Outside platforms read Archive as a state (`controllers/Vx.php` 103, 165).
- **New:** archiving is a view state, not a billing state.
- **Verdict:** match. Requirement: archiving never changes billing; whether an archived order's subscriptions keep billing is stated.
- **Covers:** order_archive order_id, status_type_id, order_notes; order_unarchive order_id, status_type_id, order_notes.

### PAR-ORD-018 Notes and the order's revision history
- **Given** an order. **When** staff add a note or anything changes. **Then** notes are added (`doNote` 2682) and changes are kept as revision rows with type, value, who and when.
- **New:** history is only added to (decisions 2026-12-03).
- **Verdict:** match.
- **Covers:** order_note order_id, order_notes; order_revision order_revision_id, customer_id, email, customer_name, order_id, orders_revision_type_id, order_revision_value, order_notes, modified_by, date_modified.

### PAR-ORD-019 Browser details kept for 3DS
- **Given** a checkout. **When** 3DS needs browser data. **Then** the user agent, accept header, language, screen size and colour depth, time zone and Java and JavaScript flags are kept with the order.
- **New:** passed to the payment provider with the attempt (FR-PAY-016).
- **Verdict:** match.
- **Covers:** order_browser_details user_agent, browser_accept_header, browser_language, browser_screen_size, browser_timezone, browser_java_enabled, browser_javascript_enabled, browser_screen_color_depth.

### PAR-ORD-020 The fraud check record
- **Given** a fraud service checks an order. **When** it answers. **Then** the request, response, score, status, rules triggered, test mode and timings are kept per order and card (`fraud` 2189).
- **New:** ScriptGate holds fraud records; Vrio Billing keeps the verdict and a reference (doc 10 §2).
- **Verdict:** intended change.
- **Covers:** order_fraud order_fraud_id, order_id, connection_name, test_mode, fraud_transaction_id, fraud_score, fraud_status, order_fraud_connection_description, fraud_request_start, fraud_rules_triggered, connection_id, fraud_request_type, fraud_response, fraud_request_end, customer_card_id, transaction_id.

### PAR-ORD-021 Refund from the order screen
- **Given** an order. **When** staff choose a transaction to refund from it. **Then** the refund follows PAR-PAY-048.
- **New:** FR-PAY-026.
- **Verdict:** match.
- **Covers:** order_refund order_id, transaction_id.

### PAR-ORD-022 Pixels fired for the order
- **Given** a campaign with tracking pixels. **When** the order's first charge is approved. **Then** pixels fire once, subject to a random-percentage gate that can block them; the order records that they fired and whether they were blocked (`process` 4600 to 4610).
- **New:** attribution and ad-network delivery are not billing (doc 10 §2); Vrio Billing carries attribution keys in events.
- **Verdict:** intended change: pixel firing moves to Webdra or ScriptGate, fed by the order event.
- **Covers:** order order_pixel, order_pixel_block.

### PAR-ORD-023 Line statuses set while an order is placed: Partial, Declined, Rejected, Removed
- **Given** offers on an order being placed. **When** charged or changed. **Then** a line starts Partial (waiting or authorised) (`_order_offers` 2610); a declined first charge sets it Declined (`_process_result` 5113 to 5121); an upsell the customer turned down can be posted as Rejected, which skips the stock check (3335); a line taken out of the cart or checkout becomes Removed (`CartUtil.php` 1463, 2485; `Util.php` 185). Callers may post only Partial, Rejected, Removed or Expired (3197 to 3200).
- **New:** lines of an agreement with explicit states (doc 04).
- **Verdict:** match. Requirement: each line state is listed with what sets it; "Partial" is renamed for what it means (pending or authorised).
- **Covers:** statuses Partial, Declined, Rejected, Removed.

### PAR-ORD-024 The cart behind an order
- **Given** an order built from a cart. **When** shown. **Then** its details list the chosen offers, prices, quantities, discounts, gift choices and total, and the cart token; "create cart" makes a cart for an order that has none (`Sublyticsbilling.php` 536).
- **New:** carts and quotes belong to Webdra and Vrio Billing's binding quotes (doc 10 §1).
- **Verdict:** intended change.
- **Covers:** order_details connection_id, campaign_id, offer_select, order_offer_price, offer_quantity, subtotal, offer_discount, button, total, is_gift, gift_content, cart_token; order create_cart.

## Batch 3: subscription action forms

The actions behind these forms were traced in offers and billing; the rows here tie each form to that trace and add what the form itself shows. Screens and API methods in `controllers/Order_offer.php`.

| ID | Scenario | Verdict | Confidence |
|---|---|---|---|
| PAR-ORD-025 | Cancel and reactivate a subscription | match | read from code (PAR-OFF-011, 012, 059) |
| PAR-ORD-026 | Pause and unpause | match | read from code (PAR-OFF-050, 051) |
| PAR-ORD-027 | Expire | match | read from code (PAR-OFF-054) |
| PAR-ORD-028 | Swap offer, swap item, change quantity | match | read from code (PAR-OFF-052, 053) |
| PAR-ORD-029 | Change frequency | match | read from code (PAR-OFF-025) |
| PAR-ORD-030 | Gift details and resending the gift | match | read from code (PAR-OFF-077) |
| PAR-ORD-031 | Add a free shipment | match | read from code (PAR-OFF-055) |
| PAR-ORD-032 | Start a return from a subscription | match | read from code (PAR-OFF-067) |
| PAR-ORD-033 | Add offers or an upsell to a subscription | match | read from code (PAR-OFF-078, 079) |
| PAR-ORD-034 | Archive and unarchive a subscription | design gap | read from code |
| PAR-ORD-035 | Edit a line before it is charged | match | read from code |
| PAR-ORD-036 | Status as shown by an outside platform | intended change | read from the field definitions (PAR-OFF-087) |
| PAR-ORD-037 | Notes and the subscription's revision history | match | read from the field definitions |
| PAR-ORD-038 | The subscription states end to end | match | read from code |

### PAR-ORD-025 Cancel and reactivate a subscription
- **Given** a subscription. **When** staff cancel it with a cancel type and note, or reactivate it, optionally resetting its expiry date (`doCancel` 602, `doReactivate` 661). **Then** as traced in PAR-OFF-059 (cancel) and PAR-OFF-011, 012 (reactivate); "reset expiration" sets a new expiry from the first step's expiry rule.
- **New:** FR-OFF-036, FR-OFF-037.
- **Verdict:** match.
- **Covers:** order_offer_cancel order_offer_id, cancel_type_id, order_offer_notes; order_offer_activate order_offer_id, reset_expiration, order_offer_notes.

### PAR-ORD-026 Pause and unpause
- **Given** a subscription. **When** staff pause or unpause it (`doPause` 1187, `doUnpause` 1239). **Then** as PAR-OFF-050, 051.
- **New:** FR-OFF-032.
- **Verdict:** match.
- **Covers:** order_offer_pause order_offer_id, status_type_id, order_offer_notes; order_offer_unpause order_offer_id, status_type_id, order_offer_notes.

### PAR-ORD-027 Expire
- **Given** a subscription. **When** staff expire it (`doExpire` 1135). **Then** as PAR-OFF-054.
- **New:** FR-OFF-035.
- **Verdict:** match.
- **Covers:** order_offer_expire order_offer_id, status_type_id, order_offer_notes.

### PAR-ORD-028 Swap offer, swap item, change quantity
- **Given** a subscription. **When** staff swap its offer, its item or variation, or its quantity (`doSwap` 711, `doSwapItem` 774, `doChangeQuantity` 826). **Then** as PAR-OFF-052, 053 (DEF-030 on a waiting retry).
- **New:** FR-OFF-033, FR-OFF-034.
- **Verdict:** match.
- **Covers:** order_offer_swap order_offer_id, swap_offer_id, order_offer_notes; order_offer_swap_item order_offer_id, item_id, items_option_variation_id, order_offer_notes; order_offer_quantity order_offer_id, order_offer_quantity, order_offer_notes.

### PAR-ORD-029 Change frequency
- **Given** a subscription. **When** staff choose a new frequency (`doChangeFrequency` 883). **Then** as PAR-OFF-025 (decision D5 held).
- **New:** FR-OFF-019.
- **Verdict:** match.
- **Covers:** order_offer_frequency order_offer_id, charge_timeframe_id, order_offer_notes.

### PAR-ORD-030 Gift details and resending the gift
- **Given** a gift subscription. **When** staff edit the recipient, message, dates or gift card code, or resend the gift (`doEditGift` 1737, `doResendGift` 1890). **Then** as PAR-OFF-077.
- **New:** FR-OFF-049.
- **Verdict:** match.
- **Covers:** order_offer_gift order_offer_id, gift_card_code, gift_name, gift_message, gift_email, gift_phone, gift_date, gift_date_sent, gift_status, order_offer_notes; order_offer_gift_resend order_offer_id.

### PAR-ORD-031 Add a free shipment
- **Given** a subscription. **When** staff add a shipment, with or without rescheduling the next one (`doAddShipment` 1921, `RewardUtil::add_order_offer_shipments`). **Then** as PAR-OFF-055.
- **New:** FR-OFF-038.
- **Verdict:** match.
- **Covers:** order_offer_shipment order_offer_id, reschedule, order_offer_notes.

### PAR-ORD-032 Start a return from a subscription
- **Given** a shipment on a subscription. **When** staff open a return for it. **Then** the return follows the offer's return profile (PAR-OFF-067); the return's own flow is the fulfilment domain's.
- **New:** FR-OFF-042.
- **Verdict:** match.
- **Covers:** order_offer_rma order_offer_id, shipment_id.

### PAR-ORD-033 Add offers or an upsell to a subscription
- **Given** a subscription. **When** staff add offers or an upsell under it (`doAddOffer` 449; upsell form with parent, price, quantity and total). **Then** the new lines join the order, an upsell linked to its parent and priced as PAR-OFF-078, 079.
- **New:** FR-OFF-050.
- **Verdict:** match.
- **Covers:** order_offer_offers order_offer_id, offers, order_notes; order_offer_upsell order_offer_id, parent_order_offer_id, offers, connection_id, campaign_id, offer_select, order_offer_price, offer_quantity, subtotal, order_offer_upsell, total, button, place_order_total.

### PAR-ORD-034 Archive and unarchive a subscription
- **Given** an active subscription. **When** staff archive it, then later unarchive it (`doArchive` 988, `doUnarchive` 1061; edit level 3, `MY_Form_validation` 3888 to 3898). **Then** archive sets the subscription's status to Archive; the renewal run takes only Active subscriptions (`Transaction_m::get_scheduled`), so its renewals stop while archived; unarchive restores the last status, and a renewal whose date passed meanwhile is charged at the next run. Archiving an order (PAR-ORD-017) does not do this.
- **New:** not stated.
- **Verdict:** design gap: "archive" silently doubles as a pause with catch-up. **Fix:** archiving never changes billing; stopping billing is pause or cancel; at migration, archived subscriptions with waiting charges are listed for a decision.
- **Covers:** order_offer_archive order_offer_id, status_type_id, order_offer_notes; order_offer_unarchive order_offer_id, status_type_id, order_offer_notes; DEF-062.

### PAR-ORD-035 Edit a line before it is charged
- **Given** a line in Partial, Rejected, Removed or Expired. **When** staff change its offer, status or extra fields, optionally resetting its expiry (`doEdit` 1291; `valid_order_offer_status[4,7,8,10]`). **Then** the changes are saved with a note of what changed; a new offer also replaces the line's first item.
- **New:** a quote or checkout line can change until confirmed.
- **Verdict:** match.
- **Covers:** order_offer_edit order_offer_id, status_type_id, offer_id, extra_fields, order_offer_notes.

### PAR-ORD-036 Status as shown by an outside platform
- **Given** a subscription mapped to an outside billing platform. **When** staff set its linked status (`doEditMap` 1400). **Then** the outside platform's status is kept beside the local one (PAR-OFF-087).
- **New:** integrations domain.
- **Verdict:** intended change.
- **Covers:** order_offer_edit_map order_offer_id, linked_status_type_id.

### PAR-ORD-037 Notes and the subscription's revision history
- **Given** a subscription. **When** staff add a note or anything changes (`doNote` 944). **Then** notes are kept and every change writes a revision row with the subscription's fields at that moment.
- **New:** history is only added to.
- **Verdict:** match.
- **Covers:** order_offer_note order_offer_id, order_offer_notes; order_offer_revision order_offer_revision_id, order_offer_id, connection_order_offer_id, status_type_id, linked_status_type_id, date_cancel, date_created, date_ordered, date_reactivate, date_pause, date_unpause, is_gift, is_recurring, is_test, offer_id, offer_name, order_id, order_offer_price, order_offer_quantity, cancel_type_id, cancel_by, discount_id, order_offer_upsell, parent_order_offer_id, charge_timeframe_id, charge_timeframe_name, connection_status_type_name, order_offer_notes, created_by, modified_by, date_modified.

### PAR-ORD-038 The subscription states end to end
- **Given** a subscription. **When** it moves through its life. **Then** Active (charged, or reactivated); Paused (PAR-OFF-050); Expired (PAR-OFF-054); Cancelled (by staff, customer, failed collection, PAR-OFF-059, PAR-PAY-009); Complete (final charge or a step's completion status, PAR-OFF-004, 080); plus Archive (PAR-ORD-034) and the checkout-time states of PAR-ORD-023. Only Active subscriptions renew.
- **New:** agreement states with events (doc 04; FR-OFF-046).
- **Verdict:** match. Requirement: every state, what moves a subscription into and out of it, and whether it renews, in one table.
- **Covers:** statuses Active, Cancelled, Complete, Paused, Expired.

## Batch 4: the transaction record and its actions

A "transaction" in the old system is one charge attempt or money movement (sale, authorisation, capture, refund, void, and the waiting charge before it runs). The record form has 155 fields, most of them columns joined in for lists and exports. Actions are in `controllers/Transaction.php`; most were traced in offers and billing or payments and are cited.

| ID | Scenario | Verdict | Confidence |
|---|---|---|---|
| PAR-ORD-039 | What identifies a charge and links it to its order, subscription and attempts | match | read from the field definitions |
| PAR-ORD-040 | The amounts on a charge | intended change | read from code |
| PAR-ORD-041 | The provider's answer kept on a charge | match | read from the field definitions |
| PAR-ORD-042 | The dates on a charge | match | read from the field definitions |
| PAR-ORD-043 | Columns copied from the customer, card, shipment, dispute and outside platform | intended change | read from the field definitions |
| PAR-ORD-044 | Forecast odds stored on each waiting charge | intended change | read from code |
| PAR-ORD-045 | Lists of a subscription's charges | match | read from the field definitions |
| PAR-ORD-046 | Charge a waiting charge now | match | read from code (PAR-OFF-024) |
| PAR-ORD-047 | Change a waiting charge: date, price, item, final, skip, delivery wait, balance | match | read from code (PAR-OFF cited) |
| PAR-ORD-048 | Capture, refund, void, cancel a pending refund, record a reversal | match | read from code (PAR-PAY cited) |
| PAR-ORD-049 | Chargebacks and dispute alerts | intended change | read from code (decisions 2026-12-03) |
| PAR-ORD-050 | Cash and check payments, and returned checks | match | read from code (PAR-PAY-053) |
| PAR-ORD-051 | Staff retry from the charge screen | design gap | read from code (PAR-PAY-051) |
| PAR-ORD-052 | Renewal consent requested by the provider (Paysafe) | design gap | read from code; to confirm |

### PAR-ORD-039 What identifies a charge and links it to its order, subscription and attempts
- **Given** a charge. **When** shown or exported. **Then** it carries its own and the outside platform's IDs, its order, subscription, offer, step, product and item, its type (sale, authorisation, capture, refund, void), whether it is a charge or a child line of one (`transaction_charge`, `transaction_charge_id`), its cycle and attempt numbers, its parent and first-charge links, its merchant account, descriptor and outside retry service, the final flag, and flags for "most recent" and "next" computed for lists.
- **New:** an invoice and its payment attempts (doc 02 §4.1, doc 05): owed separated from tried.
- **Verdict:** match, with the split of the record into invoice and attempts.
- **Covers:** transaction transaction_id, connection_transaction_id, sale_id, customer_id, customer_name, email, connection_transaction_key, order_id, order_offer_id, connection_order_offer_id, offer_name, offer_cycle_id, is_recurring, status_type_id, is_upsell, payment_method_id, transaction_type_id, transaction_charge, is_recent, is_next, transaction_cycle, transaction_attempt, transaction_declined, merchant_id, dunning_connection_id, transaction_merchant_descriptor, merchant_name, transaction_final, transaction_charge_id, transaction_notes, created_by, modified_by, campaign_id, offer_id, product_id, item_id, offer_cycle_transaction_parent_id, transaction_parent_id, parent_date_complete, transaction_initial_id, is_prepaid, is_test, order_offer_quantity, order_offer_upsell, computed.

### PAR-ORD-040 The amounts on a charge
- **Given** a charge. **When** priced and saved. **Then** it stores price, each discount by source (order, dunning, quantity, code, each with the rule that produced it), shipping, subtotal, tax, customer balance and gift card applied, total due, total, an estimated fee, and US-dollar copies of eight amounts converted at the time (`_convert_currency`); check number and amount for checks. Amounts are decimals with two places.
- **New:** invoice lines in integer minor units with currency (repository rule 3), the price steps shown (FR-OFF-020), conversions done in reporting with the rate recorded (data rules M1 to M7).
- **Verdict:** intended change.
- **Covers:** transaction currency_id, transaction_price, transaction_discount_total, transaction_shipping, transaction_sub_total, transaction_tax, transaction_fee, customer_balance_applied, gift_card_applied, transaction_total, order_discount_total, check_number, check_amount, dunning_cycle_id, dunning_cycle_total, quantity_discount_cycle_id, quantity_discount_cycle_total, discount_cycle_id, discount_cycle_total, transaction_total_usd, transaction_shipping_usd, transaction_tax_usd, transaction_price_usd, transaction_discount_total_usd, customer_balance_applied_usd, transaction_fee_usd, gift_card_applied_usd, transaction_charge_total.

### PAR-ORD-041 The provider's answer kept on a charge
- **Given** a charge sent to a gateway. **When** it answers. **Then** the result code, gateway transaction ID, authorisation code, response code and text, AVS and CVV results, processor text, 3DS verification status and the request and response times are kept (PAR-PAY-024).
- **New:** the attempt record (doc 02 §4.1).
- **Verdict:** match.
- **Covers:** transaction response_code, transaction_3ds_verified_status, gateway_response_id, gateway_auth_code, gateway_response_code, gateway_response_description, gateway_response_avs, gateway_response_cvv, processor_response_text, date_request, date_response.

### PAR-ORD-042 The dates on a charge
- **Given** a charge. **When** it moves from scheduled to complete, cancelled or skipped. **Then** each date is kept, with the estimated batch and deposit dates (PAR-PAY-039), and lists compute the next renewal date, the cycle's first attempt and its date, and the cycle's revenue.
- **New:** invoice and attempt dates; derived figures computed in reporting.
- **Verdict:** match.
- **Covers:** transaction date_scheduled, date_complete, date_cancelled, date_skip, date_batch, date_deposit, rebill_date, original_attempt_date, cycle_revenue, cycle_revenue_date, cycle_revenue_attempt, date_created, date_modified, date_ordered, order_offer_date_ordered, order_offer_date_canceled.

### PAR-ORD-043 Columns copied from the customer, card, shipment, dispute and outside platform
- **Given** the charge list and export. **When** shown. **Then** they include the customer's details and fraud and blacklist flags, the card's type, BIN, last four and expiry, the latest dispute's details, the shipment's tracking, return and item details, images, and the outside platform's linked line, all joined in at query time.
- **New:** the reporting layer (doc 06) joins these; the charge record does not copy them.
- **Verdict:** intended change.
- **Covers:** transaction is_fraud, is_blacklist, customer_date_created, customer_first_success_transaction_date, customer_first_success_transaction_id, customer_first_name, customer_last_name, customer_email, customer_phone, customer_ip_address, customer_bill_fname, customer_bill_lname, customer_bill_organization, customer_bill_country, customer_bill_address1, customer_bill_address2, customer_bill_city, customer_bill_state, customer_bill_zipcode, customer_ship_fname, customer_ship_lname, customer_ship_organization, customer_ship_country, customer_ship_address1, customer_ship_address2, customer_ship_city, customer_ship_state, customer_ship_zipcode, customer_card_type_id, customer_card_bin, customer_card_last_4, customer_card_exp_month, customer_card_exp_year, chargeback_date, chargeback_code, chargeback_reference_id, chargeback_case_id, shipment_tracking_id, shipment_rma_number, shipment_date_rma, date_ship, shipment_id, item_product, offer_title, item_name, offer_image, offer_upsell_image, item_image, linked_order_offer_id, linked_transaction_cycle, linked_transaction_attempt, linked_status_type_id, linked_is_recurring.

### PAR-ORD-044 Forecast odds stored on each waiting charge
- **Given** a waiting renewal. **When** it is created. **Then** a forecast model's odds that it renews and that it cancels are written on it (`_transaction_id` 4075 to 4078, `Forecast::return_calc`).
- **New:** forecasting is reporting and AI (doc 06, doc 07).
- **Verdict:** intended change.
- **Covers:** transaction odd_rebill, odd_cancel.

### PAR-ORD-045 Lists of a subscription's charges
- **Given** a subscription or one-time line. **When** its charges are listed (own platform, one-time, outside platform, per offer, per charge). **Then** each list shows type, cycle, attempt, declined, merchant account, item, amounts and dates.
- **New:** screens over the same records.
- **Verdict:** match.
- **Covers:** transaction_oo transaction_id, transaction_type_id, transaction_cycle, transaction_attempt, transaction_declined, merchant_id, merchant_name, shipment_id, item_product, transaction_total, date_scheduled, date_complete, date_cancelled, date_skip, transaction_final; transaction_onetime_oo transaction_id, transaction_type_id, transaction_attempt, transaction_declined, shipment_id, item_product, date_ship, currency_id, transaction_total, date_complete; transaction_oo_linked transaction_id, offer_name, connection_order_id, transaction_type_id, transaction_cycle, transaction_attempt, transaction_declined, merchant_id, merchant_name, transaction_total, date_scheduled, date_complete, date_cancelled, date_skip, transaction_final; transaction_offer transaction_id, offer_name, offer_type, transaction_cycle, transaction_shipping, transaction_sub_total, transaction_tax, transaction_discount_total, gift_card_applied, customer_balance_applied, transaction_price, transaction_total_due, transaction_total; transaction_charge transaction_id, connection_transaction_id, transaction_type_id, payment_method_id, currency_id, check_number, merchant_name, transaction_attempt, transaction_declined, transaction_price, transaction_discount_total, transaction_shipping, transaction_sub_total, transaction_tax, customer_balance_applied, gift_card_applied, transaction_total_due, transaction_total, date_complete; transaction_complete transaction_id, transaction_notes.

### PAR-ORD-046 Charge a waiting charge now
- **Given** a waiting charge. **When** staff charge it now, optionally counting the next date from today and processing the campaign's grouped charges together (`doProcess` 1027). **Then** it runs as a renewal would; "from today" is PAR-OFF-024.
- **New:** a staff action on the invoice through the same checks (FR-PAY-028).
- **Verdict:** match.
- **Covers:** transaction_process transaction_id, schedule_from_today, group_transactions, transaction_notes.

### PAR-ORD-047 Change a waiting charge: date, price, item, final, skip, delivery wait, balance
- **Given** a waiting charge. **When** staff change its date (`doChangeScheduled` 2172; PAR-OFF-024), price or shipping (`doChangePrice` 2186; PAR-OFF-035, DEF-026), item (`doSwapItem` 2361; PAR-OFF-053, DEF-030), mark it final (`doMarkFinal` 2255; PAR-OFF-010), skip or unskip it (`doSkip` 2264, `doUnskip` 2314; PAR-OFF-049), extend the delivery wait (`doAddDeliveryExtend` 2246; PAR-OFF-027) or apply customer balance (`doApplyBalance` 2195; PAR-OFF-044). **Then** as traced there.
- **New:** FR-OFF-018, 027, 031, 034.
- **Verdict:** match.
- **Covers:** transaction_scheduled transaction_id, date_scheduled, transaction_notes; transaction_price transaction_id, transaction_price, transaction_shipping, transaction_notes; transaction_swap_item transaction_id, item_id, items_option_variation_id, transaction_notes; transaction_final transaction_id, transaction_final, transaction_notes; transaction_skip transaction_id, transaction_notes; transaction_unskip transaction_id, transaction_notes; transaction_delivery_extend transaction_id, transaction_deliver_extend_value, transaction_notes; transaction_reward transaction_id, apply_customer_balance, transaction_notes.

### PAR-ORD-048 Capture, refund, void, cancel a pending refund, record a reversal
- **Given** a charge. **When** staff capture an authorisation (optionally counting the next date from today), refund (with cancel options for the subscription and active shipments, or as a check refund), void, cancel a refund request still waiting, or record a reversal with its date (`doReverse` 1758, `reversal`). **Then** as PAR-PAY-048 to 050 and 056; cancelling a waiting refund releases any balance it held (`cancel` 10147 onward).
- **New:** FR-PAY-026, 027.
- **Verdict:** match.
- **Covers:** transaction_capture transaction_id, schedule_from_today, transaction_notes; transaction_refund transaction_id, transaction_total, refunded_total, refund_amount, cancel_order_offer, cancel_active_shipment, check_refund, transaction_notes; transaction_void transaction_id, transaction_total, cancel_order_offer, transaction_notes; transaction_cancel transaction_id, transaction_notes; transaction_reversal transaction_id, date_complete, transaction_notes.

### PAR-ORD-049 Chargebacks and dispute alerts
- **Given** a charge. **When** staff or a service record a chargeback (amount, date, code, reference and case IDs) or an alert (refund or not, amount, date, code, case ID), with options to cancel all the customer's subscriptions and active shipments (`doChargeback` 1703, `doAlert` 1803). **Then** as decided 2026-12-03 (one dispute record; side effects by merchant policy; PAR-PAY-056).
- **New:** disputes contract (decisions 2026-12-03).
- **Verdict:** intended change.
- **Covers:** transaction_chargeback transaction_id, merchant_id, transaction_total, date_complete, gateway_response_id, gateway_auth_code, order_id, chargeback_amount, date_chargeback, chargeback_code, chargeback_reference_id, chargeback_case_id, cancel_all_customer_order_offer, cancel_active_shipment, transaction_notes; transaction_alert transaction_id, merchant_id, transaction_total, date_complete, gateway_response_id, gateway_auth_code, order_id, refund_transaction, amount, date, code, alert_case_id, cancel_all_customer_order_offer, cancel_active_shipment, transaction_notes.

### PAR-ORD-050 Cash and check payments, and returned checks
- **Given** a charge on cash or check. **When** staff record cash or a check (amount, number, mark complete), edit a check, or record it returned with a date (`doProcessCash` 1370, `doProcessCheck` 1148, `doEditCheck` 1249, `doReturnCheck` 1945). **Then** as PAR-PAY-053; a returned check reverses the payment.
- **New:** FR-PAY-029.
- **Verdict:** match. Requirement: a returned check reopens what was owed and runs the merchant's decline policy.
- **Covers:** transaction_process_cash transaction_id, cash_present, check_amount, mark_complete, transaction_notes; transaction_process_check transaction_id, check_present, check_amount, check_number, mark_complete, transaction_notes; transaction_edit_check transaction_id, check_present, check_amount, check_number, mark_complete, transaction_notes; transaction_return_check transaction_id, date_returned, transaction_notes.

### PAR-ORD-051 Staff retry from the charge screen
- **Given** a declined charge. **When** staff retry it from the charge screen (`doReprocess` 1519). **Then** as PAR-PAY-051 (DEF-059: checks skipped).
- **New:** FR-PAY-028.
- **Verdict:** design gap (as PAR-PAY-051).
- **Covers:** transaction_reprocess transaction_id, transaction_notes; DEF-059.

### PAR-ORD-052 Renewal consent requested by the provider (Paysafe)
- **Given** a Visa card on Paysafe v2 with a consent setting, after a first charge (for example a free trial). **When** the first renewal is created. **Then** the provider marks it as needing consent (`Paysafev2.php` 280, 403; `_transaction_id` 4059); a consent request is sent and its type, status, request and response are kept; the renewal is held until consent is given (PAR-PAY-047). *To confirm:* how the request reaches the customer and how consent is recorded.
- **New:** not stated.
- **Verdict:** design gap: consent before a renewal is a card network rule for trials and some regions, not one provider's feature. **Fix:** a consent policy per plan (which renewals need consent, how it is asked, how long to wait, what happens without it), with consent records kept for disputes (doc 08 consent export).
- **Covers:** transaction_consent transaction_consent_id, transaction_consent_type, transaction_consent_success, transaction_consent_status, transaction_consent_request, transaction_consent_response, date_request, date_response.

## Batch 5: gift cards, customer balance and the reward ledger

| ID | Scenario | Verdict | Confidence |
|---|---|---|---|
| PAR-ORD-053 | A gift card's balance and when it can be used | match | read from code |
| PAR-ORD-054 | Editing or deleting a gift card after it has been used | intended change | confirmed on a running copy (2026-12-08) |
| PAR-ORD-055 | Claiming a gift card for a gift subscription | match | read from code (PAR-OFF-077) |
| PAR-ORD-056 | The gift card ledger on orders | match | read from code |
| PAR-ORD-057 | Customer balance: adding, approving, applying, expiring, editing and deleting credit | intended change | read from code |
| PAR-ORD-058 | Bulk updates | design gap | confirmed on a running copy (2026-12-08): bulk reactivate skips the past-expiry check |
| PAR-ORD-059 | The Sale list: one billing occasion, its attempts and its status | design gap | confirmed on a running copy (2026-12-09): a declined renewal billed apart from another on the same order has no Sale (DEF-089) |

### PAR-ORD-053 A gift card's balance and when it can be used
- **Given** a gift card with a total, an expiry date and an active flag. **When** it is applied to a charge. **Then** it is refused if the code does not exist, it is inactive, its expiry date has passed, or its balance is less than the amount asked (`valid_gift_card` 6017 to 6046; `check_gc_balance`, `MY_Form_validation` 6683). The balance is the total less its uses plus its returns, worked out from the ledger each time (`Gift_card_m` 225 to 250). Spreading across lines is PAR-OFF-046; gift card products are PAR-OFF-076.
- **New:** a gift card is a stored-value account in the ledger (doc 05).
- **Verdict:** match.
- **Covers:** gift_card gift_card_id, customer, customer_id, gift_card_code, gift_card_total, gift_card_balance, date_expire, gift_card_notes, gift_card_active, created_by, modified_by, date_created, date_modified, gift_cards.

### PAR-ORD-054 Editing or deleting a gift card after it has been used
- **Given** a gift card that has been used. **When** staff change its total, expiry or active flag, or delete it (`doEdit` 371, `doDelete` 495). **Then** a new total changes the balance after the fact, since the balance is recomputed from the total; deletion is checked only for the card existing (`gift_card_delete` rules `gift_card_exists`) and removes the row (DEF-063). *To confirm:* what happens to its ledger rows and to orders that used it.
- **New:** history is only added to; a correction is a new ledger entry.
- **Verdict:** intended change: a gift card's issued amount cannot change after issue; corrections and write-offs are ledger entries with a reason; a card with uses cannot be deleted, only closed.
- **Run 2026-12-08** (`par_ord_054.py`): total raised or lowered after use changes the balance with no record (50.00 to 30.00: balance 40.00 to 20.00); a total below the amount used is refused; deleting removes the card and its use rows, while the order's charge keeps 10.00 paid by gift card. DEF-063 confirmed.
- **Covers:** gift_card_edit gift_card_id, gift_card_total, date_expire, gift_card_notes, gift_card_active; gift_card_delete gift_card_id; DEF-063.

### PAR-ORD-055 Claiming a gift card for a gift subscription
- **Given** a gift subscription. **When** the recipient's gift card code is claimed against it (`doClaim` 608). **Then** as PAR-OFF-077.
- **New:** FR-OFF-049.
- **Verdict:** match.
- **Covers:** gift_card_claim order_offer_id, gift_card_code.

### PAR-ORD-056 The gift card ledger on orders
- **Given** a gift card used or returned on an order. **When** it happens. **Then** a row records the order, customer, card, amount and whether it decreased or increased the balance (`order_m->add_gift_card`, `Sublyticsbilling.php` 6951).
- **New:** ledger entries (doc 05).
- **Verdict:** match.
- **Covers:** orders_gift_card order_gift_card_id, customer, gift_card_id, customer_id, order_id, gift_card_total, order_gift_card_type, created_by, date_created.

### PAR-ORD-057 Customer balance: adding, approving, applying, expiring, editing and deleting credit
- **Given** a customer. **When** staff add store credit (`Customer::doAddCredit` 3471: permission level 3 creates a request, level 4 completes it), complete a request (`doCompleteReward` 1749, level 4), edit a credit's amount, auto-apply flag or expiry (`doEditReward` 1604), or delete it (`doDeleteReward` 1854, row removed); or a reward profile grants credit (PAR-OFF-047). **Then** the customer's balance is the sum of completed, unexpired credits less what was applied; credits flagged auto-apply are applied to each charge when it runs (`auto_apply_transaction_reward` 6131, called from `process` 4377); a cancelled refund or charge releases what it held.
- **New:** customer credit as ledger entries with approval (doc 05).
- **Verdict:** intended change: keep request and approval by permission, auto-apply and expiry; an amount change or removal is a new entry with a reason, never an edit or delete of the old one (DEF-063).
- **Covers:** customer_balance customer_id, email, first_name, last_name, balance; order_reward order_id, order_offer_id, order_reward_total; order_reward_complete order_reward_id; order_reward_edit order_reward_id, order_id, order_reward_total, order_reward_auto_apply, date_expire; order_reward_delete order_reward_id; DEF-063.

### PAR-ORD-058 Bulk updates
- **Given** a list of IDs chosen by staff with delete-level permission and a typed confirmation. **When** they run a bulk update (`Bulk_update.php`; added from the cross-checks, `docs/parity/cross-checks.md`). **Then** by type: (1) retry declined sales, queued and run by `Batch::check_bulk_update` with the single-sale check `sale_can_reprocess` (PAR-PAY-051); (2) cancel subscriptions, with `order_offer_can_cancel` (PAR-ORD-025); (3) reactivate subscriptions, through `reactivate_order_offer`, which runs `order_offer_reactivate` inside (connection level, valid card, status cancelled or expired, offer active); that rule's past-expiry check runs only when `order_offer_id` is posted, so the bulk path (which posts a list of ids) skips it: DEF-088; (4) delete orders: the order rows are deleted outright, 200 at most, leaving their subscriptions and charges (DEF-071); (5) reschedule waiting charges, with the single checks (PAR-ORD-047); (6) move waiting charges to another merchant account (PAR-PAY-052); (7) move orders to another customer, moving the order's billing and shipping address records and card with it even when the old customer's other orders use them; (8) merge customers (PAR-CUS-012); (9) delete customers, with no check for active subscriptions (DEF-069). Each item's result is recorded.
- **New:** bulk actions call the same API actions as single ones, with the same checks, each item an event; no bulk hard delete; moving an order copies the address and card reference rather than reassigning a shared record.
- **Verdict:** design gap.
- **Run 2026-12-08** (`par_ord_058.py` setup and check, with the bulk step on the staff screen in the built-in browser): offer 20 given an expiry period, two subscriptions with expiry dates in the past, both cancelled. Single reactivate of A through the API: refused ("expiration date is in the past ... reset expiration flag"). Bulk reactivate of B from the subscriptions list ("Reactivate Now"): the preview counted it as available and the run reported "1 Success"; B became active, its waiting charge restored, with its expiry date moved to 2026-12-07, still past. The next expiry job set B to Expired and cancelled the waiting charge. DEF-088 new.
- **Covers:** bulk updates (cross-checks ledger: `bulk_update`, `bulk_update_record`).

### PAR-ORD-059 The Sale list: one billing occasion, its attempts and its status
- **Given** an order with charges. **When** staff or the API list or open Sales (`Sale.php` index 53 and view 159; API `sale/index`, `sale/view`, Api.php 62). **Then** a Sale is not stored: `Sale_m::get_all_query_new` builds each one from `transactions`. Its row and id are the first charge row of the order and cycle (`transaction_charge` 1, `transaction_attempt` 1, type 1 or 6), picked by `initial` = MIN(transaction_id) over order and cycle only (Sale_m 160); its status comes from the latest charge row of the same order and cycle, matched on `order_offer_id` too (`tran_u`, Sale_m 166-172), through the CASE in Sale_m 283 (In Dunning, Failed, Skipped, Cancelled, Pending, Scheduled, Authorized, Paid). There is no balance, no due date, and no refunded or charged-back status.
- **New:** the Sale is a stored record per billing occasion with lines, a balance, a due date and a state; transactions are events against it; past due reads from open Sales (FR-FND-017; decision 2026-12-11).
- **Verdict:** design gap.
- **Run 2026-12-09** (`tools/oldsys/par_sal_001.py` to `005.py`, `sal_common.py`): (1) a declined renewal shows one Sale "In Dunning" under the first attempt's id; after a new card and a retry it shows "Paid" with the same id; when dunning ran out the subscription was cancelled and the Sale shows "Failed", with no field recording what was owed. (2) Two subscriptions on one order renewed together are one charge row and one Sale; renewed apart (one approved, one declined), two charge rows exist but only one Sale is listed, the approved one: the declined renewal has no Sale (DEF-089). (3) The unbilled next cycle is listed as a Sale at once, status "Scheduled", with its total. (4) An upsell cannot be added to a completed order (`order/doProcess`: "Order is already complete"); placing a new order from the previous one gives it its own order and Sale. (5) A 1.00 refund and then a full chargeback leave the Sale "Paid" with no field changed.
- **Covers:** `Sale.php` index, view and doReprocess; `sale_m`; DEF-089.

