"""Pricing leftovers H2 (renewal side): D4xL1, D10xD2, D10xD3, D10xD4, D2xS3, D4xS3, D5xS3, S4xT5.

Code reading (Sublyticsbilling.php):
- Discounts on retries and later charges: format_discounts 7454-7612 (model as in par_pricing_g45b.py).
  "No discounts" (offers.offer_discount_exclude) is checked only when a code is validated (DEF-027), so the
  order, dunning and sticky discounts still apply.
- Renewal shipping threshold (_campaign_shipping 3393-3437): the line is discounted with
  calculate_discount(order offer, 1, ...) (3415). That call loads the step at or below charge 1
  (offer_cycle_load_last weight <= 1, 7281), so step 1's quantity discount lowers every renewal's threshold
  subtotal although renewals never get it (DEF-024); the order discount is included; dunning and sticky
  are not (no dunning cycle is passed).
- Renewal tax (recalculate_transaction_tax 12291) includes shipping when company setting 6 is on.

Flow for retries (as par_pricing_g45b.py): decline charge 2, retry created, approve it, charge 3 scheduled.
Setup (restored): quantity 3; offer 20 steps 1, 2, 3 priced 20.00, 15.00, 15.00 (lines 60, 45, 45);
dunning 1 attempt 1 20%; campaign 1 recurring-shipping flag on; shipping profile 3 tiers 0.00 -> 10.00 and
40.00 -> 0.00; quantity discount 1 (flat 20.00 per unit from 3, restricting) on step 1 where stated.
"""
from decimal import Decimal, ROUND_HALF_UP

import oldsys as o

OFFER, ITEM, CAMPAIGN, PROFILE, DUNNING, QUANTITY = "20", "1", "1", "3", "1", 3
PRICES = {1: "20.00", 2: "15.00", 3: "15.00"}
FL_PROFILE_NAME = "Parity H2 tax"


def cents(value):
    return Decimal(value).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)


def old_discount(line, quantity, floor, order_percent, dunning_percent):
    line = Decimal(line)
    room, base, total = line - Decimal(floor) * quantity, line, Decimal(0)
    for percent in (order_percent, dunning_percent):
        if room > 0 and percent:
            amount = min(cents(base * Decimal(percent) / 100), room)
            base -= amount
            room -= amount
            total += amount
    return float(min(total, line))


def rows(order_offer_id):
    return o.sql("SELECT transaction_id, merchant_id, transaction_cycle AS cycle, transaction_attempt AS attempt, "
                 "transaction_declined AS declined, transaction_price AS price, dunning_cycle_total AS dunning, "
                 "transaction_discount_total AS discount, transaction_shipping AS shipping, transaction_tax AS tax, "
                 "date_complete FROM transactions "
                 f"WHERE order_offer_id={int(order_offer_id)} AND transaction_type_id=1 ORDER BY transaction_id")


def pick(all_rows, cycle, attempt=None):
    found = [r for r in all_rows if r["cycle"] == str(cycle) and (attempt is None or r["attempt"] == str(attempt))]
    return found[-1] if found else None


def drive(order_percent=0, sticky=0, decline=True):
    o.sql(f"UPDATE dunnings SET dunning_discount_sticky={sticky} WHERE dunning_id={DUNNING}")
    order = o.place_order(OFFER, ITEM, quantity=str(QUANTITY), shipping_profile_id=PROFILE)
    order_offer_id = order["order_offer_id"]
    o.sql(f"UPDATE orders SET order_discount={order_percent} WHERE order_id={o.order_id_of(order_offer_id)}")
    if decline:
        good = o.order_card(order_offer_id)
        bad = o.add_card(o.subscription(order_offer_id)["customer_id"], o.DECLINE_CARD)
        o.set_order_card(order_offer_id, bad)
        o.make_due(order["next_charge"])
        o.batch("process")
        o.set_order_card(order_offer_id, good)
        retry = pick(rows(order_offer_id), 2, 2)
        if retry and retry["date_complete"] == "0000-00-00 00:00:00":
            o.make_due(retry["transaction_id"])
            o.batch("process")
    else:
        o.make_due(order["next_charge"])
        o.batch("process")
    final = rows(order_offer_id)
    return {"order_offer_id": order_offer_id, "charge_one": pick(final, 1), "charge_two": pick(final, 2, 1),
            "retry": pick(final, 2, 2), "charge_three": pick(final, 3), "all": final}


def value(record, key, column):
    found = record.get(key) or {}
    return found.get(column)


def run():
    result = {"scenario": "pricing leftovers H2"}
    steps = o.sql("SELECT offer_cycle_id, offer_cycle_weight AS weight, offer_cycle_price AS price, "
                  "offer_cycle_price_minimum AS floor, IFNULL(quantity_discount_id,'NULL') AS quantity_discount "
                  f"FROM offers_cycle WHERE offer_id={OFFER} ORDER BY offer_cycle_weight")
    step_id = {int(s["weight"]): s["offer_cycle_id"] for s in steps}
    original = {
        "steps": steps,
        "offer_dunning": o.one(f"SELECT IFNULL(dunning_id,'NULL') AS v FROM offers WHERE offer_id={OFFER}")["v"],
        "exclude": o.one(f"SELECT IFNULL(offer_discount_exclude,'NULL') AS v FROM offers WHERE offer_id={OFFER}")["v"],
        "sticky": o.one(f"SELECT dunning_discount_sticky AS v FROM dunnings WHERE dunning_id={DUNNING}")["v"],
        "dunning_discount": o.one(f"SELECT dunning_cycle_discount AS v FROM dunnings_cycle "
                                  f"WHERE dunning_id={DUNNING} AND dunning_cycle_weight=1")["v"],
        "campaign_flag": o.one(f"SELECT campaign_shipping_profile_recurring AS v FROM campaigns WHERE campaign_id={CAMPAIGN}")["v"],
        "campaign_tax_profile": o.one(f"SELECT IFNULL(tax_profile_id,'NULL') AS v FROM campaigns WHERE campaign_id={CAMPAIGN}")["v"],
        "company_setting_6": o.one("SELECT company_setting_6 AS v FROM company WHERE company_id=1")["v"],
        "tiers": o.sql(f"SELECT * FROM shipping_profiles_config WHERE shipping_profile_id={PROFILE}"),
    }
    result["original"] = original
    tax_profile_id = None
    try:
        for weight, price in PRICES.items():
            o.sql(f"UPDATE offers_cycle SET offer_cycle_price={price}, offer_cycle_price_minimum=0, quantity_discount_id=NULL, "
                  f"offer_cycle_shipping_price=0 WHERE offer_cycle_id={step_id[weight]}")
        o.sql(f"UPDATE offers SET dunning_id={DUNNING}, offer_discount_exclude=0 WHERE offer_id={OFFER}")
        o.sql(f"UPDATE dunnings_cycle SET dunning_cycle_discount=20 WHERE dunning_id={DUNNING} AND dunning_cycle_weight=1")
        o.sql(f"UPDATE campaigns SET campaign_shipping_profile_recurring=1 WHERE campaign_id={CAMPAIGN}")
        o.sql(f"DELETE FROM shipping_profiles_config WHERE shipping_profile_id={PROFILE}")
        for minimum, price in ((0, 10), (40, 0)):
            o.sql("INSERT INTO shipping_profiles_config (shipping_profile_id, shipping_profile_config_type_id, "
                  "shipping_profile_config_min, shipping_profile_config_price, shipping_profile_config_active, "
                  f"date_created, created_by, modified_by) VALUES ({PROFILE}, 1, {minimum}, {price}, 0, NOW(), 1, 1)")

        # r1 sticky with a floor of 13.00 per unit (39.00 for 3): room 6.00, so the 9.00 dunning and sticky amounts are cut to 6.00
        o.sql(f"UPDATE offers_cycle SET offer_cycle_price_minimum=13 WHERE offer_id={OFFER}")
        result["r1_sticky_floor_13"] = drive(sticky=1)
        o.sql(f"UPDATE offers_cycle SET offer_cycle_price_minimum=0 WHERE offer_id={OFFER}")
        # r2 "no discounts" with order 10%, dunning 20%, sticky
        o.sql(f"UPDATE offers SET offer_discount_exclude=1 WHERE offer_id={OFFER}")
        result["r2_no_discounts_order_dunning_sticky"] = drive(order_percent=10, sticky=1)
        o.sql(f"UPDATE offers SET offer_discount_exclude=0 WHERE offer_id={OFFER}")
        # shipping thresholds
        result["s1_control"] = drive(decline=False)
        o.sql(f"UPDATE offers_cycle SET quantity_discount_id=1 WHERE offer_cycle_id={step_id[1]}")
        result["s2_step_one_quantity_discount"] = drive(decline=False)
        o.sql(f"UPDATE offers_cycle SET quantity_discount_id=NULL WHERE offer_cycle_id={step_id[1]}")
        result["s3_order_discount_10"] = drive(order_percent=10)
        result["s4_sticky_20"] = drive(sticky=1)
        # s5 = s2 with FL 10% tax and shipping taxed
        o.sql("INSERT INTO tax_profiles (tax_profile_name, tax_profile_active, date_created, created_by, modified_by) "
              f"VALUES ('{FL_PROFILE_NAME}', 1, NOW(), 1, 1)")
        tax_profile_id = o.one(f"SELECT MAX(tax_profile_id) AS i FROM tax_profiles WHERE tax_profile_name='{FL_PROFILE_NAME}'")["i"]
        o.sql("INSERT INTO tax_profiles_record (tax_profile_id, country_code, state_code, date_created, created_by, "
              f"modified_by, tax_rate) VALUES ({tax_profile_id}, 'US', 'FL', NOW(), 1, 1, 10.00)")
        o.sql(f"UPDATE campaigns SET tax_profile_id={tax_profile_id} WHERE campaign_id={CAMPAIGN}")
        o.sql("UPDATE company SET company_setting_6=1 WHERE company_id=1")
        o.sql(f"UPDATE offers_cycle SET quantity_discount_id=1 WHERE offer_cycle_id={step_id[1]}")
        result["s5_step_one_quantity_discount_with_tax"] = drive(decline=False)
    finally:
        for s in steps:
            o.sql(f"UPDATE offers_cycle SET offer_cycle_price={s['price']}, offer_cycle_price_minimum={s['floor']}, "
                  f"quantity_discount_id={s['quantity_discount']} WHERE offer_cycle_id={s['offer_cycle_id']}")
        o.sql(f"UPDATE offers SET dunning_id={original['offer_dunning']}, offer_discount_exclude={original['exclude']} "
              f"WHERE offer_id={OFFER}")
        o.sql(f"UPDATE dunnings SET dunning_discount_sticky={original['sticky']} WHERE dunning_id={DUNNING}")
        o.sql(f"UPDATE dunnings_cycle SET dunning_cycle_discount={original['dunning_discount']} "
              f"WHERE dunning_id={DUNNING} AND dunning_cycle_weight=1")
        o.sql(f"UPDATE campaigns SET campaign_shipping_profile_recurring={original['campaign_flag']}, "
              f"tax_profile_id={original['campaign_tax_profile']} WHERE campaign_id={CAMPAIGN}")
        o.sql(f"UPDATE company SET company_setting_6={original['company_setting_6']} WHERE company_id=1")
        o.sql(f"DELETE FROM shipping_profiles_config WHERE shipping_profile_id={PROFILE}")
        for row in original["tiers"]:
            columns = ", ".join(f"`{c}`" for c in row)
            values = ", ".join("NULL" if v == "NULL" else "'" + v.replace("'", "''") + "'" for v in row.values())
            o.sql(f"INSERT INTO shipping_profiles_config ({columns}) VALUES ({values})")
        if tax_profile_id:
            o.sql(f"DELETE FROM tax_profiles_record WHERE tax_profile_id={tax_profile_id}")
            o.sql(f"DELETE FROM tax_profiles WHERE tax_profile_id={tax_profile_id}")

    expected = {
        ("r1_sticky_floor_13", "retry", "discount"): old_discount(45, QUANTITY, 13, 0, 20),
        ("r1_sticky_floor_13", "charge_three", "discount"): old_discount(45, QUANTITY, 13, 0, 20),
        ("r2_no_discounts_order_dunning_sticky", "retry", "discount"): old_discount(45, QUANTITY, 0, 10, 20),
        ("r2_no_discounts_order_dunning_sticky", "charge_three", "discount"): old_discount(45, QUANTITY, 0, 10, 20),
        ("s1_control", "charge_two", "shipping"): 0,
        ("s2_step_one_quantity_discount", "charge_two", "shipping"): 10,
        ("s3_order_discount_10", "charge_three", "shipping"): 0,
        ("s4_sticky_20", "charge_three", "shipping"): 0,
        ("s5_step_one_quantity_discount_with_tax", "charge_two", "tax"): 5.5,
    }
    differences = []
    for (case, key, column), want in expected.items():
        got = value(result.get(case, {}), key, column)
        if got in (None, "NULL") or abs(float(got) - want) >= 0.005:
            differences.append(f"{case} {key} {column} {got} (read {want:.2f})")
    result["expected_from_code"] = {f"{c} {k} {col}": v for (c, k, col), v in expected.items()}
    result["differences_from_code_reading"] = differences
    control = [d for d in differences if d.startswith("s1_control")]
    head = ("PROBE INVALID: " + "; ".join(control)) if control else (
        "ALL AS READ" if not differences else "NOT AS READ: " + " | ".join(differences))
    summary = "; ".join(f"{c} {k} {col} {value(result.get(c, {}), k, col)}" for (c, k, col) in expected)
    result["verdict"] = f"{head}. {summary}"
    return result
