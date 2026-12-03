# Status and next step

Updated 2026-12-03. Read this first in a new session, after `CLAUDE.md`.

## Where things stand

- Planning is complete: `docs/plan/01`–`13`. Roadmap summary: https://claude.ai/artifact/CyjdP9TfyKW8TnB49iqbpj
- Decisions so far: `docs/decisions.md` (standalone build, nothing copied from sublytics, TypeScript core, standalone catalog with built-in stock count).
- Step 1 (repo skeleton) is done: `npm run check` passes (type check, lint, tests). No business code yet.

## Known stale spots

- `docs/plan/11-vrio-rebuild-proposal.md` still says the repo is seeded from Vrio's framework and runs inside Vrio's AWS. Superseded by `docs/decisions.md` (standalone, portable later). Fix in proposal v2.
- `docs/plan/05` lists inventory and product-record ownership as open. Both decided in `docs/decisions.md`.

## Next steps (Phase 0, from `docs/plan/12-phase-0-test-plan.md`)

1. **Step 2 — local stack.** Docker Compose with DynamoDB Local and Postgres; scripts to start, stop and reset; a smoke test that reaches both.
2. **Step 3 — money basics and test T1.** Money rules spec first (rounding, allocation order, currencies with 0 and 3 minor units), then the money type, allocation across invoices, golden files, and the mutant. Remove `passWithNoTests` from `vitest.config.ts`. Turn on mutation testing in CI.
3. **Step 4 — interfaces.** Storage, vault stub (counts charges by idempotency key, can be slow, time out, fail), clock (simulated time).
4. **Step 5 — tests T2, T3, T5** on both databases.
5. Then a new AWS account in JB's organization for T7, T8, T10; then the decision memo.

## Still to write (documents, not blocking Phase 0)

Proposal v2 with the reviewer log; vault contract update (doc 03); compliance and retention table.
