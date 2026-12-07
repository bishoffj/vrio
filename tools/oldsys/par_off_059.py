"""PAR-OFF-059: customer or staff cancels.

Code reading (cancel_order_offer 8947-9024): immediate; waiting charges cancelled,
status Cancelled with reason and who; nothing is billed afterwards.
Control: an uncancelled order with its charge due is billed by the same batch run.
"""
import oldsys as o

OFFER, ITEM = "20", "1"


def run():
    result = {"scenario": "PAR-OFF-059"}
    test = o.place_order(OFFER, ITEM)
    ctrl = o.place_order(OFFER, ITEM)
    status, resp = o.api("order_offer/doCancel", {"order_offer_id": test["order_offer_id"], "cancel_type_id": "1"})
    result["cancel_call"] = {"status": status, "response": str(resp)[:500]}
    o.make_due(test["next_charge"])
    o.make_due(ctrl["next_charge"])
    o.batch("process")
    t = o.charges(test["order_offer_id"])
    c = o.charges(ctrl["order_offer_id"])
    sub = o.one("SELECT oo.status_type_id, oo.cancel_type_id, oo.cancel_by, oo.date_cancel FROM orders_offer oo "
                f"WHERE oo.order_offer_id={test['order_offer_id']}")
    result.update({"test_charges": t, "control_charges": c, "test_subscription": sub})
    t2 = next(r for r in t if r["transaction_id"] == test["next_charge"])
    c2 = next(r for r in c if r["transaction_id"] == ctrl["next_charge"])
    if c2["date_complete"] == "0000-00-00 00:00:00":
        result["verdict"] = "PROBE INVALID: control charge was not billed by the batch run"
    elif (t2["date_cancelled"] != "0000-00-00 00:00:00" and t2["date_complete"] == "0000-00-00 00:00:00"
          and sub["status_type_id"] == "2" and not any(int(r["cycle"]) >= 2 and r["date_complete"] != "0000-00-00 00:00:00" for r in t)):
        result["verdict"] = f"MATCH: cancel is immediate, waiting charge cancelled, nothing billed (cancel_by {sub['cancel_by']})"
    else:
        result["verdict"] = "NOT AS READ: read the record"
    return result
