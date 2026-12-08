"""Pricing group G2: the signup price override with what it touches (pricing-pairs.md).

Pairs: P6 x P1 (override equal to the step price), P6 x D1 (promotional), P6 x D5 (quantity discount),
P6 x P7 (upsell parent price), P6 x D9 (discounts stored only). P6 x C1 (currency) is not run here.

Code reading (Sublyticsbilling.php):
- 2532: the subscription is marked overridden when a signup price is posted, the offer is not priced from
  an upsell parent, and the posted price differs from step 1's (both formatted to two decimals).
- 7282-7298: an overridden subscription gets no quantity discount (any charge) and no promotional discount
  (charge 1). Vrio's doc says quantity discounts apply "before any offer-level overrides".
- 7713 discount_store_only: with company setting 1 on, an override (or product type 4) stores the discount
  code on the subscription without applying it (discount_apply 0, 2608).
- Promotional amounts and flat quantity discounts are per unit x quantity (7486, 7537). The promotional
  amount does not lower the base later percentages use.

Setup (restored): offer 20 step 24 price 40.00 with quantity discount 1 (flat 20.00 per unit from quantity 3;
the profile restricts signups to its quantities, so it is detached before the quantity-1 cases f, g, h);
a new promotional profile, flat 5.00 per unit, attached to offer 20 only. Discount code QA10OFFONETIME (10%).
Expected from code:
  (a) quantity 3, no override                 price 120, promotional 15, quantity 60, total discount 75
  (b) quantity 3, override 30.00              price 90, flagged, discounts 0
  (c) quantity 3, override 40.00 (= step)     price 120, not flagged, total discount 75
  (d) as (b) on an upsell-parent-priced offer price 90, not flagged, total discount 75
  (e) renewal of (b)                          price 45 (step 2, 15.00 x 3)
  (f) setting 1 on, quantity 1, override 30.00, code   flagged, code not applied (discount_apply 0), discount 0
  (g) setting 1 on, quantity 1, no override, code      promotional 5, code 4.00 (10% of 40), total 9
  (h) setting 1 off, quantity 1, override 30.00, code  flagged, code applied: 3.00 (10% of 30)
"""
import oldsys as o

OFFER, ITEM, STEP_ONE = "20", "1", 24
CODE = "QA10OFFONETIME"
PROMOTION_NAME = "Parity G2 flat 5 per unit"

EXPECTED = {
    "a_no_override": {"price": 120, "flag": "0", "promotional": 15, "quantity": 60, "code": 0, "discount": 75},
    "b_override_30": {"price": 90, "flag": "1", "promotional": 0, "quantity": 0, "code": 0, "discount": 0},
    "c_override_equal": {"price": 120, "flag": "0", "promotional": 15, "quantity": 60, "code": 0, "discount": 75},
    "d_override_upsell_parent": {"price": 90, "flag": "0", "promotional": 15, "quantity": 60, "code": 0, "discount": 75},
    "f_store_only_override_code": {"price": 30, "flag": "1", "promotional": 0, "quantity": 0, "code": 0, "discount": 0,
                                   "discount_apply": "0"},
    "g_store_only_code": {"price": 40, "flag": "0", "promotional": 5, "quantity": 0, "code": 4, "discount": 9,
                          "discount_apply": "1"},
    "h_override_code": {"price": 30, "flag": "1", "promotional": 0, "quantity": 0, "code": 3, "discount": 3,
                        "discount_apply": "1"},
}


def charge(order_offer_id, cycle):
    return o.one("SELECT transaction_id, transaction_price AS price, promotional_profile_discount_total AS promotional, "
                 "quantity_discount_cycle_total AS quantity, discount_cycle_total AS code, "
                 "transaction_discount_total AS discount, transaction_total AS total FROM transactions "
                 f"WHERE order_offer_id={int(order_offer_id)} AND transaction_cycle={cycle} AND transaction_type_id=1 "
                 "AND date_cancelled='0000-00-00 00:00:00' ORDER BY transaction_id DESC LIMIT 1")


def subscription_flags(order_offer_id):
    return o.one("SELECT order_offer_price_override AS flag, IFNULL(discount_apply,'NULL') AS discount_apply, "
                 f"order_offer_price FROM orders_offer WHERE order_offer_id={int(order_offer_id)}")


def place(quantity, override=None, code=None):
    extra = {}
    if override is not None:
        extra["order_offer_price"] = override
    if code:
        extra["discount_code"] = code
    order = o.place_order(OFFER, ITEM, quantity=str(quantity), offer_extra=extra)
    return order, {"order_offer_id": order["order_offer_id"], "subscription": subscription_flags(order["order_offer_id"]),
                   "charge_one": charge(order["order_offer_id"], 1)}


def matches(record, expected):
    first, flags = record["charge_one"] or {}, record["subscription"] or {}
    differences = []
    for key, want in expected.items():
        if key == "flag":
            got = flags.get("flag")
            ok = str(got) == want
        elif key == "discount_apply":
            got = flags.get("discount_apply")
            ok = str(got) == want
        else:
            got = first.get(key)
            try:
                ok = got is not None and abs(float(got) - want) < 0.005
            except ValueError:
                ok = False
        if not ok:
            differences.append(f"{key} {got} (expected {want})")
    return differences


def run():
    result = {"scenario": "pricing G2"}
    step = o.one("SELECT offer_cycle_price AS price, IFNULL(quantity_discount_id,'NULL') AS quantity_discount "
                 f"FROM offers_cycle WHERE offer_cycle_id={STEP_ONE}")
    upsell_parent = o.one(f"SELECT IFNULL(offer_upsell_parent_price,'NULL') AS v FROM offers WHERE offer_id={OFFER}")["v"]
    store_only = o.one("SELECT company_setting_1 AS v FROM company WHERE company_id=1")["v"]
    result["original"] = {"step_one": step, "offer_upsell_parent_price": upsell_parent, "company_setting_1": store_only}
    result["active_promotions_before"] = o.sql(
        "SELECT promotional_profile_id, promotional_profile_name FROM promotional_profiles WHERE promotional_profile_active=1")
    promotion_id = None
    try:
        o.sql(f"UPDATE offers_cycle SET offer_cycle_price=40.00, quantity_discount_id=1 WHERE offer_cycle_id={STEP_ONE}")
        o.sql("INSERT INTO promotional_profiles (promotional_profile_name, promotional_profile_value_type_id, "
              "promotional_profile_value, promotional_profile_active, date_created, created_by, modified_by) "
              f"VALUES ('{PROMOTION_NAME}', 2, '5.00', 1, NOW(), 1, 1)")
        promotion_id = o.one(f"SELECT MAX(promotional_profile_id) AS i FROM promotional_profiles "
                             f"WHERE promotional_profile_name='{PROMOTION_NAME}'")["i"]
        o.sql("INSERT INTO promotional_profiles_offers (offer_id, promotional_profile_id, date_created, created_by, modified_by) "
              f"VALUES ({OFFER}, {promotion_id}, NOW(), 1, 1)")
        o.sql("UPDATE company SET company_setting_1=0 WHERE company_id=1")

        _, result["a_no_override"] = place(3)
        order_b, result["b_override_30"] = place(3, override="30.00")
        _, result["c_override_equal"] = place(3, override="40.00")
        o.sql(f"UPDATE offers SET offer_upsell_parent_price=1 WHERE offer_id={OFFER}")
        _, result["d_override_upsell_parent"] = place(3, override="30.00")
        o.sql(f"UPDATE offers SET offer_upsell_parent_price={upsell_parent} WHERE offer_id={OFFER}")
        o.sql(f"UPDATE offers_cycle SET quantity_discount_id=NULL WHERE offer_cycle_id={STEP_ONE}")
        _, result["h_override_code"] = place(1, override="30.00", code=CODE)
        o.sql("UPDATE company SET company_setting_1=1 WHERE company_id=1")
        _, result["f_store_only_override_code"] = place(1, override="30.00", code=CODE)
        _, result["g_store_only_code"] = place(1, code=CODE)
        o.sql(f"UPDATE company SET company_setting_1={store_only} WHERE company_id=1")

        o.make_due(order_b["next_charge"])
        o.batch("process")
        result["e_renewal_of_b"] = charge(order_b["order_offer_id"], 2)
    finally:
        o.sql(f"UPDATE company SET company_setting_1={store_only} WHERE company_id=1")
        o.sql(f"UPDATE offers SET offer_upsell_parent_price={upsell_parent} WHERE offer_id={OFFER}")
        o.sql(f"UPDATE offers_cycle SET offer_cycle_price={step['price']}, quantity_discount_id={step['quantity_discount']} "
              f"WHERE offer_cycle_id={STEP_ONE}")
        if promotion_id:
            o.sql(f"DELETE FROM promotional_profiles_offers WHERE promotional_profile_id={promotion_id}")
            o.sql(f"DELETE FROM promotional_profiles WHERE promotional_profile_id={promotion_id}")

    differences = {case: matches(result[case], want) for case, want in EXPECTED.items()}
    renewal = result.get("e_renewal_of_b") or {}
    try:
        renewal_ok = abs(float(renewal.get("price")) - 45) < 0.005
    except (TypeError, ValueError):
        renewal_ok = False
    if not renewal_ok:
        differences["e_renewal_of_b"] = [f"price {renewal.get('price')} (expected 45)"]
    result["differences_from_code_reading"] = differences
    control = differences["a_no_override"]
    if control:
        head = "PROBE INVALID: control (a) " + "; ".join(control)
    else:
        off = {k: v for k, v in differences.items() if v}
        head = "ALL AS READ" if not off else "NOT AS READ: " + " | ".join(f"{k}: {'; '.join(v)}" for k, v in off.items())
    summary = "; ".join(
        f"{k} price {(result[k]['charge_one'] or {}).get('price')} discount {(result[k]['charge_one'] or {}).get('discount')} "
        f"flag {(result[k]['subscription'] or {}).get('flag')}" for k in EXPECTED)
    result["verdict"] = f"{head}. {summary}; e renewal price {renewal.get('price')}"
    return result
