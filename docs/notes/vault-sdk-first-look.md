# Vrio Vault SDK: first look

**Date:** 2026-12-09. **Source:** the AWS Vrio Production connector (account 309036586226, role Vrio-Claude-AIAgent-ProdRole, read only; identity checked first). Resource names and API routes only. No secrets, stored data or log contents were read.

## What is deployed

Payments Vault runs in **us-east-2 and us-west-2** (the same functions in both), with edge pieces in **us-east-1**.

| Piece | What it is (from names and descriptions) |
|---|---|
| CloudFront `payments.vrio.app` | "Payments Vault SDK Distribution": where the browser SDK is served |
| CloudFront `vault.vrio.app` | "Payments Vault CHD retrieval edge (machine-to-machine, viewer mTLS Required)" |
| `payments-vault-sdk-authorizer` (us-east-1) | Authorizer at the edge for the SDK |
| `payments-vault-tokenize` + `-tokenize-authorizer` | Card tokenization (HTTP API `POST /tokenize`) |
| `payments-vault-payments` | The payments API (routes below) |
| `payments-vault-chd` + `-chd-signer` | Card-data retrieval for machine-to-machine callers (REST API `GET /chd`, mTLS) |
| `payments-vault-public-api` | REST API with only `/` exported (likely a front door or routing to the others; to check) |
| `payments-vault-idempotency-sweeper` | Cleans up idempotency records |
| `payments-vault-pci-network-validator` | Checks PCI network rules |
| `*-default-deny`, `*-deny-all-authorizer` | Deny-by-default authorizers |
| `payments-vault-e2e-tok-valkey` | End-to-end test against a Valkey store |

## The payments API (HTTP API routes, us-east-2)

- `POST /payments`
- `GET /payments/{paymentId}`
- `GET /payments/{paymentId}/transactions`
- `POST /payments/{paymentId}/capture`
- `POST /payments/{paymentId}/complete`
- `POST /payments/{paymentId}/refund`
- `POST /payments/{paymentId}/void`
- `POST /tokenize` (tokenize API)

## What it suggests for Billing

- A **payment** with many **transactions** matches the Sale and Transaction model (a Sale paid by one or more attempts). Billing's Sale would map to a Vault payment per attempt or per Sale; to confirm with the Vault team.
- `complete` alongside `capture` suggests a step after an action the customer takes (for example 3-D Secure). To confirm.
- Card data never leaves Vault except through the mTLS edge for named machine callers. Billing should need only tokens and the payments API.

## Not yet known (next steps)

1. The request and response schemas: the API exports carry no schemas. Ask the Vault team for the OpenAPI or the SDK's typed client, or read the Lambda configuration (read only) for hints.
2. Whether the run-sheet items (§3 of `docs/notes/drew-session-run-sheet.md`) are covered: network transaction ID and ARN per charge, fingerprint per method, method type, decline categories, account updater event, gateway refund feed.
3. How a renewal is flagged merchant-initiated with the original network reference.
4. Whether the SDK at `payments.vrio.app` is the checkout component Webdra embeds.
5. The SDK's source: no CodeArtifact repositories exist in this account; the package may live in Bitbucket or npm.
