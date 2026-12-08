# Security findings in the old Vrio CRM (`sublytics`)

Findings that should reach the Vrio team as soon as they are found, not at the end of the review. No secret values appear here; key IDs are cut to their first eight characters. Nothing was tested against a live system: whether a credential still works is for the team to check.

## 1. Credentials and private keys remain in the repository's history (found 2026-12-03)

**Status (2026-12-03):** relayed to the Vrio team the same day; the team confirmed every item had already been revoked or rotated. Closed. Kept here as a record, and because the secret scanner in step 4 below is still worth adding.

**Severity at discovery:** high until each item was confirmed revoked. Anyone who has ever cloned the repository, or has read access to it, can recover these from history even though the current files no longer hold most of them.

**Measured** with `git log --all -p` on `sublytics`, all branches, on JB's machine:

| What | Where it was (history) | Added, removed | In current files? |
|------|------------------------|----------------|-------------------|
| AWS access key `AKIAIYEY…` | `application/config/config.php`; `mysql/vrio-latest.sql`, `mysql/vrio_latest.sql`; `mysql/tables/m1_settings.sql` | 2018 or earlier; dumps removed 2025-04-11, settings file removed 2026-10-25 | No |
| AWS access key `AKIAJHMV…` with a 40-character secret beside it (Elasticsearch settings) | `application/migrations/20191212110001_vrio_151.php`, later `20200191000000_vrio_151.php` | 2019-12-17 / 2020-01-24, values replaced with `XXX` 2025-04-11 | No |
| AWS access key `AKIAYKMD…` with a 40-character secret | `application/migrations/20201009000002_vrio_1435.php` (key ID), `20201009000003_vrio_1435_1.php` (secret) | 2020-10-22; secret replaced by an SSM lookup 2024-01-27 | **Key ID still present** in `20201009000002_vrio_1435.php` |
| Stripe live secret key (`sk_live_…`) | `application/migrations/20200526000000_vrio_723.php`, `20200602100000_vrio_723.php` | 2020-05-25, removed 2025-04-11 | No |
| RSA private keys for Link4Pay (`libs/NPL200121001-key.pem`, production, and `-key-sanbox.pem`) | `libs/` | 2020-02 to 2021-03, re-added 2026-05-19, removed 2026-10-25 ("hardening") | No |
| Private key `merchant.sublytics.pem` (by its name, the Apple Pay merchant identity key) | repository root | 2020-02-08, re-added 2026-05-19, removed 2026-10-25 | No |

The 2026-10-25 "hardening" commit removed the key files from the current tree, which suggests the team knows. Removing a file does not revoke the credential.

**Recommended, in order:**
1. Deactivate or rotate each AWS access key above in IAM; check CloudTrail for use of each key ID; confirm what each key could do.
2. Roll the Stripe live secret key in the Stripe dashboard if that account is still in use; review its API request logs.
3. Replace the Link4Pay key pair and the Apple Pay merchant identity certificate if they are still in use.
4. Then decide whether to rewrite history (only worth it once nothing in it is live), and add a secret scanner (for example gitleaks) to the pipeline so this cannot recur.

**Also noted, lower severity:** the Elasticsearch and API Gateway libraries load AWS credentials from the `settings` database table (`application/libraries/aws/Elasticsearch.php`, `Api_gateway.php`) instead of the runtime's IAM role. Long-lived keys in a database table are a standing exposure. The rebuild uses IAM roles only.

**Not found:** customer or card data in the committed database dumps (`mysql/vrio-latest.sql`, `mysql/vrio_latest.sql`, before removal): no rows inserted into `customers`, `customers_card`, `orders`, `transactions`, `users` or `merchants`.

## 2. Money-moving actions skip the permission level check (found 2026-12-03)

**Severity:** high. Open, relay now. Found in code only; not exercised against any system.

**Status (2026-12-03):** relayed; the Vrio team reports it is already fixed in newer code than the snapshot reviewed (`0a3a5a6db`). Not verified here; closed on the team's word.

**Measured** in `sublytics` `0a3a5a6db`, `application/libraries/auth/Permission.php` (last changed 2026-10-29):

- `check()` looks up the level a method needs in `_access_level()`, which lists method names at levels 2 (read), 3 (create and edit) and 4 (delete). A method in none of the lists gets `false`, and `$access_level >= false` is always true. The code says so itself (lines 179 to 184): "OBSERVE-ONLY (fail-open inventory)… always grants", and logs `PERMISSION FALLOPEN`.
- This is the only level check `MY_Controller` applies to a request (around line 220), so any signed-in user, whatever their group's level for that module, passes it for those methods. A module with no permission column also defaults to full access (`'5'`, line 177).

**Scale:** 681 of 1,408 routable methods are in none of the lists (excluding batch, authentication, API dispatcher and webhook controllers; `docs/inventory/generated/controller-methods.csv`). Among them, these move money or change what a customer is charged, and contain no permission call of their own:

| Method | Line | Also an API method |
|---|---|---|
| `Transaction::doRefund` | 1605 | yes (POST) |
| `Transaction::doVoid` | 1858 | yes (POST) |
| `Transaction::doChargeback` | 1703 | yes (POST) |
| `Transaction::doReverse` | 1758 | |
| `Transaction::doChangePrice` | 2186 | |
| `Transaction::doApplyBalance` | 2195 | |
| `Transaction::doProcessCash` | 1370 | |
| `Customer::doAddCredit` | 3471 | yes (POST) |
| `Sale::doReprocess` | 309 | |

For contrast, `Bulk_update::doReprocess` and `doChangeMerchant` do call `permission->check(..., 4)` themselves.

**What it means:** a user whose group is set to read-only for transactions (or an API key tied to such a user) can still refund, void, record a chargeback, change a price, apply a balance or add customer credit by sending the request directly. The screens may hide the buttons; the server does not refuse.

**How the team can confirm in minutes:** in the demo, create a user in a group with transaction access set to view only, then post a refund for a test transaction as that user. If it succeeds, this is live.

**Recommended:** assign levels to the money-moving methods first (refund, void, chargeback, reverse, change price, apply balance, cash, add credit, reprocess) and switch the fallback to deny; the `PERMISSION FALLOPEN` log they are already collecting lists the rest. The rebuild denies by default: every endpoint declares the permission it needs, and a test fails the build if one does not.

## 3. Report data scope taken from the request: restricted users can read unrestricted report data (found 2026-12-03)

**Severity:** high for any merchant that gives restricted access to staff, partners or affiliates. Open, relay now. Found in code only; not exercised against any system.

**Status (2026-12-03):** relayed; the Vrio team reports it is already fixed in newer code than the snapshot reviewed (`0a3a5a6db`). Not verified here; closed on the team's word.

**Confirmed on the snapshot (2026-12-08)** on a local copy of `0a3a5a6db`, `tools/oldsys/par_rep_010.py`: the legacy API user restricted to a campaign with no orders got 0 rows from report 29 (cancellations by campaign), and the unrestricted row (24 cancellations) when it posted `export=1&export_user_id=1` to `report/data`. Narrower than first written: restrictions come from a "view as" group in the signed-in session when one is set (`Ion_auth::get_group_id` 614, `Permission::campaign` 643 and siblings), so the swap gets round restrictions held on users (`users_campaigns` and the like), not those of a group the session is viewing as. Whether newer code fixes it is still the team's word.

**Measured** in `sublytics` `0a3a5a6db`, `application/controllers/Report.php`:

- The constructor (lines 24 to 34) and `run()` (lines 238 to 248) choose the user whose permissions scope the report: `export_user_id` from the request body when `export` is posted, or `user_id` from the request body when `graph_type_id` or `counter_id` is posted; only otherwise the signed-in user.
- That user ID goes to `Rep::execute_query` (line 571) and on to `Permission::report_permissions($user_id, ...)` (`libraries/auth/Permission.php`, line 966), which builds the row restrictions: campaigns, customer campaigns, offers, connections and tracking values the user may see.
- The per-report access check in `run()` is commented out (line 288).
- `run` requires read access to reports (`Permission.php`, line 378) and is also served as an API method (`add_api_method("run", ["post"])`, line 18).

**What it means:** a signed-in user (or API key) with read access to reports but restricted to some campaigns, offers, merchants or tracking values can post `counter_id=1&user_id=<an unrestricted user's ID>` (user IDs are small sequential numbers) and receive the report unrestricted, including dimensions such as customer email and name. The same works with `export=1&export_user_id=...` for exports. The controller sets `company_id = 1` (line 282), which suggests each merchant has its own database, so this is probably confined to one merchant's account; the team should confirm.

**How the team can confirm in minutes:** in the demo, create a user restricted to one campaign; run a report as that user with and without `counter_id=1&user_id=<an administrator's ID>` added to the POST; compare the row counts.

**Recommended:** take the scoping user only from the session. Scheduled exports and notifications that run on behalf of a user should carry a signed, server-issued token naming that user, never a plain ID in the request. Restore the per-report access check.

**Rebuild rule:** data scope is derived only from the authenticated principal; no request field can name another user. A test posts another user's ID and must get the caller's scope.

## 4. The legacy API's documented sign-in puts the user's password in the URL (found 2026-12-03)

**Severity:** medium. Relay now; the team may already have changed this in newer code. Found in code and documentation only; not exercised against any system.

**Measured** in `sublytics` `0a3a5a6db`:

- `assets/swagger.json` (the published legacy API documentation served at `/api_docs_swagger`) documents authentication only as `user_id` and `user_password` on every request; for 25 of its 27 GET operations they are query-string parameters (for example `GET /campaign/view/{campaign_id}?user_id=...&user_password=...`). No API key scheme is documented.
- `Api::index` forwards an `X-Api-Key` header when one is sent, so a key-based alternative exists but is not what the documentation tells integrators to use.
- The legacy API is limited to 26 subdomains (`LEGACY_API_ALLOWED_SUBDOMAINS`, `application/config/constants.php`, line 190) and to an endpoint allowlist (`$legacy_endpoints`, `Api.php`, line 26).

**What it means:** any integrator following the documentation sends a user's password in URLs, which web servers, load balancers, CloudFront and proxies write to their access logs, and which appear in monitoring tools and browser history. Anyone with log access can read those passwords.

**How the team can confirm in minutes:** search the access logs of the 26 allowed subdomains for `user_password=`.

**Recommended:** document and require `X-Api-Key` (or a token in a header) for the legacy API; reject `user_password` in the query string; rotate the passwords of any user whose password appears in logs; purge or restrict those logs.

**Rebuild rule:** credentials only in headers, never in URLs; API keys are scoped and revocable; no user passwords on API calls.

## 5. The routing API returns a gateway credential slot as "merchant_attempt_3ds" (found 2026-12-05)

**Severity, provisional:** high where it applies (live payment credentials in an API response); scope to confirm.

**Path (read from code, `sublytics` `0a3a5a6db`; not exercised):**
1. `Route_m::get_route_merchants` (573 onward, select at 574) reads `merchants.gateway_variable_9 as merchant_attempt_3ds` for every candidate merchant. Line 546 (`get_offer_route_merchants`, dead) does the same.
2. `gateway_variable_9` is a numbered slot whose meaning depends on the gateway library: "Attempt 3D Secure" on Agp, Axcess, Convesiopay, Link4pay, Nmi, Paysafe, Paysafev2 and Solvpath, but **Gr4vy: private key (PEM)**, **Payarc: bearer token**, **Revolv3: API static token**, Ccbill: backend merchant application ID, Braintree and Stripe: domain association file (`inventory/generated/fields.csv`). The libraries use the value directly as the credential (`Payarc.php` 122 `'Bearer ' . $merchant->gateway_variable_9`; `Revolv3.php` 136; `Gr4vy.php` 209), so it is stored usable, not as a reference.
3. `Route::getMerchant` (`controllers/Route.php` 729 to 820; an API method, GET, line 19) returns the routed merchant object as `json_data.merchant` through `handle_response` with no field filtering; the documented response (`views/api/docs_new.php` around 31388 and 53277) lists `merchant_attempt_3ds`.
4. Nothing in routing reads `merchant_attempt_3ds`; it is carried only into the response.

**Effect:** an API caller who asks which merchant a campaign would route to receives, for a Gr4vy, Payarc or Revolv3 merchant, that merchant's live gateway credential.

**To confirm:** which API users and permission levels may call `route/getMerchant` (the permission level check fails open for unlisted methods, finding 2, reported fixed in newer code); whether any production route holds a Gr4vy, Payarc or Revolv3 merchant; whether `get_object` for internal API keys (line 800) adds further gateway fields.

**Rebuild rule:** no API response ever carries a payment credential; credentials live with the payment provider (Vrio Vault), and Vrio Billing holds references only. Numbered slots with per-provider meaning are not carried into the new model.

**Relay:** relayed by JB to the Vrio team 2026-12-05 (afternoon), as an exception to the hold (`docs/decisions.md`), with the checks asked for: which tenants have Gr4vy, Payarc or Revolv3 merchant accounts on a route, who can call `route/getMerchant`, its API logs, and credential rotation where exposed. Open: their answer.

## 6. Processor portal passwords stored in plain text and included in merchant exports (found 2026-12-05)

**Severity, provisional:** medium (staff access needed; credentials for processor portals).

**Path (read from code, `sublytics` `0a3a5a6db`; not exercised):** the merchant form's "Processing Portal Password" (`portal_password`, `Fields.php` 35459 to 35475) is a plain text input showing the stored value, is offered as an index column (`merchants.portal_password`) and is listed for export (`'export' => 'merchants.portal_password'`). It is not marked admin-only. Nothing in billing reads it.

**To confirm:** which roles can open the merchant screen and export merchants; how many merchants have it filled in; whether exports honour column permissions (DEF-012 says admin-only columns are exported for every user).

**Rebuild rule:** Vrio Billing stores no third-party portal logins (PAR-PAY-040).

**Relay:** held under the 2026-12-05 decision.

## 7. Links in notices carry unsigned, guessable IDs (found 2026-12-05; provisional, to confirm)

**Severity, provisional:** unknown until the receiving application is read; high if it acts on the ID alone.

**What was read:** notice merge tags build consent, cancel and opt-out links as `/main/c?t=`, `/main/ca?o=` and `/main/optout?o=` followed by the charge or subscription ID in base64, with no signature or expiry (`Sublyticsbilling.php` 11445 to 11451). No handler for these paths exists in `sublytics`; another application serves them.

**To confirm:** which application serves `/main/c`, `/main/ca` and `/main/optout`, and whether it checks anything beyond the decoded ID. If not, anyone could consent to a renewal, cancel a subscription or opt someone out by changing the number.

**Rebuild rule:** a link that acts for a customer carries a signed, expiring token bound to that customer and action (PAR-NOT-004).

**Relay:** held under the 2026-12-05 decision; a question for the Drew session.

## 8. Legacy local passwords kept as salted SHA-1 (found 2026-12-05; provisional, to confirm)

**Severity, provisional:** medium if many rows remain; low if few.

**What was read:** `config/ion_auth.php` 69 sets `hash_method` to `sha1`; `Ion_auth_model::hash_password` (309) stores `salt + sha1(salt + password)` for staff and customer users created with a local password (824). Sign-in goes to Cognito, or Stytch when a campaign names it; the local hash is used only to move a user to Cognito on their next successful sign-in (1043 onward). Rows never migrated keep a fast, unstretched hash, which is crackable if the users table leaks.

**To confirm:** whether `Cognito::$migrateUser` is on, and how many users still hold a local password hash.

**Rebuild rule:** no local passwords; sign-in only through the identity provider (PAR-CUS-010). Remaining local hashes are cleared at migration.

**Relay:** held under the 2026-12-05 decision; a question for the Drew session.

## 9. Report index hints are written into SQL as posted (found 2026-12-05; confirmed on a local copy 2026-12-08)

**Severity, provisional:** high if confirmed: a user with rights to edit their own reports could run SQL of their choosing in the tenant database, reaching data their role does not show (users, gateway settings with finding 6's passwords).

**What was read:** `Report::pin_structural_fields` (added 2026-10-20) pins a report's model, tables, where clause and date filters to the stored values on add and edit, with a comment that these are "used by the query builder as code". `report_force_index` and `report_ignore_index` are in the same form as hidden, editable, non-admin fields (`Fields.php`), are not pinned, pass through `get_post` (which strips markup, not SQL), and are concatenated into the query as `FORCE INDEX(...)` / `IGNORE INDEX(...)` (`Rep_m::check_index` 2470 to 2473). Who may edit: administrators, and creators of non-stock reports with edit rights (`Permission::check_stock` 483 to 502).

**Confirmed 2026-12-08** on a local copy, `tools/oldsys/par_rep_002.py`: with report 15's stored `report_force_index` set to `PRIMARY) JOIN (SELECT 1 parity_probe) pp ON (1`, the report ran `FROM routes_log rl1 FORCE INDEX(PRIMARY) JOIN (SELECT 1 parity_probe) pp ON (1)` and returned its rows as normal (MySQL general log). Nothing escapes the value. The column holds 50 characters (migration subcrm_111), which limits but does not stop a join to another table.

**Confirmed through the edit form 2026-12-08** (staff screen, local copy): `report/edit/15` carries the two hints as hidden fields; changing the hidden `report_force_index` to the marker and saving stored it as posted, while a changed hidden `report_model` was ignored (pinned by `pin_structural_fields`). Saved back to empty afterwards. So anyone allowed to edit a report can put SQL into its query through the normal form.

**To confirm:** whether newer code pins these two fields as well.

**Rebuild rule:** no SQL in data (PAR-REP-002; doc 06 §2 item 3).

**Relay:** held under the 2026-12-05 decision; a question for the Drew session. If JB judges it urgent, it is a one-line addition to Vrio's own fix (pin the two index fields).

## 10. Gateway request parameters written to the batch application log (found 2026-12-07; provisional, to confirm)

**Status (2026-12-07):** relayed to Vrio by JB the same day (Vrio aware); awaiting their check.

**Seen:** CloudWatch log group `Prod-VRIO-Batch-ApplicationLogs` (us-east-2, Sublytics account) holds "NMI API - request params" lines whose JSON includes `username` and `password` fields for gateway accounts. No values were read (lines cut to 60–80 characters for classification). The account's log masking policy covers card data, bank account numbers, AWS secret keys and Vrio JWT keys, not gateway credentials.

**Code:** the JSON path masks the password with X's before logging (`gateway/Nmi.php` 291 `mask_request_data`, 1281–1296) and leaves the username; the XML path logs the raw request (`Nmi.php` 370) with only `gateway_variable_5` in the mask list. Other gateway libraries log request parameters the same way (for example `Authorizenet.php` 187).

**To confirm before relaying as a finding:** whether any logged `password` value is not all X's (check the value's shape without reading it), and what the XML path logs. If any is unmasked: rotate those credentials, stop logging request parameters, add gateway credential fields to the masking policy.

## 11. The internal request secret is held in a load balancer rule, readable with AWS read-only access (found 2026-12-07; provisional, values not compared)

**Status (2026-12-07):** relayed to Vrio by JB the same day (Vrio aware); awaiting their check.

**Seen (read-only AWS, Sublytics account):** listener rules on `Prod-Demo-Web-ALB` match fixed header values for `X-Vrio-Internal` and `Internal-Api-Key`. Rule conditions, including header values, are returned in plain text by `DescribeRules`, which any role with read-only or security-audit access can call (the AI audit role included). Values were not repeated or kept.

**Code:** `is_internal_request()` (`html_helper.php` 6249) trusts a request whose `X-Vrio-Internal` header equals the secret from `/vrio/internal/request_secret` (`internal_request_headers()` 6220-6243, whose comment says "no ALB rule outside production", i.e. the ALB rule is meant to carry this secret). A request with it skips the SNS signature check in `Trigger::sns` (723, `sns_guard_signature` 780) and can run any Trigger method, including `batch` (fan-out of any batch job to every merchant), and passes the internal check on `/batch/*`. `master.vrio.com` is behind the public ALB.

**Not confirmed:** that the ALB rule value equals the SSM secret (the SSM value cannot be decrypted with this role, by design).

**If confirmed:** rotate the secret; stop putting bearer secrets in load balancer conditions; restrict trigger and batch paths at the network layer (private load balancer or security group) and authenticate callers with signed requests (SNS signature only, or IAM-signed), not a shared header.

## 12. Charge-response permission check runs on four hosts only (found 2026-12-07; provisional, to confirm)

**Status (2026-12-07):** message given to JB for relay the same evening (rollout intent, restricted API users in production, what `post_data` can hold). Relayed by JB 2026-12-07. JB: the goal was to notify Vrio; no answer is awaited. Notified; remains provisional on our side (not run against production).

**Code:** `controllers/Order.php` `redact_charge_response` (744 onward, added in a5d8406d2 on 2026-06-09, "check permissions on with remove objects from orders response") removes gateway and money fields from API charge responses for API users whose merchant or transaction permission level is below 2: `gateway_request_text`, `gateway_response_text`, `gateway_auth_code`, `gateway_response_cvv`, `gateway_response_avs`, `processor_response_text`, `merchant_descriptor`, `merchant_id`, `post_data`, `reattempt_data` and the transaction amounts. It returns at once unless the host is `local`, `crm`, `lxcrm` or `srcrm` (747). On every other tenant a restricted API user receives those fields.

**Seen:** a local order/doAddProcess response (legacy API user with full access) carries `gateway_request_text` and `gateway_response_text`. Not checked: what `post_data` holds in a charge response, and whether production tenants have API users with merchant or transaction permission below 2.

**If confirmed:** enforce the check for every tenant (or record why it is held back); confirm `post_data` never carries card data.

## 13. Alert webhooks are not authenticated, so they can be forged to trigger refunds (found 2026-12-08; provisional, to confirm)

**Relay:** held until JB says (finding provisional; the local run confirms it on the local copy only).

**Code (sublytics 0a3a5a6db):** `/webhook/prevention_match/<connection id>` and `/webhook/rdr_match/<connection id>` are public routes (`controllers/Webhook.php` 218, 246). `process()` stores the payload for any existing connection. Vrio's 2026-10-28/29 hardening added type, route-binding and signature checks, all in observe mode (`ENFORCE_ALLOWED_TYPES`, `ENFORCE_SIGNATURE_HEADER`, `ENFORCE_ROUTE_BINDING`, `ENFORCE_TYPE_ROUTES` all `false`, lines 9 to 18). The stored payload is processed at the next `chargebacks` batch run, by connection:
- **Optimalalerts** (Card Insight's alerts connection, `cardinsight.tech`; separate from Card Insight as an outside router): `process_webhooks` (459) requires only an `event_guid`; its fetch of the prevention from the provider is commented out (`process_prevention_match` 410), so a body with an order ID and an amount refunds that amount (the whole charge if no amount is sent), cancels the subscription and blacklists the customer.
- **Midigator** (closed as a business, JB 2026-12-08): checks only that the body's `crm_account_guid` equals the connection's "CRM GUID" (1387), an identifier in every payload; its signature check is header shape only, with no key.
- **Transactclear:** verifies by fetching the prevention from the provider with stored credentials, but takes the order to refund from the webhook body (1106).
Vrio's allow-list in `process()` names only Midigator as consuming alert webhooks, so enforcing it would reject Optimalalerts and Transactclear webhooks.

**Confirmed locally 2026-12-08** (`tools/oldsys/par_dis_alerts.py`, cases C and D): Optimalalerts `prevention_match` webhooks posted with no GUID, signature or credentials were stored (status 200) and processed by the `chargebacks` job into alerts that refunded 50.00 and cancelled the subscription. Local copy only; production enforcement not checked.

**Not checked:** which of these connections are active in production (production read); whether newer code than 0a3a5a6db enforces anything (finding 2 was fixed in newer code).

**If confirmed:** deactivate remaining Midigator connections and remove unused alert routes; verify every alert webhook with a key before storing it, and enforce the checks; rebuild rule: partners call the authenticated public API with scoped credentials (FR-INT-011), inbound alerts are idempotent per case (FR-PAY-034).

## 14. A webhook route's API key is written in the code (found 2026-12-08; provisional)

**Relay:** held until JB says.

**Code (sublytics 0a3a5a6db):** `controllers/Webhook.php` `curexa_shipped` compares `?api_key=` with a literal key in the controller. This is the route Vrio's hardening relies on as authenticated for that connection type (`process()` "own authenticated route"). Finding 1 covered keys in the repository's history; this one is in the current files, readable by anyone with the repository, and the same for every tenant.

**If confirmed:** move the key to a per-connection secret (or the parameter store), rotate it, and add the file to the secret scanner (finding 1, step 4).


- **Exports include admin-only columns for every user** (`libraries/config/Export.php`, line 67: `if($f['admin_only'] || ...)`, no administrator check), while the Columns picker hides them from non-administrators. Measured contents: 448 live admin-only definitions with a column flag, almost all internal IDs and connection settings (for example "Custom domain"); no secrets found. Rebuild rule: exports, screens and the API share one permission model.
