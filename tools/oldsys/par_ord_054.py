"""PAR-ORD-054 / DEF-063: editing and deleting a gift card after it has been used.

Code reading: the balance is computed as the card's total minus its uses (Gift_card_m 225), so editing the total
after use changes the balance after the fact; the edit form refuses a total below the amount used (field help:
"Must be greater than current usage"). Delete (Gift_card::doDelete 495) checks only that the card exists and
removes the row. To confirm: what is left of its uses and the orders that used it.
Steps: a 50.00 card; an order applying 10.00 of it; then
  (b) total edited to 30.00          balance becomes 20.00, with no record of the change in the uses
  (c) total edited to 5.00           refused (below the 10.00 used)
  (d) card deleted                   card row gone; the use row and the order's applied amount left behind
"""
import oldsys as o

OFFER, ITEM = "20", "1"


def card(gift_card_id):
    return o.one(f"SELECT gift_card_id, gift_card_total AS total, gift_card_active AS active FROM gift_cards "
                 f"WHERE gift_card_id={int(gift_card_id)}")


def uses(gift_card_id):
    return o.sql(f"SELECT order_id, gift_card_total AS amount, order_gift_card_type AS type FROM orders_gift_card "
                 f"WHERE gift_card_id={int(gift_card_id)}")


def balance(gift_card_id):
    row = card(gift_card_id)
    if not row:
        return None
    used = sum(float(u["amount"]) for u in uses(gift_card_id))
    return round(float(row["total"]) - used, 2)


def run():
    result = {"scenario": "PAR-ORD-054", "defect": "DEF-063"}
    before = o.one("SELECT IFNULL(MAX(gift_card_id),0) AS v FROM gift_cards")["v"]
    holder = o.place_order(OFFER, ITEM)
    customer_id = o.subscription(holder["order_offer_id"])["customer_id"]
    status, response = o.api("gift_card/doAdd", {"gift_card_total": "50.00", "gift_card_active": "1", "customer_id": customer_id,
                                                 "date_expire": "", "gift_card_notes": "parity ORD-054"})
    created = o.one(f"SELECT gift_card_id, gift_card_code FROM gift_cards WHERE gift_card_id>{int(before)} ORDER BY gift_card_id DESC LIMIT 1")
    result["create"] = {"status": status, "response": str(response)[:400], "card": created}
    if not created:
        result["verdict"] = f"PROBE INVALID: gift_card/doAdd created no card ({status}: {str(response)[:300]})"
        return result
    gift_card_id, code = created["gift_card_id"], created["gift_card_code"]
    try:
        order = o.place_order(OFFER, ITEM, extra={"gift_cards": [{"gift_card_code": code, "gift_card_apply": "10.00"}]})
    except RuntimeError as error:
        result["verdict"] = f"PROBE INVALID: order with the gift card failed: {str(error)[:300]}"
        return result
    order_id = o.order_id_of(order["order_offer_id"])
    result["a_after_use"] = {"card": card(gift_card_id), "uses": uses(gift_card_id), "balance": balance(gift_card_id),
                             "order_charge": o.one("SELECT transaction_id, gift_card_applied_usd, transaction_total FROM transactions "
                                                   f"WHERE order_id={int(order_id)} AND transaction_cycle=1 AND transaction_type_id=1 LIMIT 1")}
    if not result["a_after_use"]["uses"]:
        result["verdict"] = f"PROBE INVALID: the order recorded no use of the card ({result['a_after_use']})"
        return result
    s, r = o.api("gift_card/doEdit", {"gift_card_id": gift_card_id, "gift_card_total": "30.00", "gift_card_active": "1"})
    result["b_total_30"] = {"status": s, "response": str(r)[:200], "card": card(gift_card_id), "balance": balance(gift_card_id)}
    s, r = o.api("gift_card/doEdit", {"gift_card_id": gift_card_id, "gift_card_total": "5.00", "gift_card_active": "1"})
    result["c_total_5"] = {"status": s, "response": str(r)[:200], "card": card(gift_card_id)}
    s, r = o.api("gift_card/doDelete", {"gift_card_id": gift_card_id})
    result["d_delete"] = {"status": s, "response": str(r)[:200], "card": card(gift_card_id), "uses": uses(gift_card_id),
                          "order_charge": o.one("SELECT transaction_id, gift_card_applied_usd, transaction_total FROM transactions "
                                                f"WHERE order_id={int(order_id)} AND transaction_cycle=1 AND transaction_type_id=1 LIMIT 1")}

    used = sum(float(u["amount"]) for u in result["a_after_use"]["uses"])
    findings = [f"(a) control: 50.00 card, {used:.2f} used, balance {result['a_after_use']['balance']}"]
    b = result["b_total_30"]
    findings.append(f"(b) CONFIRMED: total edited after use to 30.00, balance now {b['balance']} with no entry in its uses"
                    if b["card"] and abs(float(b["card"]["total"]) - 30) < 0.005 else f"(b) NOT AS READ: {b}")
    c = result["c_total_5"]
    findings.append("(c) as read: a total below the amount used was refused" if c["card"] and abs(float(c["card"]["total"]) - 30) < 0.005
                    else f"(c) NOT AS READ: total now {c['card']}")
    d = result["d_delete"]
    if d["card"] is None and d["uses"]:
        findings.append(f"(d) CONFIRMED: card deleted; its {len(d['uses'])} use row(s) and the order's applied amount remain, pointing at no card")
    elif d["card"] is None:
        findings.append("(d) card deleted together with its uses")
    else:
        findings.append(f"(d) NOT AS READ: delete refused or not done ({d['response']})")
    result["verdict"] = " / ".join(findings)
    return result
