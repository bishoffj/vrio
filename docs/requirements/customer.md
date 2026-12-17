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
**The system must:** hold several payment methods per customer, each a reference from the payment provider with its type (card, ACH or wallet, as the provider reports it; Billing never derives it), brand, BIN country, prepaid, expiry, last four, its own fingerprint, and its own network reference from the customer-initiated first use or verification when it was saved; record, when a method is saved, whether the customer consented to its use as a fallback (FR-PAY-035), with the time and a hash of the disclosure shown; never receive a card number or security code; let the customer, or staff (FR-PAY-028), name the default method of each subscription, or apply a method to chosen subscriptions or all active ones; refuse deleting a method that is the default of a subscription not yet ended; deleting a method used only as a fallback removes it from fallback and changes no subscription.
**Today:** card numbers pass through the CRM to be stored; no fallback to another saved method (doc 18 §3.3); method type, default per subscription and fallback consent as stated here are new.
**Acceptance:**
- Given a card used by a paused subscription, when the customer deletes it, then the request is refused with the reason.
- Given a customer whose second card was saved without fallback consent, when the default card's retries end on a plan with fallback on, then the second card is not tried.
- Given a wallet method saved through the provider, when Billing records it, then its type and fingerprint are the ones the provider reported.
- Given Vrio Vault removes a stored method under its retention rule, when Billing is told, then the method is shown as removed on the customer and no subscription is left charging it; a job that removes nothing does not report removals (today: the inactive-card job reports "Deleted N customer cards" and deletes nothing, DEF-075).
**Covers:** PAR-CUS-008; PAR-INT-009; DEF-075; doc 18 §3.3 (new).

## FR-CUS-008 Test payment methods
**Business need:** merchants test without risk to live traffic or rules.
**The system must:** take test methods from the provider's sandbox in the tenant's test mode, never by matching digits; test orders never reach a live provider and are excluded from caps and reports (PAR-ORD-008).
**Today:** fixed numbers and a tenant list; saved cards match on BIN and last four.
**Acceptance:**
- Given a live card whose BIN and last four match a test number, when it is used, then no rule is bypassed.
**Covers:** PAR-CUS-009; PAR-ORD-008.

## FR-CUS-009 Customer sign-in
**Business need:** customers manage their subscriptions securely, signed in by whichever Vrio product the tenant uses for sign-in, without Billing becoming a fourth sign-in system.
**The system must:** hold no customer passwords or sessions; accept a customer's signed identity only from the sign-in source named for the tenant (staff: Vrio Workspace; portal customers: expected to be Vrio Workspace, not decided, `docs/decisions.md` 2026-12-08), check its signature, issuer, audience and expiry, and tie it to one customer record of that tenant; take a changed sign-in email only as a verified change from that source, changing the customer email with it (FR-CUS-001); send no password and no set-password message of its own; give a signed-in customer the actions of FR-CUS-013.
**Today:** temporary passwords emailed; Cognito or Stytch; legacy salted SHA-1 hashes kept for migration (security finding 8, provisional).
**Acceptance:**
- Given a new customer account, when it is created at checkout, then Billing sends no password and no set-password message, and no password appears in any message Billing sends.
- Given an identity signed by a source not named for the tenant, or expired, when presented, then it is refused and no customer record is read.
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

## FR-CUS-013 Self-service API, policies and one-click links
**Business need:** customers manage their own subscriptions from the merchant's portal, emails and texts, and merchants decide what each customer may do, without Billing building the pages (doc 18 §3.1, §3.2: Webdra builds the portal and the cancel flows).
**The system must:**
1. Offer every customer action through the public API, to a signed-in customer (FR-CUS-009) or through a signed one-click link (FR-NOT-003): view orders, subscriptions, invoices and payment methods; pause, skip, swap, apply a discount the policy allows, change frequency (FR-OFF-019), change quantity, change address, change payment method and each subscription's default (FR-CUS-007), and cancel (FR-OFF-037).
2. Hold a self-service policy per plan, versioned, stating which actions customers may take and their limits (for example skips in a row, the offers a swap may go to, the discounts a save may grant); refuse an action the policy does not allow, with the reason. No policy can remove cancel (FR-OFF-037).
3. Hold no page or flow: Webdra's portal and its cancel-flow funnels (downsell pages as nodes) call these actions like any other client.
4. Record on every action who took it (customer, staff, link), the client it came from, and the flow and step when the client sends them.
5. For boxes (FR-OFF-063): return the box rules of the subscription's version with each pool item's price, surcharge and availability; check a selection and quote it; save it for the next shipment or as a standing selection for every future shipment; let the payer forward a signed link (FR-NOT-003) that allows only the selection action, so a gift recipient chooses without an account.
**Today:** the old system has a customer API (doc 18 §1: partly offered); the rebuild design named no portal owner and no cancel flows (doc 18 §3.1, §3.2).
**Acceptance:**
- Given a plan whose policy allows two skips in a row, when a customer asks for a third, then it is refused with the reason and nothing changes.
- Given an expired one-click link, when it is used, then nothing changes and the customer is told the link has expired.
- Given an action taken from a Webdra cancel-flow step, when it is recorded, then the record names the client, the flow and the step.
- Given a forwarded gift selection link, when the recipient uses it to change payment details, then it is refused; when they save a valid selection, it is saved.
**Covers:** doc 18 §3.1, §3.2 (new); doc 19 §10.

## FR-CUS-014 Accounts, contacts and roles
**Added:** 2026-12-11 (JB: decisions of 2026-12-11; gaps drafted for review).
**Business need:** a household or a company buys as one account with several people: who pays, who receives, where it ships, who may manage it.
**The system must:**
1. Hold an account (a person or a company) with contacts, each with roles: payer, recipient, ship-to, manager (may change subscriptions) and billing contact (receives invoices and billing notices).
2. Use payer and recipient for gift subscriptions (FR-OFF-049).
3. Send each notice to the contacts whose role it concerns.
4. In Phase 1, hold one person per account with every role; the structure takes several contacts with no change (business terms, Phase 6).
**Today:** a customer is one person; gift recipients are held on the gift.
**Reporting:** accounts by type and contacts per account; orders by payer and by recipient.
**Acceptance:**
- Given a gift subscription, when it renews, then the payer is charged and the recipient gets the shipment and shipping notices.
- Given a company account with a billing contact and a manager, when an invoice is sent, then it goes to the billing contact, and the manager may pause a subscription.
**Covers:** FR-OFF-049; doc 18 (business terms).

## FR-CUS-015 Agent mandates and the merchant's agent policy
**Added:** 2026-12-11 (JB: decisions of 2026-12-11; gaps drafted for review).
**Business need:** when an agent buys or starts a subscription for a customer, the merchant can prove what the customer authorised and decides what agents may do.
**The system must:**
1. Store with the order the agent's mandate: what the customer asked for and its limits, the cart approved, and the payment authority, as signed data or its hash with the issuer and the verification result (AP2 mandates, network intent data such as Verifiable Intent, or the agent platform's equivalent), beside the consent record and disclosure hash (FR-CMP-004).
2. Apply the merchant's agent policy (a rule per tenant, overridable per plan): whether agent orders are accepted; which verified agents or platforms; limits; and for recurring plans, whether the mandate must cover the recurring terms (price after any trial, frequency, how to cancel) or the customer must confirm by link. Default: a recurring plan started by an agent needs the customer's confirmation unless the mandate covers the recurring terms.
3. Give the agent the recurring terms in machine-readable form with the quote, so the disclosure the law requires reaches the customer, and record what was shown.
4. Keep agent policies as versioned rules with effective dates, as network rules and the law on agent transactions are still changing.
**Today:** none.
**Reporting:** agent orders and subscriptions by platform; share with full mandates; confirmations asked and given; refunds, first-cycle cancels and disputes on agent orders against other orders.
**Acceptance:**
- Given the default policy and an agent starting a recurring plan with a mandate for this purchase only, when it is charged, then the agreement is pending and the customer gets a confirmation link; confirmed, it is active; unconfirmed by the deadline, it ends as did not start.
- Given a merchant that does not accept agent orders, when an agent asks for a quote, then it is refused with "agent orders not accepted".
**Covers:** agentic commerce review (2026-12-10).

## FR-CUS-011 Migration
As FR-OFF-059 for these scenarios; customers carried per tenant with their source IDs; consent carried as one historical event dated at migration with its source marked "legacy flag"; addresses carried as first versions; payment methods carried as Vault references; local password hashes not carried.
**Covers:** all rows of the customer matrix.
