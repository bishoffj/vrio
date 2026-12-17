"""SAL-003: does a cycle that is scheduled but not yet charged already show as a Sale?

Code reading (Sale_m 260-265): the Sale list keeps charge rows with transaction_attempt 1 and type 1 or 6; the filter
on date_complete is commented out (line 263). Checkout writes the next cycle's charge row with a future
date_scheduled, so it should be listed at once with status Scheduled (CASE in Sale_m 283). That would make the Vrio
doc's "one Sale per billing cycle" true before any money moves, with a Sale that is a forecast, not a sale.
Expected from code:
  (a) control: after checkout, cycle 1 listed as Paid
  (b) the scheduled cycle 2 is listed too, status Scheduled, total already set
"""
import oldsys as o
import sal_common as s

OFFER, ITEM = "20", "1"


def run():
    result = {"scenario": "SAL-003"}
    order = o.place_order(OFFER, ITEM)
    order_id = o.order_id_of(order["order_offer_id"])
    result["rows"] = s.charge_rows(order_id)
    result["sales"] = s.sales(order_id)
    if s.sales_failed(result["sales"]):
        result["verdict"] = f"PROBE INVALID: Sale list failed ({result['sales']})"
        return result
    cycles = s.by_cycle(result["sales"])
    one = cycles.get("1", [])
    if len(one) != 1 or one[0].get("status") != "Paid":
        result["verdict"] = f"PROBE INVALID: checkout did not list one Paid cycle 1 Sale ({result['sales']})"
        return result
    scheduled_rows = [r for r in result["rows"] if r["cycle"] == "2"]
    if not scheduled_rows:
        result["verdict"] = f"PROBE INVALID: checkout wrote no cycle 2 charge row ({result['rows']})"
        return result
    two = cycles.get("2", [])
    if two:
        result["verdict"] = (f"CONFIRMED: the unbilled cycle 2 is already listed as a Sale (status {two[0].get('status')}, "
                             f"total {two[0].get('total', two[0].get('price'))}, scheduled {scheduled_rows[0]['date_scheduled']}); "
                             "a Sale exists before any payment is attempted")
    else:
        result["verdict"] = "NOT AS READ: the scheduled cycle 2 charge row exists but is not listed as a Sale"
    return result
