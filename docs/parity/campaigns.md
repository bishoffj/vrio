# Parity matrix: campaign settings that change billing (on paper)

**Status:** batch 1 drafted 2026-12-05; coverage complete (computed). 12 scenarios: 8 match, 2 intended change, 2 design gaps; 1 marked "to confirm".
**Old system read at:** `sublytics` `0a3a5a6db`.
**Scope:** the campaign is the sales channel. The storefront itself (look, content, scripts, analytics, hosted checkout behaviour) is Webdra's (doc 10 §2) and out of scope.
**Row shape:** as `offers-and-billing.md`; rows are `PAR-CMP-NNN`; in Covers lines a field is written after its form's function name.

## Coverage

**Denominator (decided by Claude 2026-12-05; `docs/decisions.md`):** every live field of the seven campaign settings forms (`campaign`, `campaign_simple`, `campaign_setup`, `campaign_checkout`, `campaign_offers`, `campaign_offers_add`, `campaign_offer`): 198 fields counted per form. Each is either named in a row here, or listed as out of scope with its reason in `tools/parity_coverage_campaigns.py` (92: storefront look, content, scripts, analytics and checkout behaviour for Webdra; the `campaign_setup` outside-platform sync view for integrations). Which fields billing reads was measured by searching the billing code for each field, not by name; colours and fonts appear in that search only because notices use them, and are out.
**Not here:** campaign pages, sections, menus, collections, redirects, reviews, custom domains, tracking pixels and campaign item forms (storefront, Webdra).
**Tools:** `tools/parity_matrix_csv.py campaigns`, then `tools/parity_coverage_campaigns.py` (guards proved by mutants in a scratch copy: a field neither covered nor listed out; a field both covered and listed out; a listed-out name that is not a live field; a misspelt field in a Covers line; a change in the denominator).

## Batch 1: campaign settings

| ID | Scenario | Verdict | Confidence |
|---|---|---|---|
| PAR-CMP-001 | Which merchant account or route a channel uses | match | read from code (PAR-PAY-001) |
| PAR-CMP-002 | A channel: name, category, open or closed | match | read from code |
| PAR-CMP-003 | Where a channel sells and ships | match | read from code (PAR-OFF-041, 042; PAR-ORD-002) |
| PAR-CMP-004 | Payment rules set on the channel | match | read from code (PAR-PAY-041 to 043, 048; PAR-ORD-046) |
| PAR-CMP-005 | Capture settings on the channel | design gap | read from code (PAR-PAY-050; PAR-ORD-005) |
| PAR-CMP-006 | Services attached to the channel | match | read from code (PAR-PAY-020, 044; PAR-ORD-002; PAR-CAT-022) |
| PAR-CMP-007 | Notices set on the channel, and who they come from | match | read from code (notices domain) |
| PAR-CMP-008 | Customer accounts created through the channel | intended change | read from code; to confirm (portal restriction) |
| PAR-CMP-009 | Payouts and pixels set on the channel | intended change | read from code (PAR-ORD-022) |
| PAR-CMP-010 | Reward programmes on the channel | match | read from code (PAR-CAT-020) |
| PAR-CMP-011 | Offers sold on the channel | match | read from the field definitions |
| PAR-CMP-012 | Terms a customer accepts at checkout | design gap | read from code |

### PAR-CMP-001 Which merchant account or route a channel uses
- **Given** a campaign set to a route or to one fixed merchant account. **When** a checkout on it is routed. **Then** as PAR-PAY-001 (route path or fixed-merchant path).
- **New:** the sales channel's routing setting (FR-PAY-002).
- **Verdict:** match.
- **Covers:** campaign payment_type_id, route_id, merchant_id.

### PAR-CMP-002 A channel: name, category, open or closed
- **Given** a campaign. **When** an order is placed on it. **Then** an inactive or archived campaign refuses the order ("Campaign not active", `valid_campaign`, `MY_Form_validation` 1133 to 1170); name, categories and notes are labels; revisions link to the original.
- **New:** a sales channel record (doc 10 §2: Vrio keeps a sales channel reference).
- **Verdict:** match.
- **Covers:** campaign campaign_id, original_campaign_id, campaign_name, campaign_active, primary_campaign_category_id, secondary_campaign_category_id, campaign_notes, created_by, modified_by, date_created, date_modified; campaign_simple campaign_id, campaign_name.

### PAR-CMP-003 Where a channel sells and ships
- **Given** a campaign's countries and states, its shipping profiles, "restrict to the shipping profiles' countries" and "shipping profile on renewals". **When** an order or shipment address is checked, and renewals are priced. **Then** the address country must be in the campaign's countries, or in its shipping profiles' countries when restricted (`campaign_country_exists`, `MY_Form_validation` 6495 to 6525; 2298 to 2301 for shipments); renewal shipping adds the campaign's profile when the recurring flag is on (PAR-OFF-041, 042).
- **New:** channel sales regions; one shipping-rate table (FR-OFF-030).
- **Verdict:** match.
- **Covers:** campaign campaigns_countries, campaigns_states, campaign_shipping_profile_restrict, campaigns_shipping_profiles, campaign_shipping_profile_recurring.

### PAR-CMP-004 Payment rules set on the channel
- **Given** a campaign's prepaid-card rule, BIN profile, "payment method required", "billing fields optional", refund limit in days and "group transactions". **When** orders and refunds run. **Then** as PAR-PAY-041 (prepaid), 042 (BIN), 043 (no payment method), 048 (refund window), PAR-ORD-046 (grouped charges); billing address fields are optional when set (`MY_Form_validation` 5580).
- **New:** channel eligibility and refund policy (FR-PAY-019, 026).
- **Verdict:** match.
- **Covers:** campaign campaign_prepaid, bin_profile_id, campaign_payment_method_required, campaign_billing_fields_optional, campaign_refund_limit, campaign_group_transactions.

### PAR-CMP-005 Capture settings on the channel
- **Given** a campaign's capture trigger, its renewal and "schedule on capture" options, and the abandoned-order delay. **When** orders are authorised. **Then** as PAR-PAY-050 (capture on shipment only on five hosts, DEF-058) and PAR-ORD-005 (capture date from the delay).
- **New:** capture policy per channel (FR-PAY-027).
- **Verdict:** design gap (as PAR-PAY-050).
- **Covers:** campaign campaign_auto_capture_trigger_id, campaign_auto_capture_trigger_recurring, campaign_auto_capture_schedule_on_capture, order_abandoned_delay.

### PAR-CMP-006 Services attached to the channel
- **Given** a campaign's fraud, 3DS, address validation, tax, checkout and fulfilment connections, fulfilment router and tax profile. **When** orders run. **Then** each is used as traced: fraud PAR-PAY-044, 3DS PAR-PAY-020, address validation PAR-ORD-002, tax PAR-CAT-022 and PAR-PAY-038, checkout connection (an outside checkout; required for some upsell flows, `CartUtil.php` 2706), fulfilment router and connection (fulfilment domain).
- **New:** the channel names the services it uses; each service's behaviour is its own domain.
- **Verdict:** match.
- **Covers:** campaign fraud_connection_id, threeds_connection_id, address_validation_connection_id, tax_connection_id, tax_profile_id, checkout_connection_id, fulfillment_router_id, fulfillment_connection_id.

### PAR-CMP-007 Notices set on the channel, and who they come from
- **Given** a campaign's order, authorisation, shipped, delivered, address-updated, void, refund, return-authorisation, return and partial-order notices, the order notice's delay and grouping, the sender's name, email, phone and company, and its email and SMS connections. **When** those events happen. **Then** the campaign's notice is sent where the offer has none (offer first, then campaign, as refunds in PAR-PAY-048), from that sender.
- **New:** notices are rules on events (FR-OFF-043), per channel and offer.
- **Verdict:** match; traced in full in the notices domain.
- **Covers:** campaign order_responder_id, order_responder_delay, order_responder_group, order_auth_responder_id, shipped_responder_id, deliver_responder_id, shipment_address_updated_responder_id, void_responder_id, refund_responder_id, rma_responder_id, return_responder_id, partial_responder_id, campaign_responder_from_email, campaign_responder_from, campaign_responder_connection_id, campaign_sms_responder_connection_id, campaign_phone_number, campaign_company_name.

### PAR-CMP-008 Customer accounts created through the channel
- **Given** "customer account" on the campaign and its account notice. **When** a customer's first charge is approved. **Then** a portal login is created and the notice sent (`Sublyticsbilling.php` 1533 to 1560; PAR-ORD-013). "Restrict portal orders" is read by nothing in this repository. *To confirm:* whether the portal application reads it.
- **New:** sign-in belongs to Workspace and the customer portal (doc 10 §2).
- **Verdict:** intended change.
- **Covers:** campaign campaign_customer_account, campaign_customer_account_responder_id, campaign_portal_restrict_orders; campaign_checkout campaign_customer_account, campaign_customer_account_responder_id.

### PAR-CMP-009 Payouts and pixels set on the channel
- **Given** a campaign's CPA amount, pixel type, pixel block and pixel percentage. **When** a first charge is approved. **Then** the CPA is recorded for the affiliate payout and pixels fire subject to the percentage gate (`process` 4540 to 4610; PAR-ORD-022).
- **New:** attribution and ad-network delivery are not billing (doc 10 §2).
- **Verdict:** intended change.
- **Covers:** campaign campaign_cpa, campaign_pixel_type_id, campaign_pixel_block, campaign_pixel_percentage.

### PAR-CMP-010 Reward programmes on the channel
- **Given** reward profiles attached to a campaign. **When** its orders are approved. **Then** as PAR-CAT-020.
- **New:** decision K3 held.
- **Verdict:** match.
- **Covers:** campaign campaigns_reward_profiles.

### PAR-CMP-011 Offers sold on the channel
- **Given** a campaign's list of offers, each with its checkout link. **When** staff add offers or a store lists them. **Then** the offers are offered on that channel with a link that starts a checkout.
- **New:** channel catalogue (doc 05).
- **Verdict:** match.
- **Covers:** campaign campaigns_offers; campaign_offers campaign_offer_id, campaign_id, offer_id, offer_name, offer_type_id, checkout_link, created_by, modified_by, date_created, date_modified; campaign_offers_add campaign_id, campaigns_offers; campaign_offer offer_id, campaign_offer_id, offer_name, offer_code, offer_type_id, offer_price, offer_cycles, offer_description, offer_global, offer_url, offer_active.

### PAR-CMP-012 Terms a customer accepts at checkout
- **Given** checkout terms (required and optional) applied to all offers, recurring offers or chosen offers, auto-ticked or not, and an opt-in text. **When** the hosted checkout runs. **Then** the terms are shown and required (`CartUtil.php` 907 to 915); acceptance is enforced only by the hosted checkout and nothing records which terms version the customer accepted.
- **New:** not stated; consent records are planned (doc 08 consent export).
- **Verdict:** design gap. **Fix:** the storefront collects acceptance; Vrio Billing records, per order and agreement, which terms (version) were accepted and when, and an order on a channel that requires terms is refused without it.
- **Covers:** campaign campaign_checkout_terms, campaign_checkout_terms_application, campaigns_terms_offers, campaign_checkout_terms_optional, campaign_checkout_terms_optional_application, campaigns_terms_optional_offers, campaign_auto_check_terms, campaign_checkout_opt_in_text; campaign_checkout campaign_id, campaign_checkout_terms, campaign_checkout_terms_application, campaigns_terms_offers, campaign_checkout_terms_optional, campaign_checkout_terms_optional_application, campaigns_terms_optional_offers.
