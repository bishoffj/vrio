# Requirements: orders and the subscription lifecycle beyond offers

**Status:** draft 1, 2026-12-05. Written from the parity matrix (`docs/parity/orders-and-subscriptions.md`, 57 scenarios traced from `sublytics` `0a3a5a6db`) and docs 04 and 05. Not agreed: every "proposed" answer waits for JB (decisions table), and all decisions are held until the whole review is done (decisions 2026-12-05).
**Scope:** placing an order (staff and API), the order and its edits, the forms behind subscription actions, the charge record and staff charge actions, gift cards, customer balance and the credit ledger. Subscription behaviour itself is in `offers-and-billing.md`; payment decisions are in `payments-and-routing.md`.
**For:** Vrio's AI framework (decisions 2026-12-05). Business and functional requirements; no design or technology choices.
**Cross-cutting rules:** `foundations.md` (FR-FND-001 to 015: actions, rules, automations, the delivery-to-payment chain, money, small functions, events, one public API, tenancy, principles 3, 4, 6, 8 and 9) applies here and is not repeated.

## How to read an entry

As `offers-and-billing.md`. Covers name parity rows (PAR-ORD) and defects (DEF).

## Decisions for JB

Held (JB, 2026-12-05): none is answered until the whole review is done.

| # | Question | Today | Proposed | What the choice changes | Entries |
|---|---|---|---|---|---|
| O1 | How a repeated checkout is recognised | same customer, campaign, cart token and offers within 12 hours reuses the unpaid order | **Decided 2026-12-07 (JB, principle 1 with principle 3, today is wrong):** the caller's cart or checkout key; the 12-hour match only as a fallback, and a reused order is reported to the caller, never silent | attempt limits and conversion reports | FR-ORD-003 |
| O2 | Who may supply the tax amount | any caller; it overrides every calculation | **Decided 2026-12-07 (Claude, delegated by JB; principle 3):** only keys with that permission; recorded with its source | storefronts that compute their own tax | FR-ORD-004 |
| O3 | Adding to an authorised order | hosted checkout authorises, takes upsells, captures on a date | **Decided 2026-12-07 (JB accepted Claude's recommendation):** the capture automation waits until a stated time so additions can join the order; one capture if the hold covers them, otherwise a new authorisation for the difference | post-purchase upsells | FR-ORD-005 |
| O4 | Archiving a subscription | stops renewals; unarchive charges the missed one | **Decided 2026-12-07 (Claude, delegated by JB; principle 4):** archiving never changes billing; archived subscriptions with waiting charges listed at migration | what staff expect "archive" to do | FR-ORD-009 |
| O5 | Consent before a renewal | only Paysafe v2, Visa, first renewal | **Decided 2026-12-07 (JB accepted Claude's recommendation):** a consent step before the charge automation, required where the plan or the law needs it, with records kept | trials and regions that need consent | FR-ORD-013 |
| O6 | Correcting gift cards and credit | totals editable and rows deletable after use | **Decided 2026-12-07 (Claude, delegated by JB; principle 4):** issued amounts fixed; corrections and write-offs as ledger entries; used cards closed, not deleted | balances and their history | FR-ORD-015, 016 |

## 1. Placing an order

### FR-ORD-001 Customer and refusal
**Business need:** an order must belong to a known customer, and customers the merchant has blocked must not buy.
**The system must:**
1. Use the given customer, or find or create one from the details sent.
2. Refuse a customer flagged as fraud or blacklisted, with a reason code, before anything else.
3. Keep the IP address, session and referral token on the order, and give the referral discount the reward profile allows.
**Today:** as stated (`create_attempt_order`).
**Acceptance:**
- Given a blacklisted customer, when an order is placed, then it is refused with "customer blacklisted" and no order is charged.
**Covers:** PAR-ORD-001.

### FR-ORD-002 Addresses
**Business need:** shipping and billing must be complete and allowed for the channel.
**The system must:** default shipping to billing, take billing from shipping when "same" is chosen, check the shipping address against the channel's rules and required fields, and refuse with the reason.
**Today:** as stated.
**Acceptance:**
- Given a channel that does not ship outside the US, when an order ships to Canada, then it is refused naming the address rule.
**Covers:** PAR-ORD-002.

### FR-ORD-003 A repeated checkout is the same order
**Business need:** a customer who retries after a decline must not create duplicate orders, and attempts must be counted on one order.
**The system must:** treat a checkout with the same caller key as another attempt on the same order (O1); without a key, match the same customer, channel, cart and lines within 12 hours. A retry by the customer, by staff taking a payment, or by a partner is such an attempt, with the same or a new payment method: it passes the retry policy's counter and network limits (FR-PAY-009 item 5), is checked again by ScriptGate, and is refused beyond the merchant's cap per order and per card within a window (card testing); the caller gets a reason it can show the customer.
**Today:** the 12-hour match only. "Max attempts per order" caps attempts on an order's first charge, and "reattempt restrictions" cover manual reattempts over the API, but both sit on the route and apply only to routed orders (`Routing.php` 276, 334, 1324 to 1339).
**Acceptance:**
- Given a declined checkout with key K, when it is resubmitted with K and a new card, then the same order gets a second attempt.
- Given a cap of 3 attempts per order, when a fourth is submitted, then it is refused with the reason and nothing is sent to the provider.
**Covers:** PAR-ORD-003.

### FR-ORD-004 Credits, gift cards, codes and supplied tax at checkout
**Business need:** customers pay part of an order with credit or gift cards and use codes; some storefronts compute tax themselves.
**The system must:**
1. Validate customer balance and each gift card before the order is created, refusing with the reason.
2. Apply them, and discount codes, in the price calculation (FR-OFF-020, 023 to 025).
3. Accept a supplied tax amount only from a key with that permission (O2), record it as supplied and show it in the price steps.
**Today:** balances and cards validated first; any caller may supply tax, which overrides every calculation.
**Acceptance:**
- Given a key without the permission, when it sends a tax amount, then the request is refused.
**Covers:** PAR-ORD-004, 007.

### FR-ORD-005 Authorise, add, capture
**Business need:** hosted checkouts take post-purchase upsells on the same payment.
**The system must:** keep an authorised order open for additions until a stated time (O3); price additions into the same order; capture once within the authorisation's validity, or take a new authorisation for the difference; follow the channel's capture policy (FR-PAY-027).
**Today:** authorisation, capture date from the abandoned-order delay, capture job.
**Built as (FR-FND-003):** trigger: the order is authorised; deadline: the stated time for additions, and before the authorisation expires; action: capture once, or take a new authorisation for the difference (FR-PAY-027).
**Acceptance:**
- Given an authorised 30.00 order and an accepted 15.00 upsell, when the capture time comes, then 45.00 is captured, or 30.00 captured and 15.00 charged if the provider cannot capture more than authorised.
**Covers:** PAR-ORD-005.

### FR-ORD-006 3DS data, browser details, test orders, carts
**Business need:** authentication data and test orders must be handled correctly; carts belong to the storefront.
**The system must:**
1. Accept 3DS results and browser details with an order and pass them to the provider (FR-PAY-016).
2. Mark test orders (flag or test card), never send them to a live provider, never count them in caps or reports.
3. Offer quotes and checkout links; cart screens are Webdra's or the admin's.
**Today:** as stated; one posted 3DS field is unused.
**Acceptance:**
- Given a test card, when an order is placed, then it is marked test and reaches only the test provider.
**Covers:** PAR-ORD-006, 008, 009, 019, 024.

### FR-ORD-007 Staff place and extend orders
**Business need:** staff take orders by phone and add to existing ones.
**The system must:** let staff place an order with a shipping profile, add offers or upsells to an existing order or subscription, and record who did it.
**Today:** as stated.
**Acceptance:**
- Given an existing order, when staff add an offer, then it joins the order and is charged by its plan.
**Covers:** PAR-ORD-010, 011, 033.

### FR-ORD-008 No checkout behaviour depends on the host
**Business need:** every tenant gets the same rules.
**The system must:** filter every response by the caller's permissions on every tenant; apply merchant account fallbacks by routing policy (FR-PAY-006), not host.
**Today:** response filtering on four hosts; a fallback swap on one (DEF-061).
**Acceptance:**
- Given an API user without merchant view permission, when a charge response is returned, then gateway texts and merchant details are absent on every tenant.
**Covers:** PAR-ORD-012; DEF-061.

## 2. The order and its lines

### FR-ORD-009 Order record, edits and archive
**Business need:** staff correct orders and keep lists tidy without changing billing by accident.
**The system must:**
1. Keep the order's links, dates (created, authorised, ordered, capture due, captured), initial total and test flag; create the customer's portal login at the first approved charge.
2. Let staff and callers change contact details, addresses, card, order discount, shipping profile and capture date, before and after the order is placed; a change that affects price reprices waiting charges by the same calculation, keeping their recovery discounts (DEF-026).
3. Record marketing consent with source and time, changeable later.
4. Archive and unarchive orders and subscriptions as a view state only; archiving never changes billing (O4).
5. Keep notes and a revision for every change.
**Today:** as stated, except: repricing drops recovery discounts (DEF-026); archiving a subscription stops its renewals (DEF-062).
**Acceptance:**
- Given a subscription with a renewal due tomorrow, when it is archived, then the renewal still runs tomorrow.
- Given a waiting retry with a 20% recovery discount, when the order discount changes, then the retry keeps the 20%.
**Covers:** PAR-ORD-013, 014, 015, 016, 017, 018, 034, 037; DEF-026, DEF-062.

### FR-ORD-010 Line states
**Business need:** every line's state must be clear, and only some states renew.
**The system must:** hold one table of line states (waiting or authorised, declined, rejected upsell, removed, active, paused, expired, cancelled, complete, archived), what moves a line in and out of each, and whether it renews; allow callers to set only the pre-charge states; let staff edit a line's offer and state only before it is charged.
**Today:** the same states, "Partial" meaning waiting or authorised.
**Acceptance:**
- Given a line in "rejected upsell", when the order is charged, then that line is not charged and its stock is not checked.
**Covers:** PAR-ORD-023, 035, 038.

### FR-ORD-011 Subscription actions from the order screens
**Business need:** staff manage subscriptions from the order.
**The system must:** offer cancel (with type), reactivate (optionally resetting expiry), pause, unpause, expire, swap offer, swap item, change quantity, change frequency, edit gift details and resend the gift, add a free shipment, start a return, each as specified in `offers-and-billing.md` and recorded.
**Today:** as stated.
**Acceptance:**
- Given a cancelled subscription, when staff reactivate it with "reset expiry", then its expiry is set from the first phase's rule.
**Covers:** PAR-ORD-025, 026, 027, 028, 029, 030, 031, 032.

### FR-ORD-012 Records owned elsewhere
**Business need:** fraud results, pixels and outside platform states belong to the services that produce them.
**The system must:** keep the risk verdict and a reference to ScriptGate's record; raise order events for pixels and attribution (Webdra, ScriptGate); keep an outside platform's state beside the local one (integrations).
**Today:** full fraud records, pixel firing and linked states inside the old system.
**Acceptance:**
- Given an approved first charge, when the event is published, then it carries the attribution keys the pixel service needs.
**Covers:** PAR-ORD-020, 022, 036.

## 3. Charges

### FR-ORD-013 What a charge is
**Business need:** merchants and reports need to know what was owed and what was tried.
**The system must:**
1. Split what is owed (invoice, with lines and price steps) from what was tried (attempts with the provider's answer).
2. Hold amounts in integer minor units with currency; conversions in reporting with the rate.
3. Join customer, card, shipment, dispute and outside platform details in reporting, not copy them onto charges; keep forecasts in reporting.
4. Ask consent before a renewal where the plan's consent policy requires it (O5), hold the renewal until given, and keep consent records.
**Today:** one transaction row holds both, with decimal amounts, US-dollar copies, copied columns and forecast odds; consent only for Paysafe v2.
**Acceptance:**
- Given a renewal needing consent, when consent is not given within the stated time, then the plan's rule applies (cancel or skip) and the record shows why.
**Covers:** PAR-ORD-039, 040, 041, 042, 043, 044, 045, 052.

### FR-ORD-014 Staff charge actions
**Business need:** staff manage waiting and completed charges.
**The system must:** offer charge now, change date, price, item, final, skip and unskip, extend the delivery wait, apply balance, capture, refund, void, cancel a waiting refund, record a reversal, record disputes, record cash and checks and returned checks, and retry, each as specified in `offers-and-billing.md` and `payments-and-routing.md`, through the same checks (FR-PAY-028).
**Today:** as stated; staff retry skips checks (DEF-059).
**Acceptance:**
- Given a returned check, when recorded, then what it paid is owed again and the merchant's decline policy runs.
- Given a waiting charge for quantity 3, when staff change its item, then it is priced for 3 units through the one price calculation (FR-OFF-020; today: one unit, DEF-078).
**Covers:** PAR-ORD-021, 046, 047, 048, 049, 050, 051; DEF-059, DEF-078.

## 4. Gift cards and customer balance

### FR-ORD-015 Gift cards
**Business need:** customers buy and spend stored value.
**The system must:** issue a card with a fixed amount, expiry and active flag; compute its balance from ledger entries (uses, returns, corrections); refuse use when inactive, expired or short; let staff close a card or add a correcting entry with a reason, never change its issued amount or delete it once used (O6); support claim for gift subscriptions.
**Today:** total editable and card deletable after use (DEF-063).
**Acceptance:**
- Given a used 50.00 card with 20.00 left, when staff correct it, then a correcting entry is added and the history shows both.
**Covers:** PAR-ORD-053, 054, 055, 056; DEF-063.

### FR-ORD-016 Customer balance
**Business need:** merchants give and approve store credit.
**The system must:** add credit by staff (request at one permission level, approval at a higher one) and by reward profiles; apply auto-apply credit to each charge when it runs; expire credit on its date; release credit held by a cancelled charge or refund; correct or remove credit only by a new entry with a reason.
**Today:** as stated, except credit rows can be edited and deleted (DEF-063).
**Acceptance:**
- Given a 10.00 auto-apply credit and a 25.00 renewal, when it runs, then 15.00 is charged and the credit is used.
**Covers:** PAR-ORD-057; DEF-063.

### FR-ORD-018 Bulk actions
**Business need:** staff act on many orders, subscriptions or customers at once without new risks.
**The system must:** run a bulk action as the same API action per item, with the same checks, permissions and events, recording each item's result; offer no bulk hard delete (orders and customers are closed or erased, FR-CUS-005); offer, for boxes (FR-OFF-063): send held boxes anyway with the last or the default selection, skip held boxes or move them to the next period, swap one item for another in the chosen subscriptions' upcoming and standing selections with notice to customers, and include signups made after the signup cutoff in the current period (FR-OFF-015); where a swap would break a box's rules, refuse it for that subscription with the reason and leave its selection unchanged; move an order to another customer by copying its address and payment method reference, never reassigning a record other orders use.
**Today:** bulk delete removes order rows (DEF-071) and customers (DEF-069) with no checks; bulk reactivate skips the past-expiry check that single reactivate applies, reports success, and the next expiry run expires the subscription again (DEF-088, run 2026-12-08); moving an order reassigns shared address and card records.
**Acceptance:**
- Given 50 subscriptions selected for bulk cancel, 3 of which cannot be cancelled, when it runs, then 47 are cancelled, 3 are refused with the single-action reason, and each has an event.
- Given a bulk swap of item X for item Y on a box allowing one of each, when a subscriber already has Y, then that subscriber's swap is refused with the reason, their selection is unchanged and the box is not held.
**Reporting:** bulk actions per type and user, with items succeeded and refused by reason, and the state of each item a day later (so a "success" that was undone is visible).
**Covers:** PAR-ORD-058; DEF-069, 071, 088.

## 5. Migration

### FR-ORD-019 The quote record
**Added:** 2026-12-11 (JB: decisions of 2026-12-11; gaps drafted for review).
**Business need:** a quote is the price promise a checkout charges against, and later the business quote a buyer accepts, as one record.
**The system must:**
1. Hold each quote with its lines and totals (FR-OFF-020), currency, expiry, customer or account, channel and actor (an agent included, FR-FND-019), the terms shown (FR-CUS-015 item 3), and a state: open, accepted, expired, superseded (a newer quote for the same checkout key) or cancelled.
2. Charge only an open, unexpired quote, once; it is then accepted.
3. For business terms (Phase 6): send a quote as a document, record the buyer's acceptance and create the agreement from it, on the same record.
**Today:** price worked out at charge time; no stored quote.
**Reporting:** quotes made, accepted, expired and superseded by channel and actor; time from quote to charge; refusals at charge by reason.
**Acceptance:**
- Given an expired quote, when it is charged, then it is refused with "quote expired".
- Given an accepted quote, when the same charge is sent again with the same idempotency key, then the original result is returned; with a new key, it is refused with "quote already used".
**Covers:** doc 17 §5.7.

### FR-ORD-017 Proof of parity and settings carried
As FR-OFF-059, for this document's scenarios. At migration: list archived subscriptions with waiting charges (O4), keys that supply tax (O2), unpaid orders under 12 hours old (O1), and gift cards or credits whose totals were edited after use (O6); carry gift card and credit balances as opening ledger entries with their history.
**Covers:** all rows of the orders matrix.

## Not in this document

- Shipments, returns and fulfilment release: fulfilment domain.
- Postbacks on orders, subscriptions and charges: integrations domain.
- Reward profiles: catalogue domain.
