"""SAL-004: an upsell after checkout. A new Sale, or part of the checkout's Sale?

Two paths the API offers (Api.php 50-51):
  (i)  order_offer/doAdd adds the upsell as a subscription with no charge (PAR-ORD-011), then order/doProcess is
       called on the SAME order to charge it (attempt_charge on the order).
  (ii) order/doAddProcessOrder charges a NEW order, copying the previous order's details and card
       (Order.php 1095: "validate and attempt charge from a previous order").
Code reading: a Sale is the first charge row per order and cycle (Sale_m 160). Path (i) puts a second cycle 1 charge
row on the same order, so only the lower one is listed and the upsell has no Sale of its own (as SAL-002 (b)).
Path (ii) has its own order, so its own cycle 1 Sale, linked to the first only through the customer.
Expected from code:
  (a) control: checkout lists one Paid cycle 1 Sale
  (b) path (i): two cycle 1 charge rows, one Sale (the upsell hidden), or doProcess refuses the processed order
  (c) path (ii): a second order with its own Paid cycle 1 Sale
"""
import oldsys as o
import sal_common as s

OFFER, ITEM, UPSELL = "20", "1", "21"


def run():
    result = {"scenario": "SAL-004"}
    first = o.place_order(OFFER, ITEM)
    order_id = o.order_id_of(first["order_offer_id"])
    result["a_control"] = {"order_id": order_id, "sales": s.sales(order_id)}
    a = s.by_cycle(result["a_control"]["sales"]).get("1", [])
    if s.sales_failed(result["a_control"]["sales"]) or len(a) != 1 or a[0].get("status") != "Paid":
        result["verdict"] = f"PROBE INVALID: checkout did not list one Paid cycle 1 Sale ({result['a_control']['sales']})"
        return result

    status, response = o.api("order_offer/doAdd", {"order_id": order_id, "order_notes": "parity SAL-004",
                                                   "offers": [{"offer_id": UPSELL, "item_id": ITEM, "order_offer_quantity": "1"}]})
    add = {"status": status, "response": str(response)[:300]}
    status, response = o.api("order/doProcess", {"order_id": order_id, "payment_method_id": "1", "currency_id": "1",
                                                 "card_type_id": "2", "card_number": o.APPROVE_CARD, "card_cvv": "999",
                                                 "card_exp_month": "12", "card_exp_year": "2029", "shipping_profile_id": "15"})
    result["b_same_order"] = {"add": add, "process": {"status": status, "response": str(response)[:400]},
                              "rows": [r for r in s.charge_rows(order_id) if r["cycle"] == "1"],
                              "sales": s.sales(order_id)}

    second = o.place_order(OFFER, ITEM)
    second_order = o.order_id_of(second["order_offer_id"])
    status, response = o.api("order/doAddProcessOrder", {"order_id": second_order, "connection_id": "1", "campaign_id": "1",
                                                         "shipping_profile_id": "15",
                                                         "offers": [{"offer_id": UPSELL, "item_id": ITEM, "order_offer_quantity": "1"}]})
    new_order = None
    try:
        new_order = str(response["data"]["transaction"]["order"]["order_id"])
    except (TypeError, KeyError):
        try:
            new_order = o.order_id_of(str(response["data"]["transaction"]["order"]["order_offers"][0]["id"]))
        except (TypeError, KeyError, IndexError):
            pass
    result["c_new_order"] = {"previous_order": second_order, "status": status, "response": str(response)[:400],
                             "new_order": new_order,
                             "previous_sales": s.sales(second_order),
                             "new_sales": s.sales(new_order) if new_order else None}

    findings = ["(a) control: checkout lists one Paid cycle 1 Sale"]
    b = result["b_same_order"]
    b_sales = s.by_cycle(b["sales"]).get("1", [])
    if len(b["rows"]) >= 2:
        findings.append(f"(b) same order: {len(b['rows'])} cycle 1 charge rows, {len(b_sales)} cycle 1 Sale(s) listed"
                        + (" -> DEFECT: the upsell charge has no Sale of its own" if len(b_sales) == 1 else ""))
    else:
        findings.append(f"(b) same order: no second charge row (doProcess answered {b['process']['status']}: "
                        f"{b['process']['response'][:120]})")
    c = result["c_new_order"]
    if c["new_order"]:
        n = s.by_cycle(c["new_sales"]).get("1", []) if isinstance(c["new_sales"], list) else []
        findings.append(f"(c) new order {c['new_order']}: {len(n)} cycle 1 Sale(s) "
                        f"{[x.get('status') for x in n]}; the checkout order still lists "
                        f"{len(s.by_cycle(c['previous_sales']).get('1', []))}")
    else:
        findings.append(f"(c) doAddProcessOrder made no order ({c['status']}: {c['response'][:150]})")
    result["verdict"] = " / ".join(findings)
    return result
