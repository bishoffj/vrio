# CLAUDE.md — Vrio rebuild

Guide for any AI agent working in this repository.

## Read first

- [docs/plan/17-rebuild-plan-for-audit.md](docs/plan/17-rebuild-plan-for-audit.md): the target design (supersedes doc 11, kept as the 2026-12-02 record).
- [docs/requirements/foundations.md](docs/requirements/foundations.md): the cross-cutting requirements every domain document relies on.
- [docs/plan/12-phase-0-test-plan.md](docs/plan/12-phase-0-test-plan.md): what is being proved now.
- [docs/decisions.md](docs/decisions.md): decisions made, with rejected options.
- [docs/status.md](docs/status.md): where things stand and the next step.

## Names

- **Vrio Billing**: this repository; called **Vrio Config** in the 2026-12-03 split (`docs/decisions.md`). Builds no inbound payment API. Offers, agreements, invoices, payments, routing and retry decisions, and the Configuration API.
- **Vrio Vault**: card vaulting and the gateway connector, owned by the Vrio security team; part of **Vrio Payments** in the 2026-12-03 split, which also holds the inbound payment API. In PCI scope. The first payment provider Vrio Billing supports, not the only one.
- **Payment provider**: anything that runs a payment attempt for Vrio Billing (Vrio Vault, Spreedly, or a merchant's own Basis Theory or Evervault vault through a connector).
- **ScriptGate**: fraud and approval optimization. **Webdra** (CommerceCloud): the storefront. **Vrio Workspace**: sign-in, organizations and the admin screens' home.
- **Old Vrio CRM** (`sublytics`): the system being replaced. Reference only.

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
11. **Write only inside this repository.** Other folders (the old Vrio CRM `sublytics`, ScriptGate, CommerceCloud) are read only, even when connected with write access. Anything that should change there is written up as a note for JB to pass to the window that manages that project.

## Working with JB

- JB runs every command, commit and deploy himself. Give one command per fenced block, no comments inside it.
- Diagnostic output goes to `_diag/` in this repository (gitignored), never `/tmp`.
- Plan before building; JB says when to write.
- Measure rather than infer; estimate badly and say so.
- Every design states the business reporting it makes possible (for example, units committed to shipments but not yet released, against stock). If the design can produce a number the business needs, write the reporting requirement with it.
