"""PAR-OFF-038 / DEF-024: a quantity discount set on a later step.

Reachable from the screens: "Quantity Discount Profile" is on every step's configuration.
Code reading (check_offer_quantity_discount 5897-5919): the lookup filters on this step AND
offer_cycle_weight = 1, so only step 1's discount can ever apply; a discount on step 2 or later
never does. (The "step number" is the step's own weight; no column on the discount is involved.)
Setup (restored): offer 20 steps 1 and 2 get the seeded quantity discount 1 ("Buy 2 Get 1 Free",
quantity 3). Order quantity 3. Control: the signup charge (step 1) is discounted.
"""
import oldsys as o

OFFER, ITEM = "20", "1"


def rows(oo):
    return o.sql("SELECT transaction_id, transaction_cycle AS cycle, transaction_price AS price, "
                 "transaction_discount_total AS discount, transaction_total AS total, date_complete "
                 f"FROM transactions WHERE order_offer_id={int(oo)} AND transaction_type_id=1 ORDER BY transaction_id")


def run():
    result = {"scenario": "PAR-OFF-038", "defect": "DEF-024"}
    orig = {r["offer_cycle_id"]: r["q"] for r in o.sql(
        "SELECT offer_cycle_id, IFNULL(quantity_discount_id,'NULL') AS q FROM offers_cycle WHERE offer_cycle_id IN (24,25)")}
    try:
        o.sql("UPDATE offers_cycle SET quantity_discount_id=1 WHERE offer_cycle_id IN (24,25)")
        order = o.place_order(OFFER, ITEM, quantity="3")
        result["at_signup"] = rows(order["order_offer_id"])
        o.make_due(order["next_charge"])
        o.batch("process")
        result["after_renewal"] = rows(order["order_offer_id"])
    finally:
        for cid, q in orig.items():
            o.sql(f"UPDATE offers_cycle SET quantity_discount_id={q} WHERE offer_cycle_id={cid}")
    c1 = next((r for r in result["after_renewal"] if r["cycle"] == "1"), None)
    c2 = next((r for r in result["after_renewal"] if r["cycle"] == "2"), None)
    if not c1 or float(c1["discount"]) == 0:
        head = "PROBE INVALID: the signup (step 1) was not discounted"
    elif c2 and float(c2["discount"]) == 0:
        head = "DEF-024 CONFIRMED: step 2's quantity discount did not apply"
    else:
        head = "DEF-024 NOT AS READ: step 2 was discounted"
    result["verdict"] = (f"{head}. signup: price {c1 and c1['price']}, discount {c1 and c1['discount']}; "
                         f"renewal: price {c2 and c2['price']}, discount {c2 and c2['discount']}")
    return result
