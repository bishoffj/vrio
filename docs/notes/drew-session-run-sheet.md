# Run sheet: session with Drew (Vrio engineering)

**Prepared:** 2026-12-08 for JB. **Background to send ahead:** `docs/plan/17-rebuild-plan-for-audit.md` (the rebuild plan, version 2, reviewed outside).
**Order:** the items that unblock the most come first. Each item says what we need, why, and what it decides.

---

## 1. Decisions about the framework (15 minutes)

| # | Question | Why we need it | What it decides |
|---|---|---|---|
| 1.1 | Where do our requirements go in the Vrio Billing project, and in what format? | 13 requirement documents (217 requirements with acceptance tests), the decision log and the parity matrices are ready to move | Whether we convert now or wait; we have held off converting so we do it once |
| 1.2 | Who builds the parity harness (the same scenarios run on the old system and the new, every difference explained)? | The framework tests new code against its own specification; nothing in it compares with a legacy system | Plan §11; the shadow run of one billing cycle per merchant before cutover |
| 1.3 | Do our repository rules carry into the project's `CLAUDE.md`? | No card data; money in integer minor units; every correctness test has a mutant; tenant on every record; no account IDs in code; at-least-once and idempotent; no suppression directives | Whether the rules need restating in the framework |
| 1.4 | A rough one-time build and migration estimate | The plan's first kill criterion is payback against the fixed-old-code baseline (about $16,000 to $16,500 a month); without the one-time cost it cannot be checked | Whether Phase 1 is committed |
| 1.5 | Owners and dates for the plan's open items (§14) | Proposed owners are listed there; none is confirmed | Who does what before Phase 0 |
| 1.6 | Can Vrio Workspace sign in merchants' subscribers: branded per merchant, passwordless, at subscriber volumes (millions of people with no Workspace account)? | Staff sign in through Workspace; portal customers are expected to, not decided (`docs/decisions.md` 2026-12-08). Billing trusts a signed identity from either source | Who signs in portal customers: Workspace or Webdra |

## 2. Read-only production data (20 minutes to agree; run by Vrio or with read access granted)

We can supply each query. Results go into the repository's `_diag/` and decide the items on the right.

| # | What | Decides |
|---|---|---|
| 2.1 | **API calls by partner key**: endpoints, fields used, calls a day, and the share of list queries | The equivalent API every partner keeps (FR-INT-011); how much of the 11.5% list-query database load is partner polling |
| 2.2 | **Active connections by type**: alert connections (Midigator, Optimalalerts / Card Insight, Transactclear, Chargebackdotcom), outside routers, fraud services | Whether security finding 13 is live; which alert routes can be removed; partner support (I2) |
| 2.3 | **Features in use** (last 90 days): the hidden "child merchant" retry (P5); merchant-specific rules (renew after last shipment, state-by-item sales limits; P9); stock reports opened (R1); "item of the month" rules (K5); partner enrolments (I2); tenants with "Always Store Discount" (T2) | What is carried (principle 7); per-merchant confirmations at migration |
| 2.4 | **Monthly volumes split**: payment attempts at gateways; renewals and retries due; non-money events (shipment updates, webhooks, record writes); active subscriptions; active tenants | The meaning of "30 million transactions"; cost per thousand; Phase 0 load figures |
| 2.5 | **Declines and recovery**: decline-code distribution; retry recovery rate by step; cascade lift | Whether decline recovery can be claimed as an advantage (plan §6); retry defaults |
| 2.6 | **Alerts**: alert volumes by product (Ethoca, CDRN, RDR) and how they were recorded (the alert action's refund flag on or off) | How alert outcomes are recorded in practice, for the alert resolutions in the rebuild (DEF-083 withdrawn 2026-12-08) |
| 2.7 | **Data for defaults**: delivery times after shipment; how often shipments to one address fall within 6 hours; renewal reminders missed | The 14-day event timeout and the 6-hour grouping window (estimates today) |
| 2.8 | **Local passwords left** on legacy hashes (security finding 8) | Whether the migration must force resets |

## 3. Vrio Payments interface (15 minutes; with the security team if possible)

Frozen in Phase 0 (plan §3). Routing, caps, merchant-initiated renewals, dunning and disputes depend on it.

| # | Item | Why |
|---|---|---|
| 3.1 | ARN, auth code and network transaction ID returned per charge (ARN later, after settlement) | Dispute partners match alerts on them; merchant-initiated renewals need the original network reference (P6); the old system stores neither ARN nor network transaction ID |
| 3.2 | Fingerprint per payment method, wallets included | "One per card" and "one per customer" limits (D12, K2); limits and fraud checks on each saved method (FR-FND-013) |
| 3.3 | BIN and last 4 on the charge, not only the card | Partner lookups (FR-PAY-034) |
| 3.4 | Decline categories with network advice codes, owned by the Payments team | Retry rules; the quarterly review in the plan's risks |
| 3.5 | A feed of refunds made at the gateway that Billing did not start | External refunds from alert partners; reconciliation |
| 3.6 | Other providers (Spreedly; a merchant's own vault) through the same interface | Billing is provider-agnostic |
| 3.7 | Account updater on stored cards, with a "payment method updated" event | Billing fires pending retries at once (FR-PAY-011; doc 18 §3.4) |
| 3.8 | Payment method type (card, ACH, wallet) on every method | Routing and release rules use it (FR-PAY-001, FR-FUL-002) |
| 3.9 | A network reference per stored method, from a customer-initiated first use or verification when it is saved | Fallback attempts are merchant-initiated with the method's own reference (FR-PAY-035, FR-PAY-017) |
| 3.10 | How a retry of a declined checkout made after the customer has left is flagged to the network, and whether the token from checkout may be kept for it; the current Visa reattempt limit (sources say 15 or 20 in 30 days); decoupled 3-D Secure support | "Pending approval" cannot be switched on until this is answered (FR-PAY-010); the attempt limit is enforced on every retry (FR-PAY-009) |

| 3.11 | Agent-initiated payments: which network agent programmes Vault supports (Visa Intelligent Commerce, Mastercard Agent Pay), whether an agent-bound token may be used for later merchant-initiated renewals, and the agent fields passed to the network | FR-PAY-036, FR-CUS-015 (added 2026-12-11) |
| 3.12 | The payments API's request and response schemas (or the SDK's typed client) for `POST /payments`, capture, complete, refund, void and tokenize, and what "complete" is for | `docs/notes/vault-sdk-first-look.md`; the Billing side of the interface |

| 3.13 | Vault's Payments API calls Billing's decision function on every checkout (which merchant account, what next); when Billing does not answer within the timeout, Vault routes to the merchant's default merchant account and marks the attempt "routed by fallback" | Decision 2026-12-17 (Finance tiers); Payments-tier merchants |

## 4. Messages and relays (10 minutes)

- **Answers still awaited** from the 2026-12-07 message: finding 11 (internal secret in a load-balancer rule), the jump-server crontab and SNS with no retries, why the 2024 DEF-001 fix was reverted, `performance_schema`, the logging check (finding 10).
- **Relayed 2026-12-08:** DEF-084 (alerts from alert connections refund and cancel but do not stop the disputed charge's pending shipment). DEF-083 withdrawn the same day: "no refund" records a refund made outside Vrio (JB), skipped refunds record 0.00 and failed ones are not counted.
- **Held, JB decides:** security finding 13 (Optimalalerts alert webhooks processed with no GUID, signature or credentials into real refunds; confirmed on the local copy; production enforcement unknown) and 14 (a webhook route's key written in the code).
- **Fix request not yet sent:** set the local MySQL time zone to US/Eastern, as in production (about 40 date queries run 4 to 5 hours off locally).

## 5. To confirm on production, real gateways or outside services (as time allows)

These 16 of the 44 "to confirm" scenarios cannot be settled on the local copy. The other 28 we run ourselves.

| Needs | Scenarios |
|---|---|
| Real gateway or sandbox behaviour, per gateway library | PAR-OFF-013 ($0 renewals), PAR-OFF-081, PAR-PAY-025, PAR-PAY-028 |
| Outside services | PAR-PAY-007 (outside retry services' states), PAR-PAY-044 (each fraud service), PAR-PAY-031 (sending path) |
| Marketing tools | PAR-CUS-002, PAR-REP-008, PAR-NOT-005 (consent and suppression on the tool's side) |
| A fulfilment partner | PAR-FUL-007 (3PL updates) |
| Production schedules and operations | PAR-OFF-026 (job frequency), PAR-TEN-008 (how stale locks are cleared), PAR-NOT-004 (what serves customer links) |
| Production data | PAR-CUS-010 (legacy password hashes) |
| A host other than `local` | DEF-011 (charge split across a cart), G8 host branches, T2 (outside tax connection), and whether flat quantity discounts apply per unit or per line |

## 6. Not for Drew: questions for the Chargeblast relationship

- How a partner key is scoped to sub-merchants (white label).
- Webhook retry and ordering guarantees.
- Whether RDR decisions can be made per sub-merchant on one endpoint, and whether Vrio should enrol as a platform (plan FR-PAY-034, item 10).
