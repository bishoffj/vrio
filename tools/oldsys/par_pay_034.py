"""PAR-PAY-034: the currency of a charge routed to a merchant that does not take it.

Code reading: valid_order_currency (MY_Form_validation 2449-2474) checks the posted currency against the merchant's
allowed currencies only when a merchant is posted or the campaign has a fixed merchant. On a route nothing checks
it (Routing::route_merchants). In _merchant (Sublyticsbilling 4136-4144) the route's own currency, when set, replaces
the posted one.
Setup (restored): campaign 1 switched to a throwaway route with one merchant N; N's allowed currencies without EUR (2);
a fresh EUR to USD rate stored, so the charge does not call the exchange-rate service (it times out locally, DEF-085).
Expected from code:
  (a) control: USD (1) on the route                 approved in currency 1 on N
  (b) EUR (2) on the route                          approved in currency 2 on N (no check)
  (c) EUR (2) with merchant N posted                refused: invalid currency for merchant
  (d) route currency set to USD, EUR posted         approved in currency 1 (the route's currency wins)
"""
import oldsys as o

OFFER, ITEM, CAMPAIGN = "20", "1", "1"


def attempt(extra):
    try:
        order = o.place_order(OFFER, ITEM, extra=extra)
        return {"charge": o.charge_merchant(order["order_offer_id"])}
    except RuntimeError as error:
        return {"refused": str(error)[:300]}


def run():
    result = {"scenario": "PAR-PAY-034"}
    merchants = o.card_merchants()
    if not merchants:
        result["verdict"] = "PROBE INVALID: no active merchant taking card type 2"
        return result
    n = merchants[0]
    result["merchant"] = n
    euro_rows = o.sql(f"SELECT merchant_currency_id, date_created, created_by FROM merchants_currency "
                      f"WHERE merchant_id={int(n)} AND currency_id=2")
    campaign = o.one(f"SELECT payment_type_id, IFNULL(route_id,'NULL') AS route_id FROM campaigns WHERE campaign_id={CAMPAIGN}")
    result["original"] = {"euro_rows": euro_rows, "campaign": campaign}
    rate_rows = o.sql("SELECT currency_rate_id, rate, date_modified FROM currency_rates "
                      "WHERE from_currency_code='EUR' AND to_currency_code='USD'")
    result["original"]["rate_rows"] = rate_rows
    route_id = None
    try:
        if rate_rows:
            o.sql("UPDATE currency_rates SET rate=1.1, date_modified=NOW() WHERE from_currency_code='EUR' AND to_currency_code='USD'")
        else:
            o.sql("INSERT INTO currency_rates (from_currency_code, to_currency_code, rate, date_modified) VALUES ('EUR', 'USD', 1.1, NOW())")
        o.sql(f"DELETE FROM merchants_currency WHERE merchant_id={int(n)} AND currency_id=2")
        route_id = o.make_route(1, [n])
        o.sql(f"UPDATE campaigns SET payment_type_id=1, route_id={int(route_id)} WHERE campaign_id={CAMPAIGN}")
        result["a_control_usd"] = attempt({"currency_id": "1"})
        result["b_euro_on_route"] = attempt({"currency_id": "2"})
        result["c_euro_merchant_posted"] = attempt({"currency_id": "2", "merchant_id": n})
        o.sql(f"UPDATE routes SET currency_id=1 WHERE route_id={int(route_id)}")
        result["d_route_currency_wins"] = attempt({"currency_id": "2"})
    finally:
        o.sql(f"UPDATE campaigns SET payment_type_id={campaign['payment_type_id']}, route_id={campaign['route_id']} "
              f"WHERE campaign_id={CAMPAIGN}")
        for row in euro_rows:
            o.sql(f"INSERT INTO merchants_currency (merchant_currency_id, merchant_id, currency_id, date_created, created_by) "
                  f"VALUES ({int(row['merchant_currency_id'])}, {int(n)}, 2, '{row['date_created']}', {int(row['created_by'])})")
        if route_id:
            o.drop_route(route_id)
        if rate_rows:
            for row in rate_rows:
                o.sql(f"UPDATE currency_rates SET rate={row['rate']}, date_modified='{row['date_modified']}' "
                      f"WHERE currency_rate_id={int(row['currency_rate_id'])}")
        else:
            o.sql("DELETE FROM currency_rates WHERE from_currency_code='EUR' AND to_currency_code='USD'")

    def charged(record, currency):
        c = record.get("charge")
        return c and c["merchant_id"] == n and c["currency_id"] == currency and c["declined"] == "0"

    if not charged(result["a_control_usd"], "1"):
        result["verdict"] = f"PROBE INVALID: control not approved in USD on N: {result['a_control_usd']}"
        return result
    findings = ["(a) control approved in USD on N"]
    findings.append("(b) CONFIRMED: approved in EUR on a merchant that does not take EUR (no check on a route)"
                    if charged(result["b_euro_on_route"], "2") else f"(b) NOT AS READ: {result['b_euro_on_route']}")
    c = result["c_euro_merchant_posted"]
    findings.append("(c) as read: refused when the merchant is posted" if "refused" in c and "currency" in c["refused"].lower()
                    else f"(c) NOT AS READ: {c}")
    findings.append("(d) CONFIRMED: the route's USD replaced the posted EUR without notice"
                    if charged(result["d_route_currency_wins"], "1") else f"(d) NOT AS READ: {result['d_route_currency_wins']}")
    result["verdict"] = " / ".join(findings)
    return result
