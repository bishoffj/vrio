# CLAUDE.md — Vrio rebuild

Guide for any AI agent working in this repository.

## Read first

- [docs/plan/11-vrio-rebuild-proposal.md](docs/plan/11-vrio-rebuild-proposal.md): the target design.
- [docs/plan/12-phase-0-test-plan.md](docs/plan/12-phase-0-test-plan.md): what is being proved now.
- [docs/decisions.md](docs/decisions.md): decisions made, with rejected options.
- [docs/status.md](docs/status.md): where things stand and the next step.

## Hard rules

1. **Nothing is copied from the old Vrio CRM (`sublytics`).** Read it to learn what merchants depend on; write new code from the plan.
2. **No card data, ever.** No card numbers, security codes or full track data in code, tests, logs, prompts or fixtures. The vault holds cards; this system holds vault tokens only.
3. **Money is an integer in minor units plus an ISO 4217 currency code.** Never floating point. "Not set" is never represented as zero.
4. **Every test that guards correctness has a mutant.** A deliberately broken version of the code that the test must catch. A test suite that cannot kill its mutant does not count as passing.
5. **Every record carries its tenant** (Workspace organization and sub-organization). Every read is filtered by tenant.
6. **No AWS account IDs, regions, domains or ARNs in code.** They come from deployment parameters.
7. **Timers and events are delivered at least once.** Every handler is idempotent and refuses to repeat work it has already done.
8. **Spell names out.** No abbreviations in identifiers, files or comments (`configuration`, not `cfg`). Upstream names keep their spelling.
9. **No suppression directives** (`eslint-disable`, `@ts-ignore`, `@ts-expect-error`, coverage or mutation exclusions) without JB's explicit permission. Fix the cause.
10. **Record decisions.** Any foundation choice goes in `docs/decisions.md` with the rejected options and why.

## Working with JB

- JB runs every command, commit and deploy himself. Give one command per fenced block, no comments inside it.
- Diagnostic output goes to `_diag/` in this repository (gitignored), never `/tmp`.
- Plan before building; JB says when to write.
- Measure rather than infer; estimate badly and say so.
