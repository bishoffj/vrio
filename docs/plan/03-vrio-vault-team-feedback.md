# Vrio Vault Team — Feedback Log

Running log of recommendations for the Vrio vault and gateway connector project, collected while designing the CRM rebuild. **Status: not yet shared.** It will be worked through with that team. Their plans are input, not fixed: we design for best practice, and the vault team owns card risk.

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

## Change log

- 2026-12-02: created from the PR 233 review and the CRM payment-flow review. Card migration assigned to the Vrio security team (not a vault ask).
