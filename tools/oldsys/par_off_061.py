"""PAR-OFF-061 / DEF-035: prepaid, several shipments per charge.

Code reading (schedule 8050-8213): three shipments for a count of 3, the first on the charge
date, the others 30 days apart (or by the shipping date rule using the billing day).
Not covered here: two fulfilment connections (needs a second connection set up).
Setup (restored): offer 20 step 1 offer_cycle_multiple_shipments=1, count 3, interval 30.
"""
import oldsys as o

OFFER, ITEM = "20", "1"


def run():
    result = {"scenario": "PAR-OFF-061", "defect": "DEF-035"}
    orig = o.one("SELECT offer_cycle_multiple_shipments AS m, offer_cycle_multiple_shipments_count AS c, "
                 "offer_cycle_multiple_shipments_interval AS i FROM offers_cycle WHERE offer_cycle_id=24")
    try:
        o.sql("UPDATE offers_cycle SET offer_cycle_multiple_shipments=1, offer_cycle_multiple_shipments_count=3, "
              "offer_cycle_multiple_shipments_interval=30 WHERE offer_cycle_id=24")
        order = o.place_order(OFFER, ITEM, quantity="2")
        result["shipments"] = o.shipments(order["order_offer_id"])
        result["charges"] = o.charges(order["order_offer_id"])
    finally:
        o.sql(f"UPDATE offers_cycle SET offer_cycle_multiple_shipments={orig['m']}, offer_cycle_multiple_shipments_count={orig['c']}, "
              f"offer_cycle_multiple_shipments_interval={orig['i']} WHERE offer_cycle_id=24")
    ctrl = o.place_order(OFFER, ITEM)
    result["control_shipments"] = o.shipments(ctrl["order_offer_id"])
    live = [s for s in result["shipments"] if s["date_cancel"].startswith("0000")]
    result["verdict"] = (f"RECORDED. prepaid count 3, interval 30: {len(live)} shipments dated "
                         f"{[s['date_scheduled'] for s in live]}; next charge {next((r['date_scheduled'] for r in result['charges'] if r['cycle']=='2'), None)} | "
                         f"control (not prepaid): {len(result['control_shipments'])} shipment(s)")
    return result
