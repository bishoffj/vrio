# Vrio Teams — Feedback Log

Running log of recommendations for Vrio's teams. Most of it is for the vault and gateway connector project; the infrastructure team's section is at the end. Vault-team items were collected while designing the CRM rebuild. **Status: not yet shared.** It will be worked through with that team. Their plans are input, not fixed: we design for best practice, and the vault team owns card risk.

Baseline reviewed: PR 233 "shared gateway integration framework" (review dated 2026-10-19, `https://claude.ai/artifact/Do3njBVsBPXwRShZPrsdkn`).
CRM-side context: `02-payment-orchestration.md`, section 0.

---

## Already aligned (no ask)

- `Idempotency-Key` on every money-moving route (24-hour claim, replay, mismatch)
- An append-only transaction ledger, with payment state worked out from it on read
- One gateway send per call; no retry inside the engine (the CRM owns retry policy)
- `outcome_unknown` recorded and paged on transport or parse faults after sending
- One config-driven engine replacing per-gateway adapters
- `-gateway-credentials`: vault token → gateway token per merchant
- Merchant gateway secrets field-encrypted under a separate key, bound to `{OrgID, MerchantID, SubOrgID}`
- `requires_action` → `complete` (3DS challenge)
- Raw-card merchants: tokenize with the vault first, then call the CRM with the token. **No tokenizing proxy in front of the CRM** (rejected 2026-12-02: it puts the cardholder data environment in the path of every CRM call to save one call).

## Recommendations

| # | Recommendation | Why | Needed by | Status |
|---|----------------|-----|-----------|--------|
| 1 | Split `declined` into a decline category (soft / hard / do-not-retry) plus the network advice code, mapped in each gateway config beside the existing outcome rules | The CRM retry policy depends on it; card networks restrict retrying hard declines (Visa decline categories, Mastercard merchant advice codes); it removes the CRM's per-gateway response-code tables | First renewal traffic | Open |
| 2 | Stored credentials (detail below): the vault keeps the **network** transaction ID per token and merchant and sends it on merchant-initiated charges. The CRM passes one flag saying whether the customer is present (checkout or portal) or the charge is scheduled (renewal or retry) | Required for card-on-file and recurring charges; affects approval rate and liability; must survive re-routing between gateways | First renewal traffic | Open |
| 3 | The tokenize response returns card metadata: BIN (8), brand, funding type, prepaid flag, issuer country, last 4, expiry | CRM eligibility and routing rules need it without touching card data | First checkout | Open |
| 4 | Look up a payment by client reference or idempotency key after the 24-hour claim expires | The CRM resolves `outcome_unknown` by reading the result, never by resending | First checkout | Open |
| 5 | A merchant-credential write API, as the published contract their review lists as open (`OrgID`, `MerchantID`, `SubOrgID`, key, context) | The CRM's merchant administration screens are that writer; credentials go straight to the vault | First merchant | Open |
| 6 | Agree and write down the tenant mapping: CRM tenant ↔ `OrgID`, merchant account ↔ `MerchantID` + `SubOrgID` | Both systems enforce isolation; the IDs must line up | First merchant | Open |
| 7 | Events out of the vault: async results, refunds or voids started at the gateway, disputes and chargebacks, token updates (account updater, network tokens) | Replaces CRM polling jobs (`chargebacks`, `fraud`, parts of `init_connection`); keeps token metadata current | After launch | Open |

### Added 2026-12-02 (from ScriptGate's FOUNDING §6 and its VRIO install guide)

| # | Recommendation | Why | Needed by | Status |
|---|----------------|-----|-----------|--------|
| 8 | Accept a `risk_context` on each charge (shopper IP, browser language, device-check ID, stable device ID, login ID, ScriptGate verdict and flags) and carry it into the authorization; if Visa IDX needs card data or feeds authorization field 126.9, the vault makes the IDX call | Today none of these reach the order, so VRIO can't send them; the order post comes from a server, so the IP VRIO sees is AWS's. These win disputes (Compelling Evidence 3.0) and feed the network's device check | First checkout | Open |

### Added 2026-12-03 (Vrio Billing is vault-agnostic; see `docs/decisions.md`)

| # | Recommendation | Why | Needed by | Status |
|---|----------------|-----|-----------|--------|
| 9 | A mode in the gateway configuration engine that sends the gateway request through a merchant's own vault proxy (Basis Theory, Evervault): the request carries that vault's placeholders where the card goes, and the merchant's proxy key is stored like other merchant gateway secrets | Merchants whose team requires their own vault can use Vrio Billing without the card leaving that vault, and without a second set of gateway adapters | First merchant with its own vault | Open |
| 10 | Say whether the Payment API will call a Vrio Billing decision endpoint on customer checkouts (PR 233 as reviewed takes the merchant account as input and makes one send; it calls no routing service) | Decides whether the optional checkout fast path is worth building; Vrio Billing drives the loop either way | Before Phase 0 latency test (T7) | Open |
| 11 | Say whether a single-use payment token (`tok_`, removed when redeemed in PR 233) can be used for a second attempt on another gateway, or whether the card must be stored first | A decline on the first gateway is retried on a second within the same checkout | First checkout | Open |

## Detail: stored credentials (#2)

**What the current CRM does (measured 2026-12-02):**
- 26 of the 65 adapters in `application/libraries/gateway/` send stored-credential fields; 39 send none.
- Some adapters make it opt-in per merchant (NMI: "pass Stored Credentials (CIT/MIT)" checkbox).
- CIT or MIT comes from the cycle number: cycle 1 = `initiated_by customer`, `stored_credential_indicator stored`; cycle 2 and later = `merchant`, `used`.
- `initial_transaction_id` = the **gateway's** transaction ID (`gateway_response_id`) of the first successful transaction for that order and merchant (`Transaction_m::transaction_load_first`).
- Subscriptions started outside Vrio pass `external_recurring` with `gateway_initial_transaction_id` or `vrio_transaction_id` in the POST.

**Why the rebuild needs more than that:**
- **Re-routing:** the target design re-routes renewals at charge time. A gateway's own transaction ID is meaningless to a different gateway. The reference that carries across is the network's (Visa transaction identifier, Mastercard trace ID), which the vault should capture from the initial customer-initiated approval and store per token and merchant. Portability across acquirers per network: to confirm with the vault team.
- **Cycle number isn't the right signal:** a customer-present upsell on cycle 3, or a customer updating their card in the portal, is customer-initiated; a dunning retry of a declined cycle 1 is merchant-initiated. The CRM knows which applies and sends it as a flag; the vault turns that into each gateway's fields.
- **Coverage:** applied for every gateway config, not per-merchant opt-in.
- **Imported subscriptions:** a documented way to seed a network transaction ID for a subscription that started elsewhere, replacing the `$_POST` path.

---

## Vrio infrastructure team: cut the current bill while the rebuild runs

**Added 2026-12-03. Status: not yet shared.** The current CRM keeps running until merchants move over (rebuild Phase 4), so its bill is worth tuning now. None of this changes application code. JB has no access to Vrio AWS, so this team would do it.

**Baseline:** November 2026, ~$21.3K a month: AWS $16.8K, of which the database (RDS) is $10.9K (65%), plus ~$4.5K Firebolt (doc 09).

### Data request (needed first; read-only)

| # | What | Why |
|---|------|-----|
| A | RDS per cluster and instance: instance class, count, Aurora storage type (Standard or I/O-Optimized), CPU and memory use over 30 days, read and write I/O counts, storage size, backup and snapshot storage | Shows whether the $10.9K is oversized instances, I/O charges or storage |
| B | Cost Explorer November 2026 grouped by usage type for RDS, EC2-Other, CloudWatch and "Others" | Splits the bill into fixable lines |
| C | Existing Reserved Instances or Savings Plans, and their coverage | Whether steady capacity is paying on-demand prices |
| D | CloudWatch log groups with size and retention setting | Log storage that never expires is a common silent cost |
| E | Firebolt engine size, run schedule and monthly cost breakdown | The full-snapshot load may run more often than reports need |
| F | Monthly volumes: charges, renewals, declines and API calls | Defines "transaction" for the cost model (doc 09 open question) |

### Tuning to review once the data is in

| # | Lever | Likely effect (estimated badly) | Risk |
|---|-------|---------------------------------|------|
| 1 | Right-size database instances to measured use; remove idle replicas | Large if instances run mostly idle | Low; reversible |
| 2 | Reserved pricing for the steady base (1 year, since the rebuild retires it) | Roughly a third off that portion | Commitment outlives the system if migration is fast; keep it to the steady minimum |
| 3 | Aurora I/O-Optimized if I/O is more than about a quarter of the database bill | Removes per-request I/O charges | Low; switchable |
| 4 | Expire old snapshots and manual backups beyond policy | Small to medium | Confirm retention rules first |
| 5 | Log retention (30 days hot, then archive) and lower log levels | Most of the $649 CloudWatch line | Low |
| 6 | Run the Firebolt full-snapshot load less often, or only for tables reports use | Part of the ~$4.5K | Reports become less fresh |
| 7 | Remove unused ElastiCache, NAT traffic and marketplace image fees where possible | Small | Low |

**Combined guess:** 20–40% off the database line and a few hundred dollars elsewhere, estimated badly. The data request replaces the guess with a number.

**Not proposed:** changing the application, moving it into Workspace, or splitting it up. Those cost engineering time without touching the database bill, and the rebuild replaces it anyway.

---

## Change log

- 2026-12-02: created from the PR 233 review and the CRM payment-flow review. Card migration assigned to the Vrio security team (not a vault ask).
- 2026-12-03: added the infrastructure team section (cost tuning of the current system and data request); retitled to cover all Vrio teams.
- 2026-12-03: added items 9 to 11 after the decision that Vrio Billing is vault-agnostic and drives the attempt loop.
