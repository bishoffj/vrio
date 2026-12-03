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
