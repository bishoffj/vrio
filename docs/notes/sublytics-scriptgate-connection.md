# ScriptGate connection for the old Vrio CRM (Sublytics): design, not built

Prepared 2026-12-04 from sublytics `0a3a5a6db` and scriptgate `72d251b`, both read only. For the Vrio team to build in Sublytics; nothing here is written into either repository.

## Goal

At checkout, Sublytics asks ScriptGate, server to server, about the shopper's device token and refuses the payment attempt before any gateway is called when ScriptGate says the visitor is a bot, or the token was already used for another attempt.

## What already exists (measured)

**ScriptGate.** `POST https://api.scriptgate.app/v1/sites/{site}/verify` (`lambdas/ss_verify/handler.py`):
- Auth: `Authorization: Bearer <site secret key>`, scope `verify`, one key per site and environment.
- Body: `{"token": "<device token>", "attempt": "<our attempt reference>"}`; nothing else is accepted (`unknown_field`). `attempt` matches `^[A-Za-z0-9._:-]{1,128}$`. Body at most 4,096 bytes.
- The token is single use and lives 10 minutes. The first check claims it. A later check naming the same `attempt` within the token's life is a retry (allowed); any other later check is a replay. The site setting `risk.reuse` either refuses replays (default: answer `{"valid": false, "reason": "replayed"}`) or reports them (`replayed: true` in a valid answer).
- Valid answer: `valid`, `device_session_id`, `verdict` (`human`, `suspect`, `bot`, `agent`, `unscored`), `score`, `codes`, `checks`, `uses`, `replayed`, `risk_flags` (`blocked`, `tampering`, `replayed`, `token_limit_reached`), `reasons`, `env`, `expires_at`.
- Invalid answer: `{"valid": false, "reason": ...}`, reasons `malformed`, `bad_signature`, `expired`, `wrong_site`, `env_mismatch`, `unknown_kid`, `session_not_found`, `token_invalid`, `replayed`. HTTP 200 for both; 401 bad key; 400 bad body; 503 unavailable.
- ScriptGate refuses nothing on flags or verdicts itself ("rule 10"); the merchant's server decides. That decision is what this connection adds.

**Sublytics.**
- Connections are classes in `application/libraries/connection/`, registered by a migration that inserts one `connection_type` row (`connection_type_class`, `connection_type_category_id` 3 = fraud), with settings in `connection_api_key_1`... and `test_mode` on the connection.
- Checkout calls `Sublyticsbilling::check_fraud_connection` from `process_order`, after fraud and blacklist, BIN and prepaid blocks, and before routing (`_merchant`) and any gateway call. It loads the campaign's single `fraud_connection_id`, calls `<class>->pre_check($connection, $order, $total, $items, $post_data)`, refuses when `success` is false (validation code `order_precheck_fail`), and stores the answer in `orders_fraud` through `save_order_fraud` (`fraud_transaction_id`, `fraud_status` A/R/D, `fraud_score`, `fraud_response`).
- The hook only runs for card and wallet payments (`payment_method_id` 1, 3, 4), with a stored card, not on captures, and only when the connection's "pre-auth" setting (`connection_api_key_5`) is on.
- Checkout pages get a connection's browser script from `checkout_pixel($connection, $session_id)` (`CartUtilv2.php` line 1221, keyed by the cart token). Orders carry `session_id` (Kount 360 sends it as `deviceSessionId`).
- Reference connectors: `Nofraud.php` (729 lines: `fields`, `request`, `test`, `checkout_pixel`, `pre_check`, `post_check`, `push_event`), `Kount360.php`.
- `models/Connection_m.php` has no encryption: connector API keys are stored as entered (password inputs only mask the screen).

## Design

### Where it runs: an account-wide inbound payment block (JB, 2026-12-04)

ScriptGate is not a campaign's fraud connection. It is one connection per account, listed under **Other** (connection type category 11, beside Webhook), that guards every inbound payment attempt on every campaign.

- **Only one:** `Connection::doAdd` refuses a second one, the way it already refuses a second Google Drive connection (type 72, line 617).
- **One insertion point covers checkout:** every new charge attempt reaches `Sublyticsbilling::process_order`, through `create_attempt_order` (`order/doAddProcess`, `order/doAuth`) or `attempt_charge` (`order/doProcess`, `order/doProcess3ds`, and through `config/routes.php` the PayPal, Afterpay and Sezzle completions). The guard is the first check in `process_order`, before fraud (`check_fraud_connection`, line 1103), 3D Secure and routing, so a refused attempt costs no Kount call, no authentication and no gateway call.
- **Skipped:** captures (transaction type 7, `order/doCapture` at `Order.php` line 913), renewals and other batch charges (run from the command line, no shopper and no token), and test cards on production as the fraud check does.
- **Card added without an order:** `Customer::doAddCard` (line 3566) authorises the card at a gateway, a second card-testing route; the same guard is called there.
- Rejected: the campaign's fraud connection (one per campaign, so a merchant would lose Kount or NoFraud; and the fraud hook skips PayPal, buy-now-pay-later and orders without a stored card); a per-campaign setting like 3D Secure's `threeds_connection_id` (a block tool that can be left off a campaign is a gap bots find).

### The connector: `application/libraries/connection/Scriptgate.php`

| Method | Does |
|---|---|
| `fields($connection)` | Publishable key (the key in ScriptGate's page tag; today the site ID `site_<env>_…`, planned `sg_pk_…`); secret key `sg_sk_<test|live>_…` (password input); environment (test or live, from `test_mode`); verdicts to refuse (default `bot`, `agent`); flags to refuse (default `replayed`, `blocked`, `tampering`); require a token (default off while pages are being instrumented); timeout in milliseconds (default 800) |
| `checkout_pixel($connection, $session_id)` | ScriptGate's page script for the site, so the checkout page can obtain a device token |
| `pre_check($connection, $order, $total, $items, $post_data)` | Reads `scriptgate_token` from the posted checkout. Calls verify with `attempt` = `order-<order_id>`. Returns the fraud-answer shape below. Never logs the token or the key |
| `test($connection)` | Calls verify with a dummy token and expects 200 with `valid: false` (key and site are right) rather than 401 |
| `post_check(...)` | Nothing for now (ScriptGate has no outcome endpoint for merchants) |

Answer mapping (returned to `process_order` and saved by `save_order_fraud`):

| ScriptGate answer | `success` | `status` | Shopper message (generic, never the reason) |
|---|---|---|---|
| `valid: false`, reason `replayed` | false | D | "We couldn't verify this checkout. Please refresh the page and try again." |
| `valid: false`, any other reason, and "require a token" on | false | D | same |
| `valid: false`, any other reason, "require a token" off | true | R (logged for review) | — |
| `valid: true`, verdict in the refuse list, or a flag in the refuse list | false | D | same |
| `valid: true`, otherwise | true | A | — |
| No token posted | "require a token" on: false, D; off: true, no call | | |
| 401, 400, 503 or timeout | true, R (checkout continues; flagged for review) | | |

Stored: `fraud_transaction_id` = `device_session_id`; `fraud_score` = `score`; `fraud_response` = the answer without the token. New validation codes `scriptgate_refused` and `scriptgate_unavailable` so API callers can tell this refusal from a fraud score.

### Other changes in Sublytics

1. Migration: insert `connection_type` (next free ID, name ScriptGate, class `scriptgate`, category 11 Other, inactive until released). No campaign column.
2. `Connection::doAdd`: refuse a second ScriptGate connection; a helper `get_scriptgate_connection()` (like `get_google_drive_connection()`) returns the account's active one.
3. `Sublyticsbilling::process_order`: call `check_inbound_block` first; on refusal, write an order note and return the decline the way the fraud check does. Also called from `Customer::doAddCard` before the card is authorised.
4. `CartUtilv2`: also render the ScriptGate connection's `checkout_pixel` on Vrio checkout pages, and post the token as `scriptgate_token`.
5. Order fields: accept `scriptgate_token` on `order/doAddProcess`, `order/doProcess` and `order/doProcess3ds` (form field sets `order_place` and the process sets), never stored.
6. `api.vrio.app`: add `scriptgate_token` to the request schemas of `POST /orders` and `POST /orders/{order_id}/process` and forward it (a change in `vrio-api`).
7. Secret key: store it encrypted with the existing `Kms` library rather than in a plain `connection_api_key_*` column; this connector holds a key that can verify every token for the site.

### Tests (each with a mutant that must fail them)

- Mapping: every row of the table above, against recorded ScriptGate answers. Mutant: treat `replayed` as allowed.
- The token and key never appear in logs or `fraud_response`. Mutant: log the request body.
- Timeout and 503 let checkout continue and flag the order. Mutant: refuse on timeout.
- Order of hooks: a refused bot check makes no fraud-connection call and no gateway call. Mutant: swap the two calls.
- Retry versus replay end to end against ScriptGate's test environment: the same order retried within 10 minutes passes; the same token on a second order is refused.

### Rollout

1. Report only: the connection on, refuse lists empty, "require a token" off. Compare ScriptGate verdicts with Kount scores and chargebacks for two weeks.
2. Refuse `replayed` only.
3. Add `bot` and `agent`, then `blocked` and `tampering`, per merchant.
4. "Require a token" per campaign once its pages are instrumented.

### Settled with JB (2026-12-04)

- **ScriptGate unavailable** (timeout, 503, network error): checkout continues. The attempt is allowed, logged and the order flagged for review (`fraud_status` R). Not a setting for now.
- **Exclusions:** no per-campaign off switch. A future exclusion list on the ScriptGate connection itself (for example campaigns or sources it skips) is possible; not designed yet.
- **Next step:** JB asks the Vrio team for development access to build and test it together, then the patch is written for their review.

### Open questions

- Latency budget: ScriptGate verify adds a network call to checkout; agree the timeout (proposed 800 ms) with the ScriptGate team.
- Should ScriptGate receive the outcome (approved, declined, chargeback) to improve verdicts? It has no endpoint for that today.
- ScriptGate's "vault gate" (Track E in `docs/RISK-CHECKS.md`: the vault asks ScriptGate before tokenizing a card) would refuse earlier, at card entry, inside Vrio Payments. This connection and the vault gate are complementary.

## The same check in the rebuild (Proposal v1)

The verify answer is one input to the decide step at checkout, next to the merchant's rules: decide (refuse or continue), record the verdict as a fact on the attempt, instruct nothing when refused. The contract above (token in, attempt reference, verdict and flags out, refuse lists as merchant settings) carries over unchanged.
