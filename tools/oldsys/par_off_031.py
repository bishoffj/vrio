"""PAR-OFF-031 / DEF-021: a step priced 0.00 on an item with variations.

Code reading (Offer_m::update_offer_cycle_price 393-407): when the customer chose a variation and the
step has no price for it, the step price is replaced by the variation's price, then the item's, only
when the step price is falsy. offers_cycle.offer_cycle_price is FLOAT NOT NULL; mysqli (no native
types) returns a float zero as the string "0", which PHP treats as false. So a step priced 0.00 bills
the variation's price. A string "0.00" would be true, so the run settles which way it goes.
Applies on renewals too (Sublyticsbilling::schedule_transaction 5649 passes the subscription).

Setup (restored): offer 20 steps 24 (step 1) and 25 (step 2) switched to item 6 ("QA Variant",
item price 15.00); the order chooses Red / Small (option values 1 and 4, variation 1, price 2.00).
Both steps get the same step price per case.
  (a) control: step 40.00, step-variation price 30.00 -> 30.00 (proves the variation lookup ran)
  (b) step 40.00, no step-variation price -> 40.00
  (c) step 0.00, no step-variation price -> old reading: 2.00 (DEF-021)
  (d) step 0.00, step-variation price 0.00 entered on the screen -> does the merchant's workaround hold?
"""
import oldsys as o

OFFER, ITEM, VARIATION = "20", "6", "1"
CYCLES = (24, 25)
RED_SMALL = [{"item_option_id": "1", "item_option_value_id": "1"},
             {"item_option_id": "2", "item_option_value_id": "4"}]


def charge_prices(order_offer_id):
    return {row["cycle"]: row["price"] for row in o.sql(
        "SELECT transaction_cycle AS cycle, transaction_price AS price FROM transactions "
        f"WHERE order_offer_id={int(order_offer_id)} AND transaction_type_id=1 ORDER BY transaction_id")}


def case(step_price, variation_price):
    cycle_list = ",".join(str(c) for c in CYCLES)
    o.sql(f"UPDATE offers_cycle SET offer_cycle_price={step_price} WHERE offer_cycle_id IN ({cycle_list})")
    o.sql(f"DELETE FROM offers_cycle_variations_price WHERE offer_cycle_id IN ({cycle_list}) "
          f"AND items_option_variation_id={VARIATION}")
    if variation_price is not None:
        for cycle in CYCLES:
            o.sql("INSERT INTO offers_cycle_variations_price (items_option_variation_id, offer_cycle_id, price, "
                  f"modified_by, created_by, date_created) VALUES ({VARIATION}, {cycle}, {variation_price}, 1, 1, NOW())")
    order = o.place_order(OFFER, ITEM, offer_extra={"order_offer_item_options": RED_SMALL})
    at_signup = charge_prices(order["order_offer_id"])
    o.make_due(order["next_charge"])
    o.batch("process")
    after_renewal = charge_prices(order["order_offer_id"])
    return {"order_offer_id": order["order_offer_id"], "signup": at_signup.get("1"),
            "renewal_scheduled": at_signup.get("2"), "renewal_billed": after_renewal.get("2")}


def same(value, expected):
    try:
        return value is not None and abs(float(value) - expected) < 0.005
    except ValueError:
        return False


def run():
    result = {"scenario": "PAR-OFF-031", "defect": "DEF-021"}
    cycle_list = ",".join(str(c) for c in CYCLES)
    original_cycles = {row["offer_cycle_id"]: row for row in o.sql(
        "SELECT offer_cycle_id, offer_cycle_price AS price, IFNULL(item_id,'NULL') AS item, "
        f"offer_cycle_product_type_id AS product_type FROM offers_cycle WHERE offer_cycle_id IN ({cycle_list})")}
    original_variation_prices = o.sql(
        f"SELECT * FROM offers_cycle_variations_price WHERE offer_cycle_id IN ({cycle_list})")
    result["original"] = {"cycles": original_cycles, "variation_prices": original_variation_prices}
    result["column_types"] = {
        "offer_cycle_price": o.one("SELECT COLUMN_TYPE AS t FROM information_schema.COLUMNS WHERE TABLE_SCHEMA=DATABASE() "
                                   "AND TABLE_NAME='offers_cycle' AND COLUMN_NAME='offer_cycle_price'"),
        "variation_price": o.one("SELECT COLUMN_TYPE AS t FROM information_schema.COLUMNS WHERE TABLE_SCHEMA=DATABASE() "
                                 "AND TABLE_NAME='offers_cycle_variations_price' AND COLUMN_NAME='price'")}
    result["item_and_variation"] = o.one(
        "SELECT i.item_price, v.items_option_variation_key AS variation_key, v.items_option_variation_price AS variation_price "
        f"FROM items i JOIN items_options_variations v ON v.item_id=i.item_id WHERE v.items_option_variation_id={VARIATION}")
    if any(row["product_type"] == "5" for row in original_cycles.values()):
        result["verdict"] = "PROBE INVALID: a step is product type 5 (dynamic item), which takes another branch"
        return result
    try:
        o.sql(f"UPDATE offers_cycle SET item_id={ITEM} WHERE offer_cycle_id IN ({cycle_list})")
        result["a_step_40_variation_30"] = case("40.00", "30.00")
        result["b_step_40_no_variation"] = case("40.00", None)
        result["c_step_0_no_variation"] = case("0.00", None)
        result["d_step_0_variation_0"] = case("0.00", "0.00")
    finally:
        o.sql(f"DELETE FROM offers_cycle_variations_price WHERE offer_cycle_id IN ({cycle_list})")
        for row in original_variation_prices:
            columns = ", ".join(row)
            values = ", ".join("NULL" if v == "NULL" else "'" + v.replace("'", "''") + "'" for v in row.values())
            o.sql(f"INSERT INTO offers_cycle_variations_price ({columns}) VALUES ({values})")
        for cycle_id, row in original_cycles.items():
            o.sql(f"UPDATE offers_cycle SET offer_cycle_price={row['price']}, item_id={row['item']} "
                  f"WHERE offer_cycle_id={cycle_id}")
    a, b, c, d = (result[k] for k in ("a_step_40_variation_30", "b_step_40_no_variation",
                                       "c_step_0_no_variation", "d_step_0_variation_0"))
    describe = lambda x: f"signup {x['signup']}, renewal scheduled {x['renewal_scheduled']}, billed {x['renewal_billed']}"
    if not (same(a["signup"], 30) and same(b["signup"], 40)):
        head = "PROBE INVALID: the controls did not bill 30.00 (a) and 40.00 (b)"
    elif same(c["signup"], 2) and same(c["renewal_billed"], 2):
        head = "DEF-021 CONFIRMED at signup and renewal: a 0.00 step billed the variation's 2.00"
    elif same(c["signup"], 2) or same(c["renewal_billed"], 2):
        head = "DEF-021 CONFIRMED in part: a 0.00 step billed 2.00 on one charge only"
    elif same(c["signup"], 0):
        head = "DEF-021 NOT AS READ: a 0.00 step billed 0.00"
    else:
        head = "DEF-021 UNEXPECTED: a 0.00 step billed neither 0.00 nor 2.00"
    workaround = "holds" if same(d["signup"], 0) and same(d["renewal_billed"], 0) else "does not hold"
    result["verdict"] = (f"{head}. (a) {describe(a)}; (b) {describe(b)}; (c) {describe(c)}; "
                         f"(d) workaround {workaround}: {describe(d)}")
    return result
