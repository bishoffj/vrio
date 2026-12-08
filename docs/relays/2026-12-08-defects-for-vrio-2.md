# Defect in Vrio CRM (sublytics) reproduced on a local copy — 2026-12-08 (second file)

For the Vrio team and the AI agents working in the `sublytics` repository. One defect, found by reading the code and then reproduced on a local running copy. It follows the twelve sent earlier today.

## How it was found and reproduced

- **Code:** `sublytics` at commit `0a3a5a6db` (2026-11-18). Line references are approximate ("around").
- **Running copy:** Vrio's own Docker stack on that commit with the QA seed applied. Setup and checks went through the legacy API (seeded API user 2) and SQL in the MySQL container; the bulk step was done on the staff screen, signed in as the local dev admin.
- **Cards:** offline test cards only; nothing reached a gateway. No production data was read or changed.

## DEF-088 Bulk reactivate skips the past-expiry check: it reports success, and the next expiry run expires the subscription again

**Impact:** staff are told a reactivation succeeded; the subscription is expired again at the next expiry run and its restored charge is cancelled, with nothing telling staff. If the expiry run did not catch it, the subscription would bill past the end date the merchant set.

**Where:** `MY_Form_validation::order_offer_reactivate`; `Bulk_update::reactivate` (around 454) and `Bulk_update::doReactivate` (around 521); `Sublyticsbilling::reactivate_order_offer` (around 9047).

**What happens:** `order_offer_reactivate` refuses a subscription whose offer has an expiry period (`offers.expired_timeframe_id`) and whose `date_expiration` has passed, unless `reset_expiration` is posted. That check is wrapped in `isset($_POST['order_offer_id'])`. The single action (`order_offer/doReactivate`) posts `order_offer_id`, so the check runs. The bulk screen posts a list of ids (`id[]`, then `ids`), so the check is skipped: the preview counts the subscription as available and `reactivate_order_offer` goes ahead. The other checks in the rule (connection level, valid card, status cancelled or expired, offer active) run on both paths.

**Reproduced:**
1. Offer with an expiry period; two subscriptions on it with `date_expiration` in the past; both cancelled through `order_offer/doCancel`.
2. **Control:** `order_offer/doReactivate` on the first, without `reset_expiration`: refused, "The order offers expiration date is in the past. You cannot reactivate without passing the reset expiration flag."
3. **Bulk:** the second selected on the subscriptions list, Reactivate, "Reactivate Now" typed: the preview said "You are attempting to reactivate 1 order offer"; the run reported "1 Success — Order offer is reactivated and any cancelled transactions were reset". The subscription became Active and its waiting charge was restored; its expiry date had moved to the previous day, still in the past.
4. `POST /batch/expire`: the subscription was set to Expired and the restored charge cancelled.

**Suggested fix:** apply the past-expiry check whatever the request shape (for example, pass a flag into `order_offer_reactivate` rather than reading `$_POST['order_offer_id']`), and have bulk reactivate refuse such subscriptions with the same message, or offer the reset-expiration option on the bulk form.
