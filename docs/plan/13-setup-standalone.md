# Setup — Building Standalone, Portable Later

**Date:** 2026-12-02
**Decision (JB):** the rebuild is built new and independent, in JB's own environment. Nothing from Vrio's teams is needed to start. It is designed so moving it into Vrio's environment later is a lift, not a rewrite.

**Rejected:** building inside Vrio's company AWS, Bitbucket and framework from day one. It put Bitbucket admins, infrastructure access, SSO and LocalStack tokens in the critical path before a single test could run, for no benefit to Phase 0.

## What JB does

| # | Item                    | When                     | Detail                                                                                              |
|---|-------------------------|--------------------------|-----------------------------------------------------------------------------------------------------|
| 1 | Create a private repo   | Now                      | Suggested name `vrio-billing`, on GitHub alongside his other products.                              |
| 2 | Nothing in AWS yet      | Now                      | Correctness tests (T1–T6, T9) run locally on DynamoDB Local and Postgres in Docker. Free LocalStack covers the rest; no Pro token needed. |
| 3 | One new AWS account     | When T7/T8/T10 are ready (latency, scale, cost) | Created in his own organization (`jb-org-management`), e.g. `vrio-billing-dev`, the same way ScriptGate's accounts were. Separate from ScriptGate and CommerceCloud so costs and Lambda concurrency stay isolated. Request a Lambda concurrency increase on day one (new accounts start low). |

## Portability rules (so a move to Vrio's environment stays easy)

- **Same stack shape as Vrio's framework:** AWS SAM, Node 22, strict TypeScript. Moving means copying templates, not translating them.
- **No account IDs, regions, domains or ARNs in code.** All of it comes from deployment parameters.
- **Sign-in behind one interface.** Phase 0 uses a test token issuer; Workspace / accounts.vrio plugs in later via standard OIDC.
- **Vault behind one interface.** Phase 0 uses the stub; the real vault plugs in when its contract is agreed.
- **Every record carries an org/sub-org stamp** matching Workspace's model, so tenancy doesn't change on the move.
- **CI that can be recreated anywhere:** GitHub Actions now; the same steps map to CircleCI later.

## What is not needed

No Bitbucket, Jira, Vrio SSO, Vrio AWS accounts, LocalStack Pro token, app registration, production data or vault team sign-off to start. Those come in only if and when the decision is made to move it.
