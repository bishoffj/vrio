# Parity matrix: fulfilment release (on paper)

**Status:** batch 1 drafted 2026-12-05; coverage complete (computed). 16 scenarios: 9 match, 4 intended change, 3 design gaps; 6 marked "to confirm".
**Old system read at:** `sublytics` `0a3a5a6db`.
**Row shape:** as `offers-and-billing.md`; rows are `PAR-FUL-NNN`; in Covers lines a field is written after its form's function name. When shipments are created from a charge, prepaid shipments, delay, quantity, which item ships, customer skips and the return profile were traced in offers and billing (PAR-OFF-055, 060 to 067) and are cited, not repeated. Doc 10: Vrio Billing owns the release of goods and the shipment record; each 3PL and carrier integration is an rETL adapter.

## Coverage

**Denominator (decided by Claude 2026-12-05; `docs/decisions.md`):** every live field of the 22 fulfilment forms (shipments and their actions, shipment items, the fulfilment router and its records, return profiles): 176 fields counted per form. There are no carrier forms; carriers are connection libraries (integrations domain, PAR-INT). 173 are traced in rows; 3 are listed out with their reason in `tools/parity_coverage_fulfilment.py` (screen-only text blocks on the return and RMA screens).
**Tools:** `tools/parity_matrix_csv.py fulfilment`, then `tools/parity_coverage_fulfilment.py` (same five guards as the notices tool, proved by mutants in a scratch copy).

## Batch 1: fulfilment release

| ID | Scenario | Verdict | Confidence |
|---|---|---|---|
| PAR-FUL-001 | The shipment record and its statuses | match | read from code and the local seed (2026-12-08): no status 10 locally; to confirm (status 10 in production) |
| PAR-FUL-002 | Shipments and their items, as created from a charge | match | read from code (PAR-OFF-060 to 064) |
| PAR-FUL-003 | Which fulfilment connection: the router | match | read from code |
| PAR-FUL-004 | Posting to the fulfilment connection, and grouping | intended change | read from code |
| PAR-FUL-005 | Tracking and "shipped" | match | read from code (2026-12-08): no suppression in the application; to confirm (SendGrid suppression of shipped notices) |
| PAR-FUL-006 | Delivery and transit days | intended change | read from code |
| PAR-FUL-007 | Changing the address of a shipment | design gap | read from code; to confirm (3PL update) |
| PAR-FUL-008 | Moving the scheduled date, posting or charging now | match | read from code |
| PAR-FUL-009 | Staff skip and unskip a shipment | intended change | confirmed on a running copy (2026-12-08): staff are held to the skippable setting |
| PAR-FUL-010 | Cancelling a shipment | match | read from code |
| PAR-FUL-011 | Errors and reposting | match | read from code |
| PAR-FUL-012 | Adding, changing, deleting and swapping items | intended change | confirmed on a running copy (2026-12-08) |
| PAR-FUL-013 | Reships and free shipments | match | read from code |
| PAR-FUL-014 | Authorised returns (RMA) and returned packages | intended change | read from code (PAR-OFF-066, 067) |
| PAR-FUL-015 | Staff edit of status, tracking and dates | design gap | read from code |
| PAR-FUL-016 | Shipment dates no code in this repository writes | design gap | read from code; to confirm (what writes them) |

### PAR-FUL-001 The shipment record and its statuses
- **Given** a shipment. **Then** it has a status: 1 Pending Post, 2 Pending Tracking, 3 Cancelled, 4 Shipped, 5 Error, 6 Delivered, 7 Declined, 8 Pending Transaction, 9 Skipped, 10 Bad Address. Each status is also kept as a date (scheduled, post, complete, deliver, cancel, skip, return, RMA), and the jobs select by the dates, not the status (`Ship.php` 194 to 207). Status 10 appears only in a commented-out migration (`migrations/20210930000001_vrio_2742.php` 11) and no code sets it; *to confirm* whether the live status table has it. Locally (2026-12-08) the table comes from the seed (`docker/mysql/vrio_latest.sql` 6275 to 6281: statuses 1 to 6) plus the migrations, so a local read cannot answer this; it is one read of production's `shipment_status`. Customer name, email and the item SKU are shown on the shipment from the order and its items; test orders are flagged.
- **New:** one shipment state machine with an event per transition; dates are kept as the history of transitions.
- **Verdict:** match.
- **Covers:** shipment shipment_id, customer_id, customer_name, email, fname, lname, order_id, is_test, item_sku, shipment_status_id, shipment_notes, created_by, modified_by, date_created, date_modified; the state machine.

### PAR-FUL-002 Shipments and their items, as created from a charge
- **Given** a successful charge on a step with a physical product. **When** the shipment is created. **Then** as PAR-OFF-060 to 064: a shipment per fulfilment connection, several per charge for prepaid steps (`shipment_prepaid_cycle`), scheduled after the fulfilment delay, with items, quantities and variations from the step; each item carries its order, subscription, charge cycle, prepaid and recurring flags, customer contact and shipping address as they were.
- **New:** shipments come from the release rule on the charge (FR-OFF on release; doc 10).
- **Verdict:** match.
- **Covers:** shipment transaction_charge_id, shipment_prepaid_cycle, date_scheduled; shipment_item shipment_item_id, shipment_id, customer_id, email, phone, customers_address_shipping_id, order_id, order_offer_id, quantity, item_id, item_name, item_description, item_additional_description, item_image, shipment_item_sku, shipment_status_id, transaction_cycle, is_prepaid, is_recurring, date_created, date_scheduled, items_option_variation_id.

### PAR-FUL-003 Which fulfilment connection: the router
- **Given** a campaign with a fulfilment router, and the router's records (country, optional state, connection). **When** a shipment is created. **Then** a record for the country and the customer's state wins over one for the country with no state; an inactive router is ignored; with no match the step's own fulfilment connection is used (`Sublyticsbilling::get_fulfillment_connection_id` 7945; `Fulfillment_router_m::load_record_routed`).
- **New:** a release routing table per tenant (country, region, then default), same precedence.
- **Verdict:** match.
- **Covers:** shipment connection_id; fulfillment_router fulfillment_router_id, fulfillment_router_name, fulfillment_router_active, fulfillment_router_notes, created_by, modified_by, date_created, date_modified; fulfillment_router_record fulfillment_router_record_id, fulfillment_router_id, country_code, state_code, fulfillment_connection_id, created_by, modified_by, date_created, date_modified.

### PAR-FUL-004 Posting to the fulfilment connection, and grouping
- **Given** a shipment that is due. **When** the ship job runs (`Batch.php` 1098, `Ship::post` 180). **Then** it is posted only when its charge is complete, not declined and not skipped, and the shipment is not cancelled, skipped, already posted or complete. A corrected address replaces the customer's when one is set. When the connection groups shipments, other unposted shipments to the same address scheduled up to 6 hours after this one are posted with it (`Ship.php` 263 to 277), so some go out before they are due; the grouped search does not check the grouped charge's skip date. On one tenant a separate rule decides grouping (`Ship.php` 239, QBOPS; DEF-058). Gift cards on the charge are sent with the items. A failure marks the shipment Error with fulfilment id -1; the request and response texts are stored on the shipment. A success raises the "shipment fulfilled" event and sends the step's fulfilment notice (`process_post` 506).
- **New:** release posts through rETL; grouping is a tenant setting with an explicit window that never releases a shipment before its date; request and response logs are kept in rETL with retention, not on the shipment.
- **Verdict:** intended change.
- **Covers:** shipment fulfillment_id, connection_shipment_id, date_post, connection_request_text, connection_response_text; shipment_post shipment_id, shipment_notes.

### PAR-FUL-005 Tracking and "shipped"
- **Given** a posted shipment. **When** the track job fetches tracking (`Batch.php` 1140, `Ship::fetch`) or staff enter it. **Then** the tracking number is checked (no blanks, over 255 characters or markup); the shipment becomes Shipped with the ship date, the scheduled date is pulled back to the ship date if later; grouped shipments get the same tracking unless staff choose "ignore grouped shipments"; the shipped notice is the step's, else the offer's, else the campaign's (`process_tracking` 599 onward); the "shipment shipped" event is raised. On 4 hosts a pending capture is brought forward once every shipment of the charge has shipped (`Ship.php` 737; DEF-058). Fulfilment and shipped notices are sent through the "marketing" pool (`Ship.php` 583, 701). The application checks no opt-out before sending a notice (`Sublyticsbilling::responder` 10891 onward); the pool is only the SendGrid IP pool name (`Sgrid::send`, `setIpPoolName`). *To confirm* with Drew whether SendGrid suppressions (global or group unsubscribes) stop shipped notices.
- **New:** tracking arrives as an rETL event; shipped notices are transactional.
- **Verdict:** match.
- **Covers:** shipment shipment_tracking_id, carrier_id, date_complete, shipping_profile_id; shipment_tracking shipment_id, shipment_tracking_id, carrier_id, date_complete, ignore_grouped_shipments, shipment_notes.

### PAR-FUL-006 Delivery and transit days
- **Given** a shipped shipment. **When** a carrier library reports delivery (the delivery job, `Batch.php` 1185, which does not run on quickbox) or staff mark it delivered. **Then** the shipment becomes Delivered with the delivery date, the first carrier scan date is kept, and calendar and business transit days are stored (`process_delivery` 1076). Business days subtract Sundays only, and a fixed list of 2021 holidays (`get_transit_days` 1352 to 1400): DEF-068.
- **New:** delivery arrives as an rETL event; transit days are computed in reporting from the scan and delivery dates with a tenant calendar.
- **Verdict:** intended change (fixes DEF-068).
- **Covers:** shipment date_deliver, date_scan; shipment_deliver shipment_id, date_deliver, shipment_notes.

### PAR-FUL-007 Changing the address of a shipment
- **Given** a shipment. **When** staff change its address. **Then** before posting the new address is used when it posts. After posting (Pending Tracking) only a "shipment updated" event is raised (`Ship::update_shipment_address` 1474); the fulfilment connection itself is not called, so the 3PL keeps the old address unless something listens to that event (*to confirm*). The campaign's "address updated" notice is sent. A changed customer address updates their pending shipments (`update_shipments_address`). Nothing sets "Bad Address" (PAR-FUL-001).
- **New:** an address change after release is a request to the 3PL through rETL with its answer recorded; address validation failures hold the shipment with a reason.
- **Verdict:** design gap.
- **Covers:** shipment customers_address_shipping_id; shipment_address shipment_id, order_id, customers_address_shipping_id, shipment_notes.

### PAR-FUL-008 Moving the scheduled date, posting or charging now
- **Given** a pending shipment. **When** staff move its date (rounded to the hour), post it now, or process it now. **Then** moving or posting keeps the gap to the original date so later prepaid shipments stay in step (`Shipment.php` 791, 1002); "process now" charges a pending charge first and reschedules the shipment to now (`shipment_process_now` 8840).
- **New:** staff actions on the release schedule, each an event.
- **Verdict:** match.
- **Covers:** shipment_scheduled shipment_id, date_scheduled, shipment_notes; shipment_process shipment_id, shipment_notes.

### PAR-FUL-009 Staff skip and unskip a shipment
- **Given** an unposted shipment. **When** staff skip it. **Then** the skip is refused unless the shipment is the order's next pending shipment (scheduled after now, not posted, fetched, completed, skipped, cancelled or declined) and every item's step has "shipment skippable" on; the same rule applies to customers, because `shipment/doSkip` is one method for staff and customer tokens (`shipment_skip` form rule `shipment_can_skip`, `Fields.php` 61892, `MY_Form_validation` 6027 to 6079; PAR-OFF-065). When allowed: for a first shipment whose charge has not happened, the charge is skipped too; for prepaid shipments the later ones are rescheduled; the shipment becomes Skipped with the reason (`shipment_skip` 8566). Unskip reverses it (8698). There is no staff override. (Corrected 2026-12-08: this row first said the staff path ignores the setting.)
- **New:** skip is a policy with a staff override recorded as such (F4).
- **Verdict:** intended change: the old system has no staff override; the new one adds it, recorded as an override.
- **Run 2026-12-08** (`par_ful_009.py`): offer 20 step 1 prepaid, three shipments 30 days apart. With the step skippable, staff skipped and unskipped shipment 2 (the next one); shipment 3 was refused (not the next one). With skippable off, staff skip of shipment 2 was refused: "shipment cannot be skipped" (`shipment_skip_not_supported`). Row corrected.
- **Covers:** shipment date_skip, skip_type_id; shipment_skip shipment_id, skip_type_id, shipment_notes; shipment_unskip shipment_id, shipment_notes.

### PAR-FUL-010 Cancelling a shipment
- **Given** a shipment. **When** staff cancel it with a reason. **Then** an unposted shipment is cancelled; a posted one only if its connection can cancel (37 connection libraries can) and does (`Ship::cancel_shipment` 427). Cancelling one of a group reschedules the others 15 minutes later so they are posted again without it. The "shipment cancelled" event is raised. Cancelling a shipment does not refund.
- **New:** same; cancel after release is an rETL request with its answer.
- **Verdict:** match.
- **Covers:** shipment date_cancel, cancel_type_id; shipment_cancel shipment_id, cancel_type_id, shipment_notes.

### PAR-FUL-011 Errors and reposting
- **Given** a shipment. **When** posting fails, or staff mark it as an error, or repost it. **Then** it is set to Error with notes and a "shipment updated" event (`error_shipment` 1564); repost clears the post date and fulfilment id so the next run posts it again (`Shipment.php` 852).
- **New:** same, with the failure reason from rETL.
- **Verdict:** match.
- **Covers:** shipment_error shipment_id, shipment_notes.

### PAR-FUL-012 Adding, changing, deleting and swapping items
- **Given** a shipment that is still Pending Post, Error or Pending Transaction and not posted (`shipment_can_edit_items`). **When** staff add, change, delete or swap an item. **Then** the item changes on the shipment only; a swap takes any item and variation, with no price change and no check that the item belongs to the step (`swap_shipment_item` 9791; *to confirm* that this is meant). Deleting with "refund" refunds the whole charge and deletes the item even if the refund fails (`Shipment.php` 1737 to 1741): DEF-067.
- **New:** item changes on a pending shipment are an allowed list per step; a refund for a removed item is the item's share, through the refund rules (PAR-PAY).
- **Verdict:** intended change (fixes DEF-067).
- **Run 2026-12-08** (`par_ful_012.py`, offer 20 step 1 made prepaid, 3 shipments): a swap put item 2, not part of the offer, on shipment 2 with the 20.00 charge unchanged; deleting shipment 3's item with refund refunded 20.00, the whole charge for three shipments; on a charge already fully refunded the item was still deleted. DEF-067 confirmed.
- **Covers:** shipment_item_edit shipment_item_id, shipment_id, order_offer_id, item_id, quantity, items_option_variation_id, shipment_item_sku; shipment_item_delete id, message, refund; shipment_swap_item shipment_id, item_id, items_option_variation_id, shipment_notes.

### PAR-FUL-013 Reships and free shipments
- **Given** a shipment. **When** staff reship it, choosing items and quantities or another item, a shipping profile and a reship reason. **Then** a new shipment is made at no charge against the same charge, linked to the original, scheduled 15 minutes later to allow edits, on the shipping profile's carrier (`schedule_reshipment` 8394). A free shipment added under PAR-OFF-055 is the same path with its own parent type.
- **New:** reship is a staff action creating a linked release with a reason; it raises an event.
- **Verdict:** match.
- **Covers:** shipment shipping_reship_type_id, shipment_parent_type_id; shipment_reship shipment_id, ship_country, customers_address_shipping_id, shipping_profile_id, shipping_reship_type_id, shipment_notes, computed, ship_other_item, reship_item_id, reship_item_option_variation_id, reship_item_quantity.

### PAR-FUL-014 Authorised returns (RMA) and returned packages
- **Given** a shipped shipment. **When** staff issue an RMA number, optionally cancelling the subscription and asking for a return label (only the two ShipStation connections can make one), and later record the return with quantities per item. **Then** the return is recorded once; the step's return notice and the campaign's are sent; the return profile decides cancel and refund by trial, RMA window and RMA or no RMA (`process_return` 756 onward; PAR-OFF-066, 067; partial returns DEF-036).
- **New:** returns policy per offer (FR-OFF on returns); the label is an rETL request.
- **Verdict:** intended change (fixes DEF-036, as PAR-OFF-067).
- **Covers:** shipment shipment_rma, date_rma, date_return; shipment_rma shipment_id, shipment_rma, cancel_order_offer, generate_shipping_label, shipment_notes; shipment_return shipment_id, date_return, shipment_notes, computed; return_profile return_profile_id, return_profile_name, return_profile_active, return_profile_rma_expire, return_profile_rma_expire_days, return_profile_rma_action, return_profile_rma_refund_percent, return_profile_rma_action_expire, return_profile_rma_refund_percent_expire, return_profile_no_rma_action, return_profile_no_rma_refund_percent, return_profile_trial_cancel, return_profile_trial_eot, return_profile_notes, created_by, modified_by, date_created, date_modified.

### PAR-FUL-015 Staff edit of status, tracking and dates
- **Given** a shipment. **When** staff edit it. **Then** they can set any status, tracking number, ship date and RMA number directly (`Shipment.php` 390 onward); no event is raised and no notice is sent, so a shipment marked shipped this way sends no shipped notice and downstream systems are not told.
- **New:** state changes only through the actions above, each with its event; corrections are a recorded staff action with a reason.
- **Verdict:** design gap.
- **Covers:** shipment_edit shipment_id, shipment_status_id, shipment_tracking_id, date_complete, shipment_rma, shipment_notes.

### PAR-FUL-016 Shipment dates no code in this repository writes
- **Given** the backorder, allocated and cutoff dates and the "recent status" text on shipments and items. **Then** they are shown, and reports count late shipments against the cutoff (`Calculate_m.php` 1231 to 1236), but no code in this repository writes them; the status type on items is likewise only read. *To confirm* with Drew what writes them (a 3PL webhook service outside the repository is likely).
- **New:** 3PL status detail (backorder, allocation, cutoff) arrives as rETL events on the shipment.
- **Verdict:** design gap.
- **Covers:** shipment date_backorder, date_allocated, date_cutoff, recent_status; shipment_item recent_status, status_type_id.
