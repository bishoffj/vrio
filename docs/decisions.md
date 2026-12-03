# Decision log

Each entry: what was decided, what was rejected and why. Newest first.

## 2026-12-02 — Catalog is standalone; built-in stock count by default

- **Decided:** Vrio has its own complete catalog: products, variants, bundles, SKUs, prices (all models), tax category, weight, cost, name, plain description and images for receipts and the customer portal. It sells and bills with no storefront connected (API-only, call center, any storefront). Each item carries the merchant's own keys and optional outside references (Webdra, Shopify, old Vrio) so the API and migrations never need Vrio IDs.
- **Decided:** stock comes from a built-in simple count by default; an outside source (3PL via rETL, a storefront) can replace it behind the same interface.
- **Not Vrio's job:** merchandising (page content, rich galleries, funnels, experiments). Storefronts such as CommerceCloud add that on top, referencing Vrio items by key. CommerceCloud stays vendor-agnostic; Vrio stays storefront-agnostic.
- **Rejected:** "the storefront owns presentation" and "stock only from an outside source". Both would make Vrio depend on a neighbor to function.
- **Built in:** Phase 1 (products, variants, bundles, simple prices, keys, outside references, stock interface); Phase 2 (Offer steps referencing items); Phase 5 (metered prices); Phase 6 (price lists).

## 2026-12-02 — Language: TypeScript for the engine and API, Python allowed for analytics and AI evaluation

- **Decided:** TypeScript (Node 22, strict) for the engine, API and admin screens. Python is allowed for Phase 3 analytics and AI-evaluation jobs, which only read events.
- **Why:** strict compile-time checks on state machines and money rules; one shared definition of requests and responses between screens and API; mature mutation testing (Stryker), which the every-test-has-a-mutant rule depends on; matches Vrio Workspace and its framework if this moves there.
- **Rejected:** Python for the core. It matches ScriptGate and CommerceCloud (measured: both Python backends) and has overflow-free integers, but its type checking is optional and its mutation tools are slower and less mature.
- **Guard:** money never touches floating-point arithmetic; a money test with a mutant enforces it (step 3).

## 2026-12-02 — Repository skeleton tooling

- **Decided:** Node 22, strict TypeScript, Vitest for tests, Stryker for mutation testing, ESLint with typescript-eslint strict type-checked rules, GitHub Actions running type check, lint and tests on every push.
- **Rejected:** Jest (slower, needs extra configuration for native ES modules and TypeScript; Stryker supports both, so Vitest costs nothing in mutation coverage).
- **Deferred:** the AWS SAM template. CloudFormation refuses a template with no resources, so it arrives with the first function rather than as an empty file.
- **Temporary:** `passWithNoTests` is on in `vitest.config.ts` so the empty skeleton passes. Remove it when the first real tests land (step 3, money and allocation).

## 2026-12-02 — Build standalone, portable to Vrio later

- **Decided:** a new repository (`bishoffj/vrio` on GitHub) in JB's own environment. Local first; one new AWS account in JB's organization when latency, scale and cost tests need real AWS.
- **Rejected:** building inside Vrio's company AWS, Bitbucket and framework from day one. It put other teams' access and approvals in the critical path before any test could run.
- **Portability rules:** see `plan/13-setup-standalone.md`.

## 2026-12-02 — Nothing copied from the old system

- **Decided:** the old Vrio CRM (`sublytics`) is reference only.
- **Rejected:** porting or seeding from its code. The point is to rebuild around outcomes, not to carry its design forward.

## Open — decided by Phase 0

- Transactional database: DynamoDB versus Aurora Serverless v2 (Postgres).
- Timer approach: one scheduled wake-up per due item versus a due-work table drained by a worker.
