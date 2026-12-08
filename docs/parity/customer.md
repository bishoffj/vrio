# Parity matrix: customer (on paper)

**Status:** batch 1 drafted 2026-12-05; coverage complete (computed). 12 scenarios: 5 match, 4 intended change, 3 design gaps; 4 marked "to confirm" (PAR-CUS-012 added from the cross-checks).
**Old system read at:** `sublytics` `0a3a5a6db`.
**Row shape:** as `offers-and-billing.md`; rows are `PAR-CUS-NNN`; in Covers lines a field is written after its form's function name. Who the customer is at checkout, addresses at checkout, balances and gift cards were traced in orders (PAR-ORD-001 to 004, 008, 053 to 057) and are cited, not repeated. Card numbers, security codes and gateway tokens are Vrio Vault's (doc 10); this domain keeps the customer, their addresses, their consent and the reference and metadata of each payment method.

## Coverage

**Denominator (decided by Claude 2026-12-05; `docs/decisions.md`):** every live field of the 21 customer forms (the customer, addresses, payment methods on file, card types, test cards, notes, rewards and balances on the customer, sign-in, and placing an order for a customer): 208 fields counted per form. 197 are traced in rows; 11 are listed out with their reason in `tools/parity_coverage_customer.py` (card numbers, security codes and gateway tokens: Vrio Vault; screen-only controls and text). The hosted checkout's address and contact forms are Webdra's storefront and are not in the count (orders traced what checkout posts, PAR-ORD-001, 002).
**Tools:** `tools/parity_matrix_csv.py customer`, then `tools/parity_coverage_customer.py` (same five guards as the notices tool, proved by mutants in a scratch copy).

## Batch 1: customer

| ID | Scenario | Verdict | Confidence |
|---|---|---|---|
| PAR-CUS-001 | Who a customer is, and how the record changes | intended change | read from code |
| PAR-CUS-002 | Marketing consent | design gap | read from code; to confirm (marketing connections) |
| PAR-CUS-003 | Blacklist and fraud flags | design gap | confirmed on a running copy; H1 decided |
| PAR-CUS-004 | Notes and the change history | match | read from code |
| PAR-CUS-005 | Deleting a customer, and erasure | design gap | read from code |
| PAR-CUS-006 | Addresses on file | intended change | read from code |
| PAR-CUS-007 | Address validation and correction | match | read from code |
| PAR-CUS-008 | Payment methods on file | intended change | read from code |
| PAR-CUS-009 | Test cards | match | confirmed on a running copy (2026-12-08): saved test cards only; the first matching row decides |
| PAR-CUS-010 | Customer sign-in | intended change | read from code; to confirm (local passwords left) |
| PAR-CUS-011 | Orders, rewards and balances from the customer page | match | read from code (PAR-ORD-001 to 004, 053 to 057) |
| PAR-CUS-012 | Merging customers | match | read from code |

### PAR-CUS-001 Who a customer is, and how the record changes
- **Given** a customer: name, email, phone, IP address, birthday, gender, pronoun, the billing platform they belong to (`connection_id`; the platform's own ID when imported, PAR-INT-002), the campaign and offer that brought them and 20 tracking values, and shown with their offers, campaigns, subscriber status and lifetime value. **When** staff add one, or an order is placed. **Then** a customer is one email on one billing platform (`_customer_id`, `Sublyticsbilling.php` 1384); staff adding or changing to an email already used is refused (`customer_email_exists`). An order placed with an existing email uses that customer and overwrites their name, phone, birthday, gender, pronoun, opt-in, campaign, offer and tracking values with what was posted, with no sign-in (1386 to 1433): DEF-070. Changing the email also changes the sign-in email (`Customer::doEdit` 2634 onward); the customer is saved even if the sign-in change fails.
- **New:** a customer record per tenant with a verified identity; checkout attaches to it but changes profile fields only when signed in or verified; attribution is kept per order, not overwritten on the customer.
- **Verdict:** intended change (fixes DEF-070).
- **Covers:** customer customer_id, connection_customer_id, connection_id, first_name, last_name, email, ip_address, phone, birthday, gender, pronoun_id, offers, campaigns, active_subscriber, campaign_id, offer_id, computed, created_by, modified_by, date_created, date_modified; customer_edit customer_id, connection_id, first_name, last_name, email, phone, birthday, gender, pronoun_id, computed, created_by, modified_by, date_created, date_modified; create_customer_address connection_id, first_name, last_name, email, phone, campaign_id, offer_id, computed, created_by, modified_by, date_created, date_modified; customer_email customer_id, email.

### PAR-CUS-002 Marketing consent
- **Given** the checkout's opt-in box ("Keep me up to date on news and exclusive offers"). **When** an order is placed. **Then** the customer's `optout` is set to 1 when the box is not ticked and 0 when it is, on every order, replacing the earlier value with no record of when or where consent was given (`Sublyticsbilling.php` 1425 to 1426, with a "todo" noting the problem; 1463). No code in this repository reads the flag: marketing notices and abandoned-checkout messages are sent without it (DEF-066, widened). The opt-out link in notices goes to a handler outside this repository (security finding 7). *To confirm* whether marketing connections (PAR-INT-010) send the flag on.
- **New:** consent records per channel (email, text) with time, source and wording, kept as history; every marketing send checks them (FR-NOT-004).
- **Verdict:** design gap.
- **Covers:** customer optout.

### PAR-CUS-003 Blacklist and fraud flags
- **Given** a customer flagged blacklisted or fraud by staff, an import or an outside platform. **When** they place an order. **Then** the order is refused ("Customer is flagged as ...", `Sublyticsbilling.php` 336, 870; PAR-ORD-001). Nothing else reads the flags: renewals of their existing subscriptions continue (the renewal run joins customers without checking them, `Transaction_m::get_scheduled`; `transaction_for_process` selects `is_fraud` but nothing uses it), and the flag belongs to one customer record, so the same person with another email is not stopped. The one path that stops billing is recording a chargeback or alert on a charge: it cancels that subscription, cancels all the customer's recurring subscriptions only if "Cancel All Customer Orders" is ticked, then sets the blacklist flag (`Sublyticsbilling.php` 10405 to 10444, 10600 to 10637). Setting the flag by hand, by API or by import cancels nothing. *To confirm* whether continuing renewals is intended.
- **New:** risk verdicts from ScriptGate (PAR-PAY-044); a tenant block list on email, phone, address and payment-method fingerprint; the effect on existing subscriptions is a stated choice (stop, or continue).
- **Verdict:** design gap.
- **Run 2026-12-07 on a running copy** (`tools/oldsys/par_cus_003.py`, two subscriptions per customer): (A) edit checkbox: flag set, both renewals billed, pending shipment untouched, refund allowed, new order refused; (B) chargeback: flag set, disputed subscription cancelled, other subscription billed; (C) chargeback with "cancel all": both cancelled. JB's manual chargeback on customer 1313 matched (B) for the disputed subscription. H1 decided (option 2, `docs/decisions.md`).
- **Covers:** customer is_blacklist, is_fraud; customer_edit is_blacklist, is_fraud; create_customer_address is_blacklist, is_fraud.

### PAR-CUS-004 Notes and the change history
- **Given** a customer. **When** staff add a note or change the record. **Then** each change is written to the customer's revision history with the user and the changed values, and the notes list is read from it (`Customer_m::edit`, `get_notes`).
- **New:** an append-only activity log per customer.
- **Verdict:** match.
- **Covers:** customer customer_notes; customer_edit customer_notes; customer_note customer_id, customer_notes.

### PAR-CUS-005 Deleting a customer, and erasure
- **Given** a customer with orders and active subscriptions. **When** staff delete them. **Then** the customer row and their sign-in are deleted outright with no check (`Customer::doDelete` 2794; `Customer_m::delete`); the API allows it only on staging and demo. Their orders, subscriptions, addresses and cards stay; renewals keep running because the renewal run joins customers optionally, and notices go nowhere (DEF-069). There is no erasure or anonymising process for privacy requests.
- **New:** deleting is refused while anything is active; erasure is a recorded process that anonymises personal data and keeps the financial records the law requires.
- **Verdict:** design gap.
- **Covers:** erasure requests (no form).

### PAR-CUS-006 Addresses on file
- **Given** a customer's addresses: name, organization, lines, city, state, postcode, country, an extra line, a tax code, and billing or shipping use. **When** staff or the customer add, change or delete one. **Then** a new address can be applied to chosen orders or to all active subscriptions (`Customer.php` 2981 onward); a change edits the record in place, so every order and shipment that used it, including past ones, now shows the new address, and pending shipments raise an update (3178 onward; PAR-FUL-007); deleting is refused for the only address or one used by an active, paused or pending subscription (`customer_address_can_delete`); customers from outside platforms that do not support addresses are refused.
- **New:** addresses are versioned; an order and a shipment keep the address they used; changing the address for future charges is an explicit choice.
- **Verdict:** intended change.
- **Covers:** customer bill_address1, bill_address2, bill_city, bill_state, bill_zipcode, bill_country; customer_address customer_address_id, customer_id, fname, lname, organization, address1, address2, city, country, state, zipcode, tax_code, address_additional, orders, make_default, address_type, as_default, order_id, created_by, modified_by, date_created, date_modified; customer_address_edit customer_address_id, fname, lname, organization, address1, address2, city, country, state, zipcode, address_additional, tax_code; customer_address_delete id; create_customer_address fname, lname, organization, address1, address2, city, country, state, zipcode.

### PAR-CUS-007 Address validation and correction
- **Given** a campaign with an address validation connection. **When** an address is saved. **Then** the provider marks it valid or not and may store a corrected version (`Connect.php` 692); the corrected version is used when the shipment posts (PAR-FUL-004); an invalid shipping address refuses the order when the rule is set (`valid_address` 6173; PAR-ORD-002). Adding a card checks its billing address exists for the customer.
- **New:** validation through rETL; the corrected address is offered to the customer or staff and kept as a version.
- **Verdict:** match.
- **Covers:** customer_address address_valid; customer_address_edit address_valid; customer_address_valid customers_address_billing_id.

### PAR-CUS-008 Payment methods on file
- **Given** a customer's cards: type, expiry, prepaid flag, issuer, country, card type and category from the BIN, billing address, default. **When** staff or the customer add a card, change its expiry, refresh its BIN details or delete it. **Then** the card number is sent on to be stored and only the BIN and last four are kept here (`Customer::doEditCard` 3890; `update_card_merchant_token_v2`); a new card can be applied to chosen orders or all active subscriptions; deleting is refused while an active, paused or pending subscription uses it (`customer_card_can_delete`); card types are a list. Card numbers, security codes and gateway tokens are Vrio Vault's and listed out.
- **New:** Billing holds a payment method reference from Vrio Vault with its metadata (brand, BIN country, prepaid, expiry, last four, fingerprint) and never receives a card number; the same delete rule.
- **Verdict:** intended change.
- **Covers:** customer_card customer_card_id, customer_id, card_type_id, card_exp_month, card_exp_year, card_prepaid, cc_bin_issuer, cc_bin_country, cc_bin_card_type, cc_bin_category, cc_bin_is_prepaid, customers_address_billing_id, orders, make_default, as_default, order_id, created_by, modified_by, date_created, date_modified; customer_card_edit customer_card_id, customer_id, card_type_id, card_exp_month, card_exp_year; customer_card_delete id; card_type card_type_id, card_type_name; credit_card_fields merchant_id, merchant_name, customer_card, customer_card_id, card_type_id, card_exp_month, card_exp_year.

### PAR-CUS-009 Test cards
- **Given** the tenant's test card list (number, bypass rules, active) and three fixed test numbers. **When** an order is paid with one. **Then** as PAR-ORD-008: the order is marked test and, when set, duplicate-order and one-per-card rules are bypassed (`test_card_bypass_rules` 12094). For a saved card the bypass is read only when the saved card is itself flagged test (`card_test`, set at save time only by an exact match, 1787), so a real card cannot bypass; the match is then on BIN and last four only (12106 to 12107) and the first matching row decides. (Corrected 2026-12-08: this row first said a real card sharing BIN and last four would bypass.)
- **New:** test mode per tenant; test payment methods come from the provider's sandbox, never matched by digits.
- **Verdict:** match.
- **Run 2026-12-08** (`par_cus_009.py`, second run; the first stopped because the seed already holds the approve card as test card row 1, bypass off, and numbers are unique): offer 20 with one per card on. A saved approve card (flagged test) was refused with no matching active row ("Card already used"); accepted with only a row sharing first six and last four, middle digits zero, bypass on; refused again with both that row and row 1 active (row 1, the lower ID and bypass off, decided). Posting the card number with both rows active was refused (exact row). As read.
- **Covers:** test_card test_card_id, test_card_number, test_card_bypass_rules, test_card_active, test_card_notes, created_by, modified_by, date_created, date_modified.

### PAR-CUS-010 Customer sign-in
- **Given** a campaign with customer accounts turned on. **When** an order is placed or staff add a sign-in. **Then** a sign-in is created with the customer's email and a temporary password that is emailed to them (`Sublyticsbilling.php` 1525, 1565); sign-in is through Cognito, or Stytch when the campaign names it (`IdentityProvider.php`); older local passwords are kept as salted SHA-1 and used only to move a user to Cognito on their next sign-in (`Ion_auth_model.php` 309, 1043 onward; security finding 8, provisional). Customers can change their email and password in the Shopify app.
- **New:** customer identity through the tenant's identity provider; no local passwords; no passwords sent by email (a set-password link instead).
- **Verdict:** intended change.
- **Covers:** customer_user customer_id, password; customer_password customer_id, password, password_confirm; portal_upgrade campaign_id, campaign_customer_account.

### PAR-CUS-011 Orders, rewards and balances from the customer page
- **Given** a customer's page. **When** staff place an order for them, choosing addresses and applying balance, or add credit, or view rewards and gift cards. **Then** as PAR-ORD-001 to 004 (placing) and PAR-ORD-053 to 057 (gift cards and balance ledger).
- **New:** as those rows.
- **Verdict:** match.
- **Covers:** customer_order order_id, customer_id, offers, customers_address_billing_id, customers_address_shipping_id, customer_balance; customer_reward customer_id, order_reward_total, order_reward_auto_apply, date_expire; customer_rewards order_reward_id, balance_history_id, customer_id, email, order_id, order_offer_id, offer_name, order_reward_type, order_reward_source, order_reward_total, order_reward_total_used, remaining, order_reward_auto_apply, transaction_cycle, date_created, date_complete, date_expire, created_by, modified_by, date_modified, gift_card_code, gift_card_total, gift_card_balance.

### PAR-CUS-012 Merging customers
- **Given** two customer records for one person. **When** staff merge them in a bulk update (`Bulk_update::doMergeCustomer` 1838; added from the cross-checks). **Then** the source customer's orders, addresses, cards, reward actions, tokens and claims, API logs and outbound events are moved to the target, notes are written on both, and the source customer is deleted.
- **New:** merge is a recorded action that moves everything and keeps the old customer ID as an alias, with an event.
- **Verdict:** match.
- **Covers:** merging customers (cross-checks ledger: bulk update type 8).
