# Vrio

A ground-up rebuild of the Vrio billing engine: offers, agreements (subscriptions), invoices, payments and the rules and timers that connect them, served as an API for a separate single-page app and for storefronts such as Webdra.

**Status:** Phase 0, decide and prove. No business features yet. See [docs/plan/12-phase-0-test-plan.md](docs/plan/12-phase-0-test-plan.md).

## What this is not

- Not a port of the old Vrio CRM (the `sublytics` repository). That code is read for reference only; nothing is copied from it.
- Not a card vault or gateway. Card data never enters this system; the Vrio vault holds cards and talks to gateways.
- Not a storefront (Webdra), fraud engine (ScriptGate), identity service (Vrio Workspace) or general integration hub (rETL.ai).

## Getting started

Requires Node 22 (see `.nvmrc`).

    npm install
    npm run check

`npm run check` runs type checking, linting and tests. `npm run mutate` runs mutation testing.

## Layout

| Path          | Contents                                                        |
|---------------|-----------------------------------------------------------------|
| `src/`        | Application code                                                |
| `test/`       | Tests that span more than one module                            |
| `docs/plan/`  | The analysis of the old system and the rebuild plan             |
| `docs/decisions.md` | Every foundation decision, with the options rejected and why |

## Portability

Built in JB's own AWS environment, designed so it can move into Vrio's company environment without a rewrite: AWS SAM, Node 22, strict TypeScript; no account IDs, regions or domains in code; sign-in and the vault each behind one interface. See [docs/plan/13-setup-standalone.md](docs/plan/13-setup-standalone.md).
