"""DEF-085 in the renewal batch: a EUR renewal when the stored exchange rate is stale and the rate service times out.

Code reading: Fixer::convertCurrency calls fixer.io with a 1-second timeout when the stored rate is over 6 hours old;
Fixer::request catches only RequestException, and a timeout raises ConnectException (Guzzle 7), so the exception is
uncaught (checkout: HTTP 500, confirmed in par_pay_034's first run). Batch::process (188-277) sets
company.batch_process_running to 1, loops the due charges in transaction_id order, and sets it back to 0 only after
the loop; Batch::check_status stops later runs while it is 1.
Setup (restored): campaign 1 on a throwaway route with merchant N, a fresh EUR rate for the two signups, then the
rate made 2 days old. A EUR subscription's charge 2 is due first, a USD subscription's charge 2 after it.
Reading, to test:
  the EUR renewal raises the timeout inside the batch; the USD renewal after it is not processed;
  batch_process_running is left at 1, so the next process run does nothing (renewals stop for every merchant).
"""
import oldsys as o

OFFER, ITEM, CAMPAIGN = "20", "1", "1"


def charge_two(order_offer_id):
    return o.one("SELECT transaction_id, transaction_declined AS declined, date_complete, currency_id FROM transactions "
                 f"WHERE order_offer_id={int(order_offer_id)} AND transaction_cycle=2 AND transaction_type_id=1 "
                 "ORDER BY transaction_id LIMIT 1")


def cycle_three(order_offer_id):
    return o.one(f"SELECT COUNT(*) AS v FROM transactions WHERE order_offer_id={int(order_offer_id)} AND transaction_cycle=3")["v"]


def running():
    return o.one("SELECT batch_process_running AS v FROM company WHERE company_id=1")["v"]


def run():
    result = {"scenario": "DEF-085 renewal batch", "defect": "DEF-085"}
    merchants = o.card_merchants()
    if not merchants:
        result["verdict"] = "PROBE INVALID: no active merchant taking card type 2"
        return result
    n = merchants[0]
    campaign = o.one(f"SELECT payment_type_id, IFNULL(route_id,'NULL') AS route_id FROM campaigns WHERE campaign_id={CAMPAIGN}")
    rate_rows = o.sql("SELECT currency_rate_id, rate, date_modified FROM currency_rates "
                      "WHERE from_currency_code='EUR' AND to_currency_code='USD'")
    result["original"] = {"campaign": campaign, "rate_rows": rate_rows, "batch_running": running()}
    if result["original"]["batch_running"] != "0":
        result["verdict"] = "PROBE INVALID: batch_process_running is already 1 before the run"
        return result
    route_id = None
    try:
        if rate_rows:
            o.sql("UPDATE currency_rates SET rate=1.1, date_modified=NOW() WHERE from_currency_code='EUR' AND to_currency_code='USD'")
        else:
            o.sql("INSERT INTO currency_rates (from_currency_code, to_currency_code, rate, date_modified) VALUES ('EUR', 'USD', 1.1, NOW())")
        route_id = o.make_route(1, [n])
        o.sql(f"UPDATE campaigns SET payment_type_id=1, route_id={int(route_id)} WHERE campaign_id={CAMPAIGN}")
        euro = o.place_order(OFFER, ITEM, extra={"currency_id": "2"})
        dollar = o.place_order(OFFER, ITEM, extra={"currency_id": "1"})
        result["euro_charge_two_before"] = charge_two(euro["order_offer_id"])
        result["dollar_charge_two_before"] = charge_two(dollar["order_offer_id"])
        o.sql("UPDATE currency_rates SET date_modified=NOW() - INTERVAL 2 DAY WHERE from_currency_code='EUR' AND to_currency_code='USD'")
        o.sql(f"UPDATE transactions SET date_scheduled=NOW() - INTERVAL 2 DAY WHERE transaction_id={int(euro['next_charge'])}")
        o.sql(f"UPDATE transactions SET date_scheduled=NOW() - INTERVAL 1 DAY WHERE transaction_id={int(dollar['next_charge'])}")
        result["first_run_http_status"] = o.batch("process")
        result["euro_charge_two_after"] = charge_two(euro["order_offer_id"])
        result["euro_cycle_three_rows"] = cycle_three(euro["order_offer_id"])
        result["dollar_charge_two_after"] = charge_two(dollar["order_offer_id"])
        result["batch_running_after_first_run"] = running()
        result["second_run_http_status"] = o.batch("process")
        result["dollar_charge_two_after_second_run"] = charge_two(dollar["order_offer_id"])
        result["batch_running_after_second_run"] = running()
    finally:
        if running() != "0":
            o.sql("UPDATE company SET batch_process_running=0 WHERE company_id=1")
        o.sql(f"UPDATE campaigns SET payment_type_id={campaign['payment_type_id']}, route_id={campaign['route_id']} "
              f"WHERE campaign_id={CAMPAIGN}")
        if rate_rows:
            for row in rate_rows:
                o.sql(f"UPDATE currency_rates SET rate={row['rate']}, date_modified='{row['date_modified']}' "
                      f"WHERE currency_rate_id={int(row['currency_rate_id'])}")
        else:
            o.sql("DELETE FROM currency_rates WHERE from_currency_code='EUR' AND to_currency_code='USD'")
        if route_id:
            o.drop_route(route_id)

    euro_after, dollar_after = result["euro_charge_two_after"], result["dollar_charge_two_after"]
    facts = [f"first run HTTP {result['first_run_http_status']}",
             f"EUR charge 2 complete: {not euro_after['date_complete'].startswith('0000')}, declined {euro_after['declined']}, cycle 3 rows {result['euro_cycle_three_rows']}",
             f"USD charge 2 after first run complete: {not dollar_after['date_complete'].startswith('0000')}",
             f"batch_process_running after first run {result['batch_running_after_first_run']}",
             f"USD charge 2 after second run complete: {not result['dollar_charge_two_after_second_run']['date_complete'].startswith('0000')}"]
    stopped = dollar_after["date_complete"].startswith("0000") and result["batch_running_after_first_run"] == "1"
    stuck = result["dollar_charge_two_after_second_run"]["date_complete"].startswith("0000")
    if stopped and stuck:
        head = "DEF-085 CONFIRMED IN THE BATCH: the run stopped at the EUR renewal and the flag stayed set, so the next run processed nothing"
    elif stopped:
        head = "DEF-085 PARTLY: the run stopped at the EUR renewal; the next run recovered"
    else:
        head = "NOT AS READ: the batch carried on past the EUR renewal"
    result["verdict"] = head + ". " + "; ".join(facts)
    return result
