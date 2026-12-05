# Defect findings in the old Vrio CRM (`sublytics`)

Living record of behaviour that does not work as a merchant would expect: settings that do nothing or something else, actions the system later undoes, setups that stop billing, and behaviour that differs by gateway or host. Security findings stay in `security-findings.md`. Each finding becomes a rule the rebuild must meet, and is linked to the parity row where it was found (`docs/parity/`).

All read from `sublytics` `0a3a5a6db` unless stated. Nothing here was exercised against a live system.

## How entries are kept

- **Type:** action undone · setting does not do what it says · setting breaks the engine · inconsistent by provider or host · silent dead setup · wrong calculation · screen and data disagree.
- **Trigger:** merchant setting · staff action · customer action · integration or gateway · timer.
- **Impact:** wrong money · billing continues or stops wrongly · wrong record or status · nothing visible.
- **Confidence:** read from code (path traced end to end) · to confirm (traced; a branch or runtime detail unproven) · proven (run on a copy of the old system).
- **Relay:** nothing is relayed until it is verified (JB, 2026-12-05): a finding may prove unwarranted, inaccurate or in need of update as the review goes on. Findings with a money or billing impact carry a paste-ready draft so they can go quickly once verified; others wait for the session with Drew.

## Index

| ID | Title | Type | Trigger | Impact | Confidence | Relay | Found in |
|---|---|---|---|---|---|---|---|
| DEF-001 | Staff "final" lost when that charge declines and recovers | action undone | staff action | billing continues wrongly | read from code | held: verify first | PAR-OFF-010 |
| DEF-002 | Inactive step still bills on renewal | setting does not do what it says | merchant setting | billing continues wrongly | to confirm | held: verify first | PAR-OFF-015 |
| DEF-003 | $0 renewal skip honoured by 43 of 64 gateway libraries | inconsistent by provider or host | integration or gateway | to confirm | to confirm | after confirm | PAR-OFF-013 |
| DEF-004 | Loop start that no longer matches a step divides by zero | setting breaks the engine | merchant setting | billing stops wrongly | to confirm | Drew session | PAR-OFF-008 |
| DEF-005 | "One Time Sale" offer renews if its step is not final | setting does not do what it says | merchant setting | billing continues wrongly | to confirm | Drew session | PAR-OFF-002 |
| DEF-006 | Trial flag has no billing effect | setting does not do what it says | merchant setting | nothing visible (expectation only) | read from code | Drew session | PAR-OFF-014 |
| DEF-007 | "Authorise first renewal" ignored outside step 1; capture takes the wrong step's settings | setting does not do what it says | merchant setting | wrong record or status | to confirm | Drew session | PAR-OFF-016 |
| DEF-008 | Steps after a final step are unreachable, with no warning | silent dead setup | merchant setting | nothing visible | read from code | Drew session | PAR-OFF-005 |
| DEF-009 | Offer-level routing: the route choice is dead, but the offer's hidden route still drives a decline retry to a "child merchant" | screen and data disagree | integration or gateway | to confirm | to confirm | Drew session | doc 14 §2.6, PAR-PAY-002 |
| DEF-010 | Shipping thresholds on renewals use charge-1 discounts | wrong calculation | timer | wrong money | read from code | Drew session | doc 14 §2.6, PAR-OFF-042 |
| DEF-011 | Cart-level flat discount split two different ways by host, and the even split loses the rounding cent | inconsistent by provider or host | merchant setting | wrong money (allocation) | read from code | Drew session | doc 14 §2.7, PAR-OFF-037 |
| DEF-012 | Exports include admin-only columns for every user | screen and data disagree | staff action | wrong record (exposure of internal fields) | read from code | not yet relayed | `security-findings.md` (defects section) |
| DEF-013 | Six screens fail with HTTP 500 on load | screen and data disagree | staff action | nothing saved; flow unusable | proven (live demo screens) | not yet relayed | `inventory/screens-capture.md` |
| DEF-014 | Monthly plans started on the 29th to 31st move to an earlier day for good | wrong calculation | timer | billing day moves | read from code | held: verify first | PAR-OFF-019 |
| DEF-015 | Quarter, year and next/previous-weekday rules count from today, not the charge date | wrong calculation | timer | wrong date | read from code | Drew session | PAR-OFF-020 |
| DEF-016 | Staff date edit moves the billing day on one host only | inconsistent by provider or host | staff action | billing day moves | read from code | Drew session | PAR-OFF-024 |
| DEF-017 | Frequency change allowed at any step; help says last step only | setting does not do what it says | customer action | wrong date | read from code | Drew session | PAR-OFF-025 |
| DEF-018 | A next date in the past is only logged, then charged at the next run | wrong calculation | customer action · staff action · timer | wrong money (early or catch-up charges) | read from code | held: verify first | PAR-OFF-025, 026 |
| DEF-019 | A step length of 0 days is accepted | setting breaks the engine | merchant setting | wrong money (repeat charges) | to confirm | after confirm | PAR-OFF-026 |
| DEF-020 | Delivery-started billing stops for good if no delivery is recorded | silent dead setup | integration or gateway | billing stops wrongly | read from code | Drew session | PAR-OFF-027 |
| DEF-021 | A $0 step bills the variation's or item's price | setting does not do what it says | merchant setting | wrong money | read from code | held: verify first | PAR-OFF-031 |
| DEF-022 | Promotional discount ignores the price floor and the percentage base | wrong calculation | merchant setting | wrong money | read from code | Drew session | PAR-OFF-034 |
| DEF-023 | Staff price edit checks the floor without quantity | wrong calculation | staff action | wrong money | read from code | Drew session | PAR-OFF-035 |
| DEF-024 | Quantity discounts apply only to charges on step 1 | setting does not do what it says | merchant setting | wrong money | read from code; schema to confirm | held: verify first | PAR-OFF-038 |
| DEF-025 | Renewal shipping not multiplied by quantity unless the campaign's recurring flag is on | wrong calculation | merchant setting | wrong money | to confirm | after confirm | PAR-OFF-041 |
| DEF-026 | Staff price edit drops the dunning discount (assignment in place of a comparison) | wrong calculation | staff action | wrong money | read from code | held: verify first | PAR-OFF-045 |
| DEF-027 | "No discounts" on an offer blocks discount codes only | setting does not do what it says | merchant setting | wrong money | read from code | Drew session | PAR-OFF-047 |
| DEF-028 | Pause skips declined retries and moves through steps; a plan can complete while paused | action undone | customer action | wrong money · billing stops wrongly | read from code | held: verify first | PAR-OFF-050 |
| DEF-029 | Paused customers cannot be unpaused once the offer stops allowing pause | setting breaks the engine | merchant setting | billing stops wrongly | read from code | Drew session | PAR-OFF-051 |
| DEF-030 | Swap or quantity change on a waiting retry drops its dunning discount | wrong calculation | customer action | wrong money | read from code | Drew session | PAR-OFF-052, 053 |
| DEF-031 | Quantity change ignores delayed capture, which swaps honour | inconsistent by provider or host | customer action | wrong record or status | to confirm | after confirm | PAR-OFF-053 |
| DEF-032 | Subscriptions expire up to two days early | wrong calculation | timer | billing stops wrongly | read from code | Drew session | PAR-OFF-054 |
| DEF-033 | Expiry switches complete and paused subscriptions to expired | wrong calculation | timer | wrong record or status | read from code | Drew session | PAR-OFF-054 |
| DEF-034 | One unshippable item stops a whole fulfilment group from shipping | wrong calculation | merchant setting | wrong record or status (goods not shipped) | read from code | Drew session | PAR-OFF-060 |
| DEF-035 | Prepaid dates drift when a step's items go to two fulfilment connections | wrong calculation | integration or gateway | wrong date | to confirm | after confirm | PAR-OFF-061 |
| DEF-036 | A partial return cancels with no refund, noted as "already refunded" | screen and data disagree | customer action | wrong record or status | read from code | Drew session | PAR-OFF-067 |
| DEF-037 | "Days before charge" notices are skipped unless the job runs on the exact day | wrong calculation | timer | wrong record or status (notice not sent) | read from code | Drew session | PAR-OFF-070 |
| DEF-038 | Postbacks put personal data in the URL and log it; 1-second timeout, no retry | screen and data disagree | integration or gateway | wrong record or status (data exposure, lost postbacks) | read from code | Drew session | PAR-OFF-072 |
| DEF-039 | Newer subscription events fire on 15 hosts only, and never from batch jobs | inconsistent by provider or host | timer | wrong record or status (events missing) | read from code | Drew session | PAR-OFF-074 |
| DEF-040 | Rewards earned on a charge are not reversed when it is refunded | wrong calculation | staff action | wrong money | to confirm | after confirm | PAR-OFF-075 |
| DEF-041 | Gift card codes are built from the issue time plus six random digits | wrong calculation | timer | wrong money (guessable codes) | read from code | Drew session | PAR-OFF-076 |
| DEF-042 | Upsell lists are not enforced by the API | setting does not do what it says | integration or gateway | wrong money | read from code | Drew session | PAR-OFF-078 |
| DEF-043 | "Giftable" on an offer is not enforced by the API | setting does not do what it says | integration or gateway | wrong record or status | read from code | Drew session | PAR-OFF-077 |
| DEF-044 | A subscription's projected dates, amounts and frequency ignore date rules, quantity, discounts and the next step | screen and data disagree | timer | wrong record or status (wrong figures shown) | read from the field definitions | Drew session | PAR-OFF-084 |
| DEF-045 | Retiring an offer blocks staff from retrying its declined charges and from reactivating its subscriptions | setting does not do what it says | merchant setting | billing stops wrongly | read from code | Drew session | PAR-OFF-083 |
| DEF-046 | A merchant named in the checkout request or fixed on the campaign is not checked for being active | setting does not do what it says | integration or gateway | to confirm | to confirm | Drew session | PAR-PAY-001 |
| DEF-047 | Renewals on an inactive merchant are never charged, never counted and never moved | setting breaks the engine | staff action | billing stops wrongly | read from code | held: verify first | PAR-PAY-004 |
| DEF-048 | Renewals held by a merchant cap or rebill limit slip day after day with only a count in the batch notice | silent dead setup | timer | billing stops wrongly | read from code | held: verify first | PAR-PAY-004 |
| DEF-049 | Merchant processing limit is checked without the amount being charged | wrong calculation | timer | wrong money (limit passed) | read from code | held: verify first | PAR-PAY-001, PAR-PAY-004 |
| DEF-050 | Child merchant retry skips stop codes and hard declines, uses up dunning step 1, and can loop hourly | silent dead setup | integration or gateway | billing continues wrongly | to confirm | Drew session | PAR-PAY-008 |
| DEF-051 | An inactive dunning profile on an offer cancels at the first decline, with no decline notice | setting does not do what it says | merchant setting | billing stops wrongly | read from code | held: verify first | PAR-PAY-009 |
| DEF-052 | Retry amount kept from the declined charge on one host, repriced from the offer step on others | inconsistent by provider or host | timer | wrong money | to confirm | held: verify first | PAR-PAY-010 |

## DEF-001 Staff "final" lost when that charge declines and recovers
- **Old:** staff mark a waiting charge final (`Transaction::doMarkFinal`, `controllers/Transaction.php` 2255), which sets the flag on that charge only. If it declines, the retry is created with the step's final flag (`Sublyticsbilling::_transaction_id` 4033); the line that carried the charge's own flag forward is commented out (4032). A recovered retry is therefore not final, and billing continues to the next step.
- **Impact:** a customer staff agreed to stop billing is charged again after a recovered decline.
- **Rebuild rule:** "end after this charge" is a rule on the subscription, applied to whichever attempt succeeds, and shown on the subscription until it takes effect or is removed.
- **Paste-ready draft (held until verified):** "Found in code review of sublytics 0a3a5a6db, not tested live: if staff mark a scheduled charge final (Transaction::doMarkFinal) and that charge declines, the dunning retry is created from the offer cycle's final flag (Sublyticsbilling::_transaction_id line 4033; the carry-forward at 4032 is commented out). A recovered retry is not final, so the subscription keeps billing past the point staff ended it. Worth checking whether any subscriptions completed by staff were charged again after a retry."

## DEF-002 Inactive step still bills on renewal
- **Old:** the renewal scheduler finds the next step by offer and step number only (`Offer_m::offer_cycle_load_last` 697, called at `schedule_transaction` 5649), without `offer_cycle_active`. Only the signup item list filters inactive steps (`_set_order_offer_items` 2781). *To confirm:* which step signup bills when step 1 is inactive.
- **Impact:** a merchant who switches a step off expecting it to stop being billed sees it billed on renewals.
- **Rebuild rule:** a live offer version cannot be edited; phases are changed by a new version with a stated grandfathering choice.
- **Paste-ready draft (held until verified):** "Found in code review of sublytics 0a3a5a6db, not tested live: renewals pick the next offer cycle with Offer_m::offer_cycle_load_last (called at Sublyticsbilling::schedule_transaction line 5649), which filters by offer and weight but not offer_cycle_active. A cycle set inactive on a live offer appears to still be billed on renewal. Signup filters active cycles (line 2781), so signup and renewal disagree."

## DEF-003 $0 renewal skip honoured by 43 of 64 gateway libraries
- **Old:** renewals totalling 0.00 set `merchant_bypass_zero_auth` (`process` 4418 to 4421); each gateway library decides whether to return success without calling the gateway. 21 of 64 libraries do not read the flag: Agp, Alternative_payments, Cash, Check, Everyware, Flexfactor, Flexpay, Inovio, Link4pay, Maverick, Paypal, Paysafenew, Processing, Qualpay, Seamless, Secondswype, Test, Unipay, Worldnet, Worldpay, Zero. The same flag is a per gateway account setting for first charges (42 of 64 libraries offer it, default off; PAR-OFF-013 corrected 2026-12-05). *To confirm:* what each of the 21 does with a $0 renewal (refuse, zero-auth, or charge nothing).
- **Rebuild rule:** a $0 renewal never makes a payment attempt; a $0 first charge on a new payment method runs a card verification through the payment provider (PAR-OFF-013).

## DEF-004 Loop start that no longer matches a step divides by zero
- **Old:** loop start is checked against the steps only when the offer is saved (`MY_Form_validation::valid_offer_loop_cycles` 1763). If steps are later removed so the start is past the last step, the loop length is 0 and the scheduler takes a remainder by zero (`schedule_transaction` 5657). *To confirm:* production PHP version (8 throws, so no next charge is created; 7 warns) and whether removing a step re-runs the check.
- **Rebuild rule:** an offer version is validated as a whole; a "go to phase" target must exist.

## DEF-005 "One Time Sale" offer renews if its step is not final
- **Old:** the add form makes a one-time sale by setting step 1 final (`controllers/Offer.php` 513). The scheduler never reads `offer_type_id`, so a one-time offer whose step is not final renews while screens and reports call it one-time. *To confirm:* whether the edit form allows it.
- **Rebuild rule:** the offer type is read from the phases, never stored separately.

## DEF-006 Trial flag has no billing effect
- **Old:** `offer_cycle_trial` is read only when a package is returned (`Ship.php` 825 to 855; `config/Options.php` 3780): during a trial a return can cancel the subscription, and after it return rules apply to the first full-price charge. No pricing, scheduling or completion code reads it (PAR-OFF-066).
- **Rebuild rule:** a trial is an ordinary phase; any end-of-trial shipping or return behaviour is a stated rule in those modules.

## DEF-007 "Authorise first renewal" ignored outside step 1; capture takes the wrong step's settings
- **Old:** read only at signup on the signup step (1141, 3444 to 3466, 4208); always authorises step 2's price. The capture is built from the highest step at or below charge 3 but numbered charge 2 (5206 to 5218, 5649), so on offers with three or more steps it carries step 3's settings (final flag, product). *To confirm.*
- **Rebuild rule:** the option works on any phase and the capture uses the phase it authorised.

## DEF-008 Steps after a final step are unreachable, with no warning
- **Old:** billing stops at the first final step reached (`schedule_transaction` 5414); later steps can be configured and saved with no warning.
- **Rebuild rule:** saving a version with unreachable phases warns the merchant.

## DEF-009 Offer-level routing: the route choice is dead, but the offer's hidden route still drives a decline retry to a "child merchant"
- **Old:** `Routing::offer_route_merchants` (`libraries/Routing.php` 62) has no live caller; its call sites are commented out (`Sublyticsbilling.php` 4134; `Routing.php` 448, 464). The offer form's Payment Type, Payment Route and Merchant Account fields are commented out (`Fields.php` from 14650), so no screen sets them. **But** `offers.route_id` is still read on a live path (re-read 2026-12-05, PAR-PAY-002): when a renewal on card type 2 declines, `schedule_transaction` (5478 to 5490) looks up `Route_m::child_merchant_id`, which joins the offer's `route_id` to that route's merchant row and its `child_merchant_id`, and schedules a retry on the child merchant one hour later, before dunning is considered. The route merchant form's Child Merchant field is also commented out (`Fields.php` 36971). If the old data holds values, merchants get a retry no screen shows and no screen can change. If revived, the dead function would also misroute: it passes the card type where the payment method is expected (`Routing.php` 86). *To confirm:* how many offers have `route_id` set and how many route merchants have `child_merchant_id` set (production read, Drew session); which brand card type 2 is.
- **Rebuild rule:** routing can be set per channel, offer or phase, and every setting shown is used; no stored value acts without a screen that shows it. Migration carries an old value only where it takes effect today.

## DEF-010 Shipping thresholds on renewals use charge-1 discounts
- **Old:** `_campaign_shipping` (3393) works out the profile price on the discounted total, calling `calculate_discount(..., 1, ...)` (3415) for every charge, so renewals are judged with first-charge discounts, including the promotional discount that only charge 1 gets. Re-read 2026-12-05 (PAR-OFF-042): read from code.
- **Rebuild rule:** shipping rates are evaluated on the charge's own quote.

## DEF-011 Cart-level flat discount split two different ways by host, and the even split loses the rounding cent
- **Old:** a cart-level flat discount is weighted by line value on four hosts (`hemper`, `local`, `crm`, `everything420`) and split evenly by offer count everywhere else (`format_discounts`, `Sublyticsbilling.php` 7569 to 7572). The even split has no remainder rule: 10.00 over three offers gives 3.33 each and 0.01 of the discount is never given.
- **Rebuild rule:** one allocation rule for every amount spread across lines (largest remainder).

## DEF-012 Exports include admin-only columns for every user
- **Old:** `libraries/config/Export.php` line 100 adds `admin_only` fields to exports with no administrator check (the import path at 620 does check). Re-measured at line 100 on 2026-12-05; `security-findings.md` cites 67.
- **Rebuild rule:** exports, screens and the API share one permission model.

## DEF-013 Six screens fail with HTTP 500 on load
- **Old:** `/alert/add`, `/counter/add`, `/report/add`, `/schedule/add`, `/widget/add`, `/route/view/3` fail before anything is saved (`inventory/screens-capture.md`).
- **Rebuild rule:** every screen action goes through the public API and is covered by an end-to-end test (Vrio's framework).

## DEF-014 Monthly plans started on the 29th to 31st move to an earlier day for good
- **Old:** a "+1 month" rule from 31 January gives 28 February (`helpers/timeframe_helper.php` 127 to 131). The next charge counts from 28 February with day of month 28, because the subscription's billing day is never stored at signup (only after a recovered decline, "schedule from today", or a staff date edit on `hemper`: `Sublyticsbilling.php` 5862, 5867; `controllers/Transaction.php` 2133). From March on, the customer is billed on the 28th. A "day 31 of next month" rule overflows instead: 31 February becomes 3 March (`timeframe_helper.php` 169).
- **Impact:** customers who signed up on the 29th to 31st are billed earlier than their signup day from the first short month on; the "day 31" kind skips into the following month.
- **Rebuild rule:** the anchor day is stored at signup; short months use their last day without moving the anchor.
- **Paste-ready draft (held until verified):** "Found in code review of sublytics 0a3a5a6db, not tested live: on monthly '+1 month' timeframes, a subscription started on the 29th to 31st is pulled back to the last day of February (timeframe_helper.php 127 to 131), and because charge_timeframe_day_of_month is not set at signup, every later charge is counted from that date, so billing stays on the 28th (or 29th or 30th) for good. 'Day 31' rules overflow into the next month (mktime at line 169). Worth checking subscriptions whose signup day differs from their current billing day."

## DEF-015 Quarter, year and next/previous-weekday rules count from today, not the charge date
- **Old:** `quarter_date` (16 to 17), the year rule (175) and the "next or previous weekday" rule (151 to 152) ignore the date passed in and use today. The other weekday kind compares text with a day number (145).
- **Rebuild rule:** the date-rule component always works from the date it is given.

## DEF-016 Staff date edit moves the billing day on one host only
- **Old:** `controllers/Transaction.php` 2131 to 2134 rewrites the subscription's billing day when staff edit a scheduled date, only on `hemper` ("might wanna add a checkbox for this?").
- **Rebuild rule:** staff choose "move this charge" or "move the billing day".

## DEF-017 Frequency change allowed at any step; help says last step only
- **Old:** the last-step check is commented out (`MY_Form_validation.php` 3855 to 3862); the field help says "only available if the order offer is in the last cycle" (`Fields.php` 16505, 17658). Once changed, the frequency replaces every later step's timing (`Sublyticsbilling.php` 5581 to 5583).
- **Rebuild rule:** phases where frequency changes are allowed are a stated policy; the customer frequency lasts to the end of the current phase unless set to persist.

## DEF-018 A next date in the past is only logged, then charged at the next run
- **Old:** when a next date is on or before today, the scheduler logs to Rollbar and keeps it (`Sublyticsbilling.php` 5600 to 5606); the billing job charges everything due at or before now (`Transaction_m::get_scheduled` 574 to 580). Ways in: a frequency change that moves the waiting charge to last success + new frequency (`change_order_offer_frequency` 9904 onward); late runs; "current month" date rules.
- **Impact:** customers charged earlier than expected (for example monthly to weekly, 25 days after the last charge, charges at once), or a chain of catch-up charges.
- **Rebuild rule:** a next date is never in the past; missed periods follow a stated catch-up rule.
- **Paste-ready draft (held until verified):** "Found in code review of sublytics 0a3a5a6db, not tested live: when schedule_transaction or change_order_offer_frequency produces a date on or before today, it is logged to Rollbar ('Invalid Schedule Date', Sublyticsbilling.php 5600 to 5606) and saved anyway; get_scheduled picks up everything due at or before now, so the customer is charged at the next run. Example: a monthly customer changes to weekly 25 days after their last charge; the waiting charge moves to 18 days ago and is charged immediately. The Rollbar log would show how often this happens."

## DEF-019 A step length of 0 days is accepted
- **Old:** no rule on `offer_cycle_length` (`Fields.php` 18820). A 0-day step schedules the next charge for the same day, which only logs (DEF-018), so it can charge again at every run. *To confirm* whether any other check blocks 0, and how often the job runs.
- **Rebuild rule:** phase length is at least one day.

## DEF-020 Delivery-started billing stops for good if no delivery is recorded
- **Old:** the next charge is created with no date (`Sublyticsbilling.php` 5590) and the billing job skips undated charges (`Transaction_m.php` 577). Only a recorded delivery gives it a date (`Ship.php` 1166 to 1175). A lost parcel or a carrier with no delivery tracking ends billing with no alert.
- **Rebuild rule:** a schedule waiting on an event has a timeout with a stated fallback.

## DEF-021 A $0 step bills the variation's or item's price
- **Old:** when the customer chose an item variation and the step has no price for that variation, the step price is replaced by the variation's price, or the item's, only if the step price is empty **or zero** (`models/Offer_m.php` 398). A step deliberately priced 0.00 (a free trial step, a free box) therefore bills the variation's or item's price. It applies at signup and on renewals (`Sublyticsbilling.php` 5649 passes the subscription to the step lookup).
- **Impact:** customers charged for a step the merchant set as free.
- **Rebuild rule:** "not set" is never zero (repository rule 3); a price of zero is a price.
- **Paste-ready draft (held until verified):** "Found in code review of sublytics 0a3a5a6db, not tested live: Offer_m::update_offer_cycle_price (line 398) falls back to the item variation's price, then the item's price, when the offer cycle price is falsy. A cycle priced 0.00 counts as falsy, so on offers whose item has variations, a free cycle with no cycle-variation price set bills the variation or item price, at signup and on renewals. Worth checking offers with a 0.00 cycle on an item with variations."

## DEF-022 Promotional discount ignores the price floor and the percentage base
- **Old:** the promotional amount is taken whole without checking the floor (`format_discounts` 7485 to 7493) and never lowers the base that later percentages use; the final check only stops discounts exceeding the whole line (7612).
- **Rebuild rule:** the floor applies to all discounts together; every discount's base is stated.

## DEF-023 Staff price edit checks the floor without quantity
- **Old:** `controllers/Transaction.php` 2032 compares the edited price (for all units) with the per-unit floor.
- **Rebuild rule:** one floor rule for every price, including staff overrides.

## DEF-024 Quantity discounts apply only to charges on step 1
- **Old:** `check_offer_quantity_discount` filters on the charge's step and on step number 1 (`Sublyticsbilling.php` 5914); the quantity discount table has no step number of its own (`migrations/20191209120000_vrio_150.php`), so the filter is the offer step's number. A quantity discount set on step 2 or later never applies.
- **Impact:** customers on multi-step offers lose the quantity discount the merchant configured from step 2 on.
- **Rebuild rule:** discount rules are scoped to phases explicitly.
- **Paste-ready draft (held until verified):** "Found in code review of sublytics 0a3a5a6db, not tested live: check_offer_quantity_discount (Sublyticsbilling.php line 5914) loads quantity discount cycles with 'offer_cycle_weight' => 1 alongside the current offer_cycle_id, and quantity_discounts_cycle has no offer_cycle_weight column, so the condition is on offers_cycle. Quantity discounts therefore apply only when the charge is on cycle 1; a quantity discount profile on cycle 2 or later is never applied."

## DEF-025 Renewal shipping not multiplied by quantity unless the campaign's recurring flag is on
- **Old:** signup shipping is step shipping times quantity (`Sublyticsbilling.php` 2544). On renewals the multiplication happens only inside `_campaign_shipping`, which returns early when the campaign's recurring shipping flag is off (3405 to 3407) or the product type is reward, gift card or other (3396). *To confirm* on a running copy.
- **Rebuild rule:** shipping rates are one table of rules applied the same way to every charge.

## DEF-026 Staff price edit drops the dunning discount (assignment in place of a comparison)
- **Old:** `controllers/Transaction.php` 2038 passes `['success' => $transaction->transaction_attempt = 1]` to `calculate_discount`: an assignment, so the charge is treated as a success and the dunning discount (given only after a failure, `Sublyticsbilling.php` 7300) is dropped when staff edit a retry's price.
- **Impact:** a customer offered a recovery discount loses it if staff touch the price.
- **Rebuild rule:** a staff override records which discounts it keeps.
- **Paste-ready draft (held until verified):** "Found in code review of sublytics 0a3a5a6db, not tested live: Transaction::editTransaction (controllers/Transaction.php line 2038) calls calculate_discount with ['success' => $transaction->transaction_attempt = 1], which assigns 1 rather than comparing, so the result is always treated as a success and any dunning cycle discount on the retry being edited is dropped."

## DEF-027 "No discounts" on an offer blocks discount codes only
- **Old:** `offer_discount_exclude` is checked only when a discount code is validated (`Sublyticsbilling::valid_discount_code` 5952 to 5956). Order, quantity, promotional and dunning discounts still apply; the field help says "no discount can be applied on this offer" (`Fields.php` 17607).
- **Rebuild rule:** an exclusion names the discount sources it covers, and every one of them honours it.

## DEF-028 Pause skips declined retries and moves through steps; a plan can complete while paused
- **Old:** the `pause` batch job skips every renewal of a paused subscription that comes due (`controllers/Batch.php` 278 to 343) through `Sublyticsbilling::skip`, which passes a success to the scheduler, without checking whether the step is skippable. The query (`Transaction_m::get_scheduled_pause` 721 to 735) does not exclude retries, so a declined renewal's retry is skipped as a success: the decline is forgiven. Each skip uses up a step, so the customer moves through the plan's prices while paused, and a final step skipped while paused completes the subscription.
- **Impact:** merchants lose the declined amount on any subscription paused during dunning; customers come back on a later price step, or to a completed plan.
- **Rebuild rule:** pause does not consume phase charges unless the merchant's skip rule says so; an unpaid charge stays owed through a pause.
- **Paste-ready draft (held until verified):** "Found in code review of sublytics 0a3a5a6db, not tested live: Batch::pause skips every due renewal of a paused order offer through Sublyticsbilling::skip, which calls schedule_transaction with a success. get_scheduled_pause (Transaction_m line 721) does not filter by transaction_attempt, so a dunning retry that comes due while the customer is paused is skipped as a success and the decline is never collected. Skips also count as completed cycles, so paused subscriptions advance through cycles and complete if they reach a final cycle."

## DEF-029 Paused customers cannot be unpaused once the offer stops allowing pause
- **Old:** unpause requires the offer's "allow pause" setting (`MY_Form_validation` 4011). If the merchant turns it off, subscriptions already paused cannot be resumed through the unpause action, by staff or the customer.
- **Rebuild rule:** the offer's policy decides who may pause, never whether a paused subscription may resume.

## DEF-030 Swap or quantity change on a waiting retry drops its dunning discount
- **Old:** `swap_order_offer`, `swap_order_offer_item` and `change_order_offer_quantity` work out discounts with `['success' => true]` (`Sublyticsbilling.php` 9601 to 9670, 9850 to 9900), so a waiting retry rebuilt by the change loses the dunning discount it carried.
- **Rebuild rule:** a subscription change reprices the waiting charge through the same quote and keeps every discount that still applies.

## DEF-031 Quantity change ignores delayed capture, which swaps honour
- **Old:** swaps create an authorisation when the merchant captures renewals later (`Sublyticsbilling.php` 9557, 9644); a quantity change always creates a sale (9882). *To confirm* with a merchant using delayed capture.
- **Rebuild rule:** every rebuilt charge follows the merchant's capture setting.

## DEF-032 Subscriptions expire up to two days early
- **Old:** `Order_offer_m::get_scheduled_expired` (550) selects subscriptions whose expiry date is before the day after tomorrow.
- **Rebuild rule:** expiry happens on the stated date, in the merchant's time zone.

## DEF-033 Expiry switches complete and paused subscriptions to expired
- **Old:** the same query leaves out only cancelled and already expired subscriptions (552 to 553), so complete and paused ones are switched to expired, with the expiry notice and postback (`expire_order_offer` 9445 to 9490).
- **Rebuild rule:** expiry applies to the states the merchant's policy names; a completed plan stays complete.

## DEF-034 One unshippable item stops a whole fulfilment group from shipping
- **Old:** on Vrio, `get_cycle_connection_items` (`Sublyticsbilling.php` 8018 to 8026) removes the whole group of items for a fulfilment connection when any item in it is not shippable, so a product bundling a shippable item with a digital one ships nothing from that group.
- **Rebuild rule:** shipping is decided per item; non-shippable items are left out of the shipment, not the rest of it.

## DEF-035 Prepaid dates drift when a step's items go to two fulfilment connections
- **Old:** in `schedule` (`Sublyticsbilling.php` 8134 to 8160) the next shipment date is advanced inside the loop over fulfilment-connection groups, so with two groups each later shipment of the second group is pushed one extra interval. *To confirm* on a running copy.
- **Rebuild rule:** shipment dates are worked out per shipment, independent of how items are split across warehouses.

## DEF-036 A partial return cancels with no refund, noted as "already refunded"
- **Old:** `Ship::process_return` refunds only full returns (875); otherwise it cancels the subscription with the note "already refunded bypassing return profile refund policy" (888 to 893), even when nothing was refunded.
- **Rebuild rule:** the return policy states the partial-return rule; notes record what actually happened.

## DEF-037 "Days before charge" notices are skipped unless the job runs on the exact day
- **Old:** `Responder_m::get_scheduled` (453 onward) selects charges whose date is exactly `responder_trigger_days` away today. A missed run, or a charge created or moved inside the window (a short frequency, a recovered decline, a frequency change), means the notice is never sent.
- **Impact:** customers miss a renewal notice the merchant configured, possibly one the merchant relies on to meet renewal-notice obligations.
- **Rebuild rule:** a "before charge" notice is sent on the first run on or after its time, until the charge runs.

## DEF-038 Postbacks put personal data in the URL and log it; 1-second timeout, no retry
- **Old:** `transaction_postback` and `order_offer_postback` (`Sublyticsbilling.php` 13553, 13606) place the customer's name, addresses, phone, email and card last four into the URL; `postback_request` (13475 to 13494) logs the full URL and sends it with a 1-second timeout and no retry. *During sorting, consider whether this belongs in `security-findings.md` (personal data in URLs and logs).*
- **Rebuild rule:** webhooks carry data in a signed body, are retried, and personal data is never logged.

## DEF-039 Newer subscription events fire on 15 hosts only, and never from batch jobs
- **Old:** `Order_m::detect_order_offer_events` (2458 onward) runs only when `NEW_EVENTS` is on (`config/constants.php` 124): 15 named hosts, and only when the request has a host name, which batch jobs lack. Expiry, the pause job and dunning cancels therefore never produce the newer events. "Complete" is not mapped anywhere.
- **Rebuild rule:** one versioned event per change, for every merchant and entry point.

## DEF-040 Rewards earned on a charge are not reversed when it is refunded
- **Old:** rewards are added on success (`Sublyticsbilling.php` 5256 to 5270; `calculate_rewards` 6203 onward); the only balance "decrease" entries found are for spending balance, not refunds. *To confirm* that no refund path reverses them.
- **Rebuild rule:** the reward rule states what a refund does to a reward earned on the refunded charge.

## DEF-041 Gift card codes are built from the issue time plus six random digits
- **Old:** `Sublyticsbilling.php` 5301 builds the code as `rand(100,999)` + Unix time + `rand(100,999)`. Anyone who knows roughly when a card was issued has about a million guesses per second of issue time. *During sorting, consider whether this belongs in `security-findings.md`.*
- **Rebuild rule:** gift card codes come from a cryptographically secure generator with enough length to make guessing impractical, and redemption attempts are rate-limited.

## DEF-042 Upsell lists are not enforced by the API
- **Old:** the check that an upsell is on its parent's lists or profiles is commented out (`Sublyticsbilling.php` 3301 to 3316); any offer is accepted as an upsell when the parent is on the order. Upsell prices and discounts then apply as for any upsell.
- **Rebuild rule:** the requirements state whether upsell lists are enforced; if they are, the API enforces them.

## DEF-043 "Giftable" on an offer is not enforced by the API
- **Old:** `offer_giftable` only controls the storefront's gift options (`CartUtil.php` 361; `controllers/Util.php` 469); `_order_offers` accepts gift details on any offer (2611 to 2621).
- **Rebuild rule:** every policy shown on an offer is enforced by the API.

## DEF-044 A subscription's projected dates, amounts and frequency ignore date rules, quantity, discounts and the next step
- **Old:** the subscription record's `next_recurring_plus_date` is the next date plus the current step's length in days; `recurring_amount` and `next_recurring_plus_amount` are step price plus step shipping; `offer_cycle` reads "Every N days" from the step length (field definitions, `Fields.php`, function `order_offer`). For a step timed by a date rule, with quantity above 1, a discount, a variation price or a next step at another price, the figures are wrong; "Every 0 days" is shown for date-rule steps.
- **Rebuild rule:** every projection shown comes from the same calculation as the charge (the 12-month preview).

## DEF-045 Retiring an offer blocks staff from retrying its declined charges and from reactivating its subscriptions
- **Old:** with `offer_active` off, renewals continue (the scheduler never checks it), but reactivation (`MY_Form_validation` 3687), swaps (3720, 3757, 4406), staff retries of a declined charge (5302) and discount codes (`Sublyticsbilling::valid_discount_code` 5947) are refused.
- **Rebuild rule:** retiring an offer version stops new signups and swaps to it; it never blocks servicing existing subscriptions.

## DEF-046 A merchant named in the checkout request or fixed on the campaign is not checked for being active
- **Old:** `Routing::campaign_route_merchants` takes a posted `merchant_id` (175 to 206) or the campaign's fixed merchant (payment type 2, 209 to 242) and checks only card type (posted: only when a stored card is used), payment method (campaign only), BIN block and processing limit. `Merchant_m::merchant_id` does not filter `merchant_active`. The route pipeline and the renewal scheduler both refuse inactive merchants. *To confirm:* whether the gateway call then fails or succeeds on a merchant switched off, and what a posted ID that does not exist does (`check_bin_block` receives false).
- **Rebuild rule:** every path that chooses a merchant applies the same eligibility checks, including active, and records the decision.

## DEF-047 Renewals on an inactive merchant are never charged, never counted and never moved
- **Old:** the renewal batch selects due charges only where `merchant_active` = 1 (`Transaction_m::get_scheduled` 589). A renewal scheduled on a merchant later switched off is not selected, so it is not in the batch notice's "bypassed" count either; it stays scheduled with a past date. Nothing re-routes it; the scheduler's inactive guard (5741) only acts when the next charge is created. The only remedy is staff moving charges with bulk "Change merchant" (`Bulk_update::change_merchant` 1265, card charges only).
- **Impact:** switching a merchant off stops every subscription billed on it, silently, until staff notice. It is also switched off automatically, by a single kill response code on any charge (PAR-PAY-011), so one decline can strand every renewal on that merchant.
- **Rebuild rule:** a charge that no merchant can take is held with a reason shown on the subscription, staff are alerted, and the routing policy states whether it moves to another merchant (PAR-PAY-004).
- **Paste-ready draft (held until verified):** "Found in code review of sublytics 0a3a5a6db, not tested live: Transaction_m::get_scheduled (line 589) selects due renewals only where merchant_active = 1. Renewals already scheduled on a merchant that is later set inactive are never selected, are not included in the batch's bypassed count, and are not re-routed; they appear to sit with a past date until staff move them with Bulk update > Change merchant."

## DEF-048 Renewals held by a merchant cap or rebill limit slip day after day with only a count in the batch notice
- **Old:** for an active merchant, `MY_Form_validation::transaction_can_process` (4683 onward) refuses a due renewal when the merchant's month-to-date processing limit is passed, its daily rebill limit is met, or a rebill BIN profile blocks the card. The batch skips it and retries at every run (`Batch.php` 213 to 245); the notice says only "Processed N transactions. Bypassed M". The charge is not re-routed, the subscription shows nothing, and the charge date slips until the window resets (next day, or next month for the processing limit). A BIN block never resets, so that renewal never charges.
- **Impact:** customers are billed late or never, with no record on the subscription of why.
- **Rebuild rule:** as DEF-047: held with a reason, visible, alerted, and the policy states hold or move.
- **Paste-ready draft (held until verified):** "Found in code review of sublytics 0a3a5a6db, not tested live: MY_Form_validation::transaction_can_process (from line 4683) skips a due renewal when the merchant's processing limit is passed, its daily rebill limit is met, or a rebill BIN profile matches. Batch.php (213 to 245) retries it each run and reports only a bypassed count. The charge is not re-routed and the subscription shows no reason; a rebill BIN block appears to hold the renewal indefinitely."

## DEF-049 Merchant processing limit is checked without the amount being charged
- **Old:** checkout (`Routing::check_merchant_limit` 106 to 113) refuses only when month-to-date revenue is already above the limit; the renewal check (`transaction_can_process` 4731) has the charge amount commented out of the same comparison. A merchant just under its limit takes the next charge whatever its size. *To confirm:* how often `merchant_mtd_revenue` is refreshed (a cached figure lets more charges through).
- **Rebuild rule:** caps are counters with a reservation taken for the amount before the attempt (doc 02 §4.6).
- **Paste-ready draft (held until verified):** "Found in code review of sublytics 0a3a5a6db, not tested live: the merchant processing limit is compared with month-to-date revenue only (Routing::check_merchant_limit line 108; MY_Form_validation::transaction_can_process, where the transaction total is commented out of the comparison). A charge that takes the merchant over its limit is still sent."

## DEF-050 Child merchant retry skips stop codes and hard declines, uses up dunning step 1, and can loop hourly
- **Old:** a declined card type 2 renewal whose offer route names a child merchant is retried on it one hour later (`schedule_transaction` 5478 to 5490), before stop codes and hard declines are checked (5536). The retry is attempt 2 (`_transaction_id` 4031); if it declines and the child has no child, dunning resumes at step 2. If the child's route row names a child, the pair retry each other hourly with no limit. Both settings are hidden from the screens (DEF-009). *To confirm:* production use and the loop on a running copy.
- **Rebuild rule:** every retry is a stated step of the collection policy, under its stop rules and attempt count.

## DEF-051 An inactive dunning profile on an offer cancels at the first decline, with no decline notice
- **Old:** with the offer's `dunning_id` set but the profile inactive, the step lookup filters `dunning_active` = 1 (`schedule_transaction` 5520), finds nothing and cancels with "all dunning attempts failed". The offer's decline notice is sent only on the "no profile" path (5497 to 5509). A merchant who pauses a profile expecting no retries gets cancellations with a misleading reason and no notice.
- **Rebuild rule:** a collection policy referenced by a live offer cannot be switched off; changing it is a new version; every cancel records its real reason and runs the same notices.
- **Paste-ready draft (held until verified):** "Found in code review of sublytics 0a3a5a6db, not tested live: if an offer's dunning profile is set inactive, Sublyticsbilling::schedule_transaction (around line 5520) finds no active dunning cycle on the first renewal decline and cancels the subscription with 'all dunning attempts failed'. The offer's decline responder is only sent when no dunning profile is set at all (around 5497 to 5509), so these customers are cancelled without the decline notice."

## DEF-052 Retry amount kept from the declined charge on one host, repriced from the offer step on others
- **Old:** `schedule_transaction` keeps the declined charge's price for a retry only when `check_subdomain(['admin'])` (5639 to 5642); other hosts take `offer_cycle_price` again. *To confirm:* whether and when the two differ on other hosts (customer-specific price, offer edited since, quantity).
- **Rebuild rule:** no behaviour depends on the host; a retry collects what the invoice owes.
- **Paste-ready draft (held until verified):** "Found in code review of sublytics 0a3a5a6db, not tested live: Sublyticsbilling::schedule_transaction keeps the declined transaction's price for dunning retries only on the 'admin' subdomain (check_subdomain, around line 5640). Other hosts appear to re-read the offer cycle price, which may differ from what was declined."
