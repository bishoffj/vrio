# What Vrio Is, and How It Meets Its Neighbors

Revised 2026-12-02 after JB's correction: **nothing moves to any other repository.** `vrio-workspace`, `scriptgate` and `commercecloud-catalog` were shared to show the landscape and the macro approach. **The rebuild focuses solely on Vrio.** The old Vrio/Sublytics storefront was a failure; Webdra (CommerceCloud) is the storefront, built from the ground up and continuing separately. Anything in the old CRM that isn't Vrio's job is **dropped from scope**, not migrated.

The first version of this doc framed things as "what moves to Webdra / ScriptGate". That framing was wrong and is replaced here.

---

## 1. What Vrio is

**Vrio is the billing and payments platform: the money engine.** API-first, headless, AI-operable, multi-tenant.

| Vrio owns | Notes |
|---|---|
| Commercial terms | Products/SKUs as sold, prices (all pricing models), plan versions, adjustment rules, policies (doc 05) |
| Binding quotes and checkout API | Priced with every validation, the customer and the full address, then charged by quote ID or refused. Headless: no storefront |
| Agreements | One-time orders, subscriptions, B2B contracts, usage; triggers (doc 04, 05) |
| Invoices, ledger, credits, payments and allocations | One money model for every market (doc 05) |
| Payment orchestration | Eligibility, routing, retries over the vault; agent payments (AP2 mandates, network agent tokens) (doc 02) |
| Collection | Card retries and invoice-on-terms collection on one engine (doc 02, 05) |
| Fulfillment release | Fulfillment orders and release policy as events; Vrio doesn't run 3PL integrations itself |
| Merchant analytics | Lakehouse + semantic layer + pivot (doc 06) |
| Events and webhooks | The integration surface everything else uses (doc 08) |
| AI operator | Commands as tools, simulate, approve (doc 07) |
| Billing configuration UI | An application in the Workspace shell |

## 2. What Vrio is not (dropped from scope)

| Old CRM area | Why it's not Vrio | What Vrio keeps |
|---|---|---|
| Storefront: campaign pages, menus, templates, collections, redirects, reviews, fonts (~55 tables with trackers/visits, doc 01) | The storefront attempt failed; Webdra is the storefront | A **sales channel** reference on orders and agreements |
| Trackers, visits, pixels, CPA postbacks, ad spend | Attribution and ad-network delivery aren't billing | **Attribution keys** carried on orders (doc 04 #9) and included in events |
| Fraud scoring, device checks | A risk verdict is an input to billing, not its job | Eligibility rules read a verdict; `risk_context` passed through to the vault |
| Non-PCI third-party integrations (3PLs, shipping, marketing, helpdesk, CRM sync: most of the 115 drivers, doc 08) | **rETL.ai's job** (§3) | Events out and API in |
| Tenancy, users, permissions, sign-in | Workspace's job | `orgId` / `subOrgId` on every record |
| Card data, gateways | Vault's job | Token + card metadata |

## 3. How Vrio meets its neighbors (as if each were fully working)

| Neighbor | Vrio → neighbor | Neighbor → Vrio |
|---|---|---|
| **Workspace** | Billing UI runs inside its shell | Org/sub-org IDs (Vrio's tenant keys), users, roles, sessions |
| **Payments Vault** | Charge, refund, void, capture with an idempotency key, vault token, merchant account, `risk_context` (doc 03) | Normalized outcomes, token metadata, async events |
| **rETL.ai** (non-PCI integrations; "a built Zapier") | **Events and webhooks:** order paid, agreement changed, invoice issued, fulfillment order released or cancelled, refund, dispute | **API commands:** shipment shipped/delivered (can fire a billing trigger, doc 05), returns, customer updates, catalog or price updates from outside systems; all idempotent |
| **ScriptGate** | Commerce facts (purchase, refund, cancellation, dispute, renewal) in ScriptGate's shapes | Risk verdict and flags at checkout; a session reference as an attribution key |
| **Webdra** | Binding quotes, charges, agreements, customer portal data through the public API | Checkout requests (it's the first API client) |

**The split rule:**
- Integrations on the **synchronous money path** stay as Vrio provider contracts with timeouts and fallbacks: tax quote and commit, address validation at quote, risk verdict, routing advisor, recovery and dunning services.
- **Everything asynchronous** (fulfillment, marketing, CRM, helpdesk, accounting sync) is rETL's.
- Platform migration importers (Konnektive, Sticky, Recharge, Recurly…) stay Vrio's, because they write Vrio's core records.

## 4. Evidence the money engine must be better (from Webdra's measured contract)

Webdra holds VRIO to a written provider contract and has logged defects (`commercecloud-catalog/docs/PROVIDER-ADAPTER-CONTRACT.md`, `VRIO-likely-defects-2026-11-17.md`). The rebuild treats them as **acceptance criteria**, because any API client would hit them:
1. The quote must equal the charge, with every validation, the customer, and tax with the full address (defects 6, 7, 18).
2. Null is not zero (defect 1).
3. No silent renumbering or copying of terms (defects 2, 8, 9).
4. One discount model with consistent caps (defects 3, 4, 5).
5. Versioned plans and an explicit price policy (gap 11).
6. Credits and gift balances applicable to renewals (gap 12).

## 5. Open questions

1. **Product record:** Vrio is the source for SKUs and prices. When a storefront (Webdra or another) holds the presentation, what's the sync direction for titles and variants?
2. **Customer notices** (renewal reminders, dunning, invoices, consent): does Vrio send them, or emit events for a messaging service to send? (Vrio needs some, e.g. consent and invoice delivery, regardless of storefront.)
3. **Event envelope:** align Vrio's events with ScriptGate's existing envelope, so one format serves the suite (rETL included).
4. **rETL contract:** when rETL is defined, confirm it subscribes to Vrio's webhooks/event catalog and calls the public API, with no private channel.
