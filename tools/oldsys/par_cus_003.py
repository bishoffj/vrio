"""PAR-CUS-003 (H1): what blocking a customer does today.

Code reading: (A) the blacklist flag set by staff only refuses new orders; renewals of
existing subscriptions continue (get_scheduled does not check it). (B) recording a chargeback
cancels that subscription and blacklists the customer (10405-10444); (C) with "cancel all
customer orders" ticked on the chargeback, all the customer's recurring subscriptions.
Each customer has two subscriptions on offer 20 (same email). Also recorded in (A): whether a
refund is still allowed and whether the pending shipment is touched.
"""
import time
import oldsys as o

OFFER, ITEM = "20", "1"


def customer_with_two():
    email = f"block+{int(time.time()*1000)}@vriostagingtestorder.com"
    s1 = o.place_order(OFFER, ITEM, email=email)
    s2 = o.place_order(OFFER, ITEM, email=email)
    c1 = o.subscription(s1["order_offer_id"])["customer_id"]
    c2 = o.subscription(s2["order_offer_id"])["customer_id"]
    return email, s1, s2, c1, c2


def state(s):
    oo = s["order_offer_id"]
    sub = o.subscription(oo)
    nxt = next((r for r in o.charges(oo) if r["transaction_id"] == s["next_charge"]), None)
    return {"status": sub["status_type_name"], "next_charge_billed": bool(nxt and not nxt["date_complete"].startswith("0000")),
            "next_charge_cancelled": bool(nxt and not nxt["date_cancelled"].startswith("0000"))}


def flags(cust):
    return o.one(f"SELECT is_blacklist, is_fraud FROM customers WHERE customer_id={int(cust)}")


def signup_charge(s):
    """The signup's sale (charge) row: chargebacks and refunds go on the sale, not the payment attempt."""
    row = o.one("SELECT transaction_id FROM transactions WHERE transaction_charge=1 AND transaction_cycle=1 "
                f"AND order_id={int(o.order_id_of(s['order_offer_id']))} ORDER BY transaction_id LIMIT 1")
    if not row:
        raise RuntimeError("no sale row for the signup")
    return row["transaction_id"]


def run():
    result = {"scenario": "PAR-CUS-003", "decision": "H1"}

    # A: staff blacklist
    email, s1, s2, c1, c2 = customer_with_two()
    result["a_same_customer"] = c1 == c2
    cust = o.one(f"SELECT first_name, last_name, email, phone FROM customers WHERE customer_id={int(c1)}")
    st, resp = o.api("customer/doEdit", {"customer_id": c1, "first_name": cust["first_name"], "last_name": cust["last_name"],
                                          "email": cust["email"], "phone": cust["phone"], "is_blacklist": "1", "is_fraud": "0",
                                          "customer_notes": ""})
    result["a_block_call"] = {"status": st, "response": str(resp)[:200], "flags": flags(c1)}
    ship_before = o.shipments(s1["order_offer_id"])
    o.make_due(s1["next_charge"]); o.make_due(s2["next_charge"])
    o.batch("process")
    result["a_after_renewal_run"] = {"sub1": state(s1), "sub2": state(s2)}
    try:
        o.place_order(OFFER, ITEM, email=email)
        result["a_new_order"] = "accepted"
    except RuntimeError as e:
        result["a_new_order"] = "refused: " + str(e)[:160]
    st, resp = o.api("transaction/doRefund", {"transaction_id": signup_charge(s1), "refund_amount": "1.00"})
    result["a_refund"] = {"status": st, "response": str(resp)[:200]}
    result["a_shipments_before_after"] = {"before": ship_before, "after": o.shipments(s1["order_offer_id"])}

    # B and C: chargeback without and with "cancel all"
    for key, cancel_all in (("b_chargeback", "0"), ("c_chargeback_cancel_all", "1")):
        email, s1, s2, c1, c2 = customer_with_two()
        st, resp = o.api("transaction/doChargeback", {"transaction_id": signup_charge(s1), "chargeback_amount": "20.00",
                                                       "date_chargeback": time.strftime("%Y-%m-%d"), "chargeback_code": "probe",
                                                       "chargeback_reference_id": "probe", "chargeback_case_id": "probe",
                                                       "cancel_all_customer_order_offer": cancel_all})
        o.make_due(s2["next_charge"])
        o.batch("process")
        result[key] = {"call": {"status": st, "response": str(resp)[:200]}, "same_customer": c1 == c2,
                       "flags": flags(c1), "sub1_charged_back": state(s1), "sub2_other": state(s2)}

    a, b, c = result["a_after_renewal_run"], result["b_chargeback"], result["c_chargeback_cancel_all"]
    result["verdict"] = (
        f"(A) staff blacklist (flag {result['a_block_call']['flags']['is_blacklist']}): renewals billed sub1 {a['sub1']['next_charge_billed']}, "
        f"sub2 {a['sub2']['next_charge_billed']}; new order {result['a_new_order'][:60]}; refund HTTP {result['a_refund']['status']}"
        f" | (B) chargeback: blacklisted {b['flags']['is_blacklist']}, charged-back sub {b['sub1_charged_back']['status']}, "
        f"other sub {b['sub2_other']['status']} (renewal billed {b['sub2_other']['next_charge_billed']})"
        f" | (C) chargeback + cancel all: blacklisted {c['flags']['is_blacklist']}, sub1 {c['sub1_charged_back']['status']}, "
        f"sub2 {c['sub2_other']['status']} (renewal billed {c['sub2_other']['next_charge_billed']})")
    return result
