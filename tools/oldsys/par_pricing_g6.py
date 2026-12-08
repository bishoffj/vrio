"""Pricing group G6: shipping with discounts, shipping-only codes and posted shipping.

Pairs (pricing-pairs.md): D1xS3, D6xS3, D3xS3, D7xS1, D7xS3, S1xS2; also DEF-010 (renewal shipping
threshold uses charge-1 discounts), DEF-065 (no tier matched ships free), and whether a tier's
"active" flag is honoured.

Code reading (Sublyticsbilling.php):
- Renewal shipping (_campaign_shipping 3393-3437, only with the campaign's recurring-shipping flag on):
  the tier is chosen for the renewal step's line less discounts worked out AS FOR CHARGE 1
  (calculate_discount(..., 1, ...) 3415): a charge-1-only promotional discount or one-time code lowers
  the renewal's threshold subtotal; the renewal's own dunning discount does not.
- calculate_shipping 6771: tier = highest minimum at or below the total (Shipping_profile_m::
  load_config_single_last 343, no active filter, no maximum); none at or below -> 0.00 "No Range Found".
- format_discount_shipping 7637: an offer-level shipping-only code is capped at the step's own
  shipping (offer_shipping), so it cannot reduce shipping-profile charges; a cart-level one reduces the
  profile part.
- Signup shipping posted (order_offer_shipping) replaces step shipping x quantity for charge 1 (2544).
Charge 1's profile shipping comes from the signup cart path, not read; it is recorded, not predicted.

Setup (restored): campaign 1 recurring-shipping flag on; offer 20 steps 1 and 2 priced 50.00 with no step
shipping; shipping profile 3's tiers replaced per case, all inserted with active = 0 (as every seeded tier
is); quantity 1 unless stated.
"""
import oldsys as o

OFFER, ITEM, CAMPAIGN, PROFILE, DUNNING = "20", "1", "1", "3", "1"
STEP_ONE, STEP_TWO = 24, 25
FREE_PROFILE = "15"
PROMOTION_NAME = "Parity G6 flat 10"

CASES = [
    # name, tiers [(minimum, price)], promotion, code, decline charge 2, profile, quantity, step shipping, posted shipping
    ("a_control_free_from_45", [(0, 10), (45, 0)], False, None, False, PROFILE, 1, 0, None),
    ("b_promotional_10_charge_one_only", [(0, 10), (45, 0)], True, None, False, PROFILE, 1, 0, None),
    ("c_one_time_code_100_percent", [(0, 10), (45, 0)], False, "QA100PERCOFF", False, PROFILE, 1, 0, None),
    ("d_dunning_20_on_retry", [(0, 10), (45, 0)], False, None, True, PROFILE, 1, 0, None),
    ("e_below_lowest_tier", [(60, 10)], False, None, False, PROFILE, 1, 0, None),
    ("f_offer_level_shipping_code", [(0, 10)], False, "10ShippingRecurringOffer", False, PROFILE, 1, 0, None),
    ("g_cart_level_shipping_code", [(0, 10)], False, "10ShippingCartRecurring", False, PROFILE, 1, 0, None),
    ("h_step_shipping_quantity_2", [], False, None, False, FREE_PROFILE, 2, 5, None),
    ("i_posted_shipping_7", [], False, None, False, FREE_PROFILE, 2, 5, "7.00"),
]
# Renewal (charge 2 as scheduled) shipping read from code; charge 1 only where read (h, i).
EXPECTED = {
    "a_control_free_from_45": {"renewal": 0},
    "b_promotional_10_charge_one_only": {"renewal": 10},
    "c_one_time_code_100_percent": {"renewal": 10},
    "e_below_lowest_tier": {"renewal": 0},
    "f_offer_level_shipping_code": {"renewal": 10},
    "g_cart_level_shipping_code": {"renewal": 0},
    "h_step_shipping_quantity_2": {"charge_one": 10, "renewal": 10},
    "i_posted_shipping_7": {"charge_one": 7, "renewal": 10},
}


def shipping_rows(order_offer_id):
    return o.sql("SELECT transaction_id, transaction_cycle AS cycle, transaction_attempt AS attempt, "
                 "transaction_declined AS declined, transaction_price AS price, transaction_discount_total AS discount, "
                 "transaction_shipping AS shipping, discount_cycle_total AS code, date_complete FROM transactions "
                 f"WHERE order_offer_id={int(order_offer_id)} AND transaction_type_id=1 ORDER BY transaction_id")


def pick(rows, cycle, attempt=None):
    found = [r for r in rows if r["cycle"] == str(cycle) and (attempt is None or r["attempt"] == str(attempt))]
    return found[-1] if found else None


def set_tiers(tiers):
    o.sql(f"DELETE FROM shipping_profiles_config WHERE shipping_profile_id={PROFILE}")
    for minimum, price in tiers:
        o.sql("INSERT INTO shipping_profiles_config (shipping_profile_id, shipping_profile_config_type_id, "
              "shipping_profile_config_min, shipping_profile_config_price, shipping_profile_config_active, "
              f"date_created, created_by, modified_by) VALUES ({PROFILE}, 1, {minimum}, {price}, 0, NOW(), 1, 1)")


def run():
    result = {"scenario": "pricing G6"}
    original = {
        "campaign_flag": o.one(f"SELECT campaign_shipping_profile_recurring AS v FROM campaigns WHERE campaign_id={CAMPAIGN}")["v"],
        "steps": o.sql("SELECT offer_cycle_id, offer_cycle_price AS price, offer_cycle_shipping_price AS shipping "
                       f"FROM offers_cycle WHERE offer_cycle_id IN ({STEP_ONE},{STEP_TWO})"),
        "tiers": o.sql(f"SELECT * FROM shipping_profiles_config WHERE shipping_profile_id={PROFILE}"),
        "offer_dunning": o.one(f"SELECT IFNULL(dunning_id,'NULL') AS v FROM offers WHERE offer_id={OFFER}")["v"],
        "dunning_discount": o.one(f"SELECT dunning_cycle_discount AS v FROM dunnings_cycle "
                                  f"WHERE dunning_id={DUNNING} AND dunning_cycle_weight=1")["v"],
        "codes": o.sql("SELECT d.discount_code, d.discount_type_id, d.discount_application_type_id, d.shipping_only, "
                       "c.discount_cycle_type_id, c.discount_cycle_flat_rate, c.discount_cycle_percentage, c.discount_cycle_weight "
                       "FROM discounts d JOIN discounts_cycle c ON c.discount_id=d.discount_id WHERE d.discount_code IN "
                       "('QA100PERCOFF','10ShippingRecurringOffer','10ShippingCartRecurring')"),
    }
    result["original"] = original
    promotion_id = None
    try:
        o.sql(f"UPDATE campaigns SET campaign_shipping_profile_recurring=1 WHERE campaign_id={CAMPAIGN}")
        o.sql(f"UPDATE offers SET dunning_id={DUNNING} WHERE offer_id={OFFER}")
        o.sql(f"UPDATE dunnings_cycle SET dunning_cycle_discount=20 WHERE dunning_id={DUNNING} AND dunning_cycle_weight=1")
        o.sql("INSERT INTO promotional_profiles (promotional_profile_name, promotional_profile_value_type_id, "
              "promotional_profile_value, promotional_profile_active, date_created, created_by, modified_by) "
              f"VALUES ('{PROMOTION_NAME}', 2, '10.00', 0, NOW(), 1, 1)")
        promotion_id = o.one("SELECT MAX(promotional_profile_id) AS i FROM promotional_profiles "
                             f"WHERE promotional_profile_name='{PROMOTION_NAME}'")["i"]
        o.sql("INSERT INTO promotional_profiles_offers (offer_id, promotional_profile_id, date_created, created_by, modified_by) "
              f"VALUES ({OFFER}, {promotion_id}, NOW(), 1, 1)")
        for name, tiers, promotion, code, decline, profile, quantity, step_shipping, posted in CASES:
            if tiers:
                set_tiers(tiers)
            o.sql(f"UPDATE promotional_profiles SET promotional_profile_active={1 if promotion else 0} "
                  f"WHERE promotional_profile_id={promotion_id}")
            o.sql(f"UPDATE offers_cycle SET offer_cycle_price=50.00, offer_cycle_shipping_price={step_shipping} "
                  f"WHERE offer_cycle_id IN ({STEP_ONE},{STEP_TWO})")
            extra = {}
            if code:
                extra["discount_code"] = code
            if posted:
                extra["order_offer_shipping"] = posted
            record = {}
            try:
                order = o.place_order(OFFER, ITEM, shipping_profile_id=profile, quantity=str(quantity),
                                      offer_extra=extra or None)
            except RuntimeError as error:
                record["order_refused"] = str(error)[:400]
                result[name] = record
                continue
            order_offer_id = order["order_offer_id"]
            at_signup = shipping_rows(order_offer_id)
            record["charge_one"] = pick(at_signup, 1)
            record["renewal_scheduled"] = pick(at_signup, 2)
            if decline:
                good = o.order_card(order_offer_id)
                bad = o.add_card(o.subscription(order_offer_id)["customer_id"], o.DECLINE_CARD)
                o.set_order_card(order_offer_id, bad)
                o.make_due(order["next_charge"])
                o.batch("process")
                o.set_order_card(order_offer_id, good)
                record["retry"] = pick(shipping_rows(order_offer_id), 2, 2)
            else:
                o.make_due(order["next_charge"])
                o.batch("process")
                record["renewal_billed"] = pick(shipping_rows(order_offer_id), 2)
            record["all"] = shipping_rows(order_offer_id)
            result[name] = record
    finally:
        o.sql(f"UPDATE campaigns SET campaign_shipping_profile_recurring={original['campaign_flag']} WHERE campaign_id={CAMPAIGN}")
        o.sql(f"UPDATE offers SET dunning_id={original['offer_dunning']} WHERE offer_id={OFFER}")
        o.sql(f"UPDATE dunnings_cycle SET dunning_cycle_discount={original['dunning_discount']} "
              f"WHERE dunning_id={DUNNING} AND dunning_cycle_weight=1")
        for step in original["steps"]:
            o.sql(f"UPDATE offers_cycle SET offer_cycle_price={step['price']}, offer_cycle_shipping_price={step['shipping']} "
                  f"WHERE offer_cycle_id={step['offer_cycle_id']}")
        o.sql(f"DELETE FROM shipping_profiles_config WHERE shipping_profile_id={PROFILE}")
        for row in original["tiers"]:
            columns = ", ".join(f"`{c}`" for c in row)
            values = ", ".join("NULL" if v == "NULL" else "'" + v.replace("'", "''") + "'" for v in row.values())
            o.sql(f"INSERT INTO shipping_profiles_config ({columns}) VALUES ({values})")
        if promotion_id:
            o.sql(f"DELETE FROM promotional_profiles_offers WHERE promotional_profile_id={promotion_id}")
            o.sql(f"DELETE FROM promotional_profiles WHERE promotional_profile_id={promotion_id}")

    differences = {}
    for name, want in EXPECTED.items():
        record = result.get(name, {})
        if "order_refused" in record:
            differences[name] = ["order refused: " + record["order_refused"][:160]]
            continue
        got = {"charge_one": (record.get("charge_one") or {}).get("shipping"),
               "renewal": (record.get("renewal_scheduled") or {}).get("shipping")}
        off = [f"{k} {got[k]} (read {v})" for k, v in want.items() if got[k] is None or abs(float(got[k]) - v) >= 0.005]
        if off:
            differences[name] = off
    result["differences_from_code_reading"] = differences

    def line(name):
        record = result.get(name, {})
        if "order_refused" in record:
            return f"{name}: refused"
        def ship(key):
            return (record.get(key) or {}).get("shipping", "-")
        return (f"{name}: charge 1 {ship('charge_one')}, renewal scheduled {ship('renewal_scheduled')}, "
                f"billed {ship('renewal_billed')}, retry {ship('retry')}")
    control = differences.get("a_control_free_from_45")
    head = ("PROBE INVALID: control " + "; ".join(control)) if control else (
        "ALL AS READ" if not differences else "NOT AS READ: " + " | ".join(f"{k}: {'; '.join(v)}" for k, v in differences.items()))
    result["verdict"] = head + ". " + " || ".join(line(name) for name, *_ in CASES)
    return result
