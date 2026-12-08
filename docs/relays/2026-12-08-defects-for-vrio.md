# Defects in Vrio CRM (sublytics) reproduced on a local copy — 2026-12-08

For the Vrio team and the AI agents working in the `sublytics` repository. Twelve defects, each found by reading the code and then reproduced on a local running copy. Ordered by impact, money first.

## How these were found and reproduced

- **Code:** `sublytics` at commit `0a3a5a6db` (2026-11-18). File and line references are to that commit; lines are approximate ("around") where the code may have moved.
- **Running copy:** Vrio's own Docker stack (`./local_development.sh start -d`) on that commit, with the QA seed applied (`playwright/setup/seeds/update-data.sql`, then `data.sql`). Calls went through the legacy API as the seeded API user (user 2), SQL was read and set with `docker exec` into the MySQL container, and batch jobs were run with `POST /batch/<job>`.
- **Cards:** only the offline test cards (`4111222233334444` approves, `...5555` declines). Each gateway library fakes the response for these, so nothing reached a gateway. Test-card orders are flagged test and skip stock, tax commit, merchant volume and subscription-capacity checks; none of the defects below depend on those.
- **No production data** was read or changed. Where a defect's reach in production is unknown, the entry says so.
- **Two local differences** that do not affect these results but are worth knowing: the local MySQL runs on UTC while production's clusters use US/Eastern; and the local stack needs `composer install` and the `/admin/cron/instance_id` SSM parameter before batch jobs run.

Each entry gives: where it is, what happens, how it was reproduced (with a control run that behaved normally), and a suggested fix for the team to judge.

## Summary

| # | ID | Defect | Impact |
|---|---|---|---|
| 1 | DEF-067 | Deleting one shipment item "with refund" refunds the whole charge, and deletes the item even when the refund fails | over-refunds |
| 2 | DEF-059 | Staff retry of a declined subscription charge skips every pre-charge check and takes any merchant ID | charges on switched-off or over-limit merchants |
| 3 | DEF-085 | A non-USD charge fails with HTTP 500 when the exchange-rate service is slow | EUR and GBP checkouts fail |
| 4 | DEF-054 | Volume routing with a merchant that has no processing limit set | a route can refuse every checkout |
| 5 | DEF-050 | Child-merchant retry ignores stop codes and dunning, and two merchants naming each other retry hourly with no limit | unlimited retries; dunning skipped |
| 6 | DEF-072 | "Always Store Discount" lets a discount code work on any offer | unintended discounts |
| 7 | DEF-063 | Gift cards and store credit can be edited or deleted after use, with no history | balances change or vanish |
| 8 | DEF-086 | A refunded and cancelled charge still ships its delayed shipment | goods shipped after refund |
| 9 | DEF-084 | Alerts from provider connections never stop the disputed charge's pending shipment | goods shipped after an alert |
| 10 | DEF-076 | Deleting an item strips it from every offer step, campaign, bundle and discount, while renewals keep charging for it | renewals and shipments with no product |
| 11 | DEF-074 | A batch job that stops part way leaves its lock set; renewals stop silently | billing stops for the tenant |
| 12 | DEF-087 | Shipment item lists and exports show a monthly linked item's name with the bought item's SKU | warehouse picks the wrong product |

---

## 1. DEF-067 Deleting one shipment item "with refund" refunds the whole charge

**Where:** `Shipment::doDeleteItem` (around 1708 to 1741).

**What happens:** with `refund=1`, it refunds the full `transaction_total` of the item's charge (around 1737), then deletes the item (around 1741) whatever the refund returned. A charge that paid for several items, shipping and tax, or several prepaid shipments, is refunded in full for one item; a failed refund still removes the item with nothing recorded.

**Reproduced:** on a prepaid charge of 20.00 paying for three shipments, `shipment/doDeleteItem` with `refund=1` on the third shipment's item refunded 20.00, the whole charge, and deleted the item. On another order whose charge was already refunded in full, the same call answered "Shipment item successfully deleted" and removed the item although no refund was possible.

**Suggested fix:** refund only that item's share (price, plus its share of tax and shipping by a stated rule), and delete the item only if the refund succeeds, in one transaction.

---

## 2. DEF-059 Staff retry of a declined subscription charge skips every pre-charge check

**Where:** `Sale::doReprocess` → `Sublyticsbilling::reprocess` (around 4242 to 4360); validation `Fields::sale_reprocess`, `sale_can_reprocess`.

**What happens:** for a recurring charge, `reprocess` re-creates the transaction with `schedule_transaction`, writes the posted `merchant_id` straight onto it, and calls `process()`. `transaction_can_process` is never run, so merchant active, processing limit, daily rebill limit, rebill BIN profile and consent-required checks are all skipped. The validation checks the sale, not the merchant. The API takes any merchant ID.

**Reproduced:** a declined renewal (offer with no dunning profile, so the subscription was cancelled) retried with `sale/doReprocess` naming merchant 2 while merchant 2 was switched off: charged and approved on merchant 2. Control naming the charge's own merchant: approved, and the cancelled subscription was reactivated.

**Not checked:** whether the staff screen offers only active merchants.

**Suggested fix:** run `transaction_can_process` (or the same checks) before `process()` in `reprocess`, and validate the posted merchant.

---

## 3. DEF-085 A non-USD charge fails with HTTP 500 when the exchange-rate service does not answer within 1 second

**Where:** `Sublyticsbilling::_convert_currency` (called from `_transaction_id` around 4022); `Fixer::convertCurrency`, `needRateUpdate`, `Fixer::request` (`'timeout' => 1`).

**What happens:** every charge converts its amounts to USD for reporting. For a non-USD currency the stored rate is used only if under 6 hours old; otherwise fixer.io is called with a 1-second timeout. `request` catches only `GuzzleHttp\Exception\RequestException`. A timeout raises `ConnectException`, which in the installed Guzzle 7 extends `TransferException`, not `RequestException`, so it is not caught and the charge fails.

**Reproduced:** a EUR order returned HTTP 500, "cURL error 28: Operation timed out after 1003 milliseconds" (local copy has no route to fixer.io, which is the same as the service not answering in time). The USD control on the same route was approved.

**Related behaviour seen:** when fixer.io answers with an error instead of timing out, the error is caught and the stored rate is used silently, however old; with no stored rate, `convertCurrency` uses a rate of 1 (`$rate ? $rate->rate : 1`), booking EUR amounts as the same number of USD in reporting.

**Not checked:** a timeout inside the renewal batch (could not be forced locally); it may stop the run and leave `batch_process_running` set (see DEF-074).

**Suggested fix:** take the conversion off the charge path (convert after the charge, or from a rate refreshed by a scheduled job); catch `TransferException`/`GuzzleException`; never fall back to a rate of 1.

---

## 4. DEF-054 Volume routing with a merchant that has no processing limit set

**Where:** `Routing::volume` (around 633 to 690); `Route_m::get_route_merchants`; `_perc` (around 891).

**What happens:** each merchant is weighted by its processing limit minus month-to-date revenue. Merchants not enforcing a limit stay candidates with an empty limit, giving zero or negative weight. A route whose merchants have no limit refuses every checkout ("No volume remaining on payment router"); a merchant without a limit on a mixed route never gets volume.

**Reproduced:** campaign on a volume route with merchants 1 and 2, ten orders per case. Both with limits of 100000: both picked. Merchant 2 with no limit: never picked. Neither with a limit: all ten orders refused with "No volume remaining".

**Suggested fix:** decide and state what "no limit" means for volume routing (for example, equal share or excluded with a warning) and refuse to save a route the rule cannot handle.

---

## 5. DEF-050 Child-merchant retry ignores stop codes and dunning, and can loop hourly

**Where:** `schedule_transaction` (around 5478 to 5490; stop codes and hard declines checked later, around 5536); `_transaction_id` (around 4031). The child-merchant setting on a route row and the offer's route are not shown on the screens.

**What happens:** a declined card renewal whose offer route names a child merchant is retried on the child one hour later, before stop codes and hard declines are checked. The retry counts as attempt 2, so if it declines, dunning resumes at step 2 and step 1 never runs. If the child's route row names a child, the two merchants retry each other hourly with no limit.

**Reproduced (two merchants on the same gateway library, so the decline card declines on both):**
- The child's retry ran at the next full hour, ahead of the dunning profile (control without a child: attempt 2 on the original merchant at the profile's step 1 date).
- When the child's retry declined, the subscription was cancelled with no further attempt: dunning moved to step 2, which the one-step profile lacks, so its only step never ran.
- With merchant 2's row naming merchant 1 as its child: attempts ran 1 on merchant 1, 2 on merchant 2, 3 on merchant 1, 4 on merchant 2 (pending at the next full hour), all declined, dunning never reached.

**Not checked:** whether any production merchant uses offer routes with child merchants. A read of production route rows with a child merchant set would answer it.

**Suggested fix:** run stop-code and hard-decline checks before any retry; count child retries inside the dunning profile's steps; refuse a child that leads back to the parent.

---

## 6. DEF-072 "Always Store Discount" lets a discount code work on any offer

**Where:** `Discount_m::discount_offer_by_code` (around 590 to 640, restrictions around 592 to 623); `Sublyticsbilling::valid_discount_code` (around 5938).

**What happens:** the offer and item restrictions on a discount code, and the active-offer and active-item checks, apply only when tenant setting `company_setting_1` ("Always Store Discount") is off. With it on, any active code with the right text is found for any offer, and `valid_discount_code` does not check the offer either.

**Reproduced:** a seeded code made non-global and linked to offer 1 only. Setting off: not applied on offer 20 (control linked to offer 20: applied, 2.00). Setting on: applied on offer 20 (2.00).

**Suggested fix:** apply the offer and item restrictions regardless of the setting; the setting should only decide whether an unapplied code is stored.

---

## 7. DEF-063 Gift cards and store credit can be edited or deleted after use

**Where:** `Gift_card_m` (balance around 225 to 250); `Gift_card::doEdit` (around 371), `Gift_card::doDelete` (around 495); `Order::doEditReward` (around 1604), `doDeleteReward` (around 1854).

**What happens:** a gift card's balance is recomputed from its total less uses plus returns. Staff can change the total of a used card, changing its balance after the fact, and can delete a used card. Store credit rows can be edited and deleted the same way. Nothing records why.

**Reproduced:** a 50.00 card with 10.00 used (balance 40.00). `gift_card/doEdit` to 30.00 was accepted and the balance became 20.00 with no entry recording it; 5.00 was refused (below usage). `gift_card/doDelete` removed the card and its use rows, while the order's charge still records 10.00 paid by gift card.

**Suggested fix:** once used, refuse edits to the total and deletion; make corrections adjustment entries with a reason and user.

---

## 8. DEF-086 A refunded and cancelled charge still ships its delayed shipment

**Where:** `cancel_order_offer` (around 8969, cancels shipments of unpaid charges only); `Transaction::doRefund` (around 2899, cancels shipments only when `cancel_active_shipment` is posted, off by default).

**What happens:** a paid charge whose shipment waits on a fulfilment delay, date rule or grouping keeps that shipment after a full refund with cancel, and it is released when due. API callers, partners included, must know to send `cancel_active_shipment`.

**Reproduced:** offer step with a 48-hour fulfilment delay; `transaction/doRefund` for the full charge with `cancel_order_offer=1`: subscription cancelled, shipment still pending and due two days later. Control with `cancel_active_shipment=1`: shipment cancelled.

**Suggested fix:** when a charge is refunded in full (or voided), cancel its unreleased shipments by default; make "ship anyway" the explicit option.

---

## 9. DEF-084 Alerts from provider connections never stop the disputed charge's pending shipment

**Where:** `alert()` → `cancel_order_offer` (around 8947; unpaid-charge shipments only, around 8969 to 8973); `Transaction.php` (around 2897, `cancel_active_shipment`); connection handlers for Optimalalerts and Transactclear (and Midigator).

**What happens:** the disputed charge is paid, so `cancel_order_offer` leaves its pending shipment. The screen and API path cancel it only when `cancel_active_shipment` is posted; the connection handlers never post it.

**Reproduced:** an Optimalalerts `prevention_match` webhook on a 50.00 charge with one unposted shipment was processed by the `chargebacks` job into a refunded alert and a cancelled subscription; the shipment stayed unposted. Control: `transaction/doAlert` with `cancel_active_shipment=1` cancelled the shipment.

**Suggested fix:** have every alert path cancel the disputed charge's unreleased shipments by default (a merchant setting can turn it off).

---

## 10. DEF-076 Deleting an item strips it from the catalogue while renewals keep charging for it

**Where:** `Item::doDelete` → `Item_m::delete` (around 203); API `item/doDelete` validates no form. Foreign keys on `items(item_id)`: `offers_cycle.item_id` ON DELETE SET NULL (`FK_oc_item_id`, `docker/mysql/vrio_latest.sql` around 4170); ON DELETE CASCADE from `products_item`, `discounts_items`, `campaigns_items`, `offers_items`, `items_swaps`, `items_tags`, `items_cost_history`, `routes_merchants_items`, `reward_profiles_items`, `items_links` and the connection item map (migration vrio_4140), with further cascades from `campaigns_items` and `offers_items`.

**What happens:** the item row is deleted with no check of use. Charges and offer steps join items with LEFT JOIN, so a waiting renewal still charges with an `item_id` pointing at nothing. The schema then sets the item to NULL on every offer step that sold it and deletes it from campaigns, offers, bundles, discounts, swaps, routing by item and cost history. Re-creating the item restores none of that.

**Reproduced:**
- Deleted the (non-shippable) item a renewal step sells: the waiting renewal was charged 15.00 (control 15.00), `transactions.item_id` pointing at no row; subscription stayed active.
- Deleted a shippable item a renewal step sells: the renewal was charged 15.00 and a shipment was still created, pending post, whose line has no item name and no SKU (control: name and SKU present).
- Afterwards, offer steps that sold the item had `item_id` NULL and the item's offer item, campaign item, discount item, swap and routing rows were gone (restored locally only by re-applying the QA seed).

**Suggested fix:** refuse to delete an item (or category) while any offer step, subscription, waiting charge, campaign or bundle uses it, and offer deactivation instead; consider `ON DELETE RESTRICT` for these keys.

---

## 11. DEF-074 A batch job that stops part way leaves its lock set; renewals stop silently

**Where:** `Batch::process` (flag set around 210, cleared around 263; same pattern for the other jobs); `Batch::check_status` (around 1318 to 1352); `Appprocess.php` (around 518, resets connection fetch flags only).

**What happens:** each job sets a `company.*_running` flag at start and clears it at the end. While a flag is set, `check_status` logs, emails the notifications address (not for every job) and stops, before the run is recorded in `cron_activity`. No code resets a stale company flag, so after a run that dies part way the job (renewals included) does not run again until someone clears the flag on the tenant record.

**Reproduced:** with `batch_process_running=1` and one renewal due, two `batch/process` runs answered HTTP 200, charged nothing, left the flag at 1 and wrote no `cron_activity` row. With the flag cleared, one run charged the renewal and cleared the flag. (The email could not be observed locally.)

**Question for the team:** how does operations notice and clear a stale flag in production today?

**Suggested fix:** store a start time (or lease expiry) with the flag and treat a lock older than the job's maximum run time as stale; record skipped runs in `cron_activity`; alarm when a job has not completed within its expected interval.

---

## 12. DEF-087 Shipment item lists and exports show a monthly linked item's name with the bought item's SKU

**Where:** `Fields::shipment_item` (around 60646 to 60698); `Shipment_item_search_m` (around 169 to 172); also `Shipment_m::get_all_item` (around 2001). Reached by `shipment_item/index` (API) and the `/shipment_item/` export (`Batch.php` around 3651).

**What happens:** an item can be linked to another item for a month (`items_links`). Billing and shipment creation ignore the link, but the shipment item list and export take the name, description, additional description and image from the linked item for the month of the shipment's scheduled date, while the SKU, item ID and shipment row stay the bought item's.

**Reproduced:** with no link, the list for a shipment of "QA Shippable" showed "QA Shippable". With that item linked to "QA Not Shippable" for the shipment's month, the list showed "QA Not Shippable" and its description, with SKU `qa_shippable_item`; `shipments_items` still held the bought item.

**Suggested fix:** either apply the monthly link to the shipment line itself (item and SKU together, so stock follows what ships) or show both items clearly; never mix one item's name with another's SKU.
