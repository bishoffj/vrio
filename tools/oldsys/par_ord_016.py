"""PAR-ORD-016: what an order update refuses, before and after the order is placed.

Code reading: order/doUpdate validates order_exists|order_can_edit|partial_order_update (Fields::order_update).
partial_order_update (MY_Form_validation 848) lets any field through on an unplaced order; on a placed order it
allows only order_discount, date_auto_capture, the address and card ids, is_test, create_cart, order_notes and
tracking fields. Sublyticsbilling::update_order (387): changing the email to one another customer already uses
moves the order, and its addresses, to that customer.
Expected from code:
  (a) placed order, email changed            refused ("cannot be edited once the order is complete: email")
  (b) placed order, is_test flipped          accepted: the order changes between test and live after it was placed
  (c) placed order, order_discount 5.00      accepted (recorded: whether any charge changes)
  (d) unplaced order, email of another customer   the order and its addresses move to that customer
"""
import time
import oldsys as o

OFFER, ITEM = "20", "1"


def unplaced_order(email):
    body = {
        "connection_id": "1", "campaign_id": "1",
        "offers": [{"offer_id": OFFER, "item_id": ITEM, "order_offer_quantity": "1"}],
        "email": email, "phone": "1234567890", "bill_fname": "John", "bill_lname": "Malone", "bill_organization": "ORG",
        "bill_country": "US", "bill_address1": "Address 1", "bill_city": "Denver", "bill_state": "FL", "bill_zipcode": "80014",
        "shipping_same": True, "shipping_profile_id": "15",
    }
    before = o.one("SELECT IFNULL(MAX(order_id),0) AS v FROM orders")["v"]
    status, response = o.api("order/doAdd", body)
    created = o.one(f"SELECT order_id, customer_id, date_ordered, customers_address_billing_id AS billing FROM orders "
                    f"WHERE order_id>{int(before)} ORDER BY order_id DESC LIMIT 1")
    return status, response, created


def order_row(order_id):
    return o.one("SELECT order_id, customer_id, is_test, IFNULL(order_discount,'NULL') AS order_discount, date_ordered, "
                 f"customers_address_billing_id AS billing FROM orders WHERE order_id={int(order_id)}")


def run():
    result = {"scenario": "PAR-ORD-016"}
    stamp = int(time.time())
    placed = o.place_order(OFFER, ITEM, email=f"parity+placed{stamp}@vriostagingtestorder.com")
    placed_id = o.order_id_of(placed["order_offer_id"])
    original = order_row(placed_id)
    result["placed_before"] = original
    result["charges_before"] = o.charges(placed["order_offer_id"])

    s, r = o.api("order/doUpdate", {"order_id": placed_id, "email": f"parity+changed{stamp}@vriostagingtestorder.com"})
    result["a_email"] = {"status": s, "response": str(r)[:300], "order": order_row(placed_id)}
    flipped = "0" if original["is_test"] == "1" else "1"
    s, r = o.api("order/doUpdate", {"order_id": placed_id, "is_test": flipped})
    result["b_is_test"] = {"status": s, "response": str(r)[:300], "order": order_row(placed_id)}
    o.api("order/doUpdate", {"order_id": placed_id, "is_test": original["is_test"]})
    s, r = o.api("order/doUpdate", {"order_id": placed_id, "order_discount": "5.00"})
    result["c_discount"] = {"status": s, "response": str(r)[:300], "order": order_row(placed_id),
                            "charges_after": o.charges(placed["order_offer_id"])}

    s, r, created = unplaced_order(f"parity+unplaced{stamp}@vriostagingtestorder.com")
    result["d_create"] = {"status": s, "response": str(r)[:300], "order": created}
    if not created or not created["date_ordered"].startswith("0000"):
        result["verdict"] = f"PROBE INVALID: no unplaced order created ({result['d_create']})"
        return result
    s, r = o.api("order/doUpdate", {"order_id": created["order_id"], "email": f"parity+placed{stamp}@vriostagingtestorder.com"})
    moved = order_row(created["order_id"])
    address_owner = o.one(f"SELECT customer_id FROM customers_address WHERE customer_address_id={int(created['billing'])}") if created["billing"] not in (None, "NULL", "0") else None
    result["d_email_of_other_customer"] = {"status": s, "response": str(r)[:300], "order": moved, "billing_address_owner": address_owner}

    findings = []
    a = result["a_email"]
    findings.append("(a) as read: email refused on a placed order" if a["status"] >= 400 else f"(a) NOT AS READ: {a['response'][:150]}")
    b = result["b_is_test"]
    findings.append(f"(b) CONFIRMED: a placed order's test flag changed from {original['is_test']} to {b['order']['is_test']} after placement"
                    if b["order"]["is_test"] == flipped else f"(b) refused or ignored: {b['response'][:150]}")
    c = result["c_discount"]
    changed = [x for x, y in zip(result["charges_before"], c["charges_after"]) if x != y]
    findings.append(f"(c) order discount on a placed order: stored {c['order']['order_discount']}; charges changed: {len(changed)} "
                    f"({c['response'][:80]})")
    d = result["d_email_of_other_customer"]
    if d["order"]["customer_id"] == original["customer_id"]:
        findings.append(f"(d) CONFIRMED: the unplaced order moved to the customer who owns that email (billing address owner now "
                        f"{(d['billing_address_owner'] or {}).get('customer_id')})")
    else:
        findings.append(f"(d) NOT AS READ: order customer {d['order']['customer_id']} ({d['response'][:120]})")
    result["verdict"] = " / ".join(findings)
    return result
