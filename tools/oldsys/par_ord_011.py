"""PAR-ORD-011: staff add an offer to an existing order.

Code reading: Order::doAddOffer is commented out (Order.php 2215); the form `order_offers` posts to
Order_offer::doAdd, which calls Sublyticsbilling::add_order_offers (1176). That creates the new subscription
(_order_offers) and a note, and returns; it creates no charge and schedules none. Its sibling
add_order_offer_offers carries the comment "NEED TO ACTUALLY ADD IT TO THE NEXT CHARGE HERE" and returns
"Offer successfully added to next charge".
Expected from code: the added subscription exists, with no charge now, no scheduled charge, and nothing added to
the existing subscription's next charge.
"""
import oldsys as o

OFFER, ITEM = "20", "1"


def run():
    result = {"scenario": "PAR-ORD-011"}
    order = o.place_order(OFFER, ITEM)
    order_id = o.order_id_of(order["order_offer_id"])
    before = o.sql(f"SELECT order_offer_id FROM orders_offer WHERE order_id={int(order_id)}")
    next_charge_before = o.one(f"SELECT transaction_total AS total FROM transactions WHERE transaction_id={int(order['next_charge'])}")
    status, response = o.api("order_offer/doAdd", {"order_id": order_id, "order_notes": "parity ORD-011",
                                                   "offers": [{"offer_id": OFFER, "item_id": ITEM, "order_offer_quantity": "1"}]})
    result["add"] = {"status": status, "response": str(response)[:400]}
    after = o.sql(f"SELECT order_offer_id, status_type_id FROM orders_offer WHERE order_id={int(order_id)}")
    added = [r for r in after if r["order_offer_id"] not in {b["order_offer_id"] for b in before}]
    result["added_subscriptions"] = added
    result["added_charges"] = [o.charges(r["order_offer_id"]) for r in added]
    result["existing_next_charge_total"] = {"before": next_charge_before["total"],
        "after": o.one(f"SELECT transaction_total AS total FROM transactions WHERE transaction_id={int(order['next_charge'])}")["total"]}
    if not added:
        result["verdict"] = f"NOT AS READ: no subscription was added ({result['add']})"
        return result
    no_charges = all(not c for c in result["added_charges"])
    unchanged = result["existing_next_charge_total"]["before"] == result["existing_next_charge_total"]["after"]
    if no_charges and unchanged:
        result["verdict"] = ("CONFIRMED: the added offer became a subscription with no charge, no scheduled charge, and nothing "
                             f"added to the existing next charge (API said: {result['add']['response'][:120]})")
    else:
        result["verdict"] = (f"NOT AS READ: charges on the added subscription {result['added_charges']}; "
                             f"existing next charge {result['existing_next_charge_total']}")
    return result
