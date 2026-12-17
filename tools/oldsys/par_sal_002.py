"""SAL-002: two recurring offers on one order, renewing in the same cycle. One Sale or two?

Code reading (Sale_m 160 and 166-172): the Sale's row is `initial` = MIN(transaction_id) of the order's charge rows for
the cycle, NOT split by order_offer_id; its status comes from `tran_u`, which IS split by order_offer_id. If each
subscription renews on its own charge row with the same cycle number, only the lower row is listed: the other
subscription's renewal has no Sale. If both renew on one combined charge row, one Sale is right.
Setup: one order with offers 20 and 21 (both recurring, item 1).
Expected from code:
  (a) control: checkout                              one Sale for cycle 1 (one charge covers both lines), Paid
  (b) both renewals made due in the same batch run   two charge rows with cycle 2 -> one Sale listed (suspected defect),
                                                     or one combined charge -> one Sale (correct)
  (c) the first subscription renews and approves, then the second renews and declines (separate runs, since
      renewals use the order's card): what the Sale list shows for cycle 2
"""
import oldsys as o
import sal_common as s

LINES = (("20", "1"), ("21", "1"))


def renew_both(order):
    pending = {sub["order_offer_id"]: s.pending_charge(sub["order_offer_id"]) for sub in order["subscriptions"]}
    for row in pending.values():
        if row:
            o.make_due(row["transaction_id"])
    o.batch("process")
    return pending


def renew_split(order):
    """Renewals pay with the order's card, so a mixed outcome needs two runs: the first subscription renews on the
    approving card, then the order's card becomes the declining card and the second subscription renews."""
    first, second = (sub["order_offer_id"] for sub in order["subscriptions"])
    pending = {first: s.pending_charge(first), second: s.pending_charge(second)}
    if pending[first]:
        o.make_due(pending[first]["transaction_id"])
        o.batch("process")
    bad = o.add_card(o.subscription(first)["customer_id"], o.DECLINE_CARD)
    o.sql(f"UPDATE orders SET customer_card_id={int(bad)} WHERE order_id={int(order['order_id'])}")
    if pending[second]:
        o.make_due(pending[second]["transaction_id"])
        o.batch("process")
    return pending


def cycle_rows(order_id, cycle):
    return [r for r in s.charge_rows(order_id) if r["cycle"] == str(cycle) and r["type"] in ("1", "6")]


def run():
    result = {"scenario": "SAL-002"}
    order = s.place_multi(LINES)
    result["order"] = order
    if len(order["subscriptions"]) != 2:
        result["verdict"] = f"PROBE INVALID: expected two subscriptions on the order, found {order['subscriptions']}"
        return result
    result["a_checkout"] = {"rows": cycle_rows(order["order_id"], 1), "sales": s.sales(order["order_id"])}
    result["b_pending"] = renew_both(order)
    result["b_renewal"] = {"rows": cycle_rows(order["order_id"], 2), "sales": s.sales(order["order_id"])}

    second = s.place_multi(LINES)
    result["c_order"] = second
    result["c_pending"] = renew_split(second)
    result["c_renewal"] = {"rows": cycle_rows(second["order_id"], 2), "sales": s.sales(second["order_id"]),
                           "subscriptions": [o.subscription(x["order_offer_id"]) for x in second["subscriptions"]]}

    a = result["a_checkout"]
    a_sales = s.by_cycle(a["sales"]).get("1", [])
    if s.sales_failed(a["sales"]) or len(a_sales) != 1 or a_sales[0].get("status") != "Paid":
        result["verdict"] = f"PROBE INVALID: checkout did not list one Paid cycle 1 Sale ({a['sales']})"
        return result
    if any(v is None for v in result["b_pending"].values()):
        result["verdict"] = f"PROBE INVALID: a subscription had no scheduled renewal ({result['b_pending']})"
        return result

    findings = [f"(a) control: checkout made {len(a['rows'])} charge row(s) and lists one Paid Sale for cycle 1"]
    b_rows, b_sales = result["b_renewal"]["rows"], s.by_cycle(result["b_renewal"]["sales"]).get("2", [])
    b_subs = sorted({r["order_offer_id"] for r in b_rows})
    if len(b_rows) >= 2 and len(b_sales) == 1:
        findings.append(f"(b) DEFECT CONFIRMED: two renewal charge rows for cycle 2 (subscriptions {b_subs}) but ONE Sale "
                        f"listed (sale {b_sales[0].get('sale_id')}, subscription {b_sales[0].get('order_offer_id')}); "
                        "the other renewal has no Sale")
    elif len(b_rows) >= 2 and len(b_sales) == 2:
        findings.append("(b) NOT AS READ: two charge rows and two Sales; the Sale list splits by subscription")
    elif len(b_rows) == 1:
        findings.append(f"(b) one combined renewal charge for both subscriptions; {len(b_sales)} Sale(s) listed")
    else:
        findings.append(f"(b) UNEXPECTED: rows {b_rows}, Sales {b_sales}")
    c_rows, c_sales = result["c_renewal"]["rows"], s.by_cycle(result["c_renewal"]["sales"]).get("2", [])
    outcome = [(r["order_offer_id"], "declined" if r["declined"] == "1" else "approved") for r in c_rows]
    findings.append(f"(c) mixed outcome, rows {outcome}: Sales listed "
                    f"{[(x.get('sale_id'), x.get('order_offer_id'), x.get('status')) for x in c_sales]}")
    result["verdict"] = " / ".join(findings)
    return result
