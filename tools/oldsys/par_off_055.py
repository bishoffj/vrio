"""PAR-OFF-055: add a free shipment (order_offer/doAddShipment), with and without "reschedule".

Code reading (RewardUtil::add_order_offer_shipments 409-510): adds one free shipment after the last
shipment of the last successful charge. With reschedule, it is dated one cycle after that shipment
and the waiting charge's shipments are rescheduled from it; to confirm exactly which dates move
(does the waiting charge itself move?). Without reschedule, a reshipment of the last shipment.
Refused when the offer does not allow it. Setup (restored): offer 20 offer_add_shipment per case.
"""
import oldsys as o

OFFER, ITEM = "20", "1"


def case(reschedule):
    order = o.place_order(OFFER, ITEM)
    oo = order["order_offer_id"]
    before_ship, before_tx = o.shipments(oo), o.charges(oo)
    st, resp = o.api("order_offer/doAddShipment", {"order_offer_id": oo, "reschedule": reschedule})
    after_ship, after_tx = o.shipments(oo), o.charges(oo)
    moved_tx = [(b["transaction_id"], b["date_scheduled"], a["date_scheduled"]) for b in before_tx for a in after_tx
                if a["transaction_id"] == b["transaction_id"] and a["date_scheduled"] != b["date_scheduled"]]
    moved_ship = [(b["shipment_id"], b["date_scheduled"], a["date_scheduled"]) for b in before_ship for a in after_ship
                  if a["shipment_id"] == b["shipment_id"] and a["date_scheduled"] != b["date_scheduled"]]
    new_ship = [a for a in after_ship if a["shipment_id"] not in {b["shipment_id"] for b in before_ship}]
    return {"call": {"status": st, "response": str(resp)[:300]}, "before_shipments": before_ship, "after_shipments": after_ship,
            "charges_moved": moved_tx, "shipments_moved": moved_ship, "new_shipments": new_ship}


def run():
    result = {"scenario": "PAR-OFF-055"}
    orig = o.one(f"SELECT offer_add_shipment AS a FROM offers WHERE offer_id={OFFER}")["a"]
    try:
        o.sql(f"UPDATE offers SET offer_add_shipment=0 WHERE offer_id={OFFER}")
        result["not_allowed"] = case(1)
        o.sql(f"UPDATE offers SET offer_add_shipment=1 WHERE offer_id={OFFER}")
        result["reschedule"] = case(1)
        result["no_reschedule"] = case(0)
    finally:
        o.sql(f"UPDATE offers SET offer_add_shipment={orig if orig not in ('NULL', '') else 0} WHERE offer_id={OFFER}")

    def fmt(c):
        new = ", ".join(f"new #{s['shipment_id']} {s['date_scheduled']} (parent type {s['shipment_parent_type_id']})" for s in c["new_shipments"]) or "no new shipment"
        return (f"HTTP {c['call']['status']}; {new}; charges moved {c['charges_moved'] or 'none'}; "
                f"shipments moved {c['shipments_moved'] or 'none'}")
    na = result["not_allowed"]
    head = "PROBE CHECK: not refused when the offer disallows it" if na["new_shipments"] else "refused when not allowed"
    result["verdict"] = f"{head}. reschedule: {fmt(result['reschedule'])} | no reschedule: {fmt(result['no_reschedule'])}"
    return result
