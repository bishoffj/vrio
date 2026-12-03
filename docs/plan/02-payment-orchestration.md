# Vrio CRM — Phase 1b: Payment Orchestration, Outcome Contract and Target Design

Measured from code on 2026-12-02, repository `sublytics`, head `0a3a5a6db`.
Covers request → rules → route → gateway → response → retry → terminal state, as the code implements it today, and what the rebuild should do instead.
The vault and the gateway services belong to the other Vrio project and are treated here as a black box: "charge this token on this merchant account, get a result".

Sources read:
- `libraries/connection/Sublyticsbilling.php` (14k lines, 197 functions): `process`, `process_order`, `_merchant`, `_process_result`, `schedule_transaction`, `checkout_route_reattempt`, `check_merchant_fallback`, `check_merchant_decline_code`
- `libraries/Routing.php` (1,777 lines)
- `MY_Form_validation::transaction_can_process`
- `Transaction_m::get_scheduled`

---

## 0. Boundary decision: the CRM never sees card data (agreed 2026-12-02)

Card data and gateway connectivity move to the Vrio vault and gateway connector project. The CRM keeps the business decisions: who may be charged, which merchant account, when to retry, and what happens after.

**Today, from code:** `customers_card.card_uid` is the KMS-encrypted card number, decrypted in the CRM on every charge (`get_card`). Gateway credentials sit in `merchants.gateway_variable_1..9`. Processor portal logins sit in `merchants.portal_username` and `merchants.portal_password`. 65 gateway adapters live in `libraries/gateway/`.

| Concern                                            | Owner after the rebuild                     | What the CRM holds                                                         |
|----------------------------------------------------|---------------------------------------------|----------------------------------------------------------------------------|
| Card capture (iframe fields)                        | Vault                                       | Vault token                                                                |
| Merchants who send card data by API                 | Vault: the merchant calls the vault's tokenize API server-to-server, then calls the CRM with the token | Vault token; the CRM API rejects card numbers outright |
| Card metadata for rules (BIN, brand, funding/prepaid, issuer country, last 4, expiry) | Vault returns it with the token; account updater pushes changes | A copy, non-sensitive                                 |
| Per-merchant gateway tokens, network tokens         | Connector                                   | Nothing; the connector resolves the right token for the chosen merchant account |
| Stored-credential data (initial vs subsequent, network transaction ID) | Connector stores it; the CRM flags the transaction as customer-initiated or merchant-initiated | An opaque reference returned on the first charge |
| 3DS (needs device data from the iframe)             | Vault/connector                             | The 3DS result, as routing and eligibility context                         |
| Gateway credentials, processor portal logins        | Connector                                   | A `merchant_account_id` plus business attributes (caps, accepted card types, currency, descriptor, fees, reserves) |
| Response normalization (including network merchant advice codes) | Connector                         | The normalized class plus raw codes, for policy and reporting              |
| Routing, eligibility, retry policy, caps, merchant health | **CRM**                               | All of it                                                                  |
| Refund, void, capture                              | Connector executes; the CRM decides         | Its own attempt id plus the connector's reference                          |

**Connector call (recommended shape):** one attempt per call:

`charge(idempotency_key, vault_token, merchant_account_id, amount, currency, initiator: customer|merchant, sequence: initial|subsequent, stored_credential_reference?, three_ds_result?, descriptor?)` returns `{class: approved|pending|soft_decline|hard_decline|error, retry_advice?, raw_codes, connector_reference, stored_credential_reference?}`

- **Rejected option: the CRM sends an ordered list of merchant accounts and the connector cascades.** This would split ownership of caps, merchant health and the attempt ledger across two systems. Cascading from the CRM one call at a time costs one extra server-to-server round trip per retry.
- **Rejected option: the CRM API accepts card numbers and forwards them to the vault.** Any system that receives or transmits a card number is in PCI scope.
- **Rejected option (revised 2026-12-02, after reading the vault's PR 233 review): an inbound tokenizing proxy in front of the CRM API.** The vault already has a tokenize domain and a payment-token flow. A proxy would put the cardholder data environment in the path of every CRM call and tie it to CRM payload shapes, just to save raw-card merchants one call. Tokenize first, then call the CRM: this is the standard pattern for processors.
- **Existing card migration:** owned by the Vrio security team.

### Vault plan reviewed (PR 233, "shared gateway integration framework", reviewed 2026-10-19)

Already aligned with this design: `Idempotency-Key` on every money-moving route (24-hour claim), an append-only transaction ledger with state worked out from it, one send per call with no engine retry, `outcome_unknown` on transport faults, a per-gateway config engine replacing per-gateway adapters, `-gateway-credentials` (vault token → gateway token per merchant), merchant gateway secrets field-encrypted under their own key, and a `requires_action` → `complete` flow (3DS challenge).

What we will recommend they add is logged in **`03-vrio-vault-team-feedback.md`** (the live list, with status and the stored-credential detail). The snapshot below is as of 2026-12-02:

| # | Recommendation                                                                                       | Why                                                                                                                                                       | Priority |
|---|------------------------------------------------------------------------------------------------------|-----------------------------------------------------------------------------------------------------------------------------------------------------------|----------|
| 1 | Split `declined` into a decline category (soft / hard / do-not-retry) plus the network advice code, mapped in each gateway config next to the existing outcome rules | The CRM's retry policy depends on it. Card networks restrict retrying hard declines (Visa decline categories, Mastercard merchant advice codes). It also removes the CRM's per-gateway response-code tables | Before first renewal traffic |
| 2 | Stored-credential framework: the request carries the initiator (customer/merchant) and sequence (initial/subsequent); the vault keeps the network transaction ID per token and merchant and sends it on merchant-initiated charges | Required for card-on-file and recurring charges; affects approval rates and liability                                                            | Before first renewal traffic |
| 3 | The tokenize response returns card metadata: BIN (8 digits), brand, funding type, prepaid flag, issuer country, last 4, expiry | The CRM's eligibility and routing rules (BIN blocks, BIN priority, prepaid blocks, card-type routing) need it without touching card data              | Before first checkout    |
| 4 | Look up a payment by client reference or idempotency key after the 24-hour claim expires            | The CRM resolves `outcome_unknown` by reading the result, never by resending after the claim has gone                                                    | Before first checkout    |
| 5 | A merchant-credential write API, as the published contract their review lists as an open item (`OrgID`, `MerchantID`, `SubOrgID`, key, context) | The CRM's merchant administration screens are that writer; credentials go straight to the vault and are never stored by the CRM                         | Before first merchant    |
| 6 | Events out of the vault: async results, refunds or voids started at the gateway, disputes and chargebacks, token updates (account updater, network tokens) | Replaces the CRM's polling jobs (`chargebacks`, `fraud`, parts of `init_connection`); token metadata stays current                                  | After launch             |
| 7 | Tenant mapping: CRM tenant ↔ `OrgID`, CRM merchant account ↔ `MerchantID` and `SubOrgID`, agreed and written down | Both systems enforce isolation; the IDs must line up                                                                                                       | Before first merchant    |

**Leaves the CRM entirely:** 65 adapters (~50k lines), `get_card`/`store_card` and per-tenant KMS card encryption, `customers_card_merchant_token`, `customers_card_network_token`, the `gateway_response_code`, `gateway_response_avs`, `gateway_response_cvv` and `gateway_payment_methods` catalogs, and the `delete_inactive_customer_cards` batch job.

---

## 1. The outcome contract

What the system has to do, stated without reference to how it does it today.

**Input: a charge obligation.** The obligation carries:
- who pays (customer, payment instrument token)
- how much and in what currency
- why (checkout, renewal cycle N, a retry of a previous attempt, a manual charge, a capture of an earlier authorization)
- context the rules need: campaign, items, card BIN and type, attempt number, 3DS result

**Loop, until it reaches a terminal state:**

| Stage       | Question it answers                                     | Possible results                                                               |
|-------------|---------------------------------------------------------|--------------------------------------------------------------------------------|
| Eligibility | May this obligation be charged at all, right now?       | allow / block (reason)                                                         |
| Route       | Which merchant accounts, in which order?                | ordered candidate list / no merchant (reason)                                  |
| Execute     | Charge one candidate                                    | gateway response (raw)                                                         |
| Classify    | What does the response mean?                            | approved / pending / soft decline / hard decline / gateway error               |
| Decide      | What happens next?                                      | retry now on the next candidate / retry at time T with policy P / terminal      |

**Terminal states:**
- approved
- pending (101/102: gateway async)
- blocked before routing
- no merchant available
- declined, final

A final decline cancels the subscription and may send a decline notice.

**Output: one event per state change.** Everything else reacts to those events: subscription status, next cycle scheduling, shipments, rewards, gift cards, notifications, pixels and CPA, tax commit, outbound pushes.

---

## 2. How the current code implements each stage

### 2.1 Eligibility

Checkout (`process_order`), in this order:

| # | Check                                                    | Source                                                    |
|---|----------------------------------------------------------|-----------------------------------------------------------|
| 1 | State/item restriction — **only for tenants `hemper`, `demo`** | `check_subdomain(['hemper','demo'])`                 |
| 2 | Prepaid card blocked on the campaign                     | `campaign_prepaid`, `card_prepaid`                        |
| 3 | Campaign BIN block                                       | `bin_profiles_bin`                                        |
| 4 | "No payment method" allowed                              | `_validate_payment_method_id`                             |
| 5 | Fraud connection pre-check                               | `check_fraud_connection`                                  |
| 6 | Buy-now-pay-later (Afterpay 11, Klarna 12, Sezzle 14) not allowed on recurring offers | hard-coded IDs                 |
| 7 | 3DS authentication, before routing so a 3DS-aware route can see the result | `check_3ds_connection`                   |

Offer-level rules (one per customer, one per card, discount and gift card validity, address) run earlier, during order construction: `_validate_order_offers`, `valid_one_per_card`, `valid_discount_code`.

Renewals (`transaction_can_process`, per its documented rule list), checked by the batch sweep before each charge:
- connection process level
- company past due (`COMPANY_STATUS > 3`)
- merchant active
- merchant cap
- maximum rebills
- initial and rebill BIN blocks
- consent required
- most recent transaction on the subscription

A failing renewal is **skipped**, not rerouted, and is considered again on the next sweep.

### 2.2 Route (`Routing::campaign_route_merchants` → `route_merchants`)

Override paths come first. Each still checks the merchant BIN block and the monthly processing limit:
1. Merchant passed in: from the previous transaction, or `$_POST['merchant_id']`
2. The campaign has a fixed merchant (`payment_type_id = 2`)
3. Otherwise use the route: `campaign.route_id`, or `$_POST['route_id']`

The route pipeline: the candidate set is the route's merchants that accept this payment method and card type. Then:

| Step | Filter / ordering                                                                                       | State it reads                                                       |
|------|---------------------------------------------------------------------------------------------------------|----------------------------------------------------------------------|
| 1    | Max attempts per order on this route                                                                    | last attempt row                                                     |
| 2    | Customer merchant groups: include group merchants the customer has **no** approved order on; exclude the rest | one `transactions` query per group merchant                   |
| 3    | Reattempt restriction: exclude merchants sharing a field (e.g. processor) with merchants already used by this customer | `transactions` by customer                            |
| 4    | Route BIN block per merchant                                                                            | `routes_merchant` → bin profile                                      |
| 5    | Item routing: force or exclude merchants by the items in the cart                                       | `routes_merchants_items`                                             |
| 6    | Caps: drop merchants at their cap for the timeframe                                                     | **COUNT over `transactions` per capped merchant, every decision**    |
| 7    | Merchant group fallback (decline or fall back to the full route)                                        | `merchant_group_fallback_type_id`                                    |
| 8    | 3DS rules                                                                                               | order 3DS result                                                     |
| 9    | BIN priority                                                                                            | BIN lists                                                            |
| 10   | Priority                                                                                                | route merchant priority                                              |
| 11   | Connection priority: an outside routing service (e.g. LTVx) can block the order or force an ordered cascade | external call                                                    |
| 12   | Pick one by the route type: round robin (1), volume (2), weight (3), `zamcrm1` (4)                       | round robin = **looks up the last transaction on the route**        |

Each decision writes a `routes_log` row with the full reasoning as JSON, and copies `route_id` and `route_log_id` onto the order.

### 2.3 Execute

- `process()` loads one gateway adapter by `gateway_id` (or the dunning connection's adapter) and calls `{sale|auth|capture|void}` on it.
- **65 adapters, ~50k lines, live in this repo** under `libraries/gateway/`.
- A zero-amount void and a $0 first charge (gateway 23) skip the gateway.
- No idempotency key is passed to the gateway. The only guard against a double charge is a `date_complete` check at the top of `process()`, read without a lock.

### 2.4 Classify

- `response_code`: 100 approved, 101/102 pending, 200 declined.
- Hard declines: a per-gateway table, `gateway_response_code.gateway_hard_decline`, seeded by 96 migrations.
- Dunning stop codes: `dunnings_codes`.
- Merchant kill codes: `merchants_responses_codes`. One matching response **deactivates the merchant immediately** and emails a list.

### 2.5 Decide

**At checkout (live, same request): `checkout_route_reattempt`**
- If the route has `route_reattempt`, it loops up to `route_reattempt_max` times.
- Each pass excludes the merchant that just declined, or jumps to one configured fallback merchant, and re-runs the router.
- It stops early on a hard decline or when no merchant is left.
- An outside routing service can replace the loop with its own ordered cascade.

**On a renewal decline (deferred, via a new scheduled row): `schedule_transaction`.** First match wins:
1. **Outside dunning connection** (merchant has `merchant_dunning_id`; FlexPay or FlexFactor): on the first attempt the connection returns the next date. Otherwise the gateway's `next_attempt_date` is used. No date means cancel. FlexPay "engaged recovery" can also reschedule or cancel from inside `process()`.
2. **Child merchant** (card type 2 only): retry 1 hour later on the child merchant.
3. **Offer dunning schedule** (`dunnings_cycle`, keyed by attempt number):
   - No schedule on the offer: cancel the subscription, and send the decline notice if one is configured.
   - No step for this attempt number: cancel.
   - A stop code or hard decline: cancel.
   - Otherwise the next row's date is set by the step's delay (days or a named timeframe) plus trigger-hour rules (`-1`…`-7` have special meanings). The step may also set a discount and a merchant override, and a "sticky merchant" flag keeps a successful retry merchant.
   - Non-card payment methods never change merchant.
   - Gateway 47 (FlexFactor) reuses the last declined merchant.

**On approval:**
- Schedule the next cycle: timeframe or day count, trigger-hour rules, cycle looping, and complete if final.
- Handle the auth/capture variants: authorize ahead of the next charge, auto-capture, schedule on capture.

**Merchant health:**
- Immediate kill on configured response codes.
- A route-level automatic deactivation when the last N first attempts all declined (look-back at most 7 days).
- A fallback merchant when a merchant is inactive at reactivation time.

### 2.6 Side effects (all inline, in the same call, after the result is saved)

- Order and subscription status
- Shipments (declined → status 7; approved → pending post; create if missing)
- Item quantities
- Gift card creation
- Rewards and balance release
- Up to four kinds of notification (offer, charge, initial charge, gift claim)
- Pixels and CPA, with a random-percentage gate
- Postbacks
- Tax commit
- Paysafe-specific emails (gateway 18)
- A push event to integrations
- Storing card and merchant tokens
- Fees, bank batch and deposit dates
- USD conversions of 8 amount fields

---

## 3. What must not carry over (each one seen in the code above)

| # | Issue                                                                                               | Where                                                              | Consequence                                                                                  |
|---|-----------------------------------------------------------------------------------------------------|--------------------------------------------------------------------|----------------------------------------------------------------------------------------------|
| 1 | Renewals don't re-route at charge time: the merchant is chosen when the row is created, and failing eligibility only skips | `process()` uses `transaction->gateway_id`; `transaction_can_process` | A capped or unhealthy merchant parks renewals until someone intervenes                   |
| 2 | Caps and round robin come from history queries, with no reservation                                 | `_check_cap`, `round_robin`                                        | Concurrent checkouts overshoot caps; round robin repeats; cost grows with `transactions`     |
| 3 | No idempotency on the gateway call, and the batch lock isn't atomic                                 | `process()` top check; `check_status`                              | Overlapping runs can charge one row twice. **Check in data:** `gateway_response_text` is appended to, so a double-processed row carries two responses |
| 4 | Retry policy is spread over four mechanisms with different rules                                    | checkout reattempt, outside dunning, child merchant, offer dunning | Hard to predict, test or explain to a merchant                                               |
| 5 | Side effects run inline with the charge                                                             | `_process_result`, `process()`                                     | One failing notification or tax call happens after the money moved; no retry for that side effect |
| 6 | Tenant-specific code branches                                                                       | `hemper`, `abs`, `nefertiti`, `admin`, route type `zamcrm1`        | Behavior varies per tenant in code, not configuration                                        |
| 7 | Magic IDs                                                                                           | gateways 18, 23, 47; connection type 89; card type 2; payment methods 2, 5, 11, 12, 14 | Meaning lives in people's heads                                          |
| 8 | The library reads `$_POST` deep inside routing                                                       | `campaign_route_merchants`, `checkout_route_reattempt`             | Routing depends on how the request was shaped; can't call it cleanly from a worker           |
| 9 | One bad response deactivates a merchant permanently                                                 | `check_merchant_decline_code`                                      | No half-open state, no automatic recovery                                                     |
| 10| The ledger row is mutated: the result overwrites the scheduled row, and response text is concatenated | `_process_result`                                                | No clean attempt history; amounts converted to USD at write time                             |
| 11| Gateway adapters and card decryption inside the CRM                                                 | `libraries/gateway/` (65 files), `get_card`                        | The whole CRM is in PCI scope; resolved by section 0                                          |
| 12| Processor portal passwords stored and shown in plain text                                           | `merchants.portal_password`; `Fields.php` ~35459: `input_type text`, value filled back into the form, `admin_only FALSE`, `export => merchants.portal_password`; `merchants_revision` copies the row | Readable by any user who can edit merchants, and exportable. Fix in the current system now; in the rebuild these move to the connector's secret store |

---

## 4. Target design

> **Update (doc 05):** wherever this section says `charge_obligation`, read `invoice` (with `invoice_line`). The payment workflow runs per invoice whose collection method is automatic charge. Invoices sent on terms use the same engine with a reminder, late fee and credit-hold policy instead of card retries.

### 4.1 Data: separate what is owed from what was tried

| Entity              | Meaning                                                                              | Mutability                       |
|---------------------|--------------------------------------------------------------------------------------|----------------------------------|
| `charge_obligation` | One amount owed: subscription cycle N, a checkout, a manual charge                   | Status moves forward only        |
| `payment_attempt`   | One gateway call: merchant, request, response, classification, idempotency key        | **Append-only** (ledger)         |
| `retry_plan`        | The next action for an open obligation (time, merchant preference, discount)         | Replaced as the plan changes     |
| `policy_version`    | Eligibility, routing, classification and retry rules as versioned data               | Immutable per version            |
| `merchant_counter`  | Live cap and round-robin counters per merchant, per window                           | Atomic increment with reservation |
| `merchant_health`   | Rolling outcome window per merchant (circuit breaker: closed / open / half-open)     | Updated from attempt events      |

Every attempt records the `policy_version` it ran under, so "why did this go to merchant X" can always be answered. Today that answer lives only in `routes_log` JSON.

### 4.2 Logic: four pure functions plus one executor

1. `eligibility(obligation, context, policy) → allow | block(reason)`
2. `route(obligation, candidates, counters, health, policy) → ordered plan`. The plan is the cascade, so a checkout can run it immediately and a renewal re-runs routing at charge time, with "sticky merchant" as a preference rather than a fixed field.
3. `classify(gateway_response, policy) → approved | pending | soft | hard | error`
4. `next(obligation, attempts, classification, policy) → retry_now(candidate) | retry_at(time, preferences) | terminal(reason)`

These four replace the four retry mechanisms and the tenant branches. Outside services (fraud, 3DS, LTVx-style routing, FlexPay-style dunning) plug in as optional steps that return the same shapes.

The executor is a durable workflow per obligation:
- run the four functions
- call the gateway service with an idempotency key (`obligation_id` + attempt number)
- write the attempt
- emit the event
- for `retry_at`, set a durable timer

There is no table sweep. Work is driven by timers that fire when an obligation is due.

### 4.3 Side effects move to event subscribers

Subscription status, next-cycle creation, shipments, rewards, gift cards, notifications, pixels, postbacks, tax and integration pushes each subscribe to `attempt.approved`, `attempt.declined` and `obligation.terminal`, with their own retries and dead-letter queue. The charge path does only the charge.

### 4.4 Rules as data

Eligibility checks, routing filters, retry schedules and classification tables become one versioned policy document per tenant, edited in the SPA and validated against a schema. That ends three things:
- shipping gateway and response-code catalogs as migrations (96 + 106 + 113 migration writes today)
- tenant-specific `check_subdomain` branches
- magic IDs

Candidate rule languages, to decide later:
- **CEL:** typed, sandboxed, fast, with libraries in Go, Java and JavaScript. Leading candidate.
- **JSON Logic:** simple and portable, but weak typing.
- **Plain configuration:** the current approach; simplest, but every new rule shape needs code.

### 4.5 Executor options (decide after Phase 2 volume and cost numbers)

| Option                                                        | For                                                                     | Against                                                                         | Status                  |
|---------------------------------------------------------------|-------------------------------------------------------------------------|---------------------------------------------------------------------------------|-------------------------|
| Postgres-backed durable workflow (a DBOS-style library, or a small custom one) plus a timer queue | One store for state, ledger and queue; cheapest; easy to test locally   | We own the scheduler behavior; needs care at high volume                         | **Leading**             |
| AWS Step Functions Standard plus EventBridge Scheduler       | Managed; waits up to a year; visual history                              | Billed per state transition (list price about $25 per million, to verify); lock-in; local testing is weaker | Candidate     |
| Temporal (Cloud or self-run)                                  | Best-in-class durable execution; strong SDKs                             | Cloud cost per action, or a cluster to operate                                  | Candidate if volume is large |
| Step Functions Express                                        | Cheap per execution                                                       | 5-minute limit: can't hold a multi-day retry wait                               | Rejected                |
| Keep a periodic sweep, with a better index and a row limit   | Smallest change                                                           | Cost still grows with history; still polls; still needs a real lock             | Rejected                |
| Kafka-based saga                                              | Very high throughput                                                       | Heavy to operate for this volume; the order guarantees we need are per obligation, which a database gives cheaply | Rejected |

### 4.6 Counters and health

- **Caps and round robin:** one atomic row per merchant per window, with a reservation taken when routing picks a merchant and released if the attempt never happens. Postgres `UPDATE … RETURNING` or a DynamoDB conditional update. This replaces both COUNT queries and the nightly `cache_merchants` job.
- **Merchant health:** a rolling window with circuit-breaker states. Kill codes open the breaker instead of permanently deactivating, and a half-open probe allows automatic recovery.

---

## 5. Open questions

1. **Gateway boundary:** settled in section 0. The vault's PR 233 already provides idempotency and an outcome-unknown result. The seven recommendations in section 0 go to the vault team. Card migration belongs to the security team.
2. **Double charges:** count rows in `transactions` whose `gateway_response_text` holds two gateway responses, or two completed attempts with the same `order_offer_id` and cycle and both approved. That shows whether issue 3 has happened in production.
3. **Policy usage:** per tenant, which route types, dunning mechanisms and outside services (LTVx, FlexPay, FlexFactor) are actually configured? Read-only queries on `routes`, `dunnings`, `connections`.
4. **Volume:** attempts per day, and the retry share. This decides the executor choice.

## 6. Next steps

- Read the order and subscription lifecycle (`_order_id`, `_order_offers`, `_transaction_id`, cancel, pause, reactivate, swap) to complete the obligation model.
- Draft the policy document schema from the configuration tables listed in 2.1–2.5.
