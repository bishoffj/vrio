# Requirements: campaign settings that change billing (sales channels)

**Status:** draft 1, 2026-12-05. From `docs/parity/campaigns.md` (12 scenarios). Decisions held until the whole review is done.
**Scope:** the settings on a campaign that billing reads. In the new design a campaign is a **sales channel**; its storefront (look, content, scripts, analytics, hosted checkout behaviour) is Webdra's.
**For:** Vrio's AI framework. Business and functional requirements only.
**Cross-cutting rules:** `foundations.md` (FR-FND-001 to 015: actions, rules, automations, the delivery-to-payment chain, money, small functions, events, one public API, tenancy, principles 3, 4, 6, 8 and 9) applies here and is not repeated.

## Decisions for JB

| # | Question | Today | Proposed | What the choice changes | Entries |
|---|---|---|---|---|---|
| C1 | Recording accepted terms | the hosted checkout requires terms; nothing records which version was accepted | **Decided 2026-12-07 (Claude, delegated by JB; principle 4):** Billing records terms version and time per order and agreement; orders on channels that require terms are refused without it | dispute evidence and consent records | FR-CMP-004 |

## FR-CMP-001 A sales channel holds the billing settings of its orders
**Business need:** merchants sell through several storefronts and partners, each with its own payment, shipping and service setup.
**The system must:** hold per channel: name, categories, notes, open or closed (orders refused when closed); routing (route or fixed merchant account, FR-PAY-002); sales countries and regions, and whether they come from its shipping profiles; shipping profiles and whether they apply to renewals; payment rules (prepaid cards, BIN list, payment method required, optional billing fields, refund window, grouped charges); capture policy (FR-PAY-027); the services it uses (risk, 3DS, address validation, tax, outside checkout, fulfilment); its notices and sender; customer account creation; reward programmes; the offers it sells, with checkout links. Every change is recorded.
**Today:** the same settings on the campaign, mixed with storefront settings.
**Acceptance:**
- Given a closed channel, when an order is placed on it, then it is refused with "channel closed".
- Given a channel selling only to the US, when an order ships to Canada, then it is refused naming the region rule.
**Covers:** PAR-CMP-001, 002, 003, 004, 005, 006, 007, 010, 011.

## FR-CMP-002 Customer accounts belong to the portal
**Business need:** customers manage their subscriptions themselves.
**The system must:** raise an event at a customer's first approved order on a channel that offers accounts; the portal (Workspace) creates the login and sends the notice.
**Today:** the old system creates the login itself; one portal setting is read by nothing found (to confirm).
**Acceptance:**
- Given a channel with accounts on, when a first order is approved, then the portal receives the event and the customer gets their login.
**Covers:** PAR-CMP-008.

## FR-CMP-003 Payouts and pixels leave billing
**Business need:** affiliates are paid and ad networks informed.
**The system must:** carry the channel's CPA and attribution keys in the order events; pixel firing and payout gating are done by the attribution service.
**Today:** CPA recorded and pixels fired inside the charge.
**Acceptance:**
- Given an approved first order, when its event is published, then it carries the CPA and attribution keys.
**Covers:** PAR-CMP-009.

## FR-CMP-004 Accepted terms are recorded
**Business need:** merchants must show what a customer agreed to, especially for renewals.
**The system must:** record which terms (and version) a customer accepted, for which offers, and when; refuse an order on a channel that requires terms without that record (C1).
**Today:** enforced only by the hosted checkout; nothing recorded.
**Acceptance:**
- Given a channel requiring terms for recurring offers, when an API order for a recurring offer arrives without accepted terms, then it is refused.
**Covers:** PAR-CMP-012.

## FR-CMP-005 Migration
As FR-OFF-059 for these scenarios; each campaign becomes a sales channel with these settings; its storefront settings go to Webdra.
**Covers:** all rows of the campaigns matrix.
