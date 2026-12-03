# Phase 0 Test Plan — Decide and Prove

**Status:** draft for review, 2026-12-02
**Purpose:** settle the two foundation choices with measurements, not opinions:
1. **Transactional database:** DynamoDB versus Aurora Serverless v2 (Postgres).
2. **Timer approach:** one scheduled wake-up per due item (EventBridge Scheduler) versus a due-work table that a worker drains.

Everything in Phase 1 sits on these two answers. If a test can't pass on a candidate, that candidate is out, however cheap it looks.

---

## How Phase 0 runs

- **Where:** a new standalone repo in JB's own environment, built portable to Vrio's later (doc 13). Correctness tests run locally (DynamoDB Local, Postgres in Docker, free LocalStack). Latency, burst and cost tests run in one new AWS account in JB's organization, because local emulators can't measure those.
- **What gets built:** only the minimum engine pieces the tests need: the renewal handler, cap reservation, payment allocation, ledger plus outbox. Each is built **twice**, once per database, behind the same interface, so the tests are identical.
- **The vault is a stub.** It records every charge request and its idempotency key, and can be told to be slow, time out, fail, or succeed after the caller gave up. Its counts are the evidence for "charged once."
- **Amended 2026-12-03:** the stub implements the provider-neutral payment provider interface (`docs/decisions.md`, vault-agnostic). A second fake, shaped like Spreedly (purchase names a gateway reference and a payment method reference), runs the same tests, so the interface is shown not to be shaped around Vrio Vault.
- **Every test carries a mutant.** A deliberately broken copy of the code (guard removed, atomic write replaced by read-then-write, tenant filter dropped). The test suite refuses to report a pass unless the mutant fails. A test that can't catch its mutant isn't testing anything.
- **Amounts** are integers in minor units plus a currency code. "Not set" is never zero.
- **Outputs** go to a results folder in the repo: one JSON file per run with counts, timings and the commit hash, so any number in the decision memo can be traced to a run.

---

## The tests

### T1 — One payment allocated across several invoices
**Why:** B2B pays one lump sum against many invoices; consumers get partial refunds and credits. Rounding errors here become finance tickets forever.

- **Setup:** golden files: hand-checked cases covering exact pay, underpay, overpay (excess becomes a credit), three-way splits that don't divide evenly, mixed tax lines, and one currency with no minor unit (JPY) plus one with three (KWD).
- **Run:** apply each case; then fire 50 concurrent payments at the same open invoices.
- **Pass:**
  - every golden file matches to the minor unit;
  - allocated total equals payment total, always;
  - no invoice ever allocated past its balance, even under concurrency;
  - the same input always allocates in the same order (deterministic).
- **Mutant:** remove the "balance remaining" check from the write. Must produce an over-allocated invoice under concurrency.

### T2 — A renewal is advanced exactly once
**Why:** the legacy system's non-atomic `*_running` locks and 1-second curl fan-out are the root of double-bills and skipped renewals. Timers are delivered at least once, so the handler must make duplicates harmless.

- **Setup:** 10,000 agreements due in the same minute.
- **Run:** deliver every wake-up three times, some concurrently, some minutes apart. Kill 5% of handlers at random points mid-run (before the vault call, after it, after recording).
- **Pass:**
  - vault stub sees **exactly one** charge request per agreement per period (counted by idempotency key);
  - exactly one next-period wake-up exists per agreement;
  - every agreement is in a correct final state; none stuck;
  - all 10,000 finished within 10 minutes of due time (target, estimated badly).
- **Mutant:** remove the "already done for this period" guard. Must produce duplicate vault calls.

### T3 — Merchant cap reservation under simultaneous checkouts
**Why:** gateway caps (daily/monthly volume per merchant account) decide routing. Over-shooting a cap gets a merchant account frozen.

- **Setup:** a cap of 10,000.00 USD per day; 500 simultaneous checkouts of 50.00.
- **Run:** fire all 500 at once. Repeat with the vault stub timing out on 20% of calls.
- **Pass:**
  - exactly 200 reservations succeed, never 201;
  - timed-out reservations are released by the reaper within the reservation lifetime (target: 2 minutes), and the released room is usable again;
  - after the run, no reservation is left held with no outcome.
- **Mutant:** replace the atomic conditional update with read-then-write. Must over-reserve.

### T4 — Ledger entry and outbound event written together
**Why:** a ledger entry with no event means webhooks and analytics silently miss money; an event with no ledger entry means reporting shows money that doesn't exist.

- **Run:** inject a failure at every point between the two writes (1,000 runs per point).
- **Pass:** zero cases of one without the other. Downstream consumer receives every event at least once and applies duplicates harmlessly (per-agreement sequence numbers).
- **Mutant:** write the two in separate transactions. Must leave orphans.

### T5 — No double charge across restarts
**Why:** the worst failure in a billing system: the vault charged the card, then Vrio crashed before recording it.

- **Run:** crash the process after the vault call returns but before the result is stored; restart; let the retry run. Repeat with "vault succeeded after the caller timed out."
- **Pass:** the retry sends the **same** vault idempotency key (derived deterministically from Vrio's own key), the vault stub reports one charge, and Vrio ends with one recorded payment.
- **Mutant:** generate a fresh random vault key on retry. Must produce two charges.

### T6 — No data leaks between tenants
**Why:** one codebase serving all merchants instead of a database per merchant. A single missing filter would expose another merchant's customers.

- **Setup:** two tenants (Workspace org/sub-org) with overlapping developer keys (both have an offer called `gold-monthly`).
- **Run:** call every read, search and list path with tenant A's credentials and tenant B's IDs and keys.
- **Pass:** zero rows of tenant B returned, on every path, on both databases. The test enumerates the paths from the code, so a new path without a test fails the build.
- **Mutant:** drop the tenant condition from one data-access function. Must leak.

### T7 — Checkout latency
**Why:** the top requirement. Measured in the new AWS account, not locally.

- **Setup:** quote then charge, vault stub fixed at 300 ms (so Vrio's own time is visible), provisioned concurrency on the checkout function. **Amended 2026-12-03:** run in us-east-2, the region Vrio Vault's Payment API runs in (PR 233: us-east-2 and us-west-2), and measure the per-attempt decision separately from quote and charge, since it is the step repeated on every retry.
- **Run:** steady 20 checkouts/second for 30 minutes, then a burst to 200/second for 2 minutes. Separately, a cold run with provisioned concurrency off, to know the cost of being wrong.
- **Pass (proposed targets, estimated badly; revisit after first numbers):**
  - Vrio's own time, excluding the vault: p95 under 150 ms, p99 under 300 ms;
  - zero errors and zero throttles during the burst;
  - quote always equals charge (every run compares them).
- **Mutant:** n/a for latency; the quote-equals-charge check carries a mutant (charge recomputes price from live catalog). Must catch a mismatch.

### T8 — Timer behavior at scale
**Why:** decides the timer approach.

- **Run:** 100,000 items due in the same minute across 50 tenants; one tenant with 60,000 of them. Also schedule changes: an offer edit that moves 10,000 future dates.
- **Pass:**
  - every item processed within 15 minutes (target, estimated badly);
  - the large tenant doesn't delay the others past 2 minutes (per-tenant concurrency limits work);
  - rescheduling 10,000 items completes and leaves no orphaned wake-ups;
  - early or late delivery by the scheduler never runs work before its due time.
- **Measured for the decision:** cost per million timers, operational steps needed to recover from a stuck item, and visibility (can support see what's due for one agreement).

### T9 — Next 30 days match the old system (QA data)
**Why:** proves the new model can express what merchants run today before anyone touches production data.

- **Setup:** the local sublytics QA seed. Import it into the new model with quiet import (no charges, no emails, no webhooks).
- **Run:** simulate the next 30 days in test mode; compare to what the old system's scheduled transactions would charge.
- **Pass:** identical list of (customer, date, amount, offer step), or every difference explained and accepted as a legacy defect.
- **Later, not Phase 0:** the same test on a sanitized extract of real merchants, if and when one is available.

### T10 — Write amplification and cost
**Why:** DynamoDB and Postgres cost money in different ways; only measured reads and writes per business operation tell us which is cheaper for Vrio's pattern.

- **Run:** instrument T2, T3, T5 and T7 to count per operation: database reads and writes (and their size), Lambda invocations and duration, events published, timers created.
- **Output:** the cost-model table below, filled from measurements.

---

## Cost model skeleton

Fill each cell from T10 measurements. Unit prices come from the AWS pricing page on the day of the test (us-east-2), recorded in the results file. No numbers are filled in yet on purpose.

| Business operation          | Per month (assumption) | DB reads | DB writes | Lambda ms | Events | Timers | Cost per 1,000 | Monthly cost |
|-----------------------------|------------------------|----------|-----------|-----------|--------|--------|----------------|--------------|
| Checkout (quote + charge)   | 1,000,000              |          |           |           |        |        |                |              |
| Renewal charge              | 10,000,000             |          |           |           |        |        |                |              |
| Decline retry               | 3,000,000              |          |           |           |        |        |                |              |
| Agreement change (pause etc)| 500,000                |          |           |           |        |        |                |              |
| Read API calls              | 20,000,000             |          |           |           |        |        |                |              |
| **Fixed costs** (provisioned concurrency, Aurora minimum capacity, NAT if any) | | | | | | | | |

Volumes are placeholders sized to "~30 million transactions a month" from the bill discussion; replace with real volumes if they become available (doc 09). Run the table at 1 million and 30 million monthly charges to see where each database's cost curve bends.

---

## Decision rule

1. **Correctness first.** A database that fails T1–T6 on its own merits is out. No cost saving buys back a double charge.
2. **Then latency.** Must meet T7 targets.
3. **Then cost** at both 1 million and 30 million charges a month from the filled model.
4. **Tie-breaker:** fewer moving parts to operate (no connection pooling, no capacity tuning, no schema migrations under load favor DynamoDB; ad-hoc support queries and simpler multi-row transactions favor Postgres).
5. **Timer approach:** pick by T8: correctness at scale, then per-tenant fairness, then cost, then how easily support can see and fix one stuck item.

The result is a one-page decision memo with the numbers, the winner, and **the rejected option with its reasons**.

## Exit criteria for Phase 0

- T1–T6 pass with their mutants failing, on the chosen database.
- T7 and T8 measured in the new AWS account with results files committed.
- T9 passes on QA data, or every difference is explained.
- Cost model filled from measurements.
- Vault interface written down as Vrio's side of the contract (doc 03 items: decline taxonomy, stored credential per agreement, 3DS recovery, token rotation, idempotency derivation, settlement data), implemented by the stub. Agreement with the vault team is not required to finish Phase 0.
- Decision memo written.

## Deliberately not in Phase 0

Migration of real merchants, Webdra checkout, any UI, the AI operator, analytics. Each needs Phase 0's answer first or an approval that takes longer than Phase 0.

**Rough duration:** 2–3 weeks of build time once the repo exists (estimated badly).
