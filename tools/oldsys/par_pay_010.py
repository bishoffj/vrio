"""PAR-PAY-010 / DEF-052: the amount of a retry.

Code reading (Sublyticsbilling::schedule_transaction 5636-5642): when a declined renewal's retry is created, the
step is loaded again and its price used (offer_cycle_price x quantity in _transaction_id 3949), except on host
`admin`, where the declined charge's price is kept. So a staff price edit on the charge, or an offer edit since
the charge was scheduled, changes what the retry collects.
Flow (as par_pricing_g45b.py): decline charge 2 (order card swapped to the decline card), retry created.
Setup (restored): offer 20 uses dunning 1 (attempt 1 discount set to 0 for the run); step 2 at 15.00.
Expected from code:
  (a) control                                   retry 15.00
  (b) staff edits the waiting charge to 12.00   retry 15.00 (the edit is lost)
  (c) step 2 raised to 18.00 after scheduling   charge 2 processed at 15.00, retry 18.00
  (d) quantity 2                                 retry 30.00
"""
import oldsys as o

OFFER, ITEM, DUNNING, STEP_TWO = "20", "1", "1", 25


def rows(order_offer_id):
    return o.sql("SELECT transaction_id, transaction_cycle AS cycle, transaction_attempt AS attempt, "
                 "transaction_declined AS declined, transaction_price AS price, transaction_discount_total AS discount, "
                 "transaction_total AS total, date_complete FROM transactions "
                 f"WHERE order_offer_id={int(order_offer_id)} AND transaction_type_id=1 ORDER BY transaction_id")


def drive(quantity=1, staff_price=None, step_price_after=None):
    o.sql(f"UPDATE offers_cycle SET offer_cycle_price=15.00 WHERE offer_cycle_id={STEP_TWO}")
    order = o.place_order(OFFER, ITEM, quantity=str(quantity))
    order_offer_id = order["order_offer_id"]
    record = {"order_offer_id": order_offer_id}
    if staff_price:
        status, response = o.api("transaction/doChangePrice", {"transaction_id": order["next_charge"],
                                                              "transaction_price": staff_price, "transaction_shipping": "0.00",
                                                              "transaction_notes": "parity PAY-010"})
        record["staff_edit"] = {"status": status, "response": str(response)[:200]}
    if step_price_after:
        o.sql(f"UPDATE offers_cycle SET offer_cycle_price={step_price_after} WHERE offer_cycle_id={STEP_TWO}")
    record["charge_two_before"] = next((r for r in rows(order_offer_id) if r["cycle"] == "2"), None)
    good = o.order_card(order_offer_id)
    bad = o.add_card(o.subscription(order_offer_id)["customer_id"], o.DECLINE_CARD)
    o.set_order_card(order_offer_id, bad)
    o.make_due(order["next_charge"])
    o.batch("process")
    o.set_order_card(order_offer_id, good)
    after = rows(order_offer_id)
    record["charge_two"] = next((r for r in after if r["cycle"] == "2" and r["attempt"] == "1"), None)
    record["retry"] = next((r for r in after if r["cycle"] == "2" and r["attempt"] == "2"), None)
    return record


def run():
    result = {"scenario": "PAR-PAY-010", "defect": "DEF-052"}
    original = {
        "step_two_price": o.one(f"SELECT offer_cycle_price AS v FROM offers_cycle WHERE offer_cycle_id={STEP_TWO}")["v"],
        "offer_dunning": o.one(f"SELECT IFNULL(dunning_id,'NULL') AS v FROM offers WHERE offer_id={OFFER}")["v"],
        "dunning_discount": o.one(f"SELECT dunning_cycle_discount AS v FROM dunnings_cycle "
                                  f"WHERE dunning_id={DUNNING} AND dunning_cycle_weight=1")["v"],
    }
    result["original"] = original
    try:
        o.sql(f"UPDATE offers SET dunning_id={DUNNING} WHERE offer_id={OFFER}")
        o.sql(f"UPDATE dunnings_cycle SET dunning_cycle_discount=0 WHERE dunning_id={DUNNING} AND dunning_cycle_weight=1")
        result["a_control"] = drive()
        result["b_staff_price_12"] = drive(staff_price="12.00")
        result["c_step_raised_to_18"] = drive(step_price_after="18.00")
        result["d_quantity_2"] = drive(quantity=2)
    finally:
        o.sql(f"UPDATE offers_cycle SET offer_cycle_price={original['step_two_price']} WHERE offer_cycle_id={STEP_TWO}")
        o.sql(f"UPDATE offers SET dunning_id={original['offer_dunning']} WHERE offer_id={OFFER}")
        o.sql(f"UPDATE dunnings_cycle SET dunning_cycle_discount={original['dunning_discount']} "
              f"WHERE dunning_id={DUNNING} AND dunning_cycle_weight=1")

    expected = {"a_control": (15, 15), "b_staff_price_12": (12, 15), "c_step_raised_to_18": (15, 18), "d_quantity_2": (30, 30)}
    differences, summary = [], []
    for name, (charge_price, retry_price) in expected.items():
        record = result[name]
        got_charge = (record.get("charge_two") or {}).get("price")
        got_retry = (record.get("retry") or {}).get("price")
        summary.append(f"{name}: charge 2 {got_charge}, retry {got_retry}")
        for label, got, want in (("charge 2", got_charge, charge_price), ("retry", got_retry, retry_price)):
            if got is None or abs(float(got) - want) >= 0.005:
                differences.append(f"{name} {label} {got} (read {want:.2f})")
    control = [d for d in differences if d.startswith("a_control")]
    if control:
        head = "PROBE INVALID: " + "; ".join(control)
    elif not differences:
        head = "DEF-052 CONFIRMED: the retry re-reads the step price (staff edit lost; offer edit applied)"
    else:
        head = "NOT AS READ: " + " | ".join(differences)
    result["verdict"] = head + ". " + "; ".join(summary)
    return result
