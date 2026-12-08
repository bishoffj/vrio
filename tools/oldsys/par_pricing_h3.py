"""Pricing leftovers H3: the cart-level flat split (DEF-011, host branch N5) and two-step checkout (D1xD2, D2xD5).

Part 1, code reading (format_discounts 7565-7575): a flat cart-level code (discount_application_type_id 2) is
split across the cart's lines. On hosts hemper, local, crm, everything420 (and demo, staging, which count as
crm) it is weighted by line value and the last of the largest lines takes the rounding remainder
(weighted_cart_discount); elsewhere it is divided evenly by the number of lines carrying the code
(count_discount_offers) with no remainder rule. 10.00 over three 20.00 lines: even 3.33 x 3 = 9.99 (0.01 never
given, DEF-011); weighted 3.33 + 3.33 + 3.34 = 10.00. The measured total shows which branch this copy takes.
Setup: code QA100PERCOFF's cycle switched to flat 10.00 for the run (cart-level, one-time); three lines on
three different offers, 20, 23 and 24 (step 1 at 20.00 on item 1 in the seed; offer 20's step set to 20.00),
quantity 1 each. First run (2026-12-07) posted offer 20 three times with items 1, 2, 3: the order got one
subscription (item 1, 20.00) carrying the whole 10.00, and the call answered "Order successful". For an offer
whose item is fixed, the line's item comes from the offer, so the three lines matched one existing line and
updated it (_order_offers 2549-2565).

Part 2, code reading: an order discount is stored on the order (orders.order_discount) and read for every
charge (calculate_discount 7259). Through the one-step API it cannot exist at charge 1; with order/doAdd then
order/doProcess it can be set between them. Charge 1 then takes promotional, order and quantity discounts
together (format_discounts order: promotional, order, quantity). Model: line 60.00 (3 x 20.00), promotional
5.00 per unit = 15.00 (does not lower the base), order 10% of 60.00 = 6.00, quantity 10% of 54.00 = 5.40;
total 26.40.
"""
import time

import oldsys as o

OFFER, STEP_ONE, CART_CODE = "20", 24, "QA100PERCOFF"
CART_OFFERS = ("20", "23", "24")
PROMOTION_NAME = "Parity H3 flat 5 per unit"


def body_base(email):
    return {"connection_id": "1", "campaign_id": "1", "email": email, "phone": "1234567890",
            "bill_fname": "John", "bill_lname": "Malone", "bill_organization": "ORG", "bill_country": "US",
            "bill_address1": "Address 1", "bill_city": "Denver", "bill_state": "FL", "bill_zipcode": "80014",
            "shipping_same": True, "shipping_profile_id": "15"}


def card():
    return {"payment_method_id": "1", "currency_id": "1", "card_type_id": "2", "card_number": o.APPROVE_CARD,
            "card_cvv": "999", "card_exp_month": "12", "card_exp_year": "2029"}


def charges_of_order(order_id):
    """Subscription lines only (order_offer_id 0 is the order-level charge row)."""
    return o.sql("SELECT t.transaction_id, t.order_offer_id, t.item_id, t.transaction_cycle AS cycle, "
                 "t.transaction_price AS price, t.promotional_profile_discount_total AS promotional, "
                 "t.quantity_discount_cycle_total AS quantity, t.discount_cycle_total AS code, "
                 "t.transaction_discount_total AS discount, t.transaction_total AS total FROM transactions t "
                 f"WHERE t.order_id={int(order_id)} AND t.order_offer_id>0 AND t.transaction_type_id=1 AND t.transaction_cycle=1 "
                 "ORDER BY t.transaction_id")


def find_order_id(response):
    if isinstance(response, dict):
        for key in ("order_id",):
            if key in response and str(response[key]).isdigit():
                return str(response[key])
        for value in response.values():
            found = find_order_id(value)
            if found:
                return found
    if isinstance(response, list):
        for value in response:
            found = find_order_id(value)
            if found:
                return found
    return None


def run():
    result = {"scenario": "pricing leftovers H3"}
    step = o.one("SELECT offer_cycle_price AS price, IFNULL(quantity_discount_id,'NULL') AS quantity_discount "
                 f"FROM offers_cycle WHERE offer_cycle_id={STEP_ONE}")
    code_cycle = o.one("SELECT c.discount_cycle_id, c.discount_cycle_type_id AS kind, c.discount_cycle_flat_rate AS flat, "
                       "c.discount_cycle_percentage AS percent, d.discount_application_type_id AS application "
                       f"FROM discounts d JOIN discounts_cycle c ON c.discount_id=d.discount_id WHERE d.discount_code='{CART_CODE}'")
    tier = o.one("SELECT quantity_discount_cycle_type_id AS kind, quantity_discount_cycle_percentage AS percent "
                 "FROM quantity_discounts_cycle WHERE quantity_discount_cycle_id=1")
    result["original"] = {"step_one": step, "cart_code_cycle": code_cycle, "quantity_tier": tier}
    promotion_id = None
    try:
        o.sql(f"UPDATE offers_cycle SET offer_cycle_price=20.00, quantity_discount_id=NULL WHERE offer_cycle_id={STEP_ONE}")
        o.sql(f"UPDATE discounts_cycle SET discount_cycle_type_id=2, discount_cycle_flat_rate=10.00 "
              f"WHERE discount_cycle_id={code_cycle['discount_cycle_id']}")
        email = f"parity+h3cart{int(time.time()*1000)}@vriostagingtestorder.com"
        lines = [{"offer_id": offer, "item_id": "1", "order_offer_quantity": "1", "discount_code": CART_CODE}
                 for offer in CART_OFFERS]
        status, response = o.api("order/doAddProcess", {**body_base(email), **card(), "offers": lines})
        order_id = find_order_id(response)
        result["part1_call"] = {"status": status, "response": str(response)[:400], "order_id": order_id}
        result["part1_lines"] = charges_of_order(order_id) if order_id else []
        result["part1_cart_steps"] = o.sql("SELECT offer_id, offer_cycle_price AS price, item_id, offer_cycle_product_type_id AS product_type "
                                           f"FROM offers_cycle WHERE offer_cycle_weight=1 AND offer_id IN ({','.join(CART_OFFERS)})")
        o.sql(f"UPDATE discounts_cycle SET discount_cycle_type_id={code_cycle['kind']}, discount_cycle_flat_rate={code_cycle['flat']} "
              f"WHERE discount_cycle_id={code_cycle['discount_cycle_id']}")

        o.sql(f"UPDATE quantity_discounts_cycle SET quantity_discount_cycle_type_id=1, quantity_discount_cycle_percentage=10 "
              "WHERE quantity_discount_cycle_id=1")
        o.sql(f"UPDATE offers_cycle SET quantity_discount_id=1 WHERE offer_cycle_id={STEP_ONE}")
        o.sql("INSERT INTO promotional_profiles (promotional_profile_name, promotional_profile_value_type_id, "
              "promotional_profile_value, promotional_profile_active, date_created, created_by, modified_by) "
              f"VALUES ('{PROMOTION_NAME}', 2, '5.00', 1, NOW(), 1, 1)")
        promotion_id = o.one("SELECT MAX(promotional_profile_id) AS i FROM promotional_profiles "
                             f"WHERE promotional_profile_name='{PROMOTION_NAME}'")["i"]
        o.sql("INSERT INTO promotional_profiles_offers (offer_id, promotional_profile_id, date_created, created_by, modified_by) "
              f"VALUES ({OFFER}, {promotion_id}, NOW(), 1, 1)")
        email = f"parity+h3twostep{int(time.time()*1000)}@vriostagingtestorder.com"
        status, response = o.api("order/doAdd", {**body_base(email), "offers": [
            {"offer_id": OFFER, "item_id": "1", "order_offer_quantity": "3"}]})
        order_id = find_order_id(response)
        result["part2_add"] = {"status": status, "response": str(response)[:400], "order_id": order_id}
        if order_id:
            o.sql(f"UPDATE orders SET order_discount=10 WHERE order_id={int(order_id)}")
            status, response = o.api("order/doProcess", {"order_id": order_id, **card(), "shipping_profile_id": "15"})
            result["part2_process"] = {"status": status, "response": str(response)[:400]}
            result["part2_lines"] = charges_of_order(order_id)
    finally:
        o.sql(f"UPDATE discounts_cycle SET discount_cycle_type_id={code_cycle['kind']}, discount_cycle_flat_rate={code_cycle['flat']} "
              f"WHERE discount_cycle_id={code_cycle['discount_cycle_id']}")
        o.sql(f"UPDATE quantity_discounts_cycle SET quantity_discount_cycle_type_id={tier['kind']}, "
              f"quantity_discount_cycle_percentage={tier['percent']} WHERE quantity_discount_cycle_id=1")
        o.sql(f"UPDATE offers_cycle SET offer_cycle_price={step['price']}, quantity_discount_id={step['quantity_discount']} "
              f"WHERE offer_cycle_id={STEP_ONE}")
        if promotion_id:
            o.sql(f"DELETE FROM promotional_profiles_offers WHERE promotional_profile_id={promotion_id}")
            o.sql(f"DELETE FROM promotional_profiles WHERE promotional_profile_id={promotion_id}")

    parts = []
    lines = result.get("part1_lines") or []
    codes = [float(r["code"]) for r in lines]
    if len(lines) != 3:
        parts.append(f"part 1 PROBE INVALID: {len(lines)} lines charged (call {result['part1_call']['status']})")
    elif abs(sum(codes) - 9.99) < 0.005 and all(abs(c - 3.33) < 0.005 for c in codes):
        parts.append("part 1 EVEN SPLIT: 3.33 x 3 = 9.99, DEF-011 CONFIRMED (0.01 never given); this copy takes the even branch")
    elif abs(sum(codes) - 10.00) < 0.005:
        parts.append(f"part 1 WEIGHTED SPLIT: {codes} = 10.00; this copy takes the host branch (local/crm list)")
    else:
        parts.append(f"part 1 UNEXPECTED: {codes}")
    two = result.get("part2_lines") or []
    if not two:
        parts.append("part 2 PROBE INVALID: no charge (add " + str((result.get('part2_add') or {}).get('status')) +
                     ", process " + str((result.get('part2_process') or {}).get('status')) + ")")
    else:
        line = two[0]
        got = {k: float(line[k]) for k in ("promotional", "quantity", "discount")}
        want = {"promotional": 15.00, "quantity": 5.40, "discount": 26.40}
        off = [f"{k} {got[k]:.2f} (model {v:.2f})" for k, v in want.items() if abs(got[k] - v) >= 0.005]
        parts.append("part 2 AS MODELLED: promotional 15.00 + order 6.00 + quantity 5.40 = 26.40" if not off
                     else "part 2 DIFFERS: " + "; ".join(off) + f" (price {line['price']}, total {line['total']})")
    result["verdict"] = " | ".join(parts)
    return result
