# Resolution policies (adopted 2026-12-08)

Status: adopted on JB's go, 2026-12-08 16:07; written into the requirements as listed in section 7 (FR-FND-016 and the requirements it names; `docs/decisions.md`, same day).

## 1. The idea

When something stops an obligation going ahead normally, a **resolution policy** says what happens:

1. **Trigger:** what happened, on which subject (a charge, an agreement, a shipment).
2. **Options, in order:** what may be done about it. Each option is an action Billing already has (FR-FND-001), with an optional condition (FR-FND-002), and says whether it is **applied automatically** or **offered to the customer**.
3. **Deadline:** how long to wait for the customer, or for the situation to clear.
4. **Default:** what happens when the deadline passes with no answer.

It is not a new engine. It is the automation of FR-FND-003 (trigger, condition, deadline, action) with a list of options and a default, named once and reused for every trigger. The retry policy settled today is already one: trigger a decline, options the retry steps then fallback to other saved methods, default cancel with notice.

## 2. How it behaves

- **Merchants** pick a trigger's options from that trigger's list, put them in order, and set the deadline and default: once per tenant, with an override per plan and, where it makes sense, per item. A dry run over recorded history (FR-FND-002 item 4) shows what a change would have done before it is switched on.
- **The floor is fixed.** Options sit on top of rules no merchant can loosen: the network retry rules (decision 2026-12-08, decline classification), never charging above what the customer agreed without recorded consent, never shipping what is not paid (FR-FND-005), a direct cancel no policy can hide (FR-OFF-037).
- **Offering to the customer** works with or without Webdra. Without it: a notice with signed one-click links (one per option, expiring, bound to the customer and the choice; already decided for the portal). With Webdra: the same event reaches Webdra, which shows its own page and calls the same actions. Either way the customer's choice is recorded with what they agreed to (price, item, date).
- **Every firing is recorded:** trigger, options tried or offered, the answer or the missed deadline, and the outcome (FR-FND-003 item 5).

## 3. Triggers it covers

| Trigger | Subject | Options a merchant chooses from | Default | Where it lives today |
|---|---|---|---|---|
| Out of stock before a charge or at checkout | renewal, checkout line | refuse (checkout only); process anyway; ship the rest and charge for that; back-order (charge now and ship when back, or charge when it ships); hold up to N days and re-check; skip this cycle; offer alternatives (section 4) | hold, re-check daily, skip after 30 days, tell the customer (as decided 2026-12-07) | FR-CAT-015 |
| Charge declined | charge | retry steps (when, where, how much); fall back to other saved methods (plan switch, customer's order, decided today); ask the customer to update their method; an outside retry service | cancel with reason and notice | FR-PAY-009, 011; decline decision 2026-12-08 |
| Payment needs the bank's approval | charge | 3-D Secure step-up in the session; wait for an out-of-band approval up to N minutes; ask the customer by link | end the attempt; the retry policy takes over | FR-PAY-010, 016 |
| Price or offer change for existing subscribers | agreement | keep the current price; move at the next phase with notice; ask for consent before moving | keep the current price (D13) | FR-OFF-054, D13 |
| Card expiring before the next charge | payment method | wait for the account updater (Vrio Vault); ask the customer to update N days before | charge on the date; the decline policy applies | FR-PAY-011 (account updater), FR-CUS |
| Shipment cannot be delivered (bad address, carrier return) | shipment | hold and ask the customer to correct it; reship to a corrected address; refund the line | hold and ask the customer | FR-FUL-005, 006 |
| Box selection missing at the cutoff | agreement cycle | use the last selection; use the box's default selection; hold and ask | the box's default selection | FR-OFF-063, FR-CAT-016 |
| Cancel requested | agreement | Billing supplies the actions a save flow may offer (pause, skip, swap, discount, frequency change); the flow itself is Webdra's | cancel, always reachable directly | FR-OFF-037; decision 2026-12-08 §3.2 |

## 4. "Offer alternatives": where the alternatives come from

A pluggable **suggestions** source, built as a small function with a timeout and a fallback (FR-FND-007), so nothing is duplicated:

1. **Built-in catalogue rules,** over data Billing already keeps for the store (FR-CAT-001 item 5): same product in another variant (red out, black offered); same tag; same category; a list the merchant names. A few rules, not a recommendation engine. This is what works without Webdra.
2. **A provider:** Webdra's recommendations, or any other connected service, asked first when connected; on timeout or no in-stock answer, the built-in rules are used and the fallback is recorded.

Each alternative is checked against stock before it is offered. **Price:** an offered alternative is shown at its own price, unless the merchant marks the option "at the original price"; it is never charged above what the customer agreed without their recorded choice. A concession (Webdra's, or a merchant rule) is a discount line with a reason.

## 5. Reporting it enables

One recovery-and-exceptions view instead of one per feature: for every trigger, how often it fired, by plan, item, method or merchant account; which option resolved it (automatic or chosen by the customer), and how long it took; revenue kept against revenue lost; for out of stock, swaps by original and alternative item, and how often the provider's suggestions were used against the built-in rules; for declines, recovery by reason, step, method and fallback position (decline decision).

## 6. Against the market

Recharge leaves stock to the store platform and retries an out-of-stock charge daily for up to 60 days; Ordergroove holds the item back; box apps prompt the customer or let the merchant bulk-swap (decision 2026-12-07, K1; `docs/notes/build-a-box-research.md`). Each covers one or two of these options. Here every option is available, in any order, with a default, for every trigger, and the same customer-choice links work with or without a storefront partner.

## 7. What changes on JB's go

1. **Foundations:** new FR-FND-016 "Resolution policies" (sections 1 and 2), with acceptance tests.
2. **FR-CAT-015 item 3:** the "substitute" option (named backup or recommendation function) is replaced by "offer alternatives" from the suggestions source (section 4); acceptance tests rewritten.
3. **FR-PAY-009 and 011, FR-PAY-010 and 016, FR-OFF-054, FR-FUL-005 and 006, FR-OFF-063, FR-OFF-037:** each states that its behaviour is a resolution policy, names its trigger, options and default, and points to FR-FND-016. No behaviour changes beyond the decisions already made.
4. **Payment-method choices 1 to 4** (decided today) written into FR-CUS-009, FR-PAY-011, FR-PAY-017 and FR-PAY-028, with the decline classification decision (floor, common reasons, merchant rules replacing stop and kill codes, mislabels corrected in the mapping).
5. **Decision entry:** resolution policies adopted; choice 5 closed (no substitute pricing in Billing); the 2026-12-08 §3.7 "substitute" option replaced.
6. **Vrio Vault interface list (doc 17 §3):** the retry budget per credential and MAC 21 / revocation handling.
7. Then `requirements_coverage.py`, `review_sorting.py` and the citation check.

## 8. Rejected

- A separate mechanism per feature (four retry mechanisms today shows where that leads).
- A substitute with its own pricing rules inside Billing (merchandising; Webdra's role; hard to configure).
- A recommendation engine inside Billing (duplicates Webdra; the built-in rules cover the case that must work without it).
- Item swaps rebuilt as a separate feature (the alternatives come from catalogue data and a source, not a new swap model).
- Options that can loosen the floor (network rules, consent, paid-before-ship, direct cancel).
