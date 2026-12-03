# Vrio CRM — Phase 1f: Integrations and Events, As-Is and Target Design

Measured from code on 2026-12-02, repository `sublytics`, head `0a3a5a6db`.
Sources read: `libraries/connection/` (115 drivers), `libraries/Connect.php`, `Connect::push_events`, `Push_event_m`, `Batch::init_event_push_type`, `controllers/Webhook.php`, the `connections` schema, `core/MY_Controller.php`, `config/Fields.php`.

---

## 1. What exists today

### 1.1 Connector drivers

- **115 driver classes, ~147k lines** in `libraries/connection/`. Largest: `Sublyticsbilling` 14k (the billing engine itself is filed as a "connection"), `Shopify` 7.5k, `Stickyv2` 4.1k, `Cratejoy` 3.7k, `Shopifyrecharge` 3.6k.
- Each driver is a hand-written class with its own HTTP, auth, paging, retries and logging. `Connect.php` loads them by `connection_type_id` and offers shared "store" helpers (store_customer, store_order, store_item and so on) for imports.
- The connection-type catalog (`connection_type`, `connection_type_filters`) is seeded by **222 + 81 migrations** (doc 01).
- Categories in data: Marketing, Email Marketing, Communication, Tax, 3DS, Address Validation, Website Builders, Other.

Families, grouped by driver name (needs confirming per driver):

| Family                                | Examples                                                                                                   |
|---------------------------------------|------------------------------------------------------------------------------------------------------------|
| Imports from other subscription/billing platforms | Konnektive, Limelight, Sticky / Stickyv2, M1, Recharge, Shopifyrecharge, Shopifybold, Recurly, Chargebee, Zuora, Aria, Ordergroove, Cratejoy, Clickbank, Sublyticsimport |
| Storefronts and checkout              | Shopify, Woo, Magento, Builderio, Vriocheckout                                                              |
| Fulfillment, 3PL, shipping            | Shipstation / v2, Shiphero, Shipfusion, Shipedge, Shipoffers, Cartrover, Readycloud, Logiwa / v2, Veeqo, Deacom, Fulfilio, Fulfillment_ninja, Fulfillmentlab, Fuldotcom, Stalco, Threepl, Seago, Emi, Insureship |
| Pharmacy and telehealth               | Curexa, Gogomeds, Lifefile / v2, Newliferx, Pharmacyhub, Pharmetika, Rxroute, Wizlo, Telegra                |
| Fraud, chargebacks, dispute alerts    | Kount / Kount360, Nofraud, Whitepages, Midigator, Cb911, Cbdefense, Chargebackdotcom, Optimalalerts, Cardinsight |
| Marketing, messaging, support         | Klaviyo, Activecampaign, Ontraport, Sendlane, Sendgridcon, Twiliocon, Smtpserver, Vicidial, Gorgias, Adwords, Fb |
| Tax and address                       | Avalara, Taxjar, Taxcloud, Taxify, Loqate                                                                   |
| Recovery, routing, payments-adjacent  | Flex, Flexfactorcon, Ltvx, Spreedlyconnection, Stripecon, Stripeconnection, Authorizenetcon, Converge, Paayconnection, **Vriopaymentvault** |
| Generic                               | Webhookcon, Webhookv2, Googledrive                                                                          |
| Unclassified by name                  | Access, Affinity, Everlife, Fitterapp, Healthyhabits, Idandcredit, Inteq, Liftlogic, Mbconsulting, Nutraboom, Ocenture, Precision / v2, Rapid, Rapidreward, Slyce360, Sumool, Transactclear, Tungstenrev, Undigital, Vox |

### 1.2 Outbound events: three separate mechanisms

| Mechanism                  | How it works                                                                                                                                                                       |
|----------------------------|------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------|
| Push events (an outbox, partly) | State changes write `push_events` rows (`pushed = 0`) with ~40 event types: customer, order, subscription, transaction, shipment, item, offer, merchant, campaign. A batch job **per event type** (12 types, each with its own `company.*_running` flag) loads unpushed rows and calls `push_event` on **every active connection** whose driver implements it. Update events are de-duplicated within 60 seconds. Run count and failed connections are kept in a JSON field on the event. A tenant flag (`IS_FLEXPAY`) changes the selection |
| Postbacks                  | URLs on offers, campaigns and offer cycles (`transaction_postback_url`, `offer_expire_postback_url`, pixel blocks), called **inline** during billing (doc 02 §2.6)                     |
| Connection push data       | `connections_push_data`: catalog and order sync to storefronts, with its own batch job (`init_connection_push`) and lock flag                                                        |

The generic `Webhookcon` / `Webhookv2` connectors are a fourth path for sending tenant webhooks.

### 1.3 Inbound

- `controllers/Webhook.php` (961 lines) receives events from outside platforms: subscription created, updated, cancelled, failed, skipped, activated, deleted; order updated or refunded; shipment shipped or cancelled; product updated; chargeback and prevention alerts (`chargeback_new`, `prevention_match`, `rdr_match`).
- Much of the rest is **polling**: `init_connection`, `init_backfill`, `validate_connection`, `check_connection_missing_all`, `ship`, `track`, `delivery`, `chargebacks`, `fraud` (doc 01).

### 1.4 Called inline from billing

Fraud pre-check, 3DS, outside routing (LTVx), outside dunning (FlexPay, FlexFactor), tax commit, fulfillment cancel, and Paysafe-specific calls all run **inside** the checkout and billing requests (docs 02, 04).

### 1.5 Credentials

`connections` holds `connection_api_key_1..7` and `connection_admin_password`. **No encryption was found on the write or read path** (`Connection_m`, `controllers/Connection.php`). The only protection seen is scrubbing these field names from Rollbar error reports (`MY_Controller`). The field config marks them `readonly` but queryable (`'query' => 'connections.connection_api_key_1'`). The billing path copies keys 1–6 onto the transaction object in memory (`Sublyticsbilling::process`). **For the Vrio security team,** alongside `merchants.portal_password` (doc 02 issue 12).

---

## 2. What must not carry over

| # | Issue                                                                                          | Consequence                                                                                                       |
|---|------------------------------------------------------------------------------------------------|-------------------------------------------------------------------------------------------------------------------|
| 1 | 115 bespoke driver classes, ~147k lines, each re-implementing HTTP, auth, retries and logging  | Most of the codebase's maintenance cost; quality varies per driver                                                |
| 2 | Connector catalog seeded by migrations                                                         | Adding or changing an integration is a deploy                                                                      |
| 3 | Four outbound paths with different retry and ordering behavior                                 | Tenants can't rely on delivery; no single delivery log or replay                                                  |
| 4 | Outbox delivery by polling batch per type, every event sent to every capable connection, retry state in JSON | Delay set by cron; no per-subscriber queue, backoff or dead-letter; one slow connector holds up the batch |
| 5 | Third-party calls inline in checkout and billing                                               | An outage at a fraud, tax or routing provider slows or breaks checkout                                            |
| 6 | Polling and "missing data" validation jobs                                                     | Cost and lag; invented to work around missing webhooks and missing delivery guarantees                            |
| 7 | Connector credentials apparently in plain text, in generic numbered columns                     | Exposure; no per-field meaning or validation                                                                       |
| 8 | Tenant flags in delivery code (`IS_FLEXPAY`)                                                    | Same as earlier docs                                                                                               |

---

## 3. Target design

### 3.1 One event backbone

- **Transactional outbox:** every state change writes its domain event in the **same database transaction** (the event log from docs 02–05). A relay publishes to the bus within seconds.
- **Event bus with a queue per subscriber** (EventBridge + SQS, or SNS + SQS): retries with backoff, a dead-letter queue, replay from the log, at-least-once delivery with idempotency keys.
- **Versioned event schemas** in a published catalog (CloudEvents envelope). The same events feed reporting (doc 06), side effects (docs 02, 04), connectors and tenant webhooks.

### 3.2 Tenant webhooks as a product

Replaces postbacks, `Webhookcon`/`Webhookv2` and push events for tenant systems:
- endpoints per tenant, with event filters
- signed payloads (HMAC with rotating secrets) and timestamps
- retries with backoff, and a delivery log the tenant can see
- one-click replay
- automatic disable after sustained failure, with a notice

### 3.3 Connectors: capability contracts, then adapters

> **Update 2026-12-02 (doc 10):** non-PCI, asynchronous integrations (fulfillment and 3PLs, shipping, marketing and audience sync, helpdesk, CRM and accounting sync) belong to **rETL.ai**, a planned Vrio product, "a built Zapier" for third-party integrations. Vrio meets it through events/webhooks out and the public API in. Vrio keeps only integrations on the synchronous money path (tax, address validation at quote, risk verdict, routing advisor, recovery and dunning) and the platform migration importers. Ad and pixel connectors are out of scope. The table below still describes the contracts, but most rows are now rETL's to implement.

Define a small number of **capability contracts** once. Each connector is an adapter implementing one or more of them:

| Contract                  | Operations (examples)                                                                 | Replaces today                                         |
|---------------------------|---------------------------------------------------------------------------------------|--------------------------------------------------------|
| Fulfillment provider      | create order, cancel, status / tracking events, inventory read                         | 3PL and shipping drivers, the `ship` / `track` / `delivery` polls |
| Tax provider              | quote, commit, refund                                                                 | Tax drivers, `commit_tax_connection`                   |
| Risk screen               | screen order → allow / review / block                                                 | Fraud drivers, `check_fraud_connection`                |
| Dispute and alert feed    | chargeback, prevention alert, RDR → dispute record                                    | Chargeback drivers, the `chargebacks` poll, inbound webhooks |
| Messaging                 | send email / SMS / voice using a template and an event                                | Responders through SendGrid, Twilio, SMTP              |
| Audience sync             | upsert contact, tags, lists, events                                                   | Klaviyo, ActiveCampaign, Ontraport…                    |
| Storefront sync           | catalog push, order pull, customer sync                                               | Shopify, Woo, Magento, `connections_push_data`         |
| Prescription / clinical order routing | submit order, status events                                               | Pharmacy and telehealth drivers                        |
| Routing advisor / recovery | candidate merchants, decline recovery                                                | LTVx, FlexPay, FlexFactor (doc 02 §4.2 optional steps) |
| Platform import           | read customers, subscriptions, orders, history from another billing platform           | Konnektive, Sticky, Recharge, Recurly, Chargebee, Zuora… |

- **Declarative where the API allows**, in the same style as the vault's per-gateway config engine: endpoints, auth, field mappings and status mappings as data, run by one engine. **Code only** for genuinely unusual APIs.
- Each adapter runs in an **isolated worker** that subscribes to events or is called through the workflow engine, with its own rate limit, timeout, circuit breaker and health status. Nothing third-party runs inline in a checkout request except what the policy marks as blocking (e.g. a risk screen), and those have timeouts with defined fallbacks.
- **Credentials** go in a secret store per tenant and connection (KMS-encrypted), with typed, named fields per contract. They're never readable back in the UI or exports.
- The connector catalog is **data with versions**, not migrations.

### 3.4 Inbound

- One webhook ingestion endpoint per connection: verify the signature, store the raw payload, normalize to an inbound event, run the matching command (e.g. "delivered" → fulfillment event → may fire a billing trigger, doc 05).
- Polling only where a provider has no webhooks: one generic poller with checkpoints, replacing backfill and "missing data" jobs.

### 3.5 Platform migration toolkit

Moving merchants off Konnektive, Sticky, Recharge, Recurly, Chargebee, Zuora and others is a sales path, not just plumbing. One toolkit:
1. Extract from the source.
2. Map to the target model: accounts, agreements, plan versions, invoices, payment tokens (via the vault), and the network transaction IDs that renewals need (vault feedback #2).
3. Dry-run report.
4. Cut over, or run a continuous sync during transition.

The AI drafts mappings for review (doc 07).

### 3.6 AI-first hooks (doc 07)

- Draft field and status mappings for a new connector from its API docs, with tests.
- Explain delivery failures from the delivery log.
- Suggest connector configuration from intent ("send my US shipments to ShipStation, Canada to ShipHero").

---

## 4. Options

| Option                                                                 | Decision          | Reason                                                                                                         |
|------------------------------------------------------------------------|-------------------|----------------------------------------------------------------------------------------------------------------|
| Transactional outbox + bus + queue per subscriber                       | **Chosen**        | Delivery guarantees, isolation and replay; the standard pattern                                                |
| Keep polling outbox batches (today)                                      | Rejected          | Issues 3–4                                                                                                     |
| Kafka (MSK) as the bus                                                   | Rejected for now  | Ordering and throughput this system doesn't need; heavy to operate. EventBridge/SQS cover it                   |
| Capability contracts + declarative adapters, code only where needed      | **Chosen**        | Collapses ~147k lines of bespoke drivers into a few contracts, one engine and configs                           |
| An embedded iPaaS (Workato, Tray, Paragon, Merge) for the long tail      | **Open: evaluate for long-tail connectors only** | Could cover rarely used integrations cheaply; must not sit in the billing path or hold credentials outside our controls. Unlike the billing engine, connectors aren't the core product |
| Tenant webhooks as a first-class product                                 | **Chosen**        | Replaces four paths; what tenants expect from a billing platform                                               |

## 5. Open questions

1. Which connectors are actually active, and for how many tenants? Read-only count of `connections` where `connection_active = 1`, grouped by `connection_type_id`, across tenant databases. This decides which adapters to build first and which to retire.
2. Push-event volume and lag today (`push_events` created vs pushed times).
3. Confirm with the security team whether connection credentials are encrypted anywhere this review missed (database-level encryption, an external process).

## 6. Next steps

- Tenancy, identity and access: database-per-tenant, the ~42 permission join tables, Cognito/Ion Auth, API keys.
- Then a consolidated target architecture and build order across docs 02–08.
