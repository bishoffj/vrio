# Requirements: customer

**Status:** draft 1, 2026-12-05. From `docs/parity/customer.md` (11 scenarios) and the customer rows of orders (PAR-ORD-001 to 004, 008, 053 to 057). Decisions held until the whole review is done.
**Scope:** the customer record, consent, risk flags, history, deletion and erasure, addresses, payment methods on file (references and metadata; card data is Vrio Vault's), test payment methods and customer sign-in.
**For:** Vrio's AI framework. Business and functional requirements only.
**Cross-cutting rules:** `foundations.md` (FR-FND-001 to 015: actions, rules, automations, the delivery-to-payment chain, money, small functions, events, one public API, tenancy, principles 3, 4, 6, 8 and 9) applies here and is not repeated.

## Decisions for JB

| # | Question | Today | Proposed | What the choice changes | Entries |
|---|---|---|---|---|---|
| H1 | What blocking a customer does to their existing subscriptions | depends on the path: the edit checkbox cancels nothing; a chargeback cancels the disputed subscription only (measured 2026-12-07) | **decided 2026-12-07 (option 2):** blocking stops new orders and staff choose which subscriptions stop (all or selected); a chargeback stops the disputed subscription and prompts staff to decide on blocking; default selection: all subscriptions selected, staff deselect to keep (Claude, delegated by JB, 2026-12-07) | whether a blocked customer keeps being charged | FR-CUS-003 |
| H2 | Whether checkout may change an existing customer's profile | yes, with no sign-in | **Decided 2026-12-07 (Claude, delegated by JB; principle 6):** only when signed in or verified; otherwise the order keeps what was posted and the profile is unchanged | who can change a customer's details | FR-CUS-001 |
| H3 | Privacy erasure | none; staff can only hard-delete | **Decided 2026-12-07 (Claude, delegated by JB; principle 4):** a recorded erasure that anonymises personal data and keeps the financial records the law requires, refused while anything is active | privacy compliance and record keeping | FR-CUS-005 |

## FR-CUS-001 The customer record
**Business need:** one trusted record per customer that staff, notices and reports rely on.
**The system must:** hold a customer per tenant identified by email (verified), with name, phone, birthday, gender, pronoun and the source platform's ID when imported; refuse a second customer with the same email; attach checkout orders to the existing customer, changing profile fields only when signed in or verified (H2); keep the campaign, offer and tracking values per order; change the sign-in email and the customer email together or not at all.
**Today:** profile, opt-in and attribution overwritten by any checkout with the email (DEF-070); customer saved even if the sign-in change fails.
**Acceptance:**
- Given customer jane@example.com named "Jane Doe", when an order is placed with that email and the name "J. Smith" without signing in, then the customer is still "Jane Doe" and the order records the posted name.
**Covers:** PAR-CUS-001; PAR-ORD-001; DEF-070.

## FR-CUS-002 Marketing consent
**Business need:** merchants must message only people who agreed, and prove it.
**The system must:** record consent per channel (email, text) with time, source, wording and the order or page it came from; keep it as history; change it only by the customer's action or a recorded staff action; expose it to every marketing send (FR-NOT-004) and to marketing integrations.
**Today:** one flag rewritten on every order, read by nothing (DEF-066); opt-out link handled outside the repository (security finding 7).
**Acceptance:**
- Given a customer who opted out by link, when they later order without ticking the box, then they stay opted out and both events are in the history.
**Covers:** PAR-CUS-002; DEF-066.

## FR-CUS-003 Risk flags and the block list
**Business need:** stop known bad actors without hurting good customers.
**The system must:** take risk verdicts from ScriptGate; keep a tenant block list on email, phone, address and payment-method fingerprint; refuse new orders that match, with a reason code; when staff block a customer, stop the future charges and shipments of the subscriptions they select (all, or chosen ones; H1), while refunds, disputes and required notices continue; when a chargeback or dispute alert is recorded, stop that subscription and show staff the customer's other active subscriptions with a warning, without blocking the customer automatically; record who set or cleared a flag, why, and what was stopped.
**Today:** two flags per customer record, checked only on new orders; the edit checkbox cancels nothing, a chargeback cancels only the disputed subscription unless "cancel all" is ticked (measured 2026-12-07).
**Acceptance:**
- Given a customer with two active subscriptions, when staff block them with both selected, then neither renews and their pending shipments are held; a refund on an earlier charge still succeeds.
- Given a customer with two active subscriptions, when a chargeback is recorded on one, then that one stops, the other continues, the customer is not blocked, and staff see the other subscription flagged for review.
- Given a blocked phone number, when a new customer with another email orders with that phone, then the order is refused with the block reason.
**Covers:** PAR-CUS-003; PAR-PAY-044.

## FR-CUS-004 Customer activity log
**Business need:** support sees what changed, when and by whom.
**The system must:** keep an append-only log of changes and notes per customer, with user, time and values.
**Today:** revisions and notes as stated.
**Acceptance:**
- Given a staff change of phone number, when the log is read, then it shows the old and new number, the user and the time.
**Covers:** PAR-CUS-004.

## FR-CUS-005 Deletion and erasure
**Business need:** customers can ask to be forgotten; no one is charged after they are removed.
**The system must:** refuse deleting a customer with an active, paused or pending subscription or an open balance; provide erasure (H3) that anonymises personal data and keeps the financial records the law requires, recorded with who asked and when.
**Today:** hard delete with no check; renewals continue (DEF-069).
**Acceptance:**
- Given a customer with an active subscription, when staff delete them, then the request is refused with the reason.
**Covers:** PAR-CUS-005; DEF-069.

## FR-CUS-006 Addresses
**Business need:** goods and invoices go to the right place, and history stays true.
**The system must:** hold billing and shipping addresses per customer, versioned; let an order and a shipment keep the version they used; apply a new address to chosen subscriptions or all active ones; refuse deleting the only address or one in use; validate through rETL and offer the corrected version; refuse orders to an invalid shipping address when the campaign says so.
**Today:** addresses edited in place change past orders and shipments.
**Acceptance:**
- Given an order shipped to an address, when the customer edits that address, then the shipped order still shows the address it went to.
**Covers:** PAR-CUS-006, 007; PAR-ORD-002; PAR-FUL-007.

## FR-CUS-007 Payment methods on file
**Business need:** customers keep cards on file to pay renewals, without Billing holding card data.
**The system must:** hold a payment method reference from Vrio Vault with brand, BIN country, prepaid, expiry, last four and fingerprint; never receive a card number or security code; apply a new method to chosen subscriptions or all active ones; refuse deleting a method in use.
**Today:** card numbers pass through the CRM to be stored; the rest as stated.
**Acceptance:**
- Given a card used by a paused subscription, when the customer deletes it, then the request is refused with the reason.
- Given Vrio Vault removes a stored method under its retention rule, when Billing is told, then the method is shown as removed on the customer and no subscription is left charging it; a job that removes nothing does not report removals (today: the inactive-card job reports "Deleted N customer cards" and deletes nothing, DEF-075).
**Covers:** PAR-CUS-008; PAR-INT-009; DEF-075.

## FR-CUS-008 Test payment methods
**Business need:** merchants test without risk to live traffic or rules.
**The system must:** take test methods from the provider's sandbox in the tenant's test mode, never by matching digits; test orders never reach a live provider and are excluded from caps and reports (PAR-ORD-008).
**Today:** fixed numbers and a tenant list; saved cards match on BIN and last four.
**Acceptance:**
- Given a live card whose BIN and last four match a test number, when it is used, then no rule is bypassed.
**Covers:** PAR-CUS-009; PAR-ORD-008.

## FR-CUS-009 Customer sign-in
**Business need:** customers manage their subscriptions securely.
**The system must:** sign customers in through the tenant's identity provider; hold no local passwords; send set-password links, never passwords; let customers change email (verified) and password.
**Today:** temporary passwords emailed; Cognito or Stytch; legacy salted SHA-1 hashes kept for migration (security finding 8, provisional).
**Acceptance:**
- Given a new customer account, when it is created at checkout, then the customer gets a set-password link and no password appears in any message.
**Covers:** PAR-CUS-010.

## FR-CUS-010 Orders, rewards and balances from the customer page
As FR-ORD for placing orders and the balance and gift card ledger.
**Covers:** PAR-CUS-011; PAR-ORD-001 to 004, 053 to 057.

## FR-CUS-012 Merging customers
**Business need:** one person with two records becomes one customer.
**The system must:** merge a source customer into a target, moving orders, subscriptions, addresses, payment method references, rewards and history, keeping the source ID as an alias, recording who merged and why, and raising an event.
**Today:** a bulk update moves the records and deletes the source.
**Acceptance:**
- Given a merge of customer 10 into 20, when a webhook later refers to customer 10, then it resolves to customer 20.
**Covers:** PAR-CUS-012.

## FR-CUS-011 Migration
As FR-OFF-059 for these scenarios; customers carried per tenant with their source IDs; consent carried as one historical event dated at migration with its source marked "legacy flag"; addresses carried as first versions; payment methods carried as Vault references; local password hashes not carried.
**Covers:** all rows of the customer matrix.
