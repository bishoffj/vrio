"""Pricing groups G4 and G5, part A: discounts together on charge 1, with the floor and the basis switch.

Pairs covered (pricing-pairs.md): D1xD5, D1xD6, D5xD6, D1xL1, D5xL1, D6xL1, D5xL2, D6xL2, D1xD10, D5xD10, D6xD10.
Defects checked: DEF-022 (promotional ignores the floor), DEF-027 ("no discounts" blocks codes only).

Each case is compared with old_discount(), a model of Sublyticsbilling::format_discounts (7454-7612) written
from the code: room = line - floor x quantity (7470); promotional per unit x quantity, taken whole when
room > 0 and never lowering the percentage base (7485); then order, dunning, quantity (flat per unit x
quantity or % of the base, 7537), code (% of the base or flat x quantity, 7559), each cut to the room left
and skipped once the room is 0; base reduced by each only when the basis switch is off; each % amount
rounded half up to cents (number_format); total capped at the line (7612).

Setup (restored): offer 20 step 24 at 40.00, quantity 3 (line 120.00); promotional profile flat 5.00 per unit
on offer 20 (created, then deleted); quantity discount 1 (from quantity 3) switched between flat 20.00 and
10%; code QA10OFFONETIME (10%, charge 1); floor offer_cycle_price_minimum; basis discount_calculation_total;
"no discounts" offers.offer_discount_exclude.
"""
from decimal import Decimal, ROUND_HALF_UP

import oldsys as o

OFFER, ITEM, STEP_ONE, QUANTITY_CYCLE = "20", "1", 24, 1
CODE = "QA10OFFONETIME"
PROMOTION_NAME = "Parity G45 flat 5 per unit"


def cents(value):
    return Decimal(value).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)


def old_discount(line, quantity, floor, basis_on, promotional_unit, quantity_discount, code_percent):
    """Model of format_discounts for promotional, quantity and code. quantity_discount: (kind, value) or None."""
    line, room, base = Decimal(line), Decimal(line) - Decimal(floor) * quantity, Decimal(line)
    parts = {"promotional": Decimal(0), "quantity": Decimal(0), "code": Decimal(0)}
    if room > 0 and promotional_unit:
        parts["promotional"] = Decimal(promotional_unit) * quantity
        room -= parts["promotional"]
    if room > 0 and quantity_discount:
        kind, value = quantity_discount
        amount = Decimal(value) * quantity if kind == "flat" else cents(base * Decimal(value) / 100)
        amount = min(amount, room)
        parts["quantity"] = amount
        base = base if basis_on else base - amount
        room -= amount
    if room > 0 and code_percent:
        amount = min(cents(base * Decimal(code_percent) / 100), room)
        parts["code"] = amount
        room -= amount
    parts["discount"] = min(sum(parts.values()), line)
    return {k: float(v) for k, v in parts.items()}


CASES = [
    # name, floor per unit, basis on, promotion attached, quantity discount, code, "no discounts"
    ("c0_control_no_discounts", 0, 0, False, None, None, 0),
    ("c1_all_three_basis_off", 0, 0, True, ("percent", 10), CODE, 0),
    ("c2_all_three_basis_on", 0, 1, True, ("percent", 10), CODE, 0),
    ("c3_floor_20_cuts_quantity", 20, 0, True, ("flat", 20), CODE, 0),
    ("c4_floor_38_promotional_ignores_floor", 38, 0, True, ("flat", 20), CODE, 0),
    ("c5_no_discounts_without_code", 0, 0, True, ("flat", 20), None, 1),
    ("c6_no_discounts_with_code", 0, 0, True, ("flat", 20), CODE, 1),
]
QUANTITY, PRICE = 3, "40.00"


def charge_one(order_offer_id):
    return o.one("SELECT transaction_price AS price, promotional_profile_discount_total AS promotional, "
                 "quantity_discount_cycle_total AS quantity, discount_cycle_total AS code, "
                 "transaction_discount_total AS discount, transaction_total AS total FROM transactions "
                 f"WHERE order_offer_id={int(order_offer_id)} AND transaction_cycle=1 AND transaction_type_id=1 "
                 "ORDER BY transaction_id DESC LIMIT 1")


def run():
    result = {"scenario": "pricing G4/G5 part A"}
    step = o.one("SELECT offer_cycle_price AS price, IFNULL(quantity_discount_id,'NULL') AS quantity_discount, "
                 "offer_cycle_price_minimum AS floor, discount_calculation_total AS basis "
                 f"FROM offers_cycle WHERE offer_cycle_id={STEP_ONE}")
    tier = o.one("SELECT quantity_discount_cycle_type_id AS kind, quantity_discount_cycle_flat_rate AS flat, "
                 "quantity_discount_cycle_percentage AS percent, quantity_discount_cycle_weight AS from_quantity "
                 f"FROM quantity_discounts_cycle WHERE quantity_discount_cycle_id={QUANTITY_CYCLE}")
    exclude = o.one(f"SELECT IFNULL(offer_discount_exclude,'NULL') AS v FROM offers WHERE offer_id={OFFER}")["v"]
    result["original"] = {"step_one": step, "quantity_tier": tier, "offer_discount_exclude": exclude}
    promotion_id = None
    try:
        o.sql(f"UPDATE offers_cycle SET offer_cycle_price={PRICE} WHERE offer_cycle_id={STEP_ONE}")
        o.sql("INSERT INTO promotional_profiles (promotional_profile_name, promotional_profile_value_type_id, "
              "promotional_profile_value, promotional_profile_active, date_created, created_by, modified_by) "
              f"VALUES ('{PROMOTION_NAME}', 2, '5.00', 0, NOW(), 1, 1)")
        promotion_id = o.one("SELECT MAX(promotional_profile_id) AS i FROM promotional_profiles "
                             f"WHERE promotional_profile_name='{PROMOTION_NAME}'")["i"]
        o.sql("INSERT INTO promotional_profiles_offers (offer_id, promotional_profile_id, date_created, created_by, modified_by) "
              f"VALUES ({OFFER}, {promotion_id}, NOW(), 1, 1)")
        for name, floor, basis, promotion, quantity_discount, code, no_discounts in CASES:
            o.sql(f"UPDATE promotional_profiles SET promotional_profile_active={1 if promotion else 0} "
                  f"WHERE promotional_profile_id={promotion_id}")
            if quantity_discount:
                kind_id = 2 if quantity_discount[0] == "flat" else 1
                column = "quantity_discount_cycle_flat_rate" if kind_id == 2 else "quantity_discount_cycle_percentage"
                o.sql(f"UPDATE quantity_discounts_cycle SET quantity_discount_cycle_type_id={kind_id}, "
                      f"{column}={quantity_discount[1]} WHERE quantity_discount_cycle_id={QUANTITY_CYCLE}")
            o.sql(f"UPDATE offers_cycle SET quantity_discount_id={1 if quantity_discount else 'NULL'}, "
                  f"offer_cycle_price_minimum={floor}, discount_calculation_total={basis} WHERE offer_cycle_id={STEP_ONE}")
            o.sql(f"UPDATE offers SET offer_discount_exclude={no_discounts} WHERE offer_id={OFFER}")
            record = {"setup": {"floor_per_unit": floor, "basis_on": basis, "promotion": promotion,
                                "quantity_discount": quantity_discount, "code": code, "no_discounts": no_discounts}}
            try:
                order = o.place_order(OFFER, ITEM, quantity=str(QUANTITY),
                                      offer_extra={"discount_code": code} if code else None)
                record["order_offer_id"] = order["order_offer_id"]
                record["measured"] = charge_one(order["order_offer_id"])
            except RuntimeError as error:
                record["order_refused"] = str(error)[:400]
            record["model"] = old_discount(120, QUANTITY, floor, basis, 5 if promotion else 0, quantity_discount,
                                           10 if code else 0)
            result[name] = record
    finally:
        o.sql(f"UPDATE offers SET offer_discount_exclude={exclude} WHERE offer_id={OFFER}")
        o.sql(f"UPDATE quantity_discounts_cycle SET quantity_discount_cycle_type_id={tier['kind']}, "
              f"quantity_discount_cycle_flat_rate={tier['flat']}, quantity_discount_cycle_percentage={tier['percent']} "
              f"WHERE quantity_discount_cycle_id={QUANTITY_CYCLE}")
        o.sql(f"UPDATE offers_cycle SET offer_cycle_price={step['price']}, quantity_discount_id={step['quantity_discount']}, "
              f"offer_cycle_price_minimum={step['floor']}, discount_calculation_total={step['basis']} "
              f"WHERE offer_cycle_id={STEP_ONE}")
        if promotion_id:
            o.sql(f"DELETE FROM promotional_profiles_offers WHERE promotional_profile_id={promotion_id}")
            o.sql(f"DELETE FROM promotional_profiles WHERE promotional_profile_id={promotion_id}")

    differences = {}
    for name, *_ in CASES:
        record = result[name]
        measured, model = record.get("measured") or {}, record["model"]
        if "order_refused" in record:
            differences[name] = ["order refused: " + record["order_refused"][:160]]
            continue
        off = [f"{k} {measured.get(k)} (model {model[k]:.2f})" for k in ("promotional", "quantity", "code", "discount")
               if measured.get(k) is None or abs(float(measured[k]) - model[k]) >= 0.005]
        if off:
            differences[name] = off
    result["differences_from_model"] = differences
    c4 = (result["c4_floor_38_promotional_ignores_floor"].get("measured") or {})
    below_floor = c4 and float(c4["price"]) - float(c4["discount"]) < 38 * QUANTITY
    c5 = (result["c5_no_discounts_without_code"].get("measured") or {})
    if "c0_control_no_discounts" in differences or "c1_all_three_basis_off" in differences:
        head = "PROBE INVALID: control or base case differs from the model: " + "; ".join(
            differences.get("c0_control_no_discounts", []) + differences.get("c1_all_three_basis_off", []))
    else:
        head = "ALL MATCH THE MODEL" if not differences else "DIFFERS FROM THE MODEL in " + ", ".join(differences)
    head += ("; DEF-022 CONFIRMED (c4 charged below the floor)" if below_floor else "; DEF-022 not shown (c4 within the floor)")
    head += ("; DEF-027 CONFIRMED (c5 discounted with 'no discounts' on)" if c5 and float(c5["discount"]) > 0
             else "; DEF-027 not shown")
    c6 = result["c6_no_discounts_with_code"]
    head += "; c6 " + ("order refused" if "order_refused" in c6 else f"discount {(c6.get('measured') or {}).get('discount')}")
    summary = "; ".join(f"{n} {(result[n].get('measured') or {}).get('discount', 'refused')}" for n, *_ in CASES)
    result["verdict"] = f"{head}. Discounts: {summary}"
    return result
