# Parity matrix: notices and events (on paper)

**Status:** batch 1 drafted 2026-12-05; coverage complete (computed). 6 scenarios: 3 match, 1 intended change, 2 design gaps; 3 marked "to confirm".
**Old system read at:** `sublytics` `0a3a5a6db`.
**Row shape:** as `offers-and-billing.md`; rows are `PAR-NOT-NNN`; in Covers lines a field is written after its form's function name. Which notice fires for each subscription event was traced in offers and billing (PAR-OFF-043 to 046, 070, 073, 074) and is cited, not repeated.

## Coverage

**Denominator (decided by Claude 2026-12-05; `docs/decisions.md`):** every live field of the 12 engagement forms (notice templates, sent notices, resend and manual send, abandoned-checkout sequences, outbound events and their logs, report alerts and staff tasks): 139 fields counted per form. 82 are traced in rows; 57 are listed out with their reason in `tools/parity_coverage_notices.py` (report threshold alerts: reporting; staff onboarding tasks: Workspace). Doc 01 groups all of these as "Engagement"; reading the code showed alerts watch report figures and tasks are onboarding to-dos for staff users.
**Tools:** `tools/parity_matrix_csv.py notices-and-events`, then `tools/parity_coverage_notices.py` (same five guards as the campaigns tool, proved by mutants in a scratch copy).

## Batch 1: notices and events

| ID | Scenario | Verdict | Confidence |
|---|---|---|---|
| PAR-NOT-001 | Notice templates | match | read from code |
| PAR-NOT-002 | Which notice is sent for an event, when, and grouped or not | match | read from code (PAR-OFF-070, 073; PAR-PAY-009, 048; PAR-CMP-007) |
| PAR-NOT-003 | Sending notices, and the record of each | match | read from code |
| PAR-NOT-004 | Consent, cancel and opt-out links in notices | design gap | read from code; to confirm (what serves the links) |
| PAR-NOT-005 | Abandoned checkout messages | design gap | read from code; to confirm (provider-side suppression) |
| PAR-NOT-006 | Outbound events and webhooks | intended change | read from code (2026-12-08): the older webhook connection does not sign |

### PAR-NOT-001 Notice templates
- **Given** a notice template: email or text message, sender name and address, subject, body with merge tags, the sending connection (SendGrid, Twilio), active or not, and "stock" templates provided with the platform. **When** it is used. **Then** inactive templates are never sent (`responder` 10891 onward); merge tags fill order, customer, charge, shipment, gift, dunning and link values (`Sublyticsbilling.php` 11440 to 11760).
- **New:** notices are rules on events (FR-OFF-043); templates per tenant with platform defaults.
- **Verdict:** match.
- **Covers:** responder responder_id, responder_name, responder_type_id, responder_connection_id, responder_from, responder_from_email, responder_subject, responder_body, responder_stock, responder_active, responder_notes, created_by, modified_by, date_created, date_modified; notice rules.

### PAR-NOT-002 Which notice is sent for an event, when, and grouped or not
- **Given** notices set on a step, an offer, a dunning step, a user action or a campaign. **When** an event happens. **Then** the most specific one set is used (source levels 1 to 5, `responder` 10891 onward; offer before campaign, as refunds in PAR-PAY-048); the campaign's delay in minutes and "group" setting decide when it is sent and whether it is grouped (`_responder_event`); "days before" notices are PAR-OFF-070 (DEF and D11 held); completion has no notice (PAR-OFF-073). The template's trigger list only limits where a template can be chosen on screens (`Responder.php` 422, 528).
- **New:** one rule table: event, scope (phase, offer, channel), template, delay, grouping.
- **Verdict:** match.
- **Covers:** responder responder_trigger_id; notice rules.

### PAR-NOT-003 Sending notices, and the record of each
- **Given** a notice due. **When** the notice job runs. **Then** it is queued with its scheduled time and sent by the job (`Batch.php` 882 onward); each sent notice is recorded with its template, order, subscription, charge, source, message and its scheduled, sent, delivered and read times; staff can resend one or send a template by hand with merge tags. Marketing and transactional messages go out through different sending pools (`Sgrid.php` 71).
- **New:** a notice log per customer, searchable, with delivery states from the provider.
- **Verdict:** match.
- **Covers:** responder_event responder_event_id, responder_id, responder_type_id, order_id, transaction_id, order_offer_id, responder_connection_id, responder_source_id, responder_event_parent_id, responder_event_message, created_by, modified_by, date_scheduled, date_sent, date_deliver, date_read, date_modified, date_created; responder_resend responder_event_id; responder_send responder_id, order_id, merge_tags, transaction_id; notice rules.

### PAR-NOT-004 Consent, cancel and opt-out links in notices
- **Given** a notice with the consent, cancel or opt-out merge tags. **When** it is built. **Then** the links are `/main/c?t=`, `/main/ca?o=` and `/main/optout?o=` with the charge or subscription ID base64-encoded and no signature (`Sublyticsbilling.php` 11445 to 11451). No handler for these paths exists in this repository. *To confirm:* which application serves them and whether it acts on the ID alone (if so, anyone could consent, cancel or opt out for another customer by changing the number).
- **New:** not stated.
- **Verdict:** design gap. **Fix:** every link that acts for a customer carries a signed, expiring token bound to that customer and action; acting on it is recorded.
- **Covers:** no form field (merge tags).

### PAR-NOT-005 Abandoned checkout messages
- **Given** a sequence of messages by minutes after an unpaid order (each step active or not). **When** an order created on an active campaign is still unpaid after a step's minutes, and that step has not been sent. **Then** the step is sent through the marketing pool (`Batch.php` 960 to 990; `Partial_responder_m::get_scheduled`), up to the last step's minutes plus six hours. Nothing checks the customer's marketing opt-in (stored inverted as `optout`, PAR-ORD-014), so customers who did not opt in still get these emails and text messages (DEF-066).
- **New:** not stated; marketing messages belong to the merchant's messaging tools (rETL, doc 10).
- **Verdict:** design gap. **Fix:** an abandoned checkout is an event; whoever sends the messages must check marketing consent per channel (email, text) and record it; texts never go without express consent.
- **Covers:** partial_responder partial_responder_id, partial_responder_name, partial_responder_active, partial_responder_notes, created_by, modified_by, date_created, date_modified; partial_responder_cycle partial_responder_cycle_id, partial_responder_id, partial_responder_cycle_weight, partial_responder_cycle_minutes, responder_id, partial_responder_cycle_active, created_by, modified_by, date_created, date_modified; DEF-066.

### PAR-NOT-006 Outbound events and webhooks
- **Given** 36 event types (orders, subscriptions, charges, shipments, items, offers, abandoned orders and others). **When** something changes. **Then** an event row is stored (`Connect::store_push_event` 3357); the push job sends unsent events to each connection (`Connect::push_events`, `Batch.php` 2843 to 2933); a connection that fails is tried again on the next two runs only, then the event is dropped for it; "updated" events less than 60 seconds apart are marked sent without being pushed; each request and response is logged. The v2 webhook connection signs with HMAC-SHA256 (`Webhookv2.php` 393 to 402); the older webhook connection posts plain JSON with no signature or custom headers and a 2-second timeout (`Webhookcon::request` 304 to 319, `push_event` 447 onward), and logs only the body. Which events fire for which change differs by host and entry point (PAR-OFF-074, DEF-039).
- **New:** one versioned, signed event per change, retried with backoff and a dead-letter queue (FR-OFF-045, 046; doc 08).
- **Verdict:** intended change.
- **Covers:** push_event push_event_id, push_event_type_id, customer_id, email, transaction_id, push_event_object_id, push_event_data, pushed, date_created, date_scheduled, next_event, created_by, modified_by, date_modified; push_event_log push_event_log_id, push_event_id, connection_id, push_event_type_webhook_event, push_event_log_url, push_event_log_response_code, push_event_log_request, push_event_log_response, date_created, date_request, date_response; DEF-039.
