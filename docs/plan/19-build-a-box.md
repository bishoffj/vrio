# Build-a-box: feature proposal for review

**Version:** 2 (2026-12-08), revised after review; Appendix A lists each review point and what was done with it. **Status:** written into the requirements 2026-12-08 on JB's go (FR-CAT-016, FR-OFF-063, FR-REP-013; FR-OFF-015, FR-CAT-015, FR-ORD-018, FR-CUS-013 amended). **Owner:** JB. **Decided so far (JB, 2026-12-08, `docs/decisions.md`, doc 18 §3.6):** build-a-box is needed, in Phase 2; the selection page is a Webdra page; Billing records each cycle's chosen items, prices the box with the catalogue's rules, and links each item to its invoice line and shipment line.
**Evidence:** market research `docs/notes/build-a-box-research.md` (Recharge, Skio, Appstle, read 2026-12-08: vendors' own documentation, not tested); the old Vrio CRM read in code at `sublytics` `0a3a5a6db`.
**Aim:** at par with the market everywhere, ahead where the market leaves the merchant without a choice or breaks the money.

---

## 1. Recommendations in brief

1. **One box definition, four shapes:** preset, choose-N at a fixed price, priced by contents with discount tiers, and sectioned. All four are rules on one versioned definition in the catalogue, not four features.
2. **Every item carries its share of the price.** Each chosen item becomes an invoice line with its allocated amount, linked to its shipment line. Returns, refunds, tax and reporting work per item. (Skio puts the box on one line at full price and each item at $0, so a returned item has no price.)
3. **The merchant decides what happens when a customer misses the cut-off**, per box: repeat the last selection (default), send the merchant's default selection, or hold for staff. A held box has a deadline and a fallback, so nothing waits forever. An empty box is never charged, and a selection the customer made is never replaced by the policy.
4. **Selection follows the existing schedule concepts.** The selection cut-off is a date rule from the shared engine, either a fixed day in the period (boxes that all ship on the 1st) or a set time before each subscriber's charge. It reuses the signup cutoff (FR-OFF-015) and fulfilment delay (FR-OFF-041) the old system already has.
5. **Out of stock is handled per item, then the box is checked again.** Each item's out-of-stock policy applies (including "substitute", FR-CAT-015); a substitute never costs the customer more without their consent; if the box no longer meets its rules, the customer is asked to choose before the cut-off, or the box is held after it.
6. **Staff work in bulk through the same API.** Today's bulk reschedule carries over; new bulk actions: send held boxes anyway, skip or move them, swap one item for another across chosen subscriptions, and include late signups in this period.
7. **A change to a box is a new version.** Existing subscribers stay on theirs unless the merchant moves them, with notice. No locked boxes to duplicate.

---

## 2. The market, briefly

| | Recharge | Skio | Appstle | Vrio today | Proposed |
|---|---|---|---|---|---|
| Preset box | yes | yes | yes (fixed bundle) | yes (fixed bundles, FR-CAT-001) | yes |
| Choose N at a fixed price | yes, with sizes | yes, with sizes | yes | no | yes, with sizes and optional item surcharges |
| Priced by contents, discount tiers | yes (by quantity) | yes (by quantity or amount) | yes (by count, minimum order total) | no | yes (by count or amount) |
| Sections with their own limits | not stated | yes | not stated | no | yes |
| Customer edits before each order | yes, within the rules | yes, within the rules | yes | n/a | yes, until a stated cut-off |
| Stated cut-off for edits | not stated | not stated | not stated | signup cutoff and fulfilment date rules exist for fixed-day boxes | yes, a date rule |
| No choice made | merchant: default selection, or nothing (tax and shipping may still be charged) | last selection repeats | not stated | n/a | merchant: repeat last (default), merchant default, or hold for staff; never an empty charge |
| Item price on the order | items as order lines | parent line at full price, items at $0 | not stated | n/a | each item an invoice line with its share |
| Out of stock | pool limited to in-stock items; customer prompted; merchant bulk swap or delete | inventory synced (vendor claim) | not stated | n/a | per-item policy including substitute (never dearer without consent), then box re-checked |
| Changing a live box | preset: all renewals change; customizable: swap to a new bundle | locked while it has subscribers; duplicate to change | not stated | edits reach every subscriber (D13) | new version; subscribers stay unless moved, with notice |
| Staff bulk tools | bulk swap and delete by CSV | edit one subscriber's box | API | bulk reschedule, retry, cancel and others (PAR-ORD-058) | same API actions in bulk, plus box-specific actions (§9) |

---

## 3. Terms

- **Box definition:** the merchant's rules for a box, held in the catalogue and versioned (§4).
- **Cycle:** one billing cycle numbered from signup (D15). A cycle has one shipment, or several on a prepaid plan.
- **Selection:** the items and quantities one box will contain in one shipment. A cycle has one selection per box per shipment.
- **Standing selection:** a selection the customer saved "for every future cycle" (§10).
- **Selection cut-off:** the moment after which a shipment's selection is locked.
- **Lock:** the selection the shipment will charge and ship. A change after the lock applies to the next shipment.
- **Held box:** a shipment with no valid selection at the lock, waiting for a staff decision or its deadline.

---

## 4. The box definition

A box definition belongs to the catalogue (new FR-CAT-016) and is sold through an offer phase like any product. It states:

1. **Shape:** preset, choose-N at a fixed price, priced by contents, or sectioned.
2. **Pool:** the items and variations a customer may choose from, or catalogue categories that supply them. A sectioned box has one pool per section ("pick 2 mains, 1 side"). A pool defined by categories is read when a selection is made: adding a product to the category widens the pool without a new version; removing or archiving one runs the same impact check as a version change (below).
3. **Limits:** minimum and maximum item count per box and per section; maximum per single item; a minimum value for boxes priced by contents.
4. **Sizes** (choose-N and preset): each size has its count and its price per currency ("6 for 50.00, 8 for 64.00").
5. **Pricing:** fixed per size; or the sum of the chosen items' prices less a discount tier set by count or by amount ("3 items 10% off, 6 items 15% off"). Tiers are discount rules under the fixed order of money: discounts, then tax, then credit (decided 2026-12-08).
6. **Surcharges** (optional, fixed-price and sectioned boxes): a pool item may carry a surcharge per currency ("pick 6 meals for 60.00; ribeye +4.00"). The surcharge is added to that item's own invoice line (§8). *The review cites this as a common market pattern; none of the three apps' pages read for the research mentions it, so it is added on the reviewer's evidence.*
7. **Default selection** (optional): what a new subscriber, or a customer who never chose, receives if the merchant picks that policy (§6).
8. **Missed cut-off policy** (§6), **cut-off rule** (§5), **held-box deadline** (§6) and **the customer actions allowed** (through the self-service policy, FR-CUS-013).

**Versions:** every change makes a new version (principle 4). Subscribers stay on the version they bought; the merchant may move them at the next cycle or now, with the notice the law requires (FR-OFF-054). A change that removes an item from the pool, directly or through its category, lists the subscriptions whose next selection or standing selection holds it, so staff can swap it in bulk (§9).

**Validation when saving.** A version is refused when:
- its limits cannot be met from its own pool (minimum 6 from a pool of 4);
- a size has no price in a currency the offer sells in;
- its default selection breaks the box's own rules;
- the missed cut-off policy is "send the default selection" and there is no valid default selection;
- the box is priced by its contents and an offer sells it on a prepaid plan of more than one shipment (the price is not known when the customer pays, §8).

Archiving or retiring an item that is in a box's default selection is refused until the default selection is changed.

---

## 5. A shipment, start to finish

Example: a monthly box, selection closes on the 20th, charges on the 21st, ships on the 1st (fulfilment delay rule, FR-OFF-041).

1. **Selection opens** when the previous shipment locks. The customer sees the next selection, pre-filled in this order: their standing selection if they saved one, otherwise the merchant's policy (last selection, or the default).
2. **Reminder** a stated number of days before the cut-off (a notice rule, automation on the cycle), with a one-click link to change the box (FR-NOT-003). The reminder opens the **selection window** used by the "choose again" notice (§7).
3. **Changes:** each change is checked against the box rules of the subscription's version and priced with a quote; an invalid selection is refused with the reason (for example "pick one more side").
4. **Cut-off:** at the end of the 20th in the merchant's time zone the selection locks. The cut-off is stated as the last day selections are accepted, so "up to and including the 20th" means the 20th (the old cutoff counts its own day as passed, so merchants must type the 21st, PAR-OFF-028).
5. **Stock check at the lock:** each chosen item's out-of-stock policy applies (§7). If the box still meets its rules, it is final; if not, it becomes a held box (§6).
6. **Charge:** a box priced by its contents is charged after the lock, so the charge matches the box. A fixed-price box may charge on the schedule's own date, but its item lines are written from the locked selection.
7. **A declined charge:** the locked selection stays tied to that invoice while the retry policy runs; a retry charges the same invoice and never rebuilds the selection. Shipments wait for payment as they always do (FR-FUL-002). Stock is reserved only where Billing's basic counter is the item's stock source; any other source is the merchant's system of record and Billing does not reserve in it (K1). If the retries end without payment, the invoice is closed by the retry policy's outcome and the reservation, if any, is released.
8. **Release and ship:** shipments are released by the fulfilment delay rule and posted through rETL; every shipment line links to the invoice line it fulfils.
9. **After the lock:** a customer's change applies to the next shipment, and they are told so.

**The first shipment:** the selection made at checkout is the first shipment's selection. It is locked with the order and no policy replaces it, even when checkout falls on the day before the lock.

**Boxes with no fixed day** (each subscriber renews on their own date): the cut-off is a set time before that subscriber's charge, default **48 hours** (an estimate; long enough to act on a box held at the lock before the charge is due).

**Signup cutoff:** a signup after the period's signup cutoff starts in the next period (FR-OFF-015, today's behaviour). Staff may include late signups in the current period in bulk (§9).

---

## 6. When the customer does not choose

A selection the customer made, for this shipment or as a standing selection, is always used. The policy applies only when there is none. The merchant sets one policy per box:

| Policy | What happens at the lock | When to use |
|---|---|---|
| **Repeat the last selection** (default) | The previous shipment's selection is used again, re-checked against the rules and stock | Most boxes; the customer gets a box they chose |
| **Send the merchant's default selection** | The box's default selection is used | Curated "pick or we pick for you" boxes |
| **Hold for staff** | The shipment becomes a held box; nothing is charged; staff decide (§9) | Merchants who want to decide case by case |

- A **held box has a deadline**: by default **48 hours after the lock** (merchant setting). A relative deadline works the same for fixed-day boxes and for boxes renewing on each subscriber's own date. If staff have not acted by then, the box's fallback runs: send the default selection, or skip the shipment with a notice. Nothing waits without an end.
- **An empty box is never charged** (principle 2: correctness is not a setting). Recharge's "send nothing" option can still charge tax and shipping for no goods; there is no such option here.
- The first shipment always has a selection, because checkout requires one (§5), so the policy applies only to later shipments.

**Why "repeat the last selection" by default:** closest to the market (Skio repeats; Recharge recommends sending a default), and the customer receives something they picked.

---

## 7. Stock

1. **At selection:** the pool shows each item's availability from its stock source (FR-CAT-015); items the source reports as unavailable and not back-orderable cannot be chosen.
2. **At the lock:** each chosen item runs its out-of-stock policy: process anyway, ship what is in stock, back-order, hold, or substitute (a merchant-named backup or a recommendation function with a timeout and fallback, with consent where the plan requires it).
3. **A substitute never costs more without consent:** a substitute's line is charged at no more than the original item's price unless the customer agreed to the higher price; in a box priced by its contents, a dearer substitute without consent is charged at the original item's price.
4. **Then the box is checked again:** a substitute that keeps the box within its rules is final; if the box no longer meets its rules, it is held (§6) and the customer is told.
5. **Before the cut-off**, when a chosen item runs out, the customer is told and asked to choose again, but only inside the selection window (from the reminder to the cut-off, §5). A stock dip earlier in the cycle sends nothing; the check at the reminder catches it if it lasts.
6. **Upcoming demand** by item and date is published from the selections, as events and a report, so the merchant's inventory system can plan (FR-CAT-015 item 6). Selections make this more precise than for ordinary subscriptions.
7. Billing never decides stock and Payments never reads it (K1).

---

## 8. Money

**Invoice lines:** each chosen item is an invoice line. A box priced by its contents uses each item's price less the tier discount. A fixed-price box spreads its price across the items in proportion to each item's own price, in integer minor units, with the remainder going to the largest fractional share (largest remainder; money contract addition 2). A surcharge (§4) is added to its item's line after the split.

**Example:** a 6000 (60.00 USD) box with items priced 2500, 2000 and 2000 (total 6500):

| Item | Own price | Exact share | Allocated |
|---|---|---|---|
| A | 2500 | 2307.69 | **2308** (takes the 1 left over) |
| B | 2000 | 1846.15 | 1846 |
| C | 2000 | 1846.15 | 1846 |
| **Total** | 6500 | 6000.00 | **6000** |

**Items priced 0:** a free sample in the pool gets a share of 0, and the priced items split the box. If every chosen item is priced 0 (prices not set), the box price is split equally, still by largest remainder, so no division by zero can occur.

**Prepaid boxes (several shipments per charge):** the customer pays before later selections exist. The charge's invoice has one line per shipment, the box price split across the shipments by largest remainder. At each shipment's lock, that shipment's line is split into item lines that add up to it exactly; this is an allocation record, and no money moves. Boxes priced by their contents cannot be sold on a prepaid plan of more than one shipment (§4), because their price is not known when the customer pays.

**Consequences:**
- **Returns** refund what was paid for the returned item (1846 for B), by the return policy's window and percentage (FR-FND-005).
- **Tax** is calculated per line with each item's tax code, so a box mixing taxed and untaxed goods is taxed correctly.
- **Reporting** sees revenue per item, not only per box.
- **Shipping** is charged per box by the shipping profile, as today.

---

## 9. Staff actions

Every action runs through the public API with its own permission, the same checks as a single action, and a recorded result per item (FR-ORD-018). Workspace screens are clients of these actions.

| Action | What it does | Today |
|---|---|---|
| Edit a subscriber's selection | Change items for a shipment, within the rules; an override of the rules needs its own permission and is recorded | n/a |
| Reschedule in bulk | Move chosen waiting charges and their shipments to a new date ("we have stock, let these go early") | Exists: `Bulk_update::doUpdateScheduled` moves waiting charges and their shipments, with a per-item result (PAR-ORD-058) |
| Send held boxes anyway | For the held boxes chosen, use the last or the default selection and charge | New |
| Skip or move held boxes | Skip the shipment with a notice, or move it to the next period | New |
| Swap an item in bulk | Replace one item with another in the chosen subscriptions' upcoming and standing selections, re-checked against each box's rules, with notice to customers | New (Recharge has it by CSV) |
| Include late signups | Put signups made after the signup cutoff into the current period: charged now, shipped with this period | New |
| Move subscribers to a new box version | At the next cycle or now, with notice | Covered by FR-OFF-054 |

**Partial results on a bulk swap:** where the swap would break a box's rules (the subscriber already has the new item and the box allows one of each), that subscription's swap is refused with the reason and its selection is left as it was; the bulk result lists every refusal. The box is not held, because nothing about it is unresolved yet; if the old item is truly gone, the stock check at the lock handles it (§7).

---

## 10. Customer actions (self-service API, FR-CUS-013; pages built by Webdra)

- Get the box rules for their subscription's version, with each pool item's price, surcharge and availability.
- Check a selection and get a quote for it before saving.
- Save the selection for the next shipment only, or as a **standing selection** for every future shipment. Precedence at the lock: the selection made for this shipment, then the standing selection, then the merchant's policy (§6). A standing selection holds until the customer changes it; an item in it that runs out is handled by §7 for that shipment only.
- Change box size, skip a cycle, pause, swap to another offer, cancel: the existing actions, under the merchant's self-service policy.
- One-click links from the reminder email or text.
- **Gift boxes:** the payer chooses. The payer may forward a signed selection link (FR-NOT-003) so the recipient chooses without an account; the link allows only the selection action for that subscription.

---

## 11. Notices (automations on the cycle)

| Notice | When |
|---|---|
| Selection reminder | A stated number of days before the cut-off; opens the selection window |
| Box confirmed | At the lock, listing the contents and the charge |
| Choose again | Inside the selection window only: an item ran out, or the box no longer meets its rules |
| Held | The box is held; what happens at the deadline |
| Substituted | An item was replaced, with what, why, and the price charged |
| Item changed by the merchant | After a bulk swap |

---

## 12. Reporting

Selections per item and shipment (demand); swaps in and out per item; share of customers who chose, kept a standing selection, repeated or were held; held boxes and how they ended; average box value by size and tier; surcharge revenue; substitution rate; returns per item. Values are stamped on each event; reporting does not redefine them (FR-REP-012).

---

## 13. Edge cases

| Case | Proposed behaviour |
|---|---|
| Prepaid box (several shipments per charge) | One selection per shipment, each with its own cut-off; money as §8 (one invoice line per shipment, split into item lines at each lock); boxes priced by contents cannot be prepaid |
| Gift box | The payer chooses; the payer may forward a signed selection link to the recipient (§10) |
| Quantity 2 of a box | One selection per box; the page may offer "copy box 1's choices to box 2". Partial stock and partial returns then work per box |
| Checkout the day before the lock | The checkout selection is the first shipment's selection; no policy replaces it (§5) |
| Charge declined after the lock | The selection stays tied to the invoice through the retry policy (§5) |
| Cancel after the lock, before the charge | Nothing is charged; the cycle ends with the cancellation |
| Pause or skip | The shipment has no selection; the next selection opens as usual |
| Trial box | The trial phase may use a preset or the default selection; the box rules start with the main phase |
| Customer changes currency | Not allowed mid-subscription (prices are per currency, decided 2026-12-08) |
| Dispute or alert on a box charge | Stops pending fulfilment for that charge, as for any charge (FR-PAY-034) |

---

## 14. Where it goes in the requirements (written on JB's go)

- **New FR-CAT-016 Box definitions:** §4, including surcharges and the validation rules.
- **New FR-OFF-063 Box selection per shipment:** §5, §6, §7 points 3 to 5, §8.
- **FR-OFF-015 Signup cutoff (amend):** the cut-off day is inclusive (principle 1: today's cutoff contradicts its own label); at migration each stored cutoff moves back one day so every merchant's outcomes stay the same; staff may include late signups in the current period.
- **FR-CAT-015 Out-of-stock policy (amend):** a substitute is charged at no more than the original item's price without the customer's consent (replaces "at a price the merchant states" for the dearer case).
- **FR-ORD-018 Bulk actions (amend):** §9's new actions and the partial-result rule for swaps.
- **FR-CUS-013 Self-service (amend):** §10, including standing selections and the forwardable gift link.
- **FR-REP** gains the measures in §12.
- **Parity:** the old system has no build-a-box, so no parity rows; acceptance scenarios are written new.

---

## 15. Questions answered in review (2026-12-08)

1. **Default cut-off for boxes with no fixed day:** 48 hours before the charge (was 24; an estimate either way).
2. **Allocation weight for fixed-price boxes:** each item's own price; a per-item weight only if a merchant needs it later.
3. **Gift boxes:** the payer chooses, with an optional forwardable selection link for the recipient.
4. **Quantity above 1:** one selection per box, with a "copy" convenience on the page.
5. **Held-box deadline default:** 48 hours after the lock, for every box.

Still to confirm: whether merchants on Vrio sell surcharged items in boxes today (§4 point 6 rests on the reviewer's market claim).

---

## 16. Options rejected

- **A separate feature per box shape** (as the apps present them): four configurations to support; one definition with rules covers all four.
- **Items at $0 under a parent line** (Skio): breaks per-item refunds, tax and reporting, and the delivery-to-payment chain.
- **"Send nothing" when the customer does not choose** (a Recharge option): can charge tax and shipping for no goods.
- **Locking a box while it has subscribers** (Skio): versions already keep subscribers on what they bought without blocking the merchant.
- **A Billing-owned selection page:** Webdra owns customer-facing pages (decided 2026-12-08).
- **A cut-off that counts its own day as passed** (today's signup cutoff): merchants have to type the day after they mean.
- **Holding a box when a bulk swap is refused for it** (review suggestion): nothing about the box is unresolved; refusing the swap with the reason and leaving the selection unchanged is enough, and the lock's stock check catches a truly missing item.
- **The ship date as the held-box deadline** (version 1): boxes renewing on each subscriber's own date have no shared ship date.
- **Prepaid boxes priced by their contents:** the customer would pay before the price is known.

---

## Appendix A. Review of version 1: what changed

| Review point | Result | Where |
|---|---|---|
| A cycle can hold several shipments on prepaid plans; define a selection per shipment | Accepted | §3, §5 |
| Pools defined by categories: removing a product needs the impact check | Accepted | §4 point 2, Versions |
| Item surcharges in fixed-price boxes | Accepted on the reviewer's evidence (not found in the three apps' pages read) | §4 point 6, §8, §15 |
| "Send the default" requires a valid default; protect items in the default | Accepted | §4 Validation |
| The checkout selection must not be overwritten at the first lock | Accepted | §5, §6, §13 |
| A declined charge after the lock: selection, retries and stock | Accepted; reservation only where Billing's counter is the stock source (K1) | §5 point 7, §13 |
| Held-box deadline for boxes with no fixed day | Accepted; merged with question 5 | §6 |
| A dearer substitute on a box priced by its contents | Accepted; extended to every substitute (FR-CAT-015) | §7 point 3, §14 |
| "Choose again" notices only inside the selection window | Accepted | §5 point 2, §7 point 5, §11 |
| Every chosen item priced 0 | Accepted: equal split by largest remainder | §8 |
| A bulk swap that would break a box's rules | Changed: refused for that subscription with the reason, selection unchanged, not held | §9, §16 |
| "Save for every future cycle" and the policy | Accepted: precedence this shipment, standing, policy | §3, §5, §6, §10 |
| Money on prepaid boxes; no prepaid boxes priced by contents | Accepted | §4 Validation, §8, §13 |
| Question 1: 48 hours, not 24 | Accepted | §5, §15 |
| Question 2: allocate by own price | Accepted | §15 |
| Question 3: payer chooses, optional forwardable link | Accepted | §10, §15 |
| Question 4: one selection per box | Accepted | §13, §15 |
| Question 5: 48 hours after the lock | Accepted | §6, §15 |
