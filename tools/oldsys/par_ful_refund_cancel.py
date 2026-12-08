"""A paid charge whose shipment waits on a delay, refunded in full and its subscription cancelled.

Code reading: Sublyticsbilling::cancel_order_offer cancels shipments of unpaid charges only (around 8969:
transactions.date_complete empty). transaction/doRefund cancels pending shipments only when cancel_active_shipment is
posted (Transaction.php 2899); the field is off by default. So the delayed shipment of the refunded, paid charge
survives and is released when due.
Setup (restored): offer 20 step 1 (offers_cycle 24) fulfilment delay 48 hours, so charge 1's shipment waits 2 days.
Expected from code:
  (a) control: refund with cancel_order_offer 1 and cancel_active_shipment 1     shipment cancelled
  (b) refund with cancel_order_offer 1, no cancel_active_shipment                 subscription cancelled, shipment still waiting
"""
import oldsys as o

OFFER, ITEM, STEP = "20", "1", "24"


def first_charge(order_offer_id):
    return o.one("SELECT transaction_id, transaction_total AS total FROM transactions "
                 f"WHERE order_offer_id={int(order_offer_id)} AND transaction_cycle=1 AND transaction_type_id=1 ORDER BY transaction_id LIMIT 1")


def case(cancel_shipment):
    order = o.place_order(OFFER, ITEM)
    order_offer_id = order["order_offer_id"]
    charge = first_charge(order_offer_id)
    before = o.shipments(order_offer_id)
    body = {"transaction_id": charge["transaction_id"], "refund_amount": charge["total"], "cancel_order_offer": "1",
            "transaction_notes": "parity refund and cancel"}
    if cancel_shipment:
        body["cancel_active_shipment"] = "1"
    status, response = o.api("transaction/doRefund", body)
    return {"charge": charge, "shipments_before": before, "refund": {"status": status, "response": str(response)[:250]},
            "subscription": o.subscription(order_offer_id), "shipments_after": o.shipments(order_offer_id)}


def waiting(rows):
    return [s for s in rows if (s["date_cancel"] or "0000").startswith("0000") and s["shipment_status_id"] in ("1", "5", "8")]


def run():
    result = {"scenario": "Refund and cancel with a delayed shipment", "related": ["DEF-084", "FR-FND-005 item 5"]}
    original = o.one(f"SELECT IFNULL(fulfillment_delay,'NULL') AS v FROM offers_cycle WHERE offer_cycle_id={STEP}")["v"]
    result["original_delay"] = original
    try:
        o.sql(f"UPDATE offers_cycle SET fulfillment_delay=48 WHERE offer_cycle_id={STEP}")
        result["a_control_cancel_shipment"] = case(True)
        result["b_default"] = case(False)
    finally:
        o.sql(f"UPDATE offers_cycle SET fulfillment_delay={original} WHERE offer_cycle_id={STEP}")

    a, b = result["a_control_cancel_shipment"], result["b_default"]
    if not waiting(a["shipments_before"]) or a["refund"]["status"] >= 400:
        result["verdict"] = f"PROBE INVALID: control had no waiting shipment or the refund failed ({a['refund']}; {a['shipments_before']})"
        return result
    findings = []
    findings.append("(a) control: with cancel_active_shipment the waiting shipment was cancelled"
                    if not waiting(a["shipments_after"]) else f"(a) NOT AS READ: still waiting {waiting(a['shipments_after'])}")
    if b["subscription"]["status_type_id"] == "2" and waiting(b["shipments_after"]):
        shipment = waiting(b["shipments_after"])[0]
        findings.append(f"(b) CONFIRMED: refunded in full and subscription cancelled, but the shipment still waits for release on "
                        f"{shipment['date_scheduled']}")
    else:
        findings.append(f"(b) NOT AS READ: subscription {b['subscription']['status_type_id']}, waiting {waiting(b['shipments_after'])}")
    result["verdict"] = " / ".join(findings)
    return result
