# Requirements: payments and routing

**Status:** draft 1, 2026-12-05. Written from the parity matrix (`docs/parity/payments-and-routing.md`, 59 scenarios traced from `sublytics` `0a3a5a6db`) and doc 02 §4 (target design). Not agreed: every "proposed" answer waits for JB (decisions table), and all decisions are held until the whole review is done (decisions 2026-12-05).
**Scope:** how Vrio Billing decides which merchant account a charge goes to, what may be charged, what a result means, what happens after a decline, the merchant account settings that drive these, and the staff actions on payments. Card data, gateway connectors and their credentials belong to the payment provider (Vrio Vault); Vrio Billing sends it requests and reads results.
**For:** Vrio's AI framework (decisions 2026-12-05). These are business and functional requirements; they do not choose a design or technology.
**Cross-cutting rules:** `foundations.md` (FR-FND-001 to 015: actions, rules, automations, the delivery-to-payment chain, money, small functions, events, one public API, tenancy, principles 3, 4, 6, 8 and 9) applies here and is not repeated.

## How to read an entry

As `offers-and-billing.md`: **Business need**, **The system must** (numbered, testable), **Today** (read from code, "to confirm" where unproven), **Acceptance** (given / when / then; each also runs on the old system before migration, FR-PAY-031), **Covers** (parity rows PAR-PAY, defects DEF). **Proposed** marks an answer that waits for a decision below. "Merchant account" means a merchant account at a payment provider (a MID; "merchant" in the old system).

## Decisions for JB

Held (JB, 2026-12-05): none is answered until the whole review is done. Measured corrections to "Today" go in as found.

| # | Question | Today | Proposed | What the choice changes | Entries |
|---|---|---|---|---|---|
| P1 | May an API caller name the merchant account or route for a checkout | any caller may post `merchant_id` or `route_id`; a named merchant skips the active check | **Decided 2026-12-07 (Claude, delegated by JB; principle 3):** only keys with that permission; a named merchant passes every check; migrated keys that use it keep it | partners and storefronts that pin a merchant account | FR-PAY-002 |
| P2 | Which merchant account a renewal goes to | the previous charge's, fixed when the renewal is created; routing never re-runs | **Decided 2026-12-07 (JB, principle 1):** the last merchant account is the default rule; routing re-runs only when it cannot take the charge | whether renewals spread across merchant accounts | FR-PAY-005 |
| P3 | A due renewal no merchant account can take | held silently, retried each run, never moved | **Decided 2026-12-07 (Claude, delegated by JB; principles 2 and 3):** held with a reason, shown and alerted; the policy may name a fallback; default hold | revenue and visibility when a merchant account is switched off or full | FR-PAY-006 |
| P4 | Who chooses an outside retry service (FlexPay, FlexFactor) | the merchant account it is attached to; replaces the offer's dunning | **Decided 2026-12-07 (Claude, delegated by JB; principle 5):** the collection policy of the offer or channel; migration attaches it to the offers billed on that merchant account | whether moving a renewal changes its retry policy | FR-PAY-011 |
| P5 | The hidden "child merchant" retry | live where old data has it; no screen | **Decided 2026-12-07 (Claude, delegated by JB; principle 7):** dropped unless the production read shows use, then a stated retry step; Waits for the production read | a hidden retry merchants may rely on | FR-PAY-012 |
| P6 | Merchant-initiated flags on renewals | sent only on 5 gateways when a box is ticked | **Decided 2026-12-07 (JB accepted Claude's recommendation):** every renewal and retry is sent as merchant-initiated with the original network reference (needs Vault to carry it) | approval rates and network compliance at migration | FR-PAY-017 |
| P7 | Where the 3DS policy is set | per gateway setting, five different settings | **Decided 2026-12-07 (Claude, delegated by JB; principle 2):** per sales channel, with a merchant default | how merchants control authentication | FR-PAY-016 |
| P8 | Tax from a merchant account's rate | the routed merchant account's rate wins in its own state | **Decided 2026-12-07 (Claude, delegated by JB; principle 2):** removed; tax never depends on the merchant account; a rate is migrated only if the merchant confirms a registration | tax on existing orders after migration | FR-PAY-024 |
| P9 | Rules hard-coded for named tenants | state-by-item sales limits (`hemper`), renewal not before last shipment (`shakerspoon`), capture on shipment (5 hosts) | **Decided 2026-12-07 (Claude, delegated by JB; principles 2 and 8):** item sales regions and capture policies for every tenant; "renew only after the previous shipment has shipped" offered to every tenant as an automation condition, off by default, switched on at migration for the tenant that has it today | what those tenants keep and others gain | FR-PAY-020, 027 |
| P10 | Staff overriding a pre-charge check | staff retry skips every check silently | **Decided 2026-12-07 (Claude, delegated by JB; principle 3):** the same checks always run; overriding one is a separate permission, recorded | what support staff can force through | FR-PAY-028 |
| P11 | Routing by the customer's merchant history | merchant groups ("pairing") and the reattempt restriction | **Decided 2026-12-07 (JB):** routing conditions may read the merchant accounts' attributes (company or group, processor, acquirer, bank) and the customer's history (accounts charged or declined on), e.g. "same company, different acquirer"; an outside routing service (Card Insight, LTVx) is asked with a timeout, falling back to the configured route; pairing groups and the reattempt restriction become such conditions, not separate mechanisms | whether those strategies carry over | FR-PAY-003 |
| P12 | What a cap counts | approved first charges only, per merchant account, all routes or one | **Decided 2026-12-07 (JB, principle 1):** by default a cap counts approved first charges (today); each cap states what it counts | whether renewals can fill a cap | FR-PAY-004 |
| P13 | Buy now, pay later on renewing plans | refused for hard-coded methods when a step is not final | **Decided 2026-12-07 (JB accepted Claude's recommendation):** each payment method states whether it can be used for plans that renew; routing respects it | which plans can be sold with Afterpay, Klarna, Sezzle | FR-PAY-019 |

## 1. Choosing the merchant account

### FR-PAY-001 A route decides from a stated set of candidates, in a stated order
**Business need:** merchants spread volume across merchant accounts to manage risk, caps and approval rates, and must be able to see why each charge went where it did.
**The system must:**
1. Start from the route's active merchant accounts that accept the payment method's type (card, ACH or wallet, as the provider reports it; FR-CUS-007), card type and currency, and are under their processing limit; routing rules may use the method type as a condition.
2. Apply the route's rules in a fixed, documented order: maximum attempts, customer history (FR-PAY-003), BIN block, item routing, caps, 3DS, BIN priority, priority, outside routing service, then the pick rule.
3. Pick by round robin, volume (remaining limit), weight or timeframe goal, each with stated behaviour when a weight, limit or goal is missing or zero; a route that a pick rule cannot handle cannot be saved.
4. Record every decision: candidates, each rule's effect, the choice, the policy version.
**Today:** the same steps (`Routing::route_merchants`); only route decisions are logged; volume routing with a merchant account that has no limit, and a timeframe goal of 0, can fail (DEF-054, DEF-055). Currency is not checked against the chosen merchant account on a route.
**Acceptance:**
- Given a route with three merchant accounts by weight 50, 30, 20, when 10,000 charges are routed, then each share is within 2 points of its weight and every decision is recorded.
- Given a volume route with a merchant account that has no limit, when saving the route, then it is refused with the reason.
- Given a route currency of EUR and a merchant account without EUR, when routing, then that merchant account is not a candidate.
- Given a route where only one merchant account accepts ACH, when an ACH method is charged, then it is the only candidate.
**Covers:** PAR-PAY-013, 014, 017, 018, 020, 021, 023, 034, 058; DEF-054, DEF-055.

### FR-PAY-002 Checkout chooses by channel; capture follows its authorisation
**Business need:** a checkout must reach a merchant account the merchant allows, with the same checks however it is chosen.
**The system must:**
1. Choose by the sales channel's setting: a route, or one fixed merchant account.
2. Send a capture to the merchant account of its authorisation, in its currency.
3. Let an API caller name a merchant account or route only with that permission on its key (P1); a named merchant account passes every eligibility check, the active check included.
4. Allow the checkout cascade (FR-PAY-009) whichever way the first merchant account was chosen, unless the channel turns it off.
**Today:** five paths (prior authorisation, posted merchant, campaign fixed merchant, posted route, campaign route); posted and fixed merchants are not checked for active; only route decisions cascade or are logged.
**Acceptance:**
- Given a channel with a fixed merchant account that is switched off, when a checkout runs, then it is refused with "merchant account not available", not sent.
- Given a key without the permission, when it posts a merchant account, then the request is refused.
**Covers:** PAR-PAY-001; DEF-046.

### FR-PAY-003 Routing rules may use the customer's merchant history
**Business need:** merchants pair returning customers with merchant accounts they have not been charged on, or keep them off processors they have used.
**The system must:**
1. Offer the customer's previous merchant accounts (approved and declined) and the accounts' attributes (company or group, processor, acquirer, bank, MCC) as inputs to routing conditions (P11 decided), so a merchant can say, for example, "same company, different acquirer" after a decline.
4. Ask an outside routing service, where one is set, with a timeout; on no answer or an error, use the configured route.
2. Let a rule force or exclude merchant accounts on that basis, with a stated fallback (refuse, or the whole route).
3. Apply one stated rule when a customer matches several groups.
**Today:** merchant groups and the reattempt restriction; only the first group's fallback is read.
**Acceptance:**
- Given a pairing group of A and B and a customer approved on A, when the customer's next order is routed, then B is chosen; given both used and fallback "refuse", then the order is refused with the group reason.
**Covers:** PAR-PAY-015, 016.

### FR-PAY-004 Caps and priorities are counters that hold on every path
**Business need:** a merchant account must not exceed what its acquirer allows.
**The system must:**
1. Count each cap and priority amount as stated on it (default: approved first charges in the timeframe, per merchant account, on all routes or one route; P12).
2. Reserve the charge against the counter before the attempt and release it if the attempt does not happen.
3. Apply caps and processing limits on every routing path, every host, including group fallbacks, with the charge's own amount counted.
**Today:** COUNT queries per decision; limits checked without the charge's amount (DEF-049); caps not re-checked after group fallback on most hosts, and a stored count used on three (DEF-053).
**Acceptance:**
- Given a cap of 100 and 99 counted, when two checkouts route at the same moment, then exactly one goes to that merchant account.
- Given a limit of 10,000.00 and 9,990.00 processed, when a 20.00 charge routes, then that merchant account is not a candidate.
**Covers:** PAR-PAY-019, 021, 035; DEF-049, DEF-053.

### FR-PAY-005 Renewals keep their merchant account by stated rules
**Business need:** renewals must stay where the customer's payment method and descriptor are, unless the merchant chooses otherwise.
**The system must:**
1. Default a renewal to the merchant account of the last approved charge (P2).
2. Keep payment methods held at one merchant account or provider (non-card methods, gateway vaults, billing agreements) on it.
3. Apply a dunning step's named merchant account, return to the cycle's first merchant account after a retry unless the step is "sticky", and keep FlexFactor's last-declined rule, each as stated policy rules.
4. Re-run routing at charge time when the default cannot take the charge (with P3).
**Today:** the merchant account is fixed when the renewal is created, by those rules, and routing never re-runs.
**Acceptance:**
- Given a renewal whose last approved charge was on A and whose dunning step names B, when the retry is scheduled, then it goes to B; when it is approved, then the next renewal goes back to A unless B's step is sticky.
**Covers:** PAR-PAY-003.

### FR-PAY-006 A due charge no merchant account can take is held visibly
**Business need:** switching a merchant account off, or reaching its limit, must never stop billing silently.
**The system must:**
1. Hold the charge with a reason (inactive, limit, rebill limit, BIN block, consent, account past due) shown on the subscription, and raise an event.
2. Alert staff once per merchant account and reason, with the count of held charges.
3. Apply the policy: hold (default, P3), move by a named fallback rule, or re-route; state a hold limit and what follows it.
4. Treat a merchant account switched off by a kill code the same way.
**Today:** renewals on an inactive merchant account are never selected or counted (DEF-047); capped ones slip daily with only a batch count (DEF-048); a kill code switches the account off with no follow-up.
**Built as (FR-FND-003):** a held charge is an automation: trigger: a merchant account able to take it becomes available (event) or the hold limit is reached (deadline); action: charge, or the policy's fallback.
**Acceptance:**
- Given 40 renewals due on a merchant account that is switched off, when the run happens, then 40 subscriptions show "held: merchant account inactive" and one alert names the account and the count.
**Covers:** PAR-PAY-004, 011, 037, 047; DEF-047, DEF-048.

### FR-PAY-007 An outside routing service is a stated step
**Business need:** merchants use services such as LTVx to choose merchant accounts or block orders.
**The system must:**
1. Send the service the same inputs as today (BIN, order, customer, channel, remaining candidates) and accept an ordered list, a block with a message, or an error.
2. Apply a stated setting for an error: fall back to the route (today) or refuse.
3. Use the service's descriptor for the merchant account it chose, and record the service's answer.
**Today:** as stated, failing open; the list also drives the cascade.
**Acceptance:**
- Given the service returns [B, A] and both are candidates, when routing, then B is used with the service's descriptor and the answer is recorded.
**Covers:** PAR-PAY-022.

### FR-PAY-008 Merchant account health
**Business need:** a merchant account that is failing must stop taking traffic, and come back when it recovers.
**The system must:**
1. Open a merchant account's breaker on a configured decline reason from the classification (FR-PAY-014; for example "merchant account closed" or "invalid merchant"; never a raw gateway code) or on N consecutive declines in a window (window, N, whether renewals count and whether per route or per account are settings).
2. Alert the configured staff by email or text each time.
3. Probe and close the breaker when the merchant chooses automatic recovery; otherwise staff reopen it.
4. Never count a gateway error as a decline (FR-PAY-014).
**Today:** a kill code switches the merchant account off for good; N consecutive first-charge declines within 7 days switch it off in that route.
**Acceptance:**
- Given the reason "invalid merchant" configured as a breaker reason, when a charge declines with a code the classification maps to it, then the account stops taking charges, staff are alerted, and charges due on it follow FR-PAY-006.
**Covers:** PAR-PAY-011, 012.

## 2. After a decline

### FR-PAY-009 One retry policy; at checkout, only the steps that run while the customer waits
**Business need:** a declined charge is recovered the same way wherever it happens, with the merchant's own rules, and never retried where the card networks forbid it.
**The system must:**
1. Hold one retry policy per offer or sales channel (P4), used for every declined charge: an ordered list of steps, each stating when (now, in the same request; or after a delay and hour), where (the next routing candidate, a named merchant account, the same account, or the customer's next saved method, FR-PAY-035), how much (an optional discount), and when to stop (the merchant's stop rules, written against the common decline reasons of the classification (FR-PAY-014), never raw gateway codes, and only stricter than the floor in item 5; a maximum number of attempts); or an outside service that answers the next attempt (FR-PAY-011 item 3). The policy is the decline resolution policy (FR-FND-016): its options are the steps and fallback (FR-PAY-035), its default is to cancel with the reason.
2. Run it however the first merchant account was chosen: by a route, the channel's fixed account, or a name the caller or staff gave.
3. At checkout (the customer is present and started the payment): run only the "now" steps, in the same request, skipping a candidate that cannot take the charge; stop on approval, a decline the floor or a stop rule forbids retrying, or no candidate left; then FR-PAY-010 decides what follows.
4. On renewals: every step type (FR-PAY-011).
5. Keep one attempt counter per charge across automatic, customer, staff and partner attempts, bulk ones included; refuse any attempt on the same payment method after a decline the network forbids retrying (Visa Category 1, Mastercard advice code 03), and any attempt beyond a retry budget per payment method, counted across checkout, renewals, customer, staff, partner and bulk attempts and kept under each network's limit in its window, from the classification owned by the Vrio Payments team (FR-PAY-014; run sheet 3.4). This floor cannot be loosened by any policy, stop rule, outside service or permission.
6. Record each attempt with the step that ran it and why its merchant account was chosen.
**Today:** four mechanisms in four places, added over four years: the offer's dunning profile (2018-08-08), an outside dunning service on the merchant account (2019-01-25), the child merchant retry on a route pair (2019-07-29) and the checkout reattempt on the route (2022-03-29, `72807d48e`). The checkout reattempt runs only when a route chose the merchant account (`Sublyticsbilling.php` 1153) and stops only on a hard decline; the child merchant skips stop codes and hard declines (DEF-050); staff bulk "retry declined sales" checks no decline code (`sale_can_reprocess`, `MY_Form_validation` 5326 to 5375), so Category 1 declines can be retried. No code comment gives a reason for the separation (read 2026-12-08, `docs/decisions.md`).
**Acceptance:**
- Given a policy with two "now" steps and three candidates, when the first declines soft and the second approves, then two attempts are recorded, each with its step and reason, and the order is approved.
- Given a hard decline on the first, then no retry is made.
- Given a channel with a fixed merchant account and a "now" step on a named fallback account, when a checkout declines soft, then the fallback is tried (today: no reattempt).
- Given a Category 1 decline, when any retry is requested (automatic, by the customer, by staff, or in bulk), then it is refused with the reason and nothing is sent to the provider.
- Given a card that has reached the network's attempt limit in its window, when another attempt is requested, then it is refused with the reason.
- Given a Mastercard decline with advice code 03, when any retry on that card is requested within 30 days, then it is refused with the reason.
- Given a merchant stop rule "lost or stolen: stop", when a renewal declines with a code the classification maps to lost or stolen, then the default method's retries end with reason "stop rule: lost or stolen".
**Reporting:** recovery by decline reason, step, payment method and merchant account; retry spend against each network's budget.
**Covers:** PAR-PAY-005.

### FR-PAY-010 A declined checkout ends, or waits for the bank's approval where the channel allows it
**Business need:** a customer who is declined at checkout is told so and may try again, and nothing is charged later without them; but many declines are the bank asking the cardholder to approve by text or in their banking app, and the next attempt then succeeds.
**The system must:**
1. Where the decline asks for authentication, or the issuer offers decoupled authentication within the time the merchant allows, step up with 3-D Secure in the session first (FR-PAY-016).
2. Otherwise, after the policy's "now" steps (FR-PAY-009), end the declined first charge with no deferred retry, unless the sales channel has **pending approval** on and the decline is in a category that may be retried.
3. Under pending approval, put the order in "payment pending": neither approved nor declined; nothing ships, no subscription or trial starts, no approval notice is sent. Return a named result so the page can say the payment is being confirmed and an email will follow.
4. Retry on a schedule (merchant setting; default 15 minutes, 1 hour and 4 hours, ending at 24 hours: estimates) and at once when the customer uses the signed link in the "confirming your payment" email ("I've approved it with my bank", FR-NOT-003).
5. Make each retry an attempt on the same order (FR-ORD-003), on the same counter and under the same network limits (FR-PAY-009 item 5), checked again by ScriptGate. How such a retry is flagged to the network, and whether the token from checkout may be kept for it, are fixed in the payment provider interface (run sheet 3.10) before the option can be switched on.
6. End every pending order: approved, then the normal confirmation, with the subscription starting from the approval; declined at the deadline or by a decline that may not be retried, then the order is declined and the customer is emailed a link to pay another way.
7. Report approvals recovered this way by decline code, issuer and merchant account.
**Today:** a declined signup never enters dunning (`_process_transaction_new` 3619; `_process_result` 5189 to 5201). Merchants re-run declined first charges with the bulk "retry declined sales", which checks no decline code (`sale_can_reprocess`, `MY_Form_validation` 5326 to 5375); any "being reviewed" message is the merchant's own storefront (not found in the billing code read).
**Resolution policy (FR-FND-016):** trigger: a checkout decline that asks for the bank's approval; options: step-up in the session, wait for an out-of-band approval, ask the customer by link; default: end the attempt.
**Built as (FR-FND-003):** pending approval is an automation on the order: triggers: each scheduled time, or the customer's link; condition: the order is still pending and the attempt limits allow it; deadline: the end of the window, whose missed-deadline action declines the order and sends the notice; action: charge through the payment rules.
**Acceptance:**
- Given a declined checkout on a channel without pending approval, when the day passes, then no attempt is made on that order.
- Given pending approval on and a "do not honor" decline, when the customer approves at their bank and uses the link 10 minutes later, then one attempt runs at once on the same order; on approval the order is approved and the subscription starts that day.
- Given pending approval on and a Category 1 decline, then the order is declined at once with no pending state.
- Given a pending order still declined when the window ends, then it is declined, the customer is emailed, and nothing ships.
**Covers:** PAR-PAY-006.

### FR-PAY-011 The retry policy on renewals
**Business need:** merchants recover declined renewals by a schedule or an outside service, and need to know why a subscription ended.
**The system must:**
1. Apply the retry policy of the offer or channel (FR-PAY-009; P4) to every declined renewal; every step type is allowed, and it may be a schedule of steps or an outside service.
2. For a delayed step: its delay (days or a date rule), hour (order hour, last successful charge hour, 1 to 5 hours after the decline, a fixed hour, midnight), optional merchant account, sticky flag, discount and notice.
3. For an outside service (a partner, FlexPay today, or a later in-house model): ask it for the next attempt, with Billing's recovery data for the charge available to it (decline code and category, issuer, attempt history, the hours and days of earlier attempts); its answer is a retry time or the end. No native model is promised (doc 18 §3.5).
4. End the default method's retries when: no policy; no step left; a stop rule of the policy; a decline the floor forbids retrying on that method (FR-PAY-009 item 5; an outside service cannot override it). Then fall back at once to other methods where the plan has fallback on (FR-PAY-035): a hard decline on the default ends its retries early and starts fallback, which the networks allow because it is another credential; otherwise apply the end-of-collection option (FR-OFF-064 item 10; default cancel). Record the real reason.
5. Stop billing the subscription, with no fallback to another method, when the decline says the customer stopped the payment with their bank (Mastercard advice code 21; Visa revocation codes R0, R1, R3): end the agreement's collection, tell staff and the customer, and record the reason.
6. Payment method expiring before the next charge (a resolution policy, FR-FND-016): options: wait for the account updater (Vrio Vault), ask the customer to update by link a stated number of days before; default: charge on the date and let the decline policy apply.
7. Refuse to switch off a policy used by a live offer; changing it makes a new version.
**Today:** the outside service is attached to the merchant account and replaces the offer's dunning; an inactive dunning profile cancels at the first decline with a misleading reason and no notice (DEF-051).
**Built as (FR-FND-003):** each retry step is an automation: trigger: the decline plus the step's delay and hour, or an updated payment method (fires now); condition: the amount is still owed and the agreement is not cancelled or paused, re-checked in the charge's transaction; action: charge through the payment rules; after the last step: fallback where on (FR-PAY-035), otherwise the end-of-collection option (FR-OFF-064 item 10).
**Acceptance:**
- Given no declined charge with a step due, when time passes, then no charge or subscription is read.
- Given a two-step schedule, fallback off, and a soft decline on each, when the second retry declines, then the subscription is cancelled with reason "retries exhausted" and the decline notice is sent.
- Given fallback off and a stop rule "lost or stolen: stop", when the first decline maps to lost or stolen, then it is cancelled with reason "stop rule: lost or stolen".
- Given fallback on, a second saved card with consent, and a decline with Mastercard advice code 21 on the default, then no other card is tried, billing stops with reason "customer stopped payment with their bank", and staff are told.
**Covers:** PAR-PAY-007, 009, 057; DEF-051; doc 18 §3.5.

### FR-PAY-012 No hidden retries
**Business need:** every retry a customer receives must be one the merchant can see and change.
**The system must:**
1. Run only the retry steps of the collection policy.
2. Migrate a "child merchant" pair only if it is in use, as a stated first step (P5).
**Today:** a hidden child merchant retry runs ahead of dunning, skips stop codes and hard declines, uses up step 1 and can loop hourly (DEF-050).
**Acceptance:**
- Given a migrated subscription whose old offer route had a child merchant in use, when its renewal declines, then the first retry shown in the policy is the child merchant step, under its stop rules.
**Covers:** PAR-PAY-008; DEF-009, DEF-050.

### FR-PAY-013 A retry collects what is owed
**Business need:** a retry must charge the amount that was due, less any recovery discount the policy grants.
**The system must:** charge a retry the invoice's open amount, less the policy's discount, on every tenant.
**Today:** the `admin` host keeps the declined amount; others re-read the offer step price (DEF-052, to confirm when they differ).
**Built as (FR-FND-003):** the retry's amount is read when the automation fires: the invoice's open amount less the policy's discount.
**Acceptance:**
- Given a declined renewal of 39.00 on a customer-specific price, when the retry runs, then it charges 39.00 (less any recovery discount).
**Covers:** PAR-PAY-010; DEF-052.

### FR-PAY-035 Fallback to the customer's other saved methods
**Business need:** a renewal the default method cannot pay may still be collected from another method the customer saved and agreed may be used; JB: critical for company operations as well as customers (doc 18 §3.3).
**The system must:**
1. Charge each subscription's default method (FR-CUS-007); try another method only under this requirement.
2. Let each plan switch fallback on or off in its collection policy (default off); a change makes a new version.
3. When the default method's retries end without payment (FR-PAY-011 item 4) and fallback is on, try the customer's other saved methods that are not removed or expired and have fallback consent recorded, in a stated order (the customer's order where set, otherwise most recently used first; decided 2026-12-08), skipping a method with a decline the network forbids retrying or whose retry budget is used up (FR-PAY-009 item 5), each once, for the invoice's open amount less any discount the policy grants.
4. Send each fallback attempt as merchant-initiated with that method's own network reference (FR-PAY-017), through the same eligibility and routing checks as any attempt (FR-PAY-001, FR-PAY-021); a method no merchant account accepts is skipped with the reason.
5. When a fallback method pays: leave the subscription's default unchanged unless the customer or staff change it; record which method paid; tell the customer which method was charged, that their usual method failed, with a signed link to update it (decided 2026-12-08).
8. Never fall back when billing was stopped because the customer stopped the payment with their bank (FR-PAY-011 item 5).
**Reporting:** plans with fallback on; recoveries by fallback, by position in the order and by method type; customers who update their default after the notice.
6. When no eligible method is left, cancel with reason "retries and fallback exhausted", or "retries exhausted, no fallback method" when none was eligible.
7. Record each fallback attempt on the invoice with the method, its place in the order and the result.
**Today:** no fallback to another saved method (doc 18 §3.3).
**Built as (FR-FND-003):** fallback is the collection policy's last step: trigger: the default method's retries end; condition: the amount is still owed, the agreement is not cancelled or paused, and fallback is on in the agreement's version, re-checked in the charge's transaction; action: charge the next eligible method through the payment rules; after the last method: cancel.
**Acceptance:**
- Given fallback on, a default card hard-declined, and a second card saved with fallback consent, when the default's retries end, then the second card is charged once, as merchant-initiated with its own network reference, the customer is told which card was charged, and the subscription's default is unchanged.
- Given fallback on and the only other card saved without fallback consent, when the default's retries end, then no other card is tried and the subscription is cancelled with reason "retries exhausted, no fallback method".
- Given fallback off on the plan, when the default's retries end, then no other method is tried.
**Covers:** doc 18 §3.3 (new).

## 3. Executing and classifying

### FR-PAY-014 Errors are not declines; every attempt is idempotent
**Business need:** an outage must not cancel subscriptions or switch merchant accounts off, and a timeout must not charge twice.
**The system must:**
1. Classify each result as approved, pending, soft decline, hard decline or error, with a common decline reason (insufficient funds, lost or stolen, closed, expired, do not honour, card details wrong, try later, customer stopped payment, error), the network category or merchant advice code, and any retry-timing advice, from the versioned mapping per provider owned by the Vrio Payments team (Vault contract, doc 03 recommendation 1). A mislabelled code is corrected once in the mapping, with the evidence recorded; merchants report a suspect code and cannot override the mapping (decision 2026-12-08).
4. Report recovery by raw provider code and by common reason (declined, later approved, where and after how many attempts), so a mislabel shows with numbers: a "hard" code that often recovers, a "soft" one that never does.
2. Never count an error toward retries, cascades, kill codes or health windows.
3. Send every attempt with a stable idempotency key (obligation and attempt number) and, after an error or timeout, ask the provider for the real outcome before another attempt.
**Today:** errors are saved as declines; only Finix sends a stable key (DEF-056).
**Acceptance:**
- Given a timeout on a renewal that the provider in fact approved, when the next run happens, then the outcome is fetched, the charge is recorded approved, and no second charge is made.
- Given ten errors in a row on a merchant account, then its health window and kill codes are unchanged.
**Covers:** PAR-PAY-024, 025; DEF-056.

### FR-PAY-015 Pending results end
**Business need:** a charge must not wait forever between approved and declined.
**The system must:** settle a pending attempt from the provider's callback, or fetch its state after a stated time, and show "waiting for the provider" on the subscription meanwhile.
**Today:** to confirm; no general settling path was found.
**Acceptance:**
- Given a pending attempt with no callback, when the stated time passes, then its state is fetched and recorded.
**Covers:** PAR-PAY-054.

### FR-PAY-016 One 3DS policy
**Business need:** merchants decide when to authenticate, which exemptions to request and whether to proceed without 3DS.
**The system must:** hold a 3DS policy per sales channel with a merchant default (P7): attempt (always, by region, never), exemptions, and fallback without 3DS; pass it with each attempt; route by the 3DS result (FR-PAY-001); record what the provider could not honour. On a checkout decline that asks for authentication (Visa 1A, for example), or where the issuer offers decoupled authentication (the cardholder approves in their banking app) within the wait the merchant allows, step up in the session and retry once (FR-PAY-010).
**Resolution policy (FR-FND-016):** the step-up is the first option of the bank-approval policy (FR-PAY-010).
**Today:** five per-gateway settings; routing reads the gateway's 3DS flag.
**Acceptance:**
- Given "attempt for EEA cards", when an EEA card checks out, then 3DS is requested; for a US card it is not.
- Given a checkout declined with "additional authentication required", when the policy allows step-up, then 3DS runs in the session and one retry follows on success.
**Covers:** PAR-PAY-020, 026.

### FR-PAY-017 Renewals are merchant-initiated
**Business need:** card networks require renewals to be flagged as merchant-initiated and linked to the first charge.
**The system must:** send every renewal, retry and fallback attempt as merchant-initiated with the network reference of the method charged (its first customer-initiated use or verification; FR-CUS-007), labelled recurring or installment by the agreement (P6), and carry network references at migration.
**Today:** only 5 gateways send it, and only when ticked.
**Acceptance:**
- Given a renewal, when sent, then it carries the merchant-initiated indicator and the first charge's reference.
- Given a fallback attempt on a second card, when sent, then it carries the second card's own reference, not the default card's.
**Covers:** PAR-PAY-028.

### FR-PAY-018 Descriptor, channel and card checks are Billing settings
**Business need:** what appears on the statement, how a charge is flagged, and which card checks apply are merchant choices, not gateway tick boxes.
**The system must:**
1. Set the descriptor by: a permitted caller's or routing service's descriptor, else the first descriptor while a renewal stays on the same merchant account, else the merchant account's.
2. Send the channel (online, phone, agent) with each attempt.
3. Hold card checks (accept without a security code, allow duplicate signups, funds check, $0 card verification) as eligibility settings passed to the provider.
4. Turn a customer notice a provider requires (Paysafe: free trials) into a notice rule the merchant cannot switch off while using that provider.
**Today:** the descriptor order is as stated; sending it, MOTO, the checks and Paysafe's notice sender are per-gateway settings.
**Acceptance:**
- Given a renewal on the same merchant account, when it is sent, then its descriptor equals the first charge's.
**Covers:** PAR-PAY-027, 029, 030, 031; PAR-OFF-013.

## 4. Eligibility before a charge

### FR-PAY-019 Checkout eligibility
**Business need:** some orders must be refused before any attempt.
**The system must:** refuse, with the reason recorded, before routing: prepaid cards where the channel refuses them; BINs on the channel's block list; no payment method unless the channel allows it, the total is 0 and nothing renews; a block from the risk verdict (ScriptGate); a payment method that cannot be used for renewing agreements on a plan that renews (P13). State per rule whether it also applies to renewals.
**Today:** the same checks; buy now pay later is refused by hard-coded IDs when a step is not final.
**Acceptance:**
- Given a channel refusing prepaid cards, when a prepaid card checks out, then it is refused with "prepaid card not allowed" and no attempt is made.
**Covers:** PAR-PAY-041, 042, 043, 044, 045.

### FR-PAY-020 No rule depends on the host
**Business need:** every tenant gets the same behaviour for the same settings.
**The system must:** hold item sales regions as item data checked at checkout and renewal for every tenant; offer "renew only after the previous shipment has shipped" to every tenant as an automation condition, off by default, switched on at migration for the tenant that has it today (P9).
**Today:** state-by-item limits and the timing rule are code for named hosts (DEF-058).
**Acceptance:**
- Given an item not sold to Idaho, when any tenant's customer in Idaho checks out with it, then it is refused naming the item.
**Covers:** PAR-PAY-046; DEF-058.

### FR-PAY-021 Renewal eligibility
**Business need:** a renewal must be charged only when it is allowed.
**The system must:** before each renewal, check the outside platform connection level, the tenant's own account standing, consent where required, that it is the earliest open charge, and the merchant account checks of FR-PAY-006; a failed check holds it with the reason.
**Today:** the same checks, skipped silently.
**Acceptance:**
- Given a renewal requiring consent without it, when due, then it is held "waiting for consent" on the subscription.
**Covers:** PAR-PAY-047.

## 5. Merchant accounts

### FR-PAY-022 Merchant account record
**Business need:** merchants manage their merchant accounts in one place.
**The system must:** hold for each merchant account: name, MID, processor, MCC, address, contact, categories, notes; payment methods, card types, default and allowed currencies; processing limit (with currency and what it counts) and daily rebill limit; BIN lists (first charge, renewal, priority); fallback rule; health settings; a reference to the provider connection. Every change is recorded.
**Today:** the merchant form (78 fields).
**Acceptance:**
- Given a merchant account, when its limit is changed, then the change is recorded with who and when, and routing uses it from the next decision.
**Covers:** PAR-PAY-032, 034, 035, 036, 037, 059.

### FR-PAY-023 No credentials in Vrio Billing
**Business need:** payment credentials must be held only where they are needed, and never returned by an API.
**The system must:**
1. Store gateway credentials with the payment provider only; Vrio Billing holds a reference.
2. Never return a credential, key or token in any API response or export.
3. Not store third-party portal logins.
**Today:** gateway credentials sit in numbered slots on the merchant row; the routing API returns one slot as `merchant_attempt_3ds` (security finding 5); portal passwords are plain text and exported (security finding 6).
**Acceptance:**
- Given any API response or export of merchant accounts or routes, when scanned, then it contains no credential field.
**Covers:** PAR-PAY-033, 040.

### FR-PAY-024 Tax never depends on the merchant account
**Business need:** a customer's tax must not change because a different merchant account was chosen.
**The system must:** work out tax from what is sold, to whom and where, and the seller's registrations, never from the merchant account (P8).
**Today:** the merchant account's own rate applies in its state (DEF-057).
**Acceptance:**
- Given an order taxed at 6% that cascades from merchant account A to B in another state, when approved on B, then the tax is still 6%.
**Covers:** PAR-PAY-038; DEF-057.

### FR-PAY-025 Fees and deposits are reporting outputs
**Business need:** merchants estimate processing costs and deposits.
**The system must:** compute fee and deposit estimates for reports from the merchant account's rates and the ledger, in integer minor units, not store them at charge time.
**Today:** an estimated fee (floating point) and batch and deposit dates are written on each transaction.
**Acceptance:**
- Given a 2.9% rate and a 10.00 charge, when reported, then the fee is 0.29 (rounded half away from zero, data rules).
**Covers:** PAR-PAY-039.

## 6. Staff actions

### FR-PAY-026 Refund and void
**Business need:** staff return money, with approval where the merchant requires it.
**The system must:**
1. Allow a refund up to what is left on the charge, within the channel's refund window, one pending refund per charge.
2. Let staff without refund approval create a request that an approver releases.
3. Split a refund across its parts by one rule whose parts sum exactly.
4. Optionally cancel the subscriptions; record check and outside refunds without a provider call; send the refund notice.
5. Void an unsettled charge in full.
6. Send every money movement through Vrio Payments (decisions 2026-12-03).
7. Stop, by default, every shipment not yet released whose invoice lines the refund or void covers (a partial refund stops only the lines it refunds); staff may choose "ship anyway" with a reason, which is recorded and reported; for shipments already released, cancel through FR-FUL-006.
**Today:** as stated, with parts rounded separately (DEF-060). The "cancel active shipment" option on a refund is off by default (`Transaction.php` 2899), so a refunded charge's delayed shipment is still released unless staff tick it.
**Acceptance:**
- Given a 3.00 charge of 1.00 price, 1.00 shipping, 1.00 tax, when 1.00 is refunded, then the parts sum to 1.00.
- Given a request by a user without approval, when created, then no money moves until an approver releases it.
- Given a paid charge whose shipment waits on a 3-day delay, when it is refunded in full, then the shipment is cancelled with reason "refunded"; when staff choose "ship anyway", it is released on day 3 and the choice is reported.
**Covers:** PAR-PAY-048, 049, 056; DEF-060, DEF-086.

### FR-PAY-027 Capture policy
**Business need:** merchants who authorise first must capture reliably.
**The system must:** offer every tenant a capture policy per channel (immediately, on a date, on a fulfilment event) for first charges and renewals; retry and alert a failed capture; track each authorisation's expiry and act before it lapses.
**Today:** staff capture; a capture date whose failure clears the date; capture on shipment only on five hosts (DEF-058).
**Built as (FR-FND-003):** trigger: the channel's capture policy (immediately, a date, or a fulfilment event); deadline: before the authorisation expires; missed-deadline action: re-authorise, capture anyway, or release and notify; a failed capture retries and alerts.
**Acceptance:**
- Given "capture on shipment", when the shipment gets tracking, then the authorisation is captured; if the capture fails, then it is retried and staff alerted.
**Covers:** PAR-PAY-050; DEF-058.

### FR-PAY-028 Staff retry and staff moves pass the same checks
**Business need:** support staff must not bypass the merchant's own rules by accident.
**The system must:** run the same eligibility and routing checks for a staff retry or a staff move as for any attempt; a named merchant account is a preference that must pass them; overriding a check needs its own permission and is recorded (P10); a successful retry of a cancelled subscription reactivates it; moving subscriptions from one payment method to another (one, chosen, or all on a method) needs its own permission, names the subscriptions moved and is recorded (doc 18 §3.3).
**Today:** a staff retry of a subscription charge skips every check and takes any merchant ID (DEF-059); bulk "Change merchant" moves waiting card charges to an active merchant account.
**Acceptance:**
- Given a merchant account switched off, when staff retry a charge naming it, then the retry is refused with the reason unless the staff user has the override permission and confirms.
- Given a staff user without the permission to move payment methods, when they move a subscription to another method, then the move is refused.
**Covers:** PAR-PAY-051, 052; DEF-059.

### FR-PAY-029 Cash and check payments
**Business need:** merchants take payments outside the gateway.
**The system must:** let staff record cash and check payments against what is owed, with edit and return for checks; never send cash or check renewals to a provider.
**Today:** as stated.
**Acceptance:**
- Given a cash renewal due, when the run happens, then no provider call is made and the charge waits for staff to record it.
**Covers:** PAR-PAY-053.

### FR-PAY-030 Side effects run after the result, each on its own
**Business need:** a charge must be recorded even when a notice, push or shipment step fails.
**The system must:** save the result first, then run each consequence (status, shipments, rewards, notices, pushes, tax commit, scheduling) from the result event, each retried on its own.
**Today:** all run inline in the same request.
**Acceptance:**
- Given the email service is down, when a renewal is approved, then the charge and next date are recorded and the notice is sent when the service returns.
**Covers:** PAR-PAY-055.

### FR-PAY-033 Routing simulator
**Business need:** merchants check a route before sending money through it.
**The system must:** run the routing rules in test mode for a given payment method, card type, BIN, customer, items and count, and show the merchants chosen and the rule behind each choice, without charging or moving counters.
**Today:** route test shows the merchants chosen.
**Acceptance:**
- Given a route with a BIN block on 411111, when it is tested with BIN 411111, then the blocked merchant is shown as excluded with the BIN rule as the reason.
**Covers:** PAR-PAY-060.

### FR-PAY-034 Disputes and pre-dispute alerts (Ethoca, CDRN, RDR): the partner contract
**Business need:** merchants avoid chargebacks by acting on network alerts within the providers' windows. Most do it through partners (for example Chargeblast) that call Vrio's public API with credentials the merchant gives them. Every alert, refund and credit must be recorded as what actually happened, so money is never returned twice, and the API must give partners what the networks need to match and resolve each case.
**The system must:**
1. Keep one dispute record per network case, keyed by provider and the provider's case ID, linking alert, inquiry, chargeback, pre-arbitration and outcome for the same charge; the alert action is idempotent on provider and case ID (partners retry); a second alert for the same charge (RDR and CDRN on one Visa dispute; an alert after a refund) is recorded as a duplicate with no money action.
2. Take every alert, from the screen, the API or any partner, with an explicit resolution instead of a refund flag: (a) refund now through Vrio: Billing asks Vrio Payments to refund; (b) refunded outside Vrio: an external refund with its reference, matched to the gateway refund in the Vrio Payments feed; (c) network credit: an RDR credit returned by the acquirer, no gateway call; (d) not refunded: dispute record only, no money counted; (e) cancel only (alert type Cancel): stop the subscription, no refund. A failed refund is recorded as failed, never as refunded. Fraud reports (TC40, TC15, SAFE) are recorded as risk signals for ScriptGate and the block list, with no money action.
3. Refund the alert's own amount, capped at the refundable balance (captured less refunds, external refunds, network credits and lost chargebacks); the whole remainder only where the merchant's alert policy says so.
4. Refuse any later refund on a charge with a network credit, an open chargeback or a deflected chargeback (Visa CE3.0 or First Party Trust blocked it), unless overridden by permission (T1).
5. Answer every alert action with an outcome a partner can pass straight to the provider (refunded, partially refunded, already refunded, already a chargeback, duplicate, not found, cancellation processed, escalate to chargeback), and report the fee-credit eligibility the providers define (already refunded, already a chargeback, not found, cancelled).
6. Stop pending fulfilment for the disputed charge and stop the disputed subscription (H1); never block the customer automatically.
7. Let partners find a charge the way networks describe it, by indexed lookup per tenant (no list scans): ARN; auth code + last 4 + amount + date; BIN + last 4 + amount + date; descriptor; network transaction ID.
8. Expose per charge the fields in the table below, and push charges, refunds, alerts and disputes as signed webhooks so partners need not poll.
9. Hold the merchant's alert policy as configuration (refund automatically or review first; rules by amount, card brand, fraud or not fraud; partial-refund handling); no merchant-named rules.
10. Optionally, when Vrio enrols with a provider as a platform, answer RDR decision requests itself: within 1.5 seconds; match by ARN or the fallback key; dedupe repeat cases on the same payment; "Declined" when fully refunded, "Resolved" when not refunded, the merchant's policy when partly refunded (default "Resolved", over-credit recorded); record the network credit at once after "Resolved".
11. Report alerts deflected by RDR, alerts refunded, alerts not refunded, deflections and chargebacks separately, by network and merchant account, with alert fees and fee credits; RDR-resolved disputes do not count toward the chargeback ratio that feeds routing health.

**Fields partners need per charge** (from the providers' published APIs; measured against the old code 2026-12-08):

| Purpose | Field | Source | Old system |
|---|---|---|---|
| Match | ARN | Vrio Payments, often after settlement | not stored (only typed in on a chargeback) |
| Match | Auth code | Vrio Payments | stored |
| Match | Network transaction ID | Vrio Payments | not stored (also needed for merchant-initiated renewals, P6) |
| Match | Card BIN and last 4 | payment method metadata | on the customer card, not on the charge |
| Match | Descriptor | merchant account | stored |
| Match | Amount (minor units), currency, transaction date | Billing | stored |
| Deflection and receipts | Customer IP, email, phone, billing and shipping address, line items, merchant contact phone and policy links | checkout, catalogue, merchant settings | mostly stored; not exposed together per charge |
| State | Dispute kind (inquiry, chargeback, pre-arbitration, second chargeback), status, reason, response deadline | partner or Vrio Payments | chargeback rows with code, reference and case ID only |

Amounts from partners are normalised to integer minor units (one provider documents disputes in cents and alerts in dollars).

**Today:** one "alert" action with a refund yes/no flag, used by partners through the API; "no" records a refund made outside Vrio and counts it (intended); a refund skipped by Alert Management or a merchant rule records a 0.00 alert, and a failed refund is not counted (DEF-083, withdrawn after a run 2026-12-08); the closed Midigator connection refunded the whole remainder (DEF-082); connection handlers never stop the pending shipment (DEF-084); every alert blacklists the customer; a merchant-named rule skips some refunds (DEF-058); no ARN or network transaction ID on charges.
**Acceptance:**
- Given an RDR credit of 50.00 recorded by a partner on a 50.00 charge, when staff try to refund it, then the refund is refused naming the network credit, and no gateway call is made for the RDR.
- Given an Ethoca alert recorded "not refunded", when recorded, then the refundable balance is unchanged, the outcome is "escalate to chargeback", and a later chargeback of 50.00 is the only loss recorded.
- Given an Ethoca alert for 10.00 on a 50.00 charge with "refund now", when processed, then 10.00 is refunded and the outcome is "partially refunded".
- Given the same alert posted twice with one provider case ID, when the second arrives, then nothing new happens and the first outcome is returned.
- Given a partner holding an ARN, when it looks the charge up, then the charge is returned without a list scan.
- Given an alert on a charge with an unposted shipment, when processed, then the shipment does not post.
- Given an RDR decision request for a fully refunded charge (optional capability), when answered, then the answer is "Declined" within 1.5 seconds.
**Covers:** PAR-ORD-049, PAR-TEN-004, PAR-INT-003; DEF-082, DEF-083, DEF-084.

## 7. Migration

### FR-PAY-036 Agent-initiated transactions
**Added:** 2026-12-11 (JB: decisions of 2026-12-11; gaps drafted for review).
**Business need:** card networks now define transactions made by AI agents, with agent-bound credentials and intent data; Billing must mark them, route and defend them, and keep renewals working.
**The system must:**
1. Mark every attempt made for an agent: agent-initiated, the agent and platform, the credential type (an agent-bound network token or a stored method) and the mandate reference (FR-CUS-015); pass to Vault the fields each network asks for.
2. Charge renewals of an agreement an agent started as merchant-initiated with the original network reference (FR-PAY-017); where the agent-bound credential may not be used again, ask the customer for a method under the expiring-method resolution policy (FR-PAY-011 item 6). Whether agent-bound tokens allow later merchant-initiated charges is a question for Vault (run sheet §3).
3. Put the mandate, the terms shown and the delegation into the dispute evidence (FR-PAY-034).
4. Allow routing and risk conditions on the agent fields; record ScriptGate's verdict for agent traffic as for any other.
**Today:** none.
**Reporting:** approval, decline, refund and chargeback rates for agent transactions by platform and credential type, against other transactions.
**Acceptance:**
- Given a subscription an agent started, when it renews, then the attempt is merchant-initiated with the original network reference and marked as an agent agreement.
- Given a chargeback on an agent order, when the evidence is assembled, then it holds the mandate, the terms shown and the delegation.
**Covers:** agentic commerce review (2026-12-10).

### FR-PAY-031 Proof of parity before any merchant moves
As FR-OFF-059, for this document's scenarios; coverage from `docs/parity/payments-and-routing-coverage.csv`.
**Covers:** all rows of the payments and routing matrix.

### FR-PAY-032 Settings carried at migration
**Business need:** a merchant's payments behave as before on the first day, except stated fixes.
**The system must:**
1. Move each merchant account's gateway credentials to the payment provider; map the 22 business gateway settings to their policies (3DS, descriptor, stored credentials, card checks, channel, provider notices).
2. Carry routes, route merchant settings, merchant groups, BIN lists, collection policies and outside services as they behave today (P2, P3, P4 defaults).
3. Carry network references for every stored payment method.
4. List per merchant: merchant accounts with a tax rate (P8), hidden child merchant pairs (P5), tenant-specific rules (P9), keys that post merchant accounts or routes (P1), and require a decision for each.
5. Not carry portal logins or stored offer routes that never took effect.
**Today:** not applicable.
**Acceptance:**
- Given a merchant whose route uses weight 60/40 and a two-step dunning profile, when migrated and run on the scenario set, then routing shares and retry dates match the old system.
**Covers:** PAR-PAY-002, 033, 040; all P decisions.

## Not in this document

- **Card storage, gateway connectors and credentials:** Vrio Vault (Vrio Payments).
- **Disputes and alerts:** now FR-PAY-034 (one dispute record, decided 2026-12-03; resolutions added 2026-12-08).
- **Fraud scoring:** ScriptGate supplies a verdict.
- **Rulesets** (customer segments): reporting domain.
- **Fee and deposit reports:** reporting domain (FR-PAY-025 only states where the figures come from).
