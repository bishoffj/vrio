# Parity matrix: integrations, judged by outcome (on paper)

**Status:** batch 1 drafted 2026-12-05; coverage complete (computed). 18 scenarios: 1 match on outcome, 17 intended change (the 2026-12-03 decision changes every mechanism).
**Old system read at:** `sublytics` `0a3a5a6db`.
**Rule (decisions 2026-12-03):** parity means the outcome a merchant gets, not the connector. Each group says who owns the outcome in the new design: Vrio Billing's API and events, an rETL adapter, Vrio Payments, ScriptGate or Webdra.
**Row shape:** as `offers-and-billing.md`; rows are `PAR-INT-NNN`.

## Coverage

**Denominator (decided by Claude 2026-12-05; `docs/decisions.md`):** (1) the 115 connection libraries in `application/libraries/connection` (101 of them also defined in migrations; 14 older ones seeded before migrations existed), each placed in exactly one outcome group; (2) every live field of the 21 connection, push-data and postback forms (179 fields counted per form), traced in a row or listed out with its reason (the connection test screen; Vrio's own Salesforce lead form). `tools/parity_coverage_integrations.py` refuses a library in no group or in a group twice, a group naming a library that does not exist, and the field cases of the other tools.
**Tools:** `tools/parity_matrix_csv.py integrations`, then `tools/parity_coverage_integrations.py` (reads the old repository's connection folder at `~/sublytics`, or the folder given as its argument). Guards proved by mutants in a scratch copy: a library in no group, in two groups, or named but missing; a group mapped to a missing row; a field neither traced nor listed out; a change in the denominator. The Covers-typo guard caught a real slip while drafting ("connection libraries" read as the `connection` form).

## Batch 1: outcome groups

| ID | Scenario | Verdict | Confidence |
|---|---|---|---|
| PAR-INT-001 | Fulfilment, shipping and pharmacy partners | intended change | read from the connection libraries |
| PAR-INT-002 | Outside billing platforms, carts and imports | match on outcome | read from the connection libraries |
| PAR-INT-003 | Disputes and alerts | intended change, decided 2026-12-03 | read from the connection libraries |
| PAR-INT-004 | Fraud and identity checks | intended change | read from the connection libraries |
| PAR-INT-005 | Tax services | intended change | read from the connection libraries |
| PAR-INT-006 | Address validation | intended change | read from the connection libraries |
| PAR-INT-007 | Routing services | intended change | read from the connection libraries |
| PAR-INT-008 | Retry (dunning) services | intended change | read from the connection libraries |
| PAR-INT-009 | 3DS and card vaults | intended change | read from the connection libraries |
| PAR-INT-010 | Email, text, CRM and call-centre tools | intended change | read from the connection libraries |
| PAR-INT-011 | Ads, tracking and support tools | intended change | read from the connection libraries |
| PAR-INT-012 | Partner enrolment on purchase (memberships, benefits, apps) | intended change | read from the connection libraries |
| PAR-INT-013 | Storefronts and checkouts | intended change | read from the connection libraries |
| PAR-INT-014 | Webhooks | intended change | read from the connection libraries |
| PAR-INT-015 | The core billing connection and file exports | intended change | read from the connection libraries |
| PAR-INT-016 | A connection record | intended change | read from code |
| PAR-INT-017 | Outbound data pushes per object, with templates and request logs | intended change | read from code |
| PAR-INT-018 | Postbacks on orders, subscriptions and charges | intended change | read from code |

### PAR-INT-001 Fulfilment, shipping and pharmacy partners
- **Given** a merchant using one of 36 connections. **When** it runs. **Then** each sends shipments (and for pharmacies, prescriptions) to the partner and reads back tracking, mostly by push events and polling jobs; fulfilment routers choose the partner by country and state (`get_fulfillment_connection_id`); Insureship insures shipments.
- **New:** owned by rETL adapter, fed by Vrio Billing fulfilment-release events (doc 10).
- **Verdict:** intended change: the outcome stays, through the defined process of 2026-12-03 (one contract in, versioned events out, adapters in rETL).
- **Covers:** libraries Cartrover, Curexa, Deacom, Emi, Everlife, Fuldotcom, Fulfilio, Fulfillment_ninja, Fulfillmentlab, Gogomeds, Insureship, Lifefile, Lifefilev2, Logiwa, Logiwav2, Newliferx, Pharmacyhub, Pharmetika, Precision, Precisionv2, Readycloud, Rxroute, Seago, Shipedge, Shipfusion, Shiphero, Shipoffers, Shipstation, Shipstationv2, Stalco, Sumool, Telegra, Threepl, Veeqo, Vox, Wizlo.

### PAR-INT-002 Outside billing platforms, carts and imports
- **Given** a merchant using one of 24 connections. **When** it runs. **Then** each brings subscriptions, customers and orders in from another platform (or keeps them in step), by polling, webhooks or one-off imports and backfills over a date range; offers are mapped to the other platform's products per campaign (PAR-OFF-087); Sublyticsimport and the Cratejoy-based copies (Healthyhabits, Tungstenrev) are import tools.
- **New:** owned by Vrio Billing import API (one contract) and rETL adapters; migration tooling.
- **Verdict:** match on outcome; intended change in mechanism (PAR-OFF-087).
- **Covers:** libraries Aria, Authorizenetcon, Chargebee, Clickbank, Cratejoy, Healthyhabits, Konnektive, Limelight, M1, Magento, Ordergroove, Recharge, Recurly, Shopify, Shopifybold, Shopifyrecharge, Sticky, Stickyv2, Stripecon, Stripeconnection, Sublyticsimport, Tungstenrev, Woo, Zuora; connection_backfill connection_backfill_id, connection_id, connection_backfill_active, date_created, date_begin, date_end, force_refresh, connection_backfill_type, date_current, complete_perc, created_by, modified_by, date_modified; connection_offer_map connection_offer_map_id, connection_id, offer_id, connections_offer_map_config, campaign_restrict, connection_offer_map_current, connection_offer_map_notes, created_by, modified_by, date_created, date_modified; PAR-OFF-087.

### PAR-INT-003 Disputes and alerts
- **Given** a merchant using one of 6 connections. **When** it runs. **Then** each reports chargebacks, inquiries and alerts on transactions (`doChargeback`, `doAlert`), some resolving alerts by refund, with a "cancel all" flag set by the caller.
- **New:** owned by Vrio Billing disputes contract (decisions 2026-12-03; FR-PAY-034). Alert providers integrate as clients of the public API (for example Chargeblast, which already does so through the old API with merchant-issued credentials; FR-INT-011); rETL adapter only where a vendor cannot call the API. Midigator is not carried: the business has closed (JB, 2026-12-08).
- **Verdict:** intended change, decided 2026-12-03.
- **Covers:** libraries Cb911, Cbdefense, Chargebackdotcom, Midigator, Optimalalerts, Transactclear.

### PAR-INT-004 Fraud and identity checks
- **Given** a merchant using one of 5 connections. **When** it runs. **Then** each scores an order or checks identity before routing (PAR-PAY-044); a refusal stops the order.
- **New:** owned by ScriptGate (risk verdict in, doc 10).
- **Verdict:** intended change: the outcome stays, through the defined process of 2026-12-03 (one contract in, versioned events out, adapters in rETL).
- **Covers:** libraries Idandcredit, Kount, Kount360, Nofraud, Whitepages.

### PAR-INT-005 Tax services
- **Given** a merchant using one of 4 connections. **When** it runs. **Then** each works out tax on the order (PAR-PAY-038 precedence, PAR-CAT-022).
- **New:** owned by Vrio Billing price calculation, calling the tax service (FR-PAY-024).
- **Verdict:** intended change: the outcome stays, through the defined process of 2026-12-03 (one contract in, versioned events out, adapters in rETL).
- **Covers:** libraries Avalara, Taxcloud, Taxify, Taxjar.

### PAR-INT-006 Address validation
- **Given** a merchant using one of 1 connections. **When** it runs. **Then** checks the shipping address at checkout (PAR-ORD-002).
- **New:** owned by Vrio Billing checkout checks (FR-ORD-002), calling the service.
- **Verdict:** intended change: the outcome stays, through the defined process of 2026-12-03 (one contract in, versioned events out, adapters in rETL).
- **Covers:** libraries Loqate.

### PAR-INT-007 Routing services
- **Given** a merchant using one of 2 connections. **When** it runs. **Then** each picks or blocks merchant accounts (PAR-PAY-022).
- **New:** owned by Vrio Billing routing step (FR-PAY-007).
- **Verdict:** intended change: the outcome stays, through the defined process of 2026-12-03 (one contract in, versioned events out, adapters in rETL).
- **Covers:** libraries Cardinsight, Ltvx.

### PAR-INT-008 Retry (dunning) services
- **Given** a merchant using one of 2 connections. **When** it runs. **Then** each takes over retries for declines on the merchant account it is attached to (PAR-PAY-007).
- **New:** owned by Vrio Billing collection policy (FR-PAY-011).
- **Verdict:** intended change: the outcome stays, through the defined process of 2026-12-03 (one contract in, versioned events out, adapters in rETL).
- **Covers:** libraries Flex, Flexfactorcon.

### PAR-INT-009 3DS and card vaults
- **Given** a merchant using one of 3 connections. **When** it runs. **Then** 3DS authentication and card storage at an outside vault.
- **New:** owned by Vrio Payments.
- **Verdict:** intended change: belongs to Vrio Payments.
- **Covers:** libraries Paayconnection, Spreedlyconnection, Vriopaymentvault.

### PAR-INT-010 Email, text, CRM and call-centre tools
- **Given** a merchant using one of 11 connections. **When** it runs. **Then** customers are added to lists and automations, messages sent through the merchant's provider, and call-centre leads created, from push events and scheduled marketing automations by cohort.
- **New:** owned by rETL adapter from Vrio Billing events; notices sent by Vrio use the provider connections (FR-NOT-002).
- **Verdict:** intended change: the outcome stays, through the defined process of 2026-12-03 (one contract in, versioned events out, adapters in rETL).
- **Covers:** libraries Activecampaign, Klaviyo, Liftlogic, Mbconsulting, Ontraport, Sendgridcon, Sendlane, Smtpserver, Twiliocon, Undigital, Vicidial; connection_marketing_action connection_marketing_action_id, connection_name, action_type, list_name, success, connection_marketing_automation_id, customer_count, created_by, modified_by, date_created, date_modified; connection_marketing_action_customer customer_id, created_by, modified_by, date_created, date_modified; connection_marketing_automation connection_marketing_automation_id, connection_id, cohort_id, connection_marketing_list_id, frequency, frequency_weekday, frequency_monthday, frequency_hour, delete_customers, active, created_by, modified_by, date_created, date_modified; connection_marketing_list connection_marketing_list_id, list_id, list_name, created_by, modified_by, date_created, date_modified, connection_id; connection_marketing_list_customer connection_name, list_id, list_name, created_by, modified_by, date_created, date_modified.

### PAR-INT-011 Ads, tracking and support tools
- **Given** a merchant using one of 6 connections. **When** it runs. **Then** conversions are reported to ad networks and trackers; help-desk tickets get order data.
- **New:** owned by Webdra or ScriptGate for attribution; rETL for support tools.
- **Verdict:** intended change: the outcome stays, through the defined process of 2026-12-03 (one contract in, versioned events out, adapters in rETL).
- **Covers:** libraries Adwords, Converge, Fb, Gorgias, Othermarketing, Sublyticstracking.

### PAR-INT-012 Partner enrolment on purchase (memberships, benefits, apps)
- **Given** a merchant using one of 9 connections. **When** it runs. **Then** customers are enrolled with a partner (membership, benefit club, app account) when they buy, from push events.
- **New:** owned by rETL adapter from order events.
- **Verdict:** intended change: the outcome stays, through the defined process of 2026-12-03 (one contract in, versioned events out, adapters in rETL).
- **Covers:** libraries Access, Affinity, Fitterapp, Inteq, Nutraboom, Ocenture, Rapid, Rapidreward, Slyce360.

### PAR-INT-013 Storefronts and checkouts
- **Given** a merchant using one of 2 connections. **When** it runs. **Then** a page builder or Vrio's own checkout creates carts and orders through the API; carts from those storefronts are stored.
- **New:** owned by Webdra (and partner storefronts) calling Vrio Billing quotes and checkout.
- **Verdict:** intended change: the outcome stays, through the defined process of 2026-12-03 (one contract in, versioned events out, adapters in rETL).
- **Covers:** libraries Builderio, Vriocheckout; connection_cart connection_cart_id, connection_id, date_created, date_modified, connection_cart_token, connection_cart_content; connection_cart_edit campaign_id, offers.

### PAR-INT-014 Webhooks
- **Given** a merchant using one of 2 connections. **When** it runs. **Then** events go to merchant URLs; v2 signs them (PAR-NOT-006).
- **New:** owned by Vrio Billing events and webhooks (FR-NOT-005).
- **Verdict:** intended change: the outcome stays, through the defined process of 2026-12-03 (one contract in, versioned events out, adapters in rETL).
- **Covers:** libraries Webhookcon, Webhookv2.

### PAR-INT-015 The core billing connection and file exports
- **Given** a merchant using one of 2 connections. **When** it runs. **Then** the core billing connection is the old CRM itself (connection type 18, required by renewal and push jobs); Google Drive receives exports.
- **New:** owned by Vrio Billing itself; exports in reporting.
- **Verdict:** intended change.
- **Covers:** libraries Googledrive, Sublyticsbilling.

### PAR-INT-016 A connection record
- **Given** a connection: its type, category, name, credential, active flag and notes. **When** it is used. **Then** the credential sits on the connection row (`connection_api_key_1` on the form; more keys in the table, as the dunning path reads `connection_api_key_1` to `6`, `process` 4400 to 4410).
- **New:** credentials for outside services live in a secret store owned by whichever side runs the integration; Vrio Billing keeps references (as FR-PAY-023).
- **Verdict:** intended change.
- **Covers:** connection connection_id, connection_type_id, connection_type_category_id, connection_name, connection_api_key_1, connection_active, connection_notes, created_by, modified_by, date_created, date_modified.

### PAR-INT-017 Outbound data pushes per object, with templates and request logs
- **Given** a connection that receives data. **When** an object (customer, order, offer, item) changes. **Then** a push-data row records what was sent, its template and status, and each request and response is logged; items can be hidden or given a template per offer.
- **New:** events carry the data; adapters map it (rETL).
- **Verdict:** intended change.
- **Covers:** connection_push_data connection_push_data_id, connection_id, data_type, data_id, connection_data_id, connection_push_data_status_id, date_created, created_by, modified_by, date_modified; connection_push_data_item connection_push_data_id, connection_id, connection_data_id, offer_id, connection_push_data_hidden, connection_push_data_template_id, data_type, data_id, connection_push_data_status_id, date_created, created_by, modified_by, date_modified; connection_push_data_item_connection connection_push_data_id, data_id, connection_data_id, offer_id, connection_push_data_status_id, date_modified; connection_push_data_item_edit connection_push_data_id, offer_id, connection_push_data_hidden, connection_push_data_template_id; connection_push_data_request connection_push_data_request_id, connection_id, connection_push_data_id, data_type, data_id, request_url, response_code, request_data, response_text, date_created, date_request, date_response; connection_push_data_request_item connection_push_data_request_id, connection_id, connection_push_data_id, data_type, data_id, request_url, response_code, request_data, response_text, date_created, date_request, date_response.

### PAR-INT-018 Postbacks on orders, subscriptions and charges
- **Given** postback URLs on an offer (charge, cancel, reactivate) or order. **When** that happens. **Then** the URL is called and the request and response are logged per order, subscription and charge (offers C37).
- **New:** webhooks per event (FR-NOT-005) replace per-offer URLs; migration turns each URL into a subscription.
- **Verdict:** intended change.
- **Covers:** order_postback order_postback_id, order_postback_type, order_postback_url, order_postback_response_text, order_postback_response_code, date_created, date_request, date_response; order_offer_postback order_offer_postback_id, order_offer_postback_type, order_offer_postback_url, order_offer_postback_response_text, order_offer_postback_response_code, date_created, date_request, date_response; transaction_postback transaction_postback_id, transaction_postback_url, transaction_postback_response_text, transaction_postback_response_code, date_created, date_request, date_response.
