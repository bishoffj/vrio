"""Pricing groups G4 and G5, part B: discounts together on renewals and retries, with floor and basis.

Pairs covered (pricing-pairs.md): D2xD3, D2xD4, D2xD6, D3xD6, D4xD6, D2xL1, D3xL1, D2xL2, D3xL2.
Each charge is compared with old_discount(), a model of Sublyticsbilling::format_discounts (7454-7612)
for the order, dunning and code discounts: room = line - floor x quantity; each % taken from the base,
cut to the room left, skipped once the room is 0; base reduced only with the basis switch off; each
amount rounded half up to cents; total capped at the line.

Flow (as PAR-OFF-039): signup with a recurring 10% code; order discount set on the order (orders.order_discount: it is per order, so it reaches
every subscription on the order, read by calculate_discount 7259 through order_m::order_offer_id); the
order's card swapped to the decline card; charge 2 processed (declines, the retry is created with the
dunning discount); card swapped back; the retry processed (approves, charge 3 is scheduled).
Measured: charge 2 as scheduled at signup (code only), the retry, and charge 3 as scheduled.

Setup (restored): quantity 3; offer 20 uses dunning 1; dunning 1 attempt 1 gets the case's discount; the
code QA10OFFONETIME's discount made recurring (discount_type_id 2) for the run; floor and basis on every
step of offer 20. Offer 20 prices: step 2 15.00 (line 45.00), step 3 10.00 (line 30.00).
"""
from decimal import Decimal, ROUND_HALF_UP

import oldsys as o

OFFER, ITEM, DUNNING, QUANTITY = "20", "1", "1", 3
CODE = "QA10OFFONETIME"


def cents(value):
    return Decimal(value).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)


def old_discount(line, quantity, floor, basis_on, order_percent, dunning_percent, code_percent):
    line = Decimal(line)
    room, base = line - Decimal(floor) * quantity, line
    parts = {}
    for name, percent in (("order", order_percent), ("dunning", dunning_percent), ("code", code_percent)):
        amount = Decimal(0)
        if room > 0 and percent:
            amount = min(cents(base * Decimal(percent) / 100), room)
            base = base if basis_on else base - amount
            room -= amount
        parts[name] = amount
    parts["discount"] = min(sum(parts.values()), line)
    return {k: float(v) for k, v in parts.items()}


CASES = [
    # name, order %, dunning %, sticky, floor per unit, basis on, code
    ("b1_control_none", 0, 0, 0, 0, 0, False),
    ("b2_order_dunning_code_basis_off", 10, 20, 0, 0, 0, True),
    ("b3_order_dunning_code_basis_on", 10, 20, 0, 0, 1, True),
    ("b4_sticky_basis_off", 10, 20, 1, 0, 0, True),
    ("b5_floor_12_basis_off", 10, 20, 0, 12, 0, True),
]


def rows(order_offer_id):
    return o.sql("SELECT transaction_id, transaction_cycle AS cycle, transaction_attempt AS attempt, "
                 "transaction_declined AS declined, transaction_price AS price, order_discount_total AS order_part, "
                 "dunning_cycle_total AS dunning, discount_cycle_total AS code, transaction_discount_total AS discount, "
                 "date_complete, date_cancelled FROM transactions "
                 f"WHERE order_offer_id={int(order_offer_id)} AND transaction_type_id=1 ORDER BY transaction_id")


def pick(all_rows, cycle, attempt=None):
    found = [r for r in all_rows if r["cycle"] == str(cycle) and (attempt is None or r["attempt"] == str(attempt))]
    return found[-1] if found else None


def drive(order_percent, dunning_percent, sticky, code):
    o.sql(f"UPDATE dunnings SET dunning_discount_sticky={sticky} WHERE dunning_id={DUNNING}")
    o.sql(f"UPDATE dunnings_cycle SET dunning_cycle_discount={dunning_percent} "
          f"WHERE dunning_id={DUNNING} AND dunning_cycle_weight=1")
    order = o.place_order(OFFER, ITEM, quantity=str(QUANTITY), offer_extra={"discount_code": CODE} if code else None)
    order_offer_id = order["order_offer_id"]
    at_signup = rows(order_offer_id)
    o.sql(f"UPDATE orders SET order_discount={order_percent} WHERE order_id={o.order_id_of(order_offer_id)}")
    good = o.order_card(order_offer_id)
    bad = o.add_card(o.subscription(order_offer_id)["customer_id"], o.DECLINE_CARD)
    o.set_order_card(order_offer_id, bad)
    o.make_due(order["next_charge"])
    o.batch("process")
    o.set_order_card(order_offer_id, good)
    after_decline = rows(order_offer_id)
    retry = pick(after_decline, 2, 2)
    if retry and retry["date_complete"] == "0000-00-00 00:00:00":
        o.make_due(retry["transaction_id"])
        o.batch("process")
    final = rows(order_offer_id)
    return {"order_offer_id": order_offer_id, "charge_two_at_signup": pick(at_signup, 2),
            "retry": pick(final, 2, 2), "charge_three": pick(final, 3), "all": final}


def compare(measured, model):
    if not measured:
        return ["missing"]
    names = {"order": "order_part", "dunning": "dunning", "code": "code", "discount": "discount"}
    return [f"{k} {measured.get(c)} (model {model[k]:.2f})" for k, c in names.items()
            if measured.get(c) in (None, "NULL") and model[k] != 0
            or measured.get(c) not in (None, "NULL") and abs(float(measured[c]) - model[k]) >= 0.005]


def run():
    result = {"scenario": "pricing G4/G5 part B"}
    steps = o.sql("SELECT offer_cycle_id, offer_cycle_weight AS weight, offer_cycle_price AS price, "
                  "offer_cycle_price_minimum AS floor, discount_calculation_total AS basis "
                  f"FROM offers_cycle WHERE offer_id={OFFER} ORDER BY offer_cycle_weight")
    original = {
        "steps": steps,
        "offer_dunning": o.one(f"SELECT IFNULL(dunning_id,'NULL') AS v FROM offers WHERE offer_id={OFFER}")["v"],
        "sticky": o.one(f"SELECT dunning_discount_sticky AS v FROM dunnings WHERE dunning_id={DUNNING}")["v"],
        "dunning_discount": o.one(f"SELECT dunning_cycle_discount AS v FROM dunnings_cycle "
                                  f"WHERE dunning_id={DUNNING} AND dunning_cycle_weight=1")["v"],
        "code_type": o.one(f"SELECT d.discount_id, d.discount_type_id AS v FROM discounts d WHERE d.discount_code='{CODE}'"),
    }
    result["original"] = original
    prices = {int(s["weight"]): Decimal(s["price"]) for s in steps}
    try:
        o.sql(f"UPDATE offers SET dunning_id={DUNNING} WHERE offer_id={OFFER}")
        o.sql(f"UPDATE discounts SET discount_type_id=2 WHERE discount_id={original['code_type']['discount_id']}")
        for name, order_percent, dunning_percent, sticky, floor, basis, code in CASES:
            o.sql(f"UPDATE offers_cycle SET offer_cycle_price_minimum={floor}, discount_calculation_total={basis} "
                  f"WHERE offer_id={OFFER}")
            record = drive(order_percent, dunning_percent, sticky, code)
            code_percent = 10 if code else 0
            record["model"] = {
                "charge_two_at_signup": old_discount(prices[2] * QUANTITY, QUANTITY, floor, basis, 0, 0, code_percent),
                "retry": old_discount(prices[2] * QUANTITY, QUANTITY, floor, basis, order_percent, dunning_percent, code_percent),
                "charge_three": old_discount(prices[3] * QUANTITY, QUANTITY, floor, basis, order_percent,
                                             dunning_percent if sticky else 0, code_percent),
            }
            record["differences"] = {k: d for k in record["model"] if (d := compare(record.get(k), record["model"][k]))}
            result[name] = record
    finally:
        for s in steps:
            o.sql(f"UPDATE offers_cycle SET offer_cycle_price_minimum={s['floor']}, discount_calculation_total={s['basis']} "
                  f"WHERE offer_cycle_id={s['offer_cycle_id']}")
        o.sql(f"UPDATE offers SET dunning_id={original['offer_dunning']} WHERE offer_id={OFFER}")
        o.sql(f"UPDATE dunnings SET dunning_discount_sticky={original['sticky']} WHERE dunning_id={DUNNING}")
        o.sql(f"UPDATE dunnings_cycle SET dunning_cycle_discount={original['dunning_discount']} "
              f"WHERE dunning_id={DUNNING} AND dunning_cycle_weight=1")
        o.sql(f"UPDATE discounts SET discount_type_id={original['code_type']['v']} "
              f"WHERE discount_id={original['code_type']['discount_id']}")

    off = {name: result[name]["differences"] for name, *_ in CASES if result[name]["differences"]}
    control = result["b1_control_none"]
    if not control.get("retry") or control["retry"]["declined"] == "1" and control["retry"]["date_complete"] == "0000-00-00 00:00:00":
        head = "PROBE INVALID: the control's retry was not created or did not approve"
    elif "b1_control_none" in off:
        head = "PROBE INVALID: control differs from the model: " + "; ".join(sum(off["b1_control_none"].values(), []))
    else:
        head = "ALL MATCH THE MODEL" if not off else "DIFFERS FROM THE MODEL: " + " | ".join(
            f"{n} {k}: {'; '.join(v)}" for n, d in off.items() for k, v in d.items())

    def show(record, key):
        measured = record.get(key) or {}
        return f"{key} {measured.get('discount', 'missing')} (model {record['model'][key]['discount']:.2f})"
    result["verdict"] = head + ". " + " || ".join(
        f"{name}: " + ", ".join(show(result[name], k) for k in ("charge_two_at_signup", "retry", "charge_three"))
        for name, *_ in CASES)
    return result
