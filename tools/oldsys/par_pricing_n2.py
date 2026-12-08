"""DEF-078 (pricing inputs N2): a staff item swap on a waiting charge prices one unit.

Code reading: transaction/doSwapItem -> Sublyticsbilling::swap_transaction_item sets the charge price to the
step's unit price (9709) and passes it to format_discounts as the line total (9718). Every other path
passes unit price x quantity (3949). The subscription-level swap (order_offer/doSwapItem ->
swap_order_offer_item) goes through _transaction_id, so it should multiply.

Validation (MY_Form_validation::transaction_can_swap_item 4478-4500): the waiting charge's step must be
product type 5 (dynamic item) and the subscription's item must have variations or swap options.

Setup (restored): offer 20 step 24 (step 1) on item 6; step 25 (step 2) on item 6 with product type 5.
Quantity 3, Red / Small chosen (variation 1, 2.00). The waiting charge 2 is priced from the dynamic-item
chain: variation price x 3 = 6.00 (control: shows quantity is applied when the charge is scheduled).
Then the item is swapped to Red / Medium (variation 2, 4.00):
  (A) on the waiting charge (staff path)        -> read from code: 4.00 (one unit)    correct: 12.00
  (B) on the subscription (control path)        -> expected 12.00
"""
import oldsys as o

OFFER, ITEM = "20", "6"
STEP_ONE, STEP_TWO = 24, 25
RED_SMALL = [{"item_option_id": "1", "item_option_value_id": "1"},
             {"item_option_id": "2", "item_option_value_id": "4"}]
RED_MEDIUM_VARIATION = "2"
QUANTITY = 3


def waiting_charge(order_offer_id):
    return o.one("SELECT transaction_id, transaction_price AS price, transaction_discount_total AS discount, "
                 "transaction_total AS total, item_id FROM transactions "
                 f"WHERE order_offer_id={int(order_offer_id)} AND transaction_cycle=2 AND transaction_type_id IN (1,6) "
                 "AND date_complete='0000-00-00 00:00:00' AND date_cancelled='0000-00-00 00:00:00' "
                 "ORDER BY transaction_id DESC LIMIT 1")


def new_order():
    order = o.place_order(OFFER, ITEM, quantity=str(QUANTITY), offer_extra={"order_offer_item_options": RED_SMALL})
    return order["order_offer_id"], waiting_charge(order["order_offer_id"])


def same(value, expected):
    try:
        return value is not None and abs(float(value) - expected) < 0.005
    except ValueError:
        return False


def run():
    result = {"scenario": "pricing N2", "defect": "DEF-078"}
    original = {row["offer_cycle_id"]: row for row in o.sql(
        "SELECT offer_cycle_id, IFNULL(item_id,'NULL') AS item, offer_cycle_product_type_id AS product_type "
        f"FROM offers_cycle WHERE offer_cycle_id IN ({STEP_ONE},{STEP_TWO})")}
    result["original"] = original
    result["variations"] = o.sql("SELECT items_option_variation_id AS id, items_option_variation_key AS variation_key, "
                                 "items_option_variation_price AS price FROM items_options_variations "
                                 f"WHERE items_option_variation_id IN (1,{RED_MEDIUM_VARIATION})")
    try:
        o.sql(f"UPDATE offers_cycle SET item_id={ITEM} WHERE offer_cycle_id IN ({STEP_ONE},{STEP_TWO})")
        o.sql(f"UPDATE offers_cycle SET offer_cycle_product_type_id=5 WHERE offer_cycle_id={STEP_TWO}")

        order_offer_a, before_a = new_order()
        status, response = o.api("transaction/doSwapItem", {
            "transaction_id": before_a["transaction_id"], "item_id": ITEM,
            "items_option_variation_id": RED_MEDIUM_VARIATION, "transaction_notes": "parity N2"})
        result["a_charge_swap"] = {"order_offer_id": order_offer_a, "before": before_a,
                                   "call": {"status": status, "response": str(response)[:400]},
                                   "after": waiting_charge(order_offer_a)}

        order_offer_b, before_b = new_order()
        status, response = o.api("order_offer/doSwapItem", {
            "order_offer_id": order_offer_b, "item_id": ITEM,
            "items_option_variation_id": RED_MEDIUM_VARIATION, "order_offer_notes": "parity N2"})
        result["b_subscription_swap"] = {"order_offer_id": order_offer_b, "before": before_b,
                                         "call": {"status": status, "response": str(response)[:400]},
                                         "after": waiting_charge(order_offer_b)}
    finally:
        for cycle_id, row in original.items():
            o.sql(f"UPDATE offers_cycle SET item_id={row['item']}, offer_cycle_product_type_id={row['product_type']} "
                  f"WHERE offer_cycle_id={cycle_id}")
    a, b = result["a_charge_swap"], result["b_subscription_swap"]
    price = lambda record: record and record["price"]
    describe = lambda x: f"before {price(x['before'])}, after {price(x['after'])} (call {x['call']['status']})"
    if not (same(price(a["before"]), 6) and same(price(b["before"]), 6)):
        head = "PROBE INVALID: the waiting charge was not 3 x 2.00 = 6.00 before the swap"
    elif not same(price(b["after"]), 12):
        head = "PROBE INVALID: the subscription swap (control) did not give 3 x 4.00 = 12.00"
    elif same(price(a["after"]), 4):
        head = "DEF-078 CONFIRMED: the charge-level swap priced one unit (4.00) where the subscription swap gave 12.00"
    elif same(price(a["after"]), 12):
        head = "DEF-078 NOT AS READ: the charge-level swap gave 12.00"
    else:
        head = "DEF-078 UNEXPECTED: see the record"
    result["verdict"] = f"{head}. (A) charge swap: {describe(a)}; (B) subscription swap: {describe(b)}"
    return result
