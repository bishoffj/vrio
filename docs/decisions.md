# Decision log

Each entry: what was decided, what was rejected and why. Newest first.

## 2026-12-03 — Vrio Billing drives the payment attempt loop

- **Decided:** Vrio Billing calls the payment provider for each attempt ("run this attempt on merchant account X with payment credential Y") and decides what happens next. This holds for customer checkouts, renewals and retries alike.
- **Why:** Spreedly, Basis Theory and Evervault are called; none of them calls out to a routing service. A vault-agnostic Vrio Billing therefore has to drive the loop. One loop also serves renewals, which Vrio Billing starts itself.
- **Kept as an option, not built yet:** a decision endpoint that Vrio Vault's Payment API calls on customer checkouts ("which gateway?", then "what next?"). Each attempt costs one Vrio Billing to Payment API round trip in either direction, so this is a convenience for Vrio Vault, not a speed gain. It depends on the security team (doc 03, item 10).
- **Rejected:** the Payment API as the only entry point, with Vrio Billing answering its questions. It cannot work with providers that never call out, and it puts order data through the cardholder data environment.
- **Design rule:** the decision is one function ("given this charge and the attempts so far, what next?") with thin entry points around it, so adding the optional endpoint later changes no decision code.

## 2026-12-03 — Vrio Billing is vault-agnostic; Vrio Vault is the first provider

- **Decided:** Vrio Billing works with any payment provider behind one interface, the same way CommerceCloud stays vendor-agnostic. Vrio Vault is the first provider built. A merchant whose team requires its own vault (for example Basis Theory) can still use Vrio Billing.
- **Measured (2026-12-03, providers' own docs):** Spreedly vaults cards and connects to gateways (a purchase names a gateway token and a payment method token). Basis Theory and Evervault hold or encrypt the card and swap it into a request someone else writes, through their proxy, on its way to the processor; they have no gateway connectors.
- **So "the vault" is three jobs:** hold the card; speak each gateway's language; translate each gateway's decline reasons into common categories. Vrio Vault and Spreedly do all three. Basis Theory and Evervault do the first, plus a pipe.
- **Interface:** run one attempt on a merchant account with a payment credential, and return a standard outcome. Each adapter declares what it supports (decline categories, card details such as BIN, where the network transaction ID is kept, 3DS, duplicate-charge protection) instead of Vrio Billing assuming it.
- **Records:** a stored payment credential is provider, provider reference and non-sensitive card details. A merchant account is executing provider plus that provider's own reference (for example a Spreedly gateway token or a Vrio Vault merchant ID).
- **Recommended for Basis Theory and Evervault merchants:** Vrio Vault's gateway configuration engine gains a mode that sends through the merchant's own vault proxy (doc 03, item 9). The card never leaves the merchant's vault.
- **Rejected:** Vrio Billing building gateway requests itself (brings back the old CRM's 65 gateway adapters, about 50,000 lines); supporting only providers that connect to gateways themselves (turns away merchants whose team requires their own vault); running connectors inside each vault provider's hosted code (rebuilt for every provider).
- **Phase 0:** the vault stub implements this provider-neutral interface, and a second fake shaped like Spreedly checks that the interface is not shaped around one product (doc 12, amended).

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

## Open — owned by the Vrio security team (doc 03, items 9 to 11)

- Will Vrio Vault's connector send through a merchant's own Basis Theory or Evervault proxy?
- Will Vrio Vault's Payment API call a Vrio Billing decision endpoint on customer checkouts?
- Can a single-use payment token be retried on a second gateway?

## Open — decided by Phase 0

- Transactional database: DynamoDB versus Aurora Serverless v2 (Postgres).
- Timer approach: one scheduled wake-up per due item versus a due-work table drained by a worker.
