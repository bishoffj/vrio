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

### Where it runs: a second hook, not the fraud connection

Recommended: a new campaign setting `bot_connection_id` and a call to `check_bot_connection` in `process_order` immediately **before** `check_fraud_connection`.

- Rejected: making ScriptGate the campaign's fraud connection. A campaign has one, so a merchant would have to choose between ScriptGate and Kount, NoFraud or Whitepages; and the fraud hook skips PayPal, buy-now-pay-later and orders without a stored card, which is where bots also test.
- Running first means a bot is refused before Sublytics pays for a Kount call or a 3D Secure authentication.
- Retries and gateway cascades (`checkout_route_reattempt`) happen after this point in the same request, so the check runs once per attempt.

### The connector: `application/libraries/connection/Scriptgate.php`

| Method | Does |
|---|---|
| `fields($connection)` | Site ID; secret key (password input); environment (test or live, from `test_mode`); verdicts to refuse (default `bot`, `agent`); flags to refuse (default `replayed`, `blocked`, `tampering`); require a token (default off while pages are being instrumented); on ScriptGate error or timeout: allow or refuse (default allow); timeout in milliseconds (default 800) |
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
| 401, 400, 503 or timeout | per the error setting (default true, R) | | |

Stored: `fraud_transaction_id` = `device_session_id`; `fraud_score` = `score`; `fraud_response` = the answer without the token. New validation codes `scriptgate_refused` and `scriptgate_unavailable` so API callers can tell this refusal from a fraud score.

### Other changes in Sublytics

1. Migration: insert `connection_type` (next free ID, class `scriptgate`, category 3, inactive until released); add `campaigns.bot_connection_id`.
2. `Fields.php` (campaign): the `bot_connection_id` select, listing active ScriptGate connections.
3. `Sublyticsbilling::process_order`: call `check_bot_connection` before `check_fraud_connection`; on refusal, write an order note and return the decline the way the fraud check does.
4. `CartUtilv2`: also render the bot connection's `checkout_pixel` on Vrio checkout pages, and post the token as `scriptgate_token`.
5. Order fields: accept `scriptgate_token` on `order/doAddProcess`, `order/doProcess` and `order/doProcess3ds` (form field sets `order_place` and the process sets), never stored.
6. `api.vrio.app`: add `scriptgate_token` to the request schemas of `POST /orders` and `POST /orders/{order_id}/process` and forward it (a change in `vrio-api`).
7. Secret key: store it encrypted with the existing `Kms` library rather than in a plain `connection_api_key_*` column; this connector holds a key that can verify every token for the site.

### Tests (each with a mutant that must fail them)

- Mapping: every row of the table above, against recorded ScriptGate answers. Mutant: treat `replayed` as allowed.
- The token and key never appear in logs or `fraud_response`. Mutant: log the request body.
- Timeout and 503 follow the error setting. Mutant: always allow.
- Order of hooks: a refused bot check makes no fraud-connection call and no gateway call. Mutant: swap the two calls.
- Retry versus replay end to end against ScriptGate's test environment: the same order retried within 10 minutes passes; the same token on a second order is refused.

### Rollout

1. Report only: the connection on, refuse lists empty, "require a token" off. Compare ScriptGate verdicts with Kount scores and chargebacks for two weeks.
2. Refuse `replayed` only.
3. Add `bot` and `agent`, then `blocked` and `tampering`, per merchant.
4. "Require a token" per campaign once its pages are instrumented.

### Open questions

- Latency budget: ScriptGate verify adds a network call to checkout; agree the timeout (proposed 800 ms) with the ScriptGate team.
- Should ScriptGate receive the outcome (approved, declined, chargeback) to improve verdicts? It has no endpoint for that today.
- ScriptGate's "vault gate" (Track E in `docs/RISK-CHECKS.md`: the vault asks ScriptGate before tokenizing a card) would refuse earlier, at card entry, inside Vrio Payments. This connection and the vault gate are complementary.

## The same check in the rebuild (Proposal v1)

The verify answer is one input to the decide step at checkout, next to the merchant's rules: decide (refuse or continue), record the verdict as a fact on the attempt, instruct nothing when refused. The contract above (token in, attempt reference, verdict and flags out, refuse lists as merchant settings) carries over unchanged.
