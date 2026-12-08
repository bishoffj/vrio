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
| DEF-001 | Staff "final" lost when that charge declines and recovers | action undone | staff action | billing continues wrongly | confirmed on a running copy (2026-12-07) | relayed 2026-12-07 with the question why 431d59034 was reverted | PAR-OFF-010 |
| DEF-002 | Inactive step still bills on renewal | setting does not do what it says | merchant setting | billing continues wrongly | confirmed on a running copy (2026-12-07) | verified; ready to relay | PAR-OFF-015 |
| DEF-003 | $0 renewal skip honoured by 43 of 64 gateway libraries | inconsistent by provider or host | integration or gateway | to confirm | to confirm | after confirm | PAR-OFF-013 |
| DEF-004 | Loop start that no longer matches a step crashes the renewal run: that subscription stops after being charged, later customers in the run are not billed, and the stuck lock blocks later runs | setting breaks the engine | merchant setting | billing stops wrongly | confirmed on a running copy (2026-12-07) | relayed 2026-12-07 (critical) | PAR-OFF-008 |
| DEF-005 | "One Time Sale" offer renews if its step is not final | setting does not do what it says | integration or gateway | billing continues wrongly | read from code; not reachable from the screens (2026-12-07) | low: imports only | PAR-OFF-002 |
| DEF-006 | Trial flag has no billing effect | setting does not do what it says | merchant setting | nothing visible (expectation only) | read from code | Drew session | PAR-OFF-014 |
| DEF-007 | "Authorise first renewal" ignored outside step 1; capture takes the wrong step's settings | setting does not do what it says | merchant setting | wrong record or status | confirmed on a running copy (2026-12-07) | verified; ready to relay | PAR-OFF-016 |
| DEF-008 | Steps after a final step are unreachable, with no warning | silent dead setup | merchant setting | nothing visible | read from code | Drew session | PAR-OFF-005 |
| DEF-009 | Offer-level routing: the route choice is dead, but the offer's hidden route still drives a decline retry to a "child merchant" | screen and data disagree | integration or gateway | to confirm | to confirm | Drew session | doc 14 §2.6, PAR-PAY-002 |
| DEF-010 | Shipping thresholds on renewals use charge-1 discounts | wrong calculation | timer | wrong money | confirmed on a running copy (2026-12-07) | verified; ready to relay | doc 14 §2.6, PAR-OFF-042 |
| DEF-011 | Cart-level flat discount split two different ways by host, and the even split loses the rounding cent | inconsistent by provider or host | merchant setting | wrong money (allocation) | read from code | Drew session | doc 14 §2.7, PAR-OFF-037 |
| DEF-012 | Exports include admin-only columns for every user | screen and data disagree | staff action | wrong record (exposure of internal fields) | read from code | not yet relayed | `security-findings.md` (defects section) |
| DEF-013 | Six screens fail with HTTP 500 on load | screen and data disagree | staff action | nothing saved; flow unusable | proven (live demo screens) | not yet relayed | `inventory/screens-capture.md` |
| DEF-014 | Monthly plans started on the 29th to 31st move to an earlier day for good | wrong calculation | timer | billing day moves | confirmed on a running copy (2026-12-07) | verified; ready to relay | PAR-OFF-019 |
| DEF-015 | Quarter, year and next/previous-weekday rules count from today, not the charge date | wrong calculation | timer | wrong date | confirmed on a running copy (2026-12-07) | verified; ready to relay | PAR-OFF-020 |
| DEF-016 | Staff date edit moves the billing day on one host only | inconsistent by provider or host | staff action | billing day moves | read from code | Drew session | PAR-OFF-024 |
| DEF-017 | Frequency change allowed at any step; help says last step only | setting does not do what it says | customer action | wrong date | read from code | Drew session | PAR-OFF-025 |
| DEF-018 | A next date in the past is only logged, then charged at the next run | wrong calculation | customer action · staff action · timer | wrong money (early or catch-up charges) | read from code | held: verify first | PAR-OFF-025, 026 |
| DEF-019 | A step length of 0 days is accepted | setting breaks the engine | merchant setting | wrong money (repeat charges) | to confirm | after confirm | PAR-OFF-026 |
| DEF-020 | Delivery-started billing stops for good if no delivery is recorded | silent dead setup | integration or gateway | billing stops wrongly | confirmed on a running copy (2026-12-07) | verified; ready to relay | PAR-OFF-027 |
| DEF-021 | A $0 step bills the variation's or item's price | setting does not do what it says | merchant setting | wrong money | confirmed on a running copy (2026-12-07) | verified; ready to relay | PAR-OFF-031 |
| DEF-022 | Promotional discount ignores the price floor and the percentage base | wrong calculation | merchant setting | wrong money | confirmed on a running copy (2026-12-07) | verified; ready to relay | PAR-OFF-034 |
| DEF-023 | Staff price edit checks the floor without quantity | wrong calculation | staff action | wrong money | confirmed on a running copy (2026-12-07) | verified; ready to relay | PAR-OFF-035 |
| DEF-024 | Quantity discounts apply only to charges on step 1 | setting does not do what it says | merchant setting | wrong money | confirmed on a running copy (2026-12-07) | verified; ready to relay | PAR-OFF-038 |
| DEF-025 | Renewal shipping not multiplied by quantity unless the campaign's recurring flag is on | wrong calculation | merchant setting | wrong money | confirmed on a running copy (2026-12-07) | verified; ready to relay | PAR-OFF-041 |
| DEF-026 | Staff price edit, or an order discount or shipping profile change, drops the dunning discount (assignment in place of a comparison) | wrong calculation | staff action | wrong money | read from code | held: verify first | PAR-OFF-045, PAR-ORD-015 |
| DEF-027 | "No discounts" on an offer blocks discount codes only | setting does not do what it says | merchant setting | wrong money | confirmed on a running copy (2026-12-07) | verified; ready to relay | PAR-OFF-047 |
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
| DEF-040 | Rewards earned on a charge are not reversed when it is refunded | wrong calculation | staff action | wrong money | confirmed on a running copy (2026-12-07) | verified; ready to relay | PAR-OFF-075 |
| DEF-041 | Gift card codes are built from the issue time plus six random digits | wrong calculation | timer | wrong money (guessable codes) | read from code | Drew session | PAR-OFF-076 |
| DEF-042 | Upsell lists are not enforced by the API | setting does not do what it says | integration or gateway | wrong money | read from code | Drew session | PAR-OFF-078 |
| DEF-043 | "Giftable" on an offer is not enforced by the API | setting does not do what it says | integration or gateway | wrong record or status | confirmed on a running copy (2026-12-07) | verified; ready to relay | PAR-OFF-077 |
| DEF-044 | A subscription's projected dates, amounts and frequency ignore date rules, quantity, discounts and the next step | screen and data disagree | timer | wrong record or status (wrong figures shown) | read from the field definitions | Drew session | PAR-OFF-084 |
| DEF-045 | Retiring an offer blocks staff from retrying its declined charges and from reactivating its subscriptions | setting does not do what it says | merchant setting | billing stops wrongly | read from code | Drew session | PAR-OFF-083 |
| DEF-046 | A merchant named in the checkout request or fixed on the campaign is not checked for being active | setting does not do what it says | integration or gateway | to confirm | to confirm | Drew session | PAR-PAY-001 |
| DEF-047 | Renewals on an inactive merchant are never charged, never counted and never moved | setting breaks the engine | staff action | billing stops wrongly | read from code | held: verify first | PAR-PAY-004 |
| DEF-048 | Renewals held by a merchant cap or rebill limit slip day after day with only a count in the batch notice | silent dead setup | timer | billing stops wrongly | read from code | held: verify first | PAR-PAY-004 |
| DEF-049 | Merchant processing limit is checked without the amount being charged | wrong calculation | timer | wrong money (limit passed) | read from code | held: verify first | PAR-PAY-001, PAR-PAY-004 |
| DEF-050 | Child merchant retry skips stop codes and hard declines, uses up dunning step 1, and can loop hourly | silent dead setup | integration or gateway | billing continues wrongly | confirmed on a running copy (2026-12-08); production use to confirm | verified; ready to relay | PAR-PAY-008 |
| DEF-051 | An inactive dunning profile on an offer cancels at the first decline, with no decline notice | setting does not do what it says | merchant setting | billing stops wrongly | read from code | held: verify first | PAR-PAY-009 |
| DEF-052 | Retry amount kept from the declined charge on one host, repriced from the offer step on others | inconsistent by provider or host | timer | wrong money | confirmed on a running copy (2026-12-07) | verified; ready to relay | PAR-PAY-010 |
| DEF-053 | Order caps enforced differently by host: a stored count on some, no re-check after group fallback on most | inconsistent by provider or host | merchant setting | wrong record or status (cap passed) | read from code | Drew session | PAR-PAY-019 |
| DEF-054 | Volume routing with a merchant that has no processing limit set | setting breaks the engine | merchant setting | billing continues or stops wrongly | confirmed on a running copy (2026-12-08) | verified; ready to relay | PAR-PAY-023 |
| DEF-055 | Timeframe goal routing divides by zero when a merchant's goal is 0 | setting breaks the engine | merchant setting | to confirm | to confirm | Drew session | PAR-PAY-023 |
| DEF-056 | A gateway error is saved as a decline, and most libraries send no stable idempotency key | setting breaks the engine | integration or gateway | wrong money (possible double charge); billing stops wrongly | to confirm | held: verify first | PAR-PAY-025 |
| DEF-057 | Tax depends on which merchant account routing picks | wrong calculation | merchant setting | wrong money | confirmed on a running copy (2026-12-07) | verified; ready to relay | PAR-PAY-038 |
| DEF-058 | Sales, renewal and capture rules written into the code for named tenants | inconsistent by provider or host | merchant setting | wrong record or status | read from code | Drew session | PAR-PAY-046, PAR-PAY-050, PAR-CAT-023 |
| DEF-059 | Staff retry of a declined subscription charge skips every pre-charge check and takes any merchant ID | action undone | staff action | wrong money | confirmed on a running copy (2026-12-08) | verified; ready to relay | PAR-PAY-051 |
| DEF-060 | Refund parts (price, discount, shipping, tax) rounded separately can differ from the refund | wrong calculation | staff action | wrong record or status | read from code | Drew session | PAR-PAY-048 |
| DEF-061 | Charge responses hide gateway details from unpermitted API users only on four hosts | inconsistent by provider or host | integration or gateway | wrong record (exposure of gateway details) | read from code | Drew session | PAR-ORD-012 |
| DEF-062 | Archiving a subscription stops its renewals; unarchiving charges the missed one at once | setting does not do what it says | staff action | billing stops wrongly | read from code | Drew session | PAR-ORD-034 |
| DEF-063 | Gift cards and store credit can be edited or deleted after use, changing balances with no history | action undone | staff action | wrong money | confirmed on a running copy (2026-12-08) | verified; ready to relay | PAR-ORD-054, PAR-ORD-057 |
| DEF-064 | "Restrict quantities to the tiers" on a quantity discount is enforced only by the hosted cart | setting does not do what it says | integration or gateway | wrong money | read from code | Drew session | PAR-CAT-017 |
| DEF-065 | An order below the lowest shipping tier ships free | setting does not do what it says | merchant setting | wrong money | confirmed on a running copy (2026-12-07) | verified; ready to relay | PAR-CAT-023 |
| DEF-066 | Abandoned-checkout emails and texts go to customers who did not opt in to marketing | setting does not do what it says | timer | nothing visible (consent risk) | read from code; to confirm (provider suppression) | held: verify first | PAR-NOT-005 |
| DEF-067 | Deleting a shipment item "with refund" refunds the whole charge, and deletes the item even when the refund fails | action undone | staff action | wrong money | confirmed on a running copy (2026-12-08) | verified; ready to relay | PAR-FUL-012 |
| DEF-068 | Business transit days subtract Sundays only and a fixed list of 2021 holidays | wrong calculation | timer | wrong record or status | read from code | held: verify first | PAR-FUL-006 |
| DEF-069 | Deleting a customer leaves their subscriptions renewing with no customer record | setting breaks the engine | staff action | billing continues or stops wrongly | read from code | held: verify first | PAR-CUS-005 |
| DEF-070 | An order placed with an existing customer's email overwrites their profile, opt-in and attribution, with no sign-in | action undone | customer action | wrong record or status | read from code | held: verify first | PAR-CUS-001 |
| DEF-071 | Bulk delete of orders removes the order rows and leaves their subscriptions and charges behind | setting breaks the engine | staff action | billing continues or stops wrongly | read from code; to confirm (what renewals of the orphaned subscriptions do) | held: verify first | PAR-ORD-058 |
| DEF-072 | "Always Store Discount" also lets discount codes work on offers and items they are not set for | setting does not do what it says | merchant setting | wrong money | confirmed on a running copy (2026-12-08) | verified; ready to relay | PAR-TEN-002 |
| DEF-073 | Two tenant settings are read by nothing ("Campaign Tracking Pixel Percentage", "Status") | silent dead setup | merchant setting | nothing visible | read from code | held: verify first | PAR-TEN-007 |
| DEF-074 | A batch job that stops part way leaves its lock set, and the job (renewals included) does not run again until staff clear it | setting breaks the engine | timer | billing continues or stops wrongly | read from code; to confirm (operations runbook) | held: verify first | PAR-TEN-008 |
| DEF-075 | The inactive-card clean-up job reports cards deleted but deletes nothing | setting does not do what it says | timer | nothing visible (card data kept longer than stated) | read from code | held: verify first | cross-checks (batch jobs) |
| DEF-076 | Deleting an item removes it outright, while offer steps, subscriptions and charges still use it | setting breaks the engine | staff action | wrong record or status | read from code; to confirm (what renewals and shipments then carry) | held: verify first | PAR-CAT-030 |
| DEF-077 | Retiring an offer does not stop new signups through the API | setting does not do what it says | merchant setting | wrong record or status | confirmed on a running copy (2026-12-07) | verified; ready to relay | PAR-OFF-083 |
| DEF-078 | Staff item swap on a waiting charge prices one unit, ignoring quantity | wrong calculation | staff action | wrong money | confirmed on a running copy (2026-12-07) | verified; ready to relay | pricing inputs N2 |
| DEF-079 | Charges do not record their order-discount amount | wrong record or status | merchant setting | wrong record or status | confirmed on a running copy (2026-12-07) | verified; ready to relay | PAR-OFF-040 |
| DEF-080 | Offer-level shipping-only codes do nothing on shipping-profile charges | setting does not do what it says | customer action | wrong money | confirmed on a running copy (2026-12-07) | verified; ready to relay | PAR-OFF-043 |
| DEF-081 | "Not on the initial shipment" uses this month's date of the delay rule, not today | setting does not do what it says | merchant setting | wrong date | confirmed on a running copy (2026-12-07) | verified; ready to relay | PAR-OFF-062 |
| DEF-082 | The Midigator prevention alert refunds everything left on the charge, not the alert's amount | wrong calculation | integration or gateway | wrong money | read from code; Midigator closed: dead unless a Midigator connection is still active | with the production read | PAR-ORD-049 |
| DEF-083 | An alert recorded with "no refund" counts as refunded | wrong record or status | staff action | wrong record or status | confirmed on a running copy (2026-12-08) | verified; ready to relay | PAR-ORD-049 |
| DEF-084 | Alerts from alert connections (Midigator, Optimalalerts, Transactclear) never stop the disputed charge's pending shipment | setting does not do what it says | integration or gateway | wrong money | confirmed on a running copy (2026-12-08) | verified; ready to relay | PAR-ORD-049 |
| DEF-085 | A non-USD charge fails with a server error when the exchange-rate service does not answer within 1 second | setting breaks the engine | integration or gateway | billing continues or stops wrongly | confirmed on a running copy (2026-12-08, checkout); to confirm (renewal batch) | verified; ready to relay | PAR-PAY-034 |
| DEF-086 | A charge refunded in full with its subscription cancelled still ships its delayed shipment, unless staff tick "cancel active shipment" (off by default) | setting does not do what it says | staff action | wrong money | confirmed on a running copy (2026-12-08) | verified; ready to relay | PAR-PAY-048 |

## DEF-001 Staff "final" lost when that charge declines and recovers
- **Old:** staff mark a waiting charge final (`Transaction::doMarkFinal`, `controllers/Transaction.php` 2255), which sets the flag on that charge only. If it declines, the retry is created with the step's final flag (`Sublyticsbilling::_transaction_id` 4033); the line that carried the charge's own flag forward is commented out (4032). A recovered retry is therefore not final, and billing continues to the next step.
- **Impact:** a customer staff agreed to stop billing is charged again after a recovered decline.
- **Rebuild rule:** "end after this charge" is a rule on the subscription, applied to whichever attempt succeeds, and shown on the subscription until it takes effect or is removed.
- **Confirmed 2026-12-07** on the old system running locally (sublytics 0a3a5a6db, Vrio's Docker stack), by `tools/oldsys/par_off_010.py`: charge 2 of offer 20 marked final and declined; the retry was created with `transaction_final` 0, succeeded, and charge 3 ($10.00) was scheduled for 2027-01-07 with the subscription still Active. Control (charge 2 marked final, approved): the subscription completed with no charge 3. Record: `_diag/oldsys/par-off-010.json` (not committed).
- **History:** the carry-forward was added as a fix on 2024-10-11 (`431d59034`, "bug fixes": the retry takes the declined charge's final flag) and reverted on 2024-12-27 (`5b3dbfdd8`, "fix"), with no reason recorded. The reverted line also applies to charges that are not retries (it reads whichever previous charge `_transaction_id` is given), so the revert may have fixed a side effect elsewhere. Ask Vrio why before treating this as a plain defect.
- **Paste-ready draft (held until verified):** "Found in code review of sublytics 0a3a5a6db and reproduced on a local copy: if staff mark a scheduled charge final (Transaction::doMarkFinal) and that charge declines, the dunning retry is created from the offer cycle's final flag (Sublyticsbilling::_transaction_id line 4033; the carry-forward at 4032 is commented out). A recovered retry is not final, so the subscription keeps billing past the point staff ended it. Worth checking whether any subscriptions completed by staff were charged again after a retry."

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
- **Confirmed 2026-12-07** on a running copy (PHP 8.3, as production), `tools/oldsys/par_off_008.py`: offer 20 set to loop from step 3, then steps 3 and 4 removed (as "delete step" does, `Offer::doDeleteCycle` 2089, which renumbers later steps and does not re-check the loop). In one renewal run: the customer on that offer was charged for cycle 2, then the run died with "Modulo by zero" at `Sublyticsbilling.php` 5657 (app log), so no next charge was created; a second customer on a healthy offer, due in the same run, was not billed; the batch returned HTTP 500; its `cron_activity` row stayed "started"; and `company.batch_process_running` stayed 1. `Batch::check_status` (1318-1350) then cancels every later `process` run for that tenant and emails sublytics-notifications@vrio.com each time; there is no automatic reset (DEF-074).
- **Impact:** one merchant setting stops all renewals for that tenant until someone clears the lock by hand, and leaves the affected subscription billed once and never again.
- **Rebuild rule:** an offer version is validated as a whole; a "go to phase" target must exist.

## DEF-005 "One Time Sale" offer renews if its step is not final
- **Old:** the add form makes a one-time sale by setting step 1 final (`controllers/Offer.php` 513). The scheduler never reads `offer_type_id`, so a one-time offer whose step is not final renews while screens and reports call it one-time. *To confirm:* whether the edit form allows it.
- **Checked 2026-12-07 (code and JB on the screen):** not reachable from the screens. The add form sets final (`Offer.php` 513); the edit form sends final as a hidden field that is always true for a one-time offer (`Fields.php` 19329-19331; JB saw no Final option on a one-time offer); the type cannot be changed after creation (`Offer.php` 633). Only data written another way (platform imports, direct database changes, old records) can hold a non-final one-time step. Worth one production count at migration time.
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
- **Confirmed 2026-12-07** on a running copy, `tools/oldsys/par_pricing_g6.py`, record `_diag/oldsys/par-pricing-g6.json` (not committed): shipping profile free from 45.00, otherwise 10.00; steps priced 50.00. With a 10.00 promotional discount (charge 1 only), the renewal at 50.00 was charged 10.00 shipping; after a 100% one-time code on charge 1, the same. The other way: a retry discounted to 40.00 by dunning shipped free. Control: no discounts, both free.
- **Widened 2026-12-07** (`tools/oldsys/par_pricing_h2.py`, record `_diag/oldsys/par-pricing-h2.json` (not committed)): the threshold discount is worked out against step 1 (`calculate_discount` loads the step at or below charge 1, 7281), so a quantity discount on step 1 lowers every renewal's threshold subtotal. Quantity 3 with step 1's flat 20.00 per unit: renewals of 45.00 with no discount, above the free line of 40.00, were each charged 10.00 shipping (charges 2 and 3). The other way, a sticky dunning discount is left out: charge 3 discounted to 36.00 shipped free.
- **Rebuild rule:** shipping rates are evaluated on the charge's own quote.

## DEF-011 Cart-level flat discount split two different ways by host, and the even split loses the rounding cent
- **Old:** a cart-level flat discount is weighted by line value on four hosts (`hemper`, `local`, `crm`, `everything420`) and split evenly by offer count everywhere else (`format_discounts`, `Sublyticsbilling.php` 7569 to 7572). The even split has no remainder rule: 10.00 over three offers gives 3.33 each and 0.01 of the discount is never given.
- **Run 2026-12-07** (`tools/oldsys/par_pricing_h3.py`): the local copy takes the weighted branch (10.00 over three 20.00 lines gave 3.33 + 3.33 + 3.34), so the even split and its lost cent cannot be confirmed locally; it needs a tenant on another host (Drew session).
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
- **Confirmed 2026-12-07** on a running copy (sublytics 0a3a5a6db, Vrio's Docker stack), `tools/oldsys/par_off_031.py`: offer 20 with both steps on item 6 (item 15.00), variation Red / Small (2.00) chosen. Steps priced 0.00 with no step-variation price billed 2.00 at signup and 2.00 on the renewal. Controls: steps 40.00 billed 40.00; a step-variation price of 30.00 billed 30.00. Merchant workaround: typing 0.00 as the step's price for each variation bills 0.00, because that column is `decimal(10,2)` ("0.00" counts as set in PHP) while the step price is `float` ("0" counts as unset). Record: `_diag/oldsys/par-off-031.json` (not committed).
- **Widened 2026-12-07** (`tools/oldsys/par_pricing_h1.py`, record `_diag/oldsys/par-pricing-h1.json` (not committed)): with the step at 0.00 and the variation's own price left empty (NULL), charge 1 and the renewal billed the item's price (15.00); with the variation's price stored as 0.00 they billed 0.00 (the variation price is DECIMAL, so "0.00" counts as set in PHP). Whether a free step stays free therefore depends on whether a variation's price was left blank or typed as 0.
- **Rebuild rule:** "not set" is never zero (repository rule 3); a price of zero is a price.
- **Paste-ready draft (verified 2026-12-07):** "Found in code review of sublytics 0a3a5a6db and confirmed on a local run: Offer_m::update_offer_cycle_price (line 398) falls back to the item variation's price, then the item's price, when the offer cycle price is falsy. A cycle priced 0.00 counts as falsy, so on offers whose item has variations, a free cycle with no cycle-variation price set bills the variation or item price, at signup and on renewals. Worth checking offers with a 0.00 cycle on an item with variations. Workaround until fixed: set the cycle's variation price to 0.00 for each variation (that column is decimal, so 0.00 counts as set)."

## DEF-022 Promotional discount ignores the price floor and the percentage base
- **Old:** the promotional amount is taken whole without checking the floor (`format_discounts` 7485 to 7493) and never lowers the base that later percentages use; the final check only stops discounts exceeding the whole line (7612).
- **Confirmed 2026-12-07** on a running copy, `tools/oldsys/par_pricing_g45a.py`: 3 × 40.00 with a floor of 38.00 per unit (114.00) and a promotional profile of 5.00 per unit: charge 1 was 105.00, below the floor. With 10% percentage discounts after it, the promotional amount did not lower their base. Record: `_diag/oldsys/par-pricing-g45a.json` (not committed).
- **Rebuild rule:** the floor applies to all discounts together; every discount's base is stated.

## DEF-023 Staff price edit checks the floor without quantity
- **Old:** `controllers/Transaction.php` 2032 compares the edited price (for all units) with the per-unit floor.
- **Confirmed 2026-12-07** on a running copy, `tools/oldsys/par_pricing_h1.py`, record `_diag/oldsys/par-pricing-h1.json` (not committed): floor 12.00 per unit, quantity 3 (36.00): `transaction/doChangePrice` to 30.00 on the waiting renewal was accepted ("Transaction successfully updated", charge now 30.00). An edit to 10.00 was refused by validation with "10.00 is less that the minimum amount allowed on the offer of 12.00" (`transaction_price_invalid`): the per-unit floor, not 36.00. The replacement at line 2032 is therefore not reached for prices under the per-unit floor.
- **Rebuild rule:** one floor rule for every price, including staff overrides.

## DEF-024 Quantity discounts apply only to charges on step 1
- **Old:** `check_offer_quantity_discount` filters on the charge's step and on step number 1 (`Sublyticsbilling.php` 5914); the quantity discount table has no step number of its own (`migrations/20191209120000_vrio_150.php`), so the filter is the offer step's number. A quantity discount set on step 2 or later never applies.
- **Impact:** customers on multi-step offers lose the quantity discount the merchant configured from step 2 on.
- **Rebuild rule:** discount rules are scoped to phases explicitly.
- **Paste-ready draft (held until verified):** "Found in code review of sublytics 0a3a5a6db, not tested live: check_offer_quantity_discount (Sublyticsbilling.php line 5914) loads quantity discount cycles with 'offer_cycle_weight' => 1 alongside the current offer_cycle_id, and quantity_discounts_cycle has no offer_cycle_weight column, so the condition is on offers_cycle. Quantity discounts therefore apply only when the charge is on cycle 1; a quantity discount profile on cycle 2 or later is never applied."

## DEF-025 Renewal shipping not multiplied by quantity unless the campaign's recurring flag is on
- **Old:** signup shipping is step shipping times quantity (`Sublyticsbilling.php` 2544). On renewals the multiplication happens only inside `_campaign_shipping`, which returns early when the campaign's recurring shipping flag is off (3405 to 3407) or the product type is reward, gift card or other (3396). *To confirm* on a running copy.
- **Rebuild rule:** shipping rates are one table of rules applied the same way to every charge.

## DEF-026 Staff price edit, or an order discount or shipping profile change, drops the dunning discount (assignment in place of a comparison)
- **Old:** `controllers/Transaction.php` 2038 passes `['success' => $transaction->transaction_attempt = 1]` to `calculate_discount`: an assignment, so the charge is treated as a success and the dunning discount (given only after a failure, `Sublyticsbilling.php` 7300) is dropped when staff edit a retry's price.
- **Impact:** a customer offered a recovery discount loses it if staff touch the price.
- **Rebuild rule:** a staff override records which discounts it keeps.
- **Paste-ready draft (held until verified):** "Found in code review of sublytics 0a3a5a6db, not tested live: Transaction::editTransaction (controllers/Transaction.php line 2038) calls calculate_discount with ['success' => $transaction->transaction_attempt = 1], which assigns 1 rather than comparing, so the result is always treated as a success and any dunning cycle discount on the retry being edited is dropped."
- **Also (found 2026-12-05, PAR-ORD-015):** `controllers/Order.php` 1329, in `apply_order_discount_address_update`, makes the same call for every waiting charge when staff change the order discount or shipping profile.

## DEF-027 "No discounts" on an offer blocks discount codes only
- **Old:** `offer_discount_exclude` is checked only when a discount code is validated (`Sublyticsbilling::valid_discount_code` 5952 to 5956). Order, quantity, promotional and dunning discounts still apply; the field help says "no discount can be applied on this offer" (`Fields.php` 17607).
- **Confirmed 2026-12-07** on a running copy, `tools/oldsys/par_pricing_g45a.py`: offer 20 with `offer_discount_exclude` on: a promotional profile (15.00) and a quantity discount (60.00) both applied at signup; posting a discount code refused the whole order (`offer_discount_not_allowed`). Widened the same day (`tools/oldsys/par_pricing_h2.py`, record `_diag/oldsys/par-pricing-h2.json` (not committed)): on renewals and retries the order discount, the dunning discount and sticky dunning also still apply (12.60 off a 45.00 retry and off charge 3).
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
- **Partly confirmed 2026-12-08** on a running copy, `tools/oldsys/par_pay_008.py` case b: with offer 20's route naming merchant 2 as the child of merchant 1, a declined card type 2 renewal on merchant 1 was retried as attempt 2 on merchant 2 at the next full hour, ahead of the dunning profile (control: attempt 2 on merchant 1 at the profile's step 1 date). After that retry was approved, the next cycle's charge went back to merchant 1 ("No merchant set on this dunning attempt, using merchant 1"). The step-1 skip and the hourly loop were not proven on that run: merchant 2's gateway library approved the decline test card.
- **Confirmed 2026-12-08** on the re-run (merchant 2 given merchant 1's gateway): (c) when the child's retry declined, the subscription was cancelled with no further attempt: dunning went to step 2, which profile 1 lacks, so its only step never ran; (d) with merchant 2's row naming merchant 1 as its child, attempts ran 1 on merchant 1, 2 on merchant 2, 3 on merchant 1, 4 on merchant 2 (pending at the next full hour), every one declined, and dunning was never reached. Production use of offer routes and child merchants is still to confirm (PAR-PAY-002).

## DEF-051 An inactive dunning profile on an offer cancels at the first decline, with no decline notice
- **Old:** with the offer's `dunning_id` set but the profile inactive, the step lookup filters `dunning_active` = 1 (`schedule_transaction` 5520), finds nothing and cancels with "all dunning attempts failed". The offer's decline notice is sent only on the "no profile" path (5497 to 5509). A merchant who pauses a profile expecting no retries gets cancellations with a misleading reason and no notice.
- **Rebuild rule:** a collection policy referenced by a live offer cannot be switched off; changing it is a new version; every cancel records its real reason and runs the same notices.
- **Paste-ready draft (held until verified):** "Found in code review of sublytics 0a3a5a6db, not tested live: if an offer's dunning profile is set inactive, Sublyticsbilling::schedule_transaction (around line 5520) finds no active dunning cycle on the first renewal decline and cancels the subscription with 'all dunning attempts failed'. The offer's decline responder is only sent when no dunning profile is set at all (around 5497 to 5509), so these customers are cancelled without the decline notice."

## DEF-052 Retry amount kept from the declined charge on one host, repriced from the offer step on others
- **Old:** `schedule_transaction` keeps the declined charge's price for a retry only when `check_subdomain(['admin'])` (5639 to 5642); other hosts take `offer_cycle_price` again. *To confirm:* whether and when the two differ on other hosts (customer-specific price, offer edited since, quantity).
- **Confirmed 2026-12-07** on a running copy (host `local`, not `admin`), `tools/oldsys/par_pay_010.py` (record `_diag/oldsys/par-pay-010.json`, not committed): offer 20 step 2 at 15.00. Staff changed the waiting renewal to 12.00 (`transaction/doChangePrice`, accepted); it declined and the retry was created at **15.00**. With the step raised to 18.00 after the renewal was scheduled at 15.00, the declined charge was 15.00 and the retry **18.00**. Controls: no change, 15.00 and 15.00; quantity 2, 30.00 and 30.00.
- **Rebuild rule:** no behaviour depends on the host; a retry collects what the invoice owes.
- **Paste-ready draft (verified 2026-12-07):** "Found in code review of sublytics 0a3a5a6db and confirmed on a local run (host local): Sublyticsbilling::schedule_transaction keeps the declined transaction's price for dunning retries only on the 'admin' subdomain (check_subdomain, around line 5640). Other hosts appear to re-read the offer cycle price, which may differ from what was declined."

## DEF-053 Order caps enforced differently by host: a stored count on some, no re-check after group fallback on most
- **Old:** `Routing::_check_cap` replaces the counted approved first charges with `route_merchant_cap_count` when set, but only on hosts `abs`, `local` and `demo` (953 to 960). After a merchant group falls back to the whole route, caps are checked again only on hosts `nefertiti`, `local`, `demo` and `crm` (467 to 470); on every other host the fallback list goes on uncapped.
- **Rebuild rule:** no behaviour depends on the host; caps apply on every routing path.

## DEF-054 Volume routing with a merchant that has no processing limit set
- **Old:** `Routing::volume` (633 to 690) weights each merchant by its processing limit minus month-to-date revenue. The candidate query keeps merchants not enforcing a limit (`Route_m::get_route_merchants`), whose limit may be empty, giving a negative remainder. Negative weights can push the total to zero or below ("No volume remaining on payment router") or leave `_perc` (891) with no winner, which the caller then reads as a merchant. *To confirm:* the result on a running copy with one merchant without a limit.
- **Rebuild rule:** every pick rule states its behaviour when an input is missing or zero; a route cannot be saved in a state its pick rule cannot handle.
- **Confirmed 2026-12-08** on a running copy, `tools/oldsys/par_pay_023.py`, campaign 1 on a throwaway volume route with merchants 1 and 2, 10 orders per case. Control (both limits 100000): both picked. Merchant 2 with no limit (empty, not enforced): never picked; it stays a candidate with weight 0. Neither with a limit: all 10 orders refused with "No volume remaining". So a route whose merchants have no limit set refuses every checkout, and an unlimited merchant on a mixed route takes no volume.

## DEF-055 Timeframe goal routing divides by zero when a merchant's goal is 0
- **Old:** `Routing::zamcrm1` computes each merchant's percentage as approved first charges divided by its `route_timeframe_cap` (833); a goal left at 0 divides by zero as soon as that merchant has a charge in the timeframe. *To confirm:* PHP version in production (8 throws).
- **Rebuild rule:** as DEF-054.

## DEF-056 A gateway error is saved as a decline, and most libraries send no stable idempotency key
- **Old:** `process` logs a `GATEWAY ERROR` result (4486 to 4489) and `_process_result` saves it as declined (5031); only 4 libraries return that code at all. The error then counts as a decline everywhere: checkout cascade passes, dunning attempts, kill codes (PAR-PAY-011), route auto-deactivation (PAR-PAY-012), and cancellation when the schedule runs out. Finix sends the transaction ID as its idempotency key; Flexfactor and Gr4vy send a new random key each call; ConvesioPay's library notes it is not idempotent. A charge that went through but timed out can be charged again by the next attempt. *To confirm:* how each library maps timeouts and connection errors.
- **Impact:** an outage can cancel subscriptions and switch merchants off; a timeout can double charge.
- **Rebuild rule:** an error is its own classification, never counted as a decline; every attempt carries a stable idempotency key and the provider is asked for the real outcome before another attempt.
- **Paste-ready draft (held until verified):** "Found in code review of sublytics 0a3a5a6db, not tested live: Sublyticsbilling::process only logs a 'GATEWAY ERROR' result (around line 4486) and _process_result saves it with transaction_declined = 1, so gateway outages count as declines for dunning, route reattempts, merchant kill codes and route auto-deactivation. Only Finix sends a stable idempotency key (the transaction ID); Flexfactor and Gr4vy generate a new key per call, so a retry after a timeout is not protected against a double charge."

## DEF-057 Tax depends on which merchant account routing picks
- **Old:** the tax calculation (`Sublyticsbilling.php` 12345 to 12395) uses the merchant account's own rate whenever the shipping state equals the merchant's state, ahead of the campaign's tax profile (an outside tax connection, when present, comes first). The same order is taxed differently depending on the merchant account chosen, so a checkout cascade to another merchant account, a renewal moved to another merchant, or a routing change can change the customer's tax.
- **Confirmed 2026-12-07** on a running copy, `tools/oldsys/par_pricing_g7.py`, record `_diag/oldsys/par-pricing-g7.json` (not committed): FL address, campaign tax profile FL 10%, the order's merchant account set to state FL with a 6% rate: charge 1 was taxed 3.00 (6% of 50.00 with shipping taxed) and the renewal 1.50 (6% of 25.00), not 10%. Control: account rate 0, profile 10%: 5.00 and 2.50.
- **Rebuild rule:** tax never depends on the merchant account (PAR-PAY-038).
- **Paste-ready draft (verified 2026-12-07):** "Found in code review of sublytics 0a3a5a6db and confirmed on a local run: the tax calculation in Sublyticsbilling (around lines 12345 to 12395) applies the merchant account's merchant_tax whenever the shipping state matches merchant_state, before the campaign tax profile. Tax on the same order therefore depends on which merchant account routing selects, including on reattempts and renewals moved to another merchant."

## DEF-058 Sales, renewal and capture rules written into the code for named tenants
- **Old:** `Sublyticsbilling::check_invalid_state` (1016 to 1066) holds 12 lists of US states and about 120 item IDs, applied only on hosts `hemper` and `demo` (1073); `MY_Form_validation::transaction_can_process` holds a "test rule" that stops a renewal before the previous charge or shipment date plus an offset, applied only on hosts `local`, `shakerspoon`, `demo` and `staging`. Custom shipping pricing has a branch for the tenant `shakerspoon.sublytics` (`calculate_custom_shipping`, 6692; PAR-CAT-023). Capture on shipment (`Batch::auto_capture` 657 to 662) runs only on hosts `fp`, `everything420`, `ryanstore`, `crm` and `local`, and its campaign fields are shown only there (PAR-PAY-050). Changing any of these needs a code release; other tenants cannot use them.
- **Rebuild rule:** no behaviour depends on the host; tenant rules are data (PAR-PAY-046).
- **Widened 2026-12-05 (fulfilment and reporting):** grouping of shipments on the QBOPS tenant (`Ship.php` 239, PAR-FUL-004); capture brought forward when all shipments ship, on `aspire` and `lifesprout` (`Ship.php` 737, PAR-FUL-005); the `malemd` tenant's ad spend report always answered by the warehouse (`Rep.php` 1627, PAR-REP-001).

## DEF-059 Staff retry of a declined subscription charge skips every pre-charge check and takes any merchant ID
- **Old:** `Sublyticsbilling::reprocess` (4242 to 4360), for a subscription charge, re-creates it with `schedule_transaction`, writes the posted `merchant_id` straight onto it (`edit_no_revision`) and calls `process` at once. `process` does not run `transaction_can_process`, so merchant active, processing limit, daily rebill limit, rebill BIN block and consent are not checked; the validation for the screen and API (`Fields::sale_reprocess`, `sale_can_reprocess`) checks the sale, not the merchant. *To confirm:* whether the screen offers only active merchants (the API takes any ID).
- **Impact:** a charge can go to a merchant account that was switched off or is over its limit, or charge a customer whose renewal needed consent.
- **Rebuild rule:** a staff retry runs the same checks as any attempt (PAR-PAY-051).
- **Confirmed 2026-12-08** on a running copy, `tools/oldsys/par_pay_051.py`: a declined renewal on offer 20 (no dunning profile, so the subscription was cancelled) retried by `sale/doReprocess` naming merchant 2 while merchant 2 was switched off: the retry was charged and approved on merchant 2. Control naming the charge's own merchant: approved, and the cancelled subscription was reactivated (status 2 to 1).
- **Paste-ready draft (verified 2026-12-08 on a local copy):** "Found in code review of sublytics 0a3a5a6db and reproduced on a local copy: Sale::doReprocess -> Sublyticsbilling::reprocess, for a recurring charge, writes the posted merchant_id onto the new transaction without validation and calls process() directly, so transaction_can_process is never run: merchant active, processing limit, daily rebill limit, rebill BIN profile and consent-required checks are bypassed for staff retries."

## DEF-060 Refund parts (price, discount, shipping, tax) rounded separately can differ from the refund
- **Old:** `Sublyticsbilling::refund` (10067 to 10072) sets each part to the refund times that part's share, rounded to cents separately, and sets the total to the refund. Example: a charge of 3.00 made of 1.00 price, 1.00 shipping and 1.00 tax, refunded 1.00, records 0.33 + 0.33 + 0.33 = 0.99 of parts against a 1.00 refund.
- **Rebuild rule:** amounts are split by one rule whose parts always sum exactly (largest remainder).

## DEF-061 Charge responses hide gateway details from unpermitted API users only on four hosts
- **Old:** `Order::redact_charge_response` removes gateway request and response texts, codes, AVS and CVV results and merchant details for API users whose merchant, shipment or transaction permission level is too low, but returns at once unless the host is `local`, `crm`, `lxcrm` or `srcrm`. On every other host those users receive them. Also on `malemd` only, an inactive posted merchant account is swapped for its fallback (`doAddProcess` 655 to 665). *To confirm:* what the stored gateway request text contains per library (security review if it holds credentials).
- **Rebuild rule:** responses are filtered by the caller's permissions on every tenant; no behaviour depends on the host.

## DEF-062 Archiving a subscription stops its renewals; unarchiving charges the missed one at once
- **Old:** `Order_offer::doArchive` (988 onward) sets the subscription's status to Archive; the renewal run selects only status Active (`Transaction_m::get_scheduled` 574 onward), so no renewal is charged while archived. `doUnarchive` restores the last status, and the waiting renewal, whose date has passed, is charged at the next run. Archiving an order does not touch its subscriptions' billing, so the same word does two different things.
- **Rebuild rule:** archiving never changes billing (PAR-ORD-034).

## DEF-063 Gift cards and store credit can be edited or deleted after use, changing balances with no history
- **Old:** a gift card's balance is its total less uses plus returns, recomputed each time (`Gift_card_m` 225 to 250). `Gift_card::doEdit` (371) lets staff change the total of a used card, so its balance changes after the fact; `doDelete` (495) checks only that the card exists and removes it. Store credit entries can be edited (`Order::doEditReward` 1604) or removed (`doDeleteReward` 1854, `delete_reward`). *To confirm:* what deleting a used gift card leaves in `orders_gift_card` and on orders.
- **Impact:** a customer's balance can change, or disappear, with nothing recording why.
- **Rebuild rule:** balances come from append-only ledger entries; corrections are new entries with a reason (PAR-ORD-054, 057).
- **Confirmed 2026-12-08** on a running copy, `tools/oldsys/par_ord_054.py`: a 50.00 card with 10.00 used on an order (balance 40.00); `gift_card/doEdit` to 30.00 was accepted and the balance became 20.00 with no entry in its uses; 5.00 was refused ("less than the current usage of 10.00"); `gift_card/doDelete` removed the card **and its use rows**, while the order's charge still records 10.00 paid by gift card. The card's history is erased, and the money on the order points at nothing.
- **Paste-ready draft (verified 2026-12-08 on a local copy):** "Found in code review of sublytics 0a3a5a6db and reproduced on a local copy: gift card balances are recomputed from gift_card_total (Gift_card_m around lines 225 to 250), and Gift_card::doEdit lets staff change gift_card_total on a card that has been used; Gift_card::doDelete only checks that the card exists before deleting it. Store credit rows can be edited and deleted the same way (Order::doEditReward, doDeleteReward). Balances can change with no record of why."

## DEF-064 "Restrict quantities to the tiers" on a quantity discount is enforced only by the hosted cart
- **Old:** `quantity_discount_restrict` is read by the hosted cart (`CartUtil.php` 2737), the quantity options (`Options.php` 2669) and the Builder.io connection (`Builderio.php` 1051, 1063); nothing in the order API (`Sublyticsbilling::_validate_order_offers`) reads it, so an API caller can buy any quantity.
- **Rebuild rule:** every policy shown on an offer or profile is enforced by the API (as DEF-043).

## DEF-065 An order below the lowest shipping tier ships free
- **Old:** `Sublyticsbilling::calculate_shipping` (6771 onward) picks the tier with the highest minimum at or below the order total (`Shipping_profile_m::load_config_single_last` 343; tiers have no maximum, so an order above the highest tier takes the highest tier's price and gaps cannot occur). When no tier's minimum is at or below the total it returns 0.00 with "No Range Found" (6817 to 6822). Corrected 2026-12-07: the earlier entry said orders above the highest tier or in gaps also ship free; they do not.
- **Confirmed 2026-12-07** on a running copy, `tools/oldsys/par_pricing_g6.py`, record `_diag/oldsys/par-pricing-g6.json` (not committed): a profile whose only tier starts at 60.00 charged 0.00 shipping on a 50.00 order at signup and on the renewal.
- **Also seen:** `shipping_profiles_config.shipping_profile_config_active` is never read by the code or shown on a screen; every seeded tier has it at 0 and applies.
- **Rebuild rule:** a shipping rate table must cover every order it can be applied to, or the order is refused with the reason (PAR-CAT-023).
- **Paste-ready draft (verified 2026-12-07):** "Found in code review of sublytics 0a3a5a6db and confirmed on a local run: Sublyticsbilling::calculate_shipping returns 0.00 ('No Range Found') when no tier's minimum is at or below the order total. A profile whose lowest tier starts at 60.00 shipped a 50.00 order free at signup and on renewal."

## DEF-066 Abandoned-checkout emails and texts go to customers who did not opt in to marketing
- **Old:** the abandoned-checkout job (`Batch.php` 960 to 990) sends each sequence step for unpaid orders through `responder` with the "marketing" pool; neither the query (`Partial_responder_m::get_scheduled`) nor the send path reads the customer's `optout` (set when the "offers opt in" box is left empty, PAR-ORD-014). The pool only chooses the sending IP (`Sgrid.php` 71). *To confirm:* whether SendGrid unsubscribe groups or Twilio opt-out lists stop some of these at the provider.
- **Impact:** marketing messages, including text messages, reach people who did not consent (a legal exposure for texts in the US).
- **Rebuild rule:** marketing messages check recorded consent per channel before sending (PAR-NOT-005).
- **Widened 2026-12-05 (customer domain):** no code in the repository reads the customer's `optout` flag at all; it is rewritten on every order from the checkout box, with no history (PAR-CUS-002).
- **Paste-ready draft (held until verified):** "Found in code review of sublytics 0a3a5a6db, not tested live: the partial (abandoned checkout) responder job in Batch.php (around lines 960 to 990) sends emails and SMS to every unpaid order's customer via the 'marketing' pool; Partial_responder_m::get_scheduled and the send path never check the customer's optout flag, so customers who did not tick the offers opt-in appear to receive marketing messages, including texts."

## DEF-067 Deleting a shipment item "with refund" refunds the whole charge, and deletes the item even when the refund fails
- **Old:** `Shipment::doDeleteItem` (1708 onward) refunds `transaction_total` of the item's charge when "refund" is ticked (1737), then deletes the item (1741) whatever the refund returned. A charge that paid for several items, shipping and tax, or for several prepaid shipments, is refunded in full for removing one item; a failed refund still removes the item with no note of the failure.
- **Impact:** over-refunds; or an item removed with no refund and nothing recording why.
- **Rebuild rule:** removing an item refunds that item's share through the refund rules, and the item change and the refund succeed or fail together (PAR-FUL-012).
- **Confirmed 2026-12-08** on a running copy, `tools/oldsys/par_ful_012.py`: on a prepaid charge of 20.00 paying for three shipments, `shipment/doDeleteItem` with refund 1 on the third shipment's item refunded 20.00, the whole charge, and deleted the item. On a second order whose charge had already been refunded in full, the same call answered "Shipment item successfully deleted" and removed the item although no refund was possible.
- **Paste-ready draft (verified 2026-12-08 on a local copy):** "Found in code review of sublytics 0a3a5a6db and reproduced on a local copy: Shipment::doDeleteItem, when refund=1, calls refund() for the full transaction_total of the item's transaction (around line 1737) and then deletes the shipment item (around line 1741) regardless of the refund result. Removing one item from a multi-item or prepaid charge appears to refund the whole charge; a failed refund still removes the item."

## DEF-068 Business transit days subtract Sundays only and a fixed list of 2021 holidays
- **Old:** `Ship::get_transit_days` (1352 to 1400) subtracts a day for each Sunday and for each date in a hard-coded list of 2021 US holidays; Saturdays count as business days and no holiday after 2021 is excluded. The figure is stored on each delivered shipment (`shipment_business_transit_days`).
- **Impact:** business transit days reported on carriers and 3PLs are overstated.
- **Rebuild rule:** transit days are computed in reporting from the scan and delivery dates with a tenant calendar (PAR-FUL-006).

## DEF-069 Deleting a customer leaves their subscriptions renewing with no customer record
- **Old:** `Customer::doDelete` (2794) deletes the customer row and their sign-in (`Customer_m::delete`) with no check for orders or active subscriptions; the API is limited to staging and demo, the staff screen is not. Orders, subscriptions, addresses and cards remain. The renewal run joins customers optionally (`Transaction_m::get_scheduled`, left join), so renewals keep charging the stored card while the customer cannot be found by search and notices have no email to go to.
- **Impact:** a customer staff believe is gone keeps being charged, with no receipts.
- **Rebuild rule:** a customer with anything active cannot be deleted; erasure is a recorded process (PAR-CUS-005).
- **Widened 2026-12-05 (cross-checks):** the bulk update "delete customers" (`Bulk_update::doDeleteCustomer` 2095) does the same for a list of customers, with only a permission check and a typed confirmation (PAR-ORD-058).
- **Paste-ready draft (held until verified):** "Found in code review of sublytics 0a3a5a6db, not tested live: Customer::doDelete (around line 2794) hard-deletes the customers row without checking for active subscriptions. Transaction_m::get_scheduled joins customers with a LEFT JOIN, so renewals for that customer's subscriptions appear to keep charging, with no customer record and no email for receipts."

## DEF-070 An order placed with an existing customer's email overwrites their profile, opt-in and attribution, with no sign-in
- **Old:** `Sublyticsbilling::_customer_id` (1384 onward) finds the customer by email and billing platform and, when found, replaces first and last name, phone, birthday, gender and pronoun with what the order posted, sets the opt-in flag from the checkout box, and replaces the campaign, offer and 20 tracking values. No sign-in or verification is needed; the code carries a "todo" about the opt-in.
- **Impact:** anyone who knows a customer's email can change the name and phone staff see; staff corrections are undone by the next order; marketing consent and the original attribution are lost.
- **Rebuild rule:** checkout attaches to an existing customer but changes the profile only when signed in or verified; consent and attribution are history, not overwritten (PAR-CUS-001, 002).

## DEF-071 Bulk delete of orders removes the order rows and leaves their subscriptions and charges behind
- **Old:** the bulk update "delete" for orders (`Bulk_update::doDelete` 345 onward) calls `Order_m::delete_ids`, which deletes up to 200 rows from `orders` and nothing else. Subscriptions (`orders_offer`), charges and shipments keep pointing at the deleted orders. The renewal run joins `orders` with an inner join (`Transaction_m::get_scheduled`), so renewals for those subscriptions silently stop; the charges stay in reports with no order.
- **Impact:** subscriptions stop billing with no cancel record; financial history loses its orders.
- **Rebuild rule:** no hard delete of orders; bulk actions are single actions with their checks (PAR-ORD-058).
- **Paste-ready draft (held until verified):** "Found in code review of sublytics 0a3a5a6db, not tested live: Bulk_update::doDelete with object=order calls Order_m::delete_ids, which deletes rows from orders only. Subscriptions and transactions referencing those orders remain; Transaction_m::get_scheduled inner-joins orders, so their renewals appear to stop silently."

## DEF-072 "Always Store Discount" also lets discount codes work on offers and items they are not set for
- **Old:** `Discount_m::discount_offer_by_code` (590 to 640) applies the offer and item restrictions, and the active offer and item checks, only when the tenant setting `company_setting_1` ("Always Store Discount") is off. When it is on, any active code with the right text is found for any offer. `Sublyticsbilling::valid_discount_code` (5938 onward) checks that the offer allows discounts at all, then active, expiry, item presence and usage limits, but not that the code is set for this offer.
- **Impact:** a code meant for one offer discounts any offer, on tenants with the setting on.
- **Rebuild rule:** where a code is valid is a rule on the discount, independent of whether it is stored (PAR-TEN-002).
- **Paste-ready draft (verified 2026-12-08 on a local copy):** "Found in code review of sublytics 0a3a5a6db and reproduced on a local copy: Discount_m::discount_offer_by_code only restricts discount codes to their offers and items when company_setting_1 ('Always Store Discount') is off (around lines 592 to 623). With it on, a code limited to one offer appears to be accepted for any offer."
- **Confirmed 2026-12-08** on a running copy, `tools/oldsys/par_ten_002.py`: the code QA10OFFONETIME made non-global and linked to offer 1 only. With company setting 1 off, it was not applied on offer 20 (control linked to offer 20: applied, 2.00). With the setting on, it was applied on offer 20 (2.00): no later check refuses it.

## DEF-073 Two tenant settings are read by nothing
- **Old:** `company_setting_2` ("Campaign Tracking Pixel Percentage") and `company_setting_9` ("Status") are on the tenant form but appear in no code other than their migrations.
- **Rebuild rule:** not carried (PAR-TEN-007).

## DEF-074 A batch job that stops part way leaves its lock set
- **Old:** each job sets a "running" flag on the tenant record at start and clears it at the end (for example `Batch::process` 210 and 263). `Batch::check_status` refuses to start while the flag is set and emails Vrio's notifications address. Nothing resets a stale company flag (`Appprocess.php` 518 resets connection fetch flags only); staff can clear it on the tenant form (PAR-TEN-008).
- **Impact:** after a crash, renewals (or capture, shipping, notices) stop for that tenant until someone clears the flag.
- **Rebuild rule:** scheduled jobs with expiring leases, idempotent steps and a missed-run alarm (PAR-TEN-008).
- **Paste-ready draft (held until verified):** "Found in code review of sublytics 0a3a5a6db, not tested live: batch jobs lock with company.*_running flags (e.g. batch_process_running set at Batch.php ~210, cleared ~263). If a run dies between those points, check_status blocks every later run and only emails; no code resets stale company flags."

## DEF-075 The inactive-card clean-up job reports cards deleted but deletes nothing
- **Old:** `Batch::delete_inactive_customer_cards` (1437 onward) finds cards whose last charge is over two years old; the line that would clear their tokens is commented out, yet the job's notice and activity log say "Deleted N customer cards".
- **Impact:** card references are kept longer than the job claims; anyone relying on the log for retention is misled.
- **Rebuild rule:** card retention is Vrio Vault's and its jobs report what they did (cross-checks, batch jobs).

## DEF-076 Deleting an item removes it outright, while offer steps, subscriptions and charges still use it
- **Old:** `Item::doDelete` deletes the `items` row (`Item_m::delete`) and its image with no check; the API endpoint `item/doDelete` validates no form. Offer steps and charges join items with left joins (`Offer_m` 271; `Transaction_m` 86, 394, 1397), so renewals of steps that named the item go on with no item name, SKU or weight.
- **Impact:** renewals and shipments with no product; reports lose the item.
- **Rebuild rule:** items in use are retired, never deleted (PAR-CAT-030).

## DEF-077 Retiring an offer does not stop new signups through the API
- **Old:** with `offers.offer_active` = 0, `order/doAddProcess` accepted a new order on that offer and charged it (run 2026-12-07, `tools/oldsys/par_off_083.py`). Renewals of existing subscriptions also continue (expected).
- **Impact:** a merchant who retires an offer still gets new subscribers on it from any integration that posts orders.
- **Rebuild rule:** a retired offer version refuses new signups and swaps to it; renewals, reactivation, swaps away and staff retries continue (PAR-OFF-083).
- **Paste-ready draft (held until relayed):** "Reproduced on a local copy of sublytics 0a3a5a6db: with an offer set inactive (offer_active = 0), POST api/order/doAddProcess still creates and charges a new order on it. Inactive offers appear to be filtered only in the storefront."

## DEF-078 Staff item swap on a waiting charge prices one unit, ignoring quantity
- **Old:** swapping the item on a waiting charge from the charge screen (`controllers/Transaction.php` 2383) calls `swap_transaction_item`, which sets the charge price to the step's unit price (`Sublyticsbilling.php` 9709) and passes that unit price to `format_discounts` as the line total with the subscription's quantity (9718). Every other path passes unit price × quantity (3949, 3416, 3517, 3767). A waiting charge for 2 × 30.00 becomes 30.00; the floor (per unit × quantity) and flat discounts (× quantity) are then measured against one unit's price, so discounts can be cut to nothing.
- **Impact:** customers with quantity above 1 are undercharged after a staff item swap, and their discounts are miscalculated.
- **Rebuild rule:** every price change goes through the one price calculation (`docs/parity/pricing-inputs.md` §2).
- **Confirmed 2026-12-07** on a running copy (sublytics 0a3a5a6db), `tools/oldsys/par_pricing_n2.py`: offer 20, step 2 set to product type 5, item 6, quantity 3, Red / Small (2.00). The waiting renewal was 6.00 before the swap. Swapping to Red / Medium (4.00) on the waiting charge (`transaction/doSwapItem`, answered 200 "Transaction item successfully swapped") left the same charge at **4.00**. Control: the same swap on the subscription (`order_offer/doSwapItem`) cancelled the waiting charge and created one at 12.00. `transaction/doSwapItem` is not in Vrio's published API spec but is routed for API callers with legacy credentials. Record: `_diag/oldsys/par-pricing-n2.json` (not committed).
- **Paste-ready draft (verified 2026-12-07):** "Found in code review of sublytics 0a3a5a6db and confirmed on a local run: Sublyticsbilling::swap_transaction_item (line 9709) sets transaction_price to the offer cycle's unit price and passes it to format_discounts as the line total (9718), without multiplying by order_offer_quantity as _transaction_id does (3949). Swapping the item on a pending charge with quantity 3 changed it from 6.00 (3 x 2.00) to 4.00 instead of 12.00 (3 x 4.00); the same swap through order_offer/doSwapItem gave 12.00. Price floors and flat discounts on that charge are also measured against one unit. Reachable from the charge screen and from api/transaction/doSwapItem."

## DEF-079 Charges do not record their order-discount amount
- **Old:** `format_discounts` returns the order-discount amount (7620), but charges created through `_transaction_id` do not write it to `transactions.order_discount_total`; only the staff item swap does (9727). The other parts (promotional, dunning, quantity, code) are written. The total discount includes the order discount, so the parts do not add up to the total on the record.
- **Confirmed 2026-12-07** on a running copy, `tools/oldsys/par_pricing_g45b.py`: with a 10% order discount, the retry of charge 2 recorded dunning 8.10 and code 3.24 with a total discount of 15.84, and `order_discount_total` empty; charge 3 likewise (2.70 code, total 5.70).
- **Impact:** reports cannot show what order discounts cost; refunds or audits that rebuild a charge from its parts come out short.
- **Rebuild rule:** every charge records each discount line it applied, and the lines add up to the total.

## DEF-080 Offer-level shipping-only codes do nothing on shipping-profile charges
- **Old:** `format_discount_shipping` (7637) caps an offer-level (application type 1) shipping-only code at the step's own shipping (`offer_shipping`), and takes it only from that part. Shipping from a shipping profile is added on top (`_campaign_shipping` 3434) and is reduced only by cart-level codes. A merchant whose offers ship through a profile and who issues an offer-level "10 off shipping" code gives nothing.
- **Confirmed 2026-12-07** on a running copy, `tools/oldsys/par_pricing_g6.py`, record `_diag/oldsys/par-pricing-g6.json` (not committed): profile charging 10.00, no step shipping, code `10ShippingRecurringOffer` (flat 10.00, recurring, offer-level): charge 1 and the renewal each charged 10.00 shipping with 0.00 code discount. Control: `10ShippingCartRecurring` (the same as cart-level) took the 10.00 off both.
- **Widened 2026-12-07** (`tools/oldsys/par_pricing_h1.py`, record `_diag/oldsys/par-pricing-h1.json` (not committed)): on renewals the step's own shipping (`base_offer_cycle_shipping_price`) is set only inside `_campaign_shipping`, which returns at once when the campaign's recurring-shipping flag is off (3406). The cap is then 0, so a recurring offer-level shipping code takes nothing off any renewal. Measured: step shipping 5.00, quantity 2, code `10ShippingRecurringOffer`: charge 1 shipping 0.00 (code 10.00 off); renewal shipping 5.00 with 0.00 code discount.
- **Impact:** customers given a shipping code pay full shipping; merchants see the code accepted at checkout.
- **Rebuild rule:** a shipping discount applies to the shipping charged, whatever its source.

## DEF-081 "Not on the initial shipment" uses this month's date of the delay rule, not today
- **Old:** the field help says "Check this box if you want to allow shipments that come in today to have a shipment get scheduled today" (`Fields.php` 19070). The code gives the first shipment of charge 1 the delay rule's current-period date instead (`schedule` 8158-8161; `create_temp_timeframe` with current on forces "this month", `timeframe_helper` 399-421). When the rule's day is still ahead this month, the first shipment is delayed to it; when it has passed, the shipment is dated in the past.
- **Confirmed 2026-12-07** on a running copy, `tools/oldsys/par_off_062.py` (record `_diag/oldsys/par-off-062.json`, not committed): order on 2026-12-07; rule "15th of next month" with the box ticked: first shipment 2026-12-15, not today; rule "1st of next month" with the box ticked: first shipment 2026-12-01, six days before the order.
- **Impact:** merchants who tick the box to ship the first box now still delay it for most of the month, or get shipments dated before the order, which skews fulfilment reports and cut-off handling.
- **Rebuild rule:** a fulfilment plan states the first shipment's timing explicitly (now, or a stated rule), and no shipment is dated before its order.

## DEF-082 The Midigator prevention alert refunds everything left on the charge, not the alert's amount
- **Status (2026-12-08):** Midigator has closed down as a business (JB). The other alert connections refund the alert's own amount (Optimalalerts 410 passes the webhook's amount; Transactclear 1106 the amount fetched from the provider), so the defect is Midigator-only and dead code unless a Midigator connection is still active in production (production read). Kept as a design lesson; not run locally.
- **Old:** the Midigator prevention-match handler (`libraries/connection/Midigator.php` 1242 onward) computes what is left on the charge (`max_refund_amount` = charge total less refunds so far) and passes it to `alert()` as the refund amount. The alert's own `amount` is not used. A partial dispute alert (for example 10.00 on a 50.00 charge) refunds 50.00; an alert on a partly refunded charge refunds the remainder.
- **Impact:** over-refunds on partial alerts; the outcome reported to the provider ("issued full refund") does not match the dispute.
- **Rebuild rule:** an alert refunds its own amount, capped at what is refundable; refunding the whole remainder is a stated merchant policy (FR-PAY-034).
- **To confirm:** post a `prevention_match` webhook with an amount below the charge total to the local copy.

## DEF-083 An alert recorded with "no refund" counts as refunded
- **Old:** `Sublyticsbilling::alert` (10514) always writes an alert charge row (type 5) whose total is the alert amount and sets its completion date (10645), whether or not a refund was sent; `Transaction_m::get_refund_total` (2138) counts type 5 with refunds. The screen and API (`Transaction::doAlert` 1803, field `refund_transaction`) and the RDR handler (`Midigator.php` 1321, refund false) use the same path; so do alerts whose refund was skipped by the "Alert Management" setting or a merchant-named rule, and alerts whose refund and fallback void both failed.
- **How partners reach it (2026-12-08):** alert partners such as Chargeblast integrate through the public API with merchant-issued credentials, so their alert recordings (including RDR credits and "not refunded" outcomes) go through `transaction/doAlert` and this path. This is the live alert defect.
- **Correct for:** an RDR credit (Visa's acquirer returned the money) and a refund the merchant made outside Vrio. **Wrong for:** an Ethoca or CDRN alert the merchant chose not to refund (outcome NOT_REFUNDED, left to become a chargeback), a skipped refund and a failed one: no money moved, yet refund totals and the refundable balance say it did; a later chargeback on the same charge counts the same money again.
- **Impact:** refund reports overstated; staff cannot refund what was never refunded; dispute losses double-counted.
- **Rebuild rule:** an alert states its resolution (refund now through Vrio; refunded outside Vrio; network credit; not refunded); only money that moved reaches the ledger (FR-PAY-034).
- **Confirmed 2026-12-08** on a running copy (sublytics 0a3a5a6db), `tools/oldsys/par_dis_alerts.py` case B (record `_diag/oldsys/par-dis-alerts.json`, not committed): on a 50.00 charge, `transaction/doAlert` with `refund_transaction` 0 answered "Alert processed and order cancelled" and wrote an alert row of 50.00 with a completion date; the amount counted as returned (as `get_refund_total` counts it) went from 0 to 50.00 with no money moved; a refund of 1.00 was then refused ("Cannot refund transaction", `transaction_refund_not_supported`); a chargeback of 50.00 was accepted, and the total counted as returned became 100.00 on a 50.00 charge. Control: a 1.00 refund on a fresh charge succeeded and counted 1.00.

## DEF-084 Alerts from provider connections never stop the disputed charge's pending shipment
- **Old:** `alert()` cancels the disputed subscription through `cancel_order_offer` (8947), which cancels shipments of unpaid charges only (8969 to 8973: `date_complete` empty). The disputed charge is paid, so its pending shipment stays. The screen and API path cancels it only when staff post `cancel_active_shipment` (`Transaction.php` 2897); the connection handlers (Midigator, closed; Optimalalerts; Transactclear) never do. Partners calling `transaction/doAlert` through the API must pass `cancel_active_shipment` themselves.
- **Impact:** goods ship after the issuer has reported fraud or a dispute and the merchant has refunded; Ethoca's guidance is to stop fulfilment as well as refund.
- **Rebuild rule:** every alert stops pending fulfilment for the disputed charge unless the merchant's alert policy says otherwise (FR-PAY-034).
- **Confirmed 2026-12-08** on a running copy, `tools/oldsys/par_dis_alerts.py` case C: an Optimalalerts `prevention_match` webhook on a 50.00 charge with one unposted shipment was processed by the `chargebacks` job into a 50.00 alert (refunded) and the subscription was cancelled; the charge's shipment stayed unposted (1 before, 1 after). Control: `transaction/doAlert` with `cancel_active_shipment` 1 on the same kind of charge cancelled its shipment (1 to 0).

## DEF-085 A non-USD charge fails with a server error when the exchange-rate service does not answer within 1 second
- **Old:** every charge converts its amounts to USD for reporting (`Sublyticsbilling::_convert_currency`, called from `_transaction_id` around 4022). For a non-USD currency, `Fixer::convertCurrency` uses the stored rate only if it is under 6 hours old (`needRateUpdate`); otherwise it calls fixer.io with a 1-second timeout (`Fixer::request`, `'timeout' => 1`). `request` catches only `GuzzleHttp\Exception\RequestException`; a timeout raises `ConnectException`, which in the installed Guzzle 7 extends `TransferException`, not `RequestException`, so it is not caught.
- **Impact:** whenever the stored rate is older than 6 hours and the rate service is slow or down, every EUR or GBP checkout fails with HTTP 500. If the same happens inside the renewal batch, the uncaught exception may stop the whole run and leave `batch_process_running` set (to confirm).
- **Confirmed 2026-12-08** on a running copy, `tools/oldsys/par_pay_034.py` case b: a EUR order on campaign 1 returned HTTP 500, "cURL error 28: Operation timed out after 1003 milliseconds" (`logs/log-2026-12-08.txt` 4350); the USD control on the same route was approved. The local copy has no route to fixer.io, so this is the production behaviour whenever the service does not answer in time.
- **Rebuild rule:** no outside call the charge does not need sits on the charge path; reporting conversion is a separate operation with a stated rate source and date (FR-FND-007; money contract addition 8).
- **Renewal batch, run 2026-12-08 12:20** (`tools/oldsys/par_def_085.py`): not reproduced, because fixer.io answered this time with a client error (an invalid local key) instead of timing out. A client error is a `RequestException`, so it is caught: the EUR renewal was charged with the stored rate, two days old, and the batch carried on. What happens therefore depends on how the service fails: a timeout fails the charge (HTTP 500 at checkout, seen 12:03); an error answer is absorbed and a stale rate is used silently, or a rate of 1 when none is stored (`convertCurrency`: `$rate ? $rate->rate : 1`), which books EUR amounts as the same number of USD in reporting. The batch under a timeout stays to confirm.

## DEF-086 A refunded and cancelled charge still ships its delayed shipment unless staff tick "cancel active shipment"
- **Old:** `cancel_order_offer` cancels shipments of unpaid charges only (`Sublyticsbilling.php` around 8969, `transactions.date_complete` empty). `Transaction::doRefund` cancels the charge's pending shipments only when `cancel_active_shipment` is posted (`Transaction.php` 2899); the field is off by default on the refund form, and API callers, partners included, must know to send it. A charge already paid whose shipment waits on a fulfilment delay, a date rule or grouping therefore keeps that shipment after a full refund and a cancel, and it is released when due.
- **Impact:** goods ship after the money was returned and the customer cancelled; the merchant loses the goods and the shipping, and stock reports count units that should be back on the shelf. Alerts have the same gap (DEF-084).
- **Confirmed 2026-12-08** on a running copy, `tools/oldsys/par_ful_refund_cancel.py`: offer 20 step 1 with a 48-hour fulfilment delay; `transaction/doRefund` for the full charge with `cancel_order_offer` 1: the subscription was cancelled and the shipment stayed pending (status 1), due 2026-12-10. Control with `cancel_active_shipment` 1: the shipment was cancelled (status 3).
- **Rebuild rule:** a shipment is released only if the invoice lines it fulfils are still paid when it is due; a refund or void stops the unreleased shipments it covers by default, "ship anyway" being a recorded choice (FR-FND-005 item 5, FR-PAY-026 item 7, FR-OFF-037).
- **Paste-ready draft (verified 2026-12-08 on a local copy):** "Found in code review of sublytics 0a3a5a6db and reproduced on a local copy: refunding a paid charge in full with cancel_order_offer=1 cancels the subscription but not the charge's pending shipment, because cancel_order_offer only cancels shipments of unpaid charges (Sublyticsbilling around line 8969) and Transaction::doRefund cancels shipments only when cancel_active_shipment is posted (around line 2899), which is off by default. A shipment held by a fulfilment delay is then released after the refund."
