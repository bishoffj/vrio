"""PAR-FUL-012 / DEF-067: swapping and deleting items on a pending shipment.

Code reading: shipment/doSwapItem (swap_shipment_item 9791) takes any item, with no price change and no check that
the item belongs to the step. shipment/doDeleteItem with refund=1 (Shipment.php 1708-1741) refunds the whole
transaction_total of the item's charge, then deletes the item whatever the refund returned.
Setup (restored): offer 20 step 1 (offers_cycle 24) prepaid: 3 shipments per charge, 30 days apart.
Expected from code:
  (a) swap shipment 2's item for an item outside the offer        accepted; the charge is unchanged
  (b) delete shipment 3's item with refund                         the whole charge (all 3 shipments) refunded
  (c) the same on a charge already refunded in full                the refund fails, the item is deleted anyway
"""
import oldsys as o

OFFER, ITEM, STEP = "20", "1", "24"


def money(order_id):
    return o.sql("SELECT transaction_id, transaction_type_id AS type, transaction_total AS total, transaction_declined AS declined "
                 f"FROM transactions WHERE order_id={int(order_id)} ORDER BY transaction_id")


def items(shipment_id):
    return o.sql(f"SELECT shipment_item_id, item_id, quantity FROM shipments_items WHERE shipment_id={int(shipment_id)}")


def live_shipments(order_offer_id):
    return [s for s in o.shipments(order_offer_id) if (s["date_cancel"] or "0000").startswith("0000")]


def run():
    result = {"scenario": "PAR-FUL-012", "defect": "DEF-067"}
    orig = o.one("SELECT offer_cycle_multiple_shipments AS m, offer_cycle_multiple_shipments_count AS c, "
                 f"offer_cycle_multiple_shipments_interval AS i FROM offers_cycle WHERE offer_cycle_id={STEP}")
    other_item = o.one(f"SELECT item_id FROM items WHERE item_active=1 AND item_id<>{ITEM} ORDER BY item_id LIMIT 1")
    if not other_item:
        result["verdict"] = "PROBE INVALID: needs a second active item"
        return result
    try:
        o.sql("UPDATE offers_cycle SET offer_cycle_multiple_shipments=1, offer_cycle_multiple_shipments_count=3, "
              f"offer_cycle_multiple_shipments_interval=30 WHERE offer_cycle_id={STEP}")
        first = o.place_order(OFFER, ITEM)
        second = o.place_order(OFFER, ITEM)
    finally:
        o.sql(f"UPDATE offers_cycle SET offer_cycle_multiple_shipments={orig['m']}, offer_cycle_multiple_shipments_count={orig['c']}, "
              f"offer_cycle_multiple_shipments_interval={orig['i']} WHERE offer_cycle_id={STEP}")

    order_id = o.order_id_of(first["order_offer_id"])
    shipments = live_shipments(first["order_offer_id"])
    result["shipments"] = shipments
    if len(shipments) < 3:
        result["verdict"] = f"PROBE INVALID: expected 3 prepaid shipments, found {len(shipments)}"
        return result
    charge = next(r for r in money(order_id) if r["type"] == "1")
    result["charge"] = charge

    s2 = shipments[1]["shipment_id"]
    status, response = o.api("shipment/doSwapItem", {"shipment_id": s2, "item_id": other_item["item_id"],
                                                     "items_option_variation_id": "", "shipment_notes": "parity FUL-012"})
    result["a_swap"] = {"status": status, "response": str(response)[:200], "items": items(s2), "money": money(order_id)}

    s3 = shipments[2]["shipment_id"]
    item_row = items(s3)[0]
    status, response = o.api("shipment/doDeleteItem", {"id": item_row["shipment_item_id"], "refund": "1"})
    result["b_delete_with_refund"] = {"status": status, "response": str(response)[:200], "items": items(s3), "money": money(order_id)}

    order_two = o.order_id_of(second["order_offer_id"])
    shipments_two = live_shipments(second["order_offer_id"])
    charge_two = next(r for r in money(order_two) if r["type"] == "1")
    status, response = o.api("transaction/doRefund", {"transaction_id": charge_two["transaction_id"],
                                                      "refund_amount": charge_two["total"], "transaction_notes": "parity FUL-012"})
    result["c_refund_first"] = {"status": status, "response": str(response)[:200], "money": money(order_two)}
    target = items(shipments_two[2]["shipment_id"])[0]
    status, response = o.api("shipment/doDeleteItem", {"id": target["shipment_item_id"], "refund": "1"})
    result["c_delete_after_refund"] = {"status": status, "response": str(response)[:200],
                                       "items": items(shipments_two[2]["shipment_id"]), "money": money(order_two)}

    findings = []
    a = result["a_swap"]
    swapped = any(i["item_id"] == other_item["item_id"] for i in a["items"])
    findings.append(f"(a) CONFIRMED: shipment 2 now carries item {other_item['item_id']}, not part of the offer; charge {charge['total']} unchanged"
                    if swapped and a["money"][0]["total"] == charge["total"] else f"(a) NOT AS READ: {a['response']} items {a['items']}")
    b = result["b_delete_with_refund"]
    refunds = [m for m in b["money"] if m["type"] != "1" and m["transaction_id"] != charge["transaction_id"]]
    whole = refunds and abs(abs(float(refunds[-1]["total"])) - float(charge["total"])) < 0.005
    findings.append(f"(b) DEF-067 CONFIRMED: removing one of three prepaid shipments' item refunded {refunds[-1]['total']}, the whole charge"
                    if whole and not b["items"] else f"(b) NOT AS READ: refunds {refunds}; items left {b['items']}")
    c = result["c_delete_after_refund"]
    new_rows = len(c["money"]) - len(result["c_refund_first"]["money"])
    findings.append(f"(c) DEF-067 CONFIRMED: on a fully refunded charge the item was still deleted ({new_rows} new money rows; delete said: {c['response'][:80]})"
                    if not c["items"] else f"(c) NOT AS READ: item kept ({c['response']})")
    result["verdict"] = " / ".join(findings)
    return result
