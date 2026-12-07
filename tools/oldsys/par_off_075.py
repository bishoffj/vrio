"""PAR-OFF-075 / DEF-040: a flat reward to the customer's balance, then a refund.

Code reading: (a) a successful charge on a step with a flat reward adds an orders_reward
"increase" row with its expiry (5256-5270); (b) no reversal on refund was found. To confirm.
Setup (restored): offer 20 step 2 gets a flat $5.00 reward, type 1, expiring in 30 days.
Control: before charge 2 is billed there is no reward row.
"""
import oldsys as o

OFFER, ITEM = "20", "1"


def rewards(oo):
    return o.sql("SELECT order_reward_id, order_reward_total AS total, order_reward_source AS source, "
                 f"order_reward_type AS type, date_expire FROM orders_reward WHERE order_offer_id={int(oo)} ORDER BY order_reward_id")


def run():
    result = {"scenario": "PAR-OFF-075", "defect": "DEF-040"}
    orig = o.one("SELECT offer_cycle_reward_type_id AS t, offer_cycle_reward_flat_rate AS f, offer_cycle_reward_expiration AS e "
                 "FROM offers_cycle WHERE offer_cycle_id=25")
    try:
        o.sql("UPDATE offers_cycle SET offer_cycle_reward_type_id=1, offer_cycle_reward_flat_rate=5.00, "
              "offer_cycle_reward_expiration=30 WHERE offer_cycle_id=25")
        order = o.place_order(OFFER, ITEM)
        oo = order["order_offer_id"]
        result["before_charge_2"] = rewards(oo)
        o.make_due(order["next_charge"])
        o.batch("process")
        result["after_charge_2"] = rewards(oo)
        st, resp = o.api("transaction/doRefund", {"transaction_id": order["next_charge"], "refund_amount": "15.00"})
        result["refund_call"] = {"status": st, "response": str(resp)[:300]}
        result["after_refund"] = rewards(oo)
    finally:
        o.sql(f"UPDATE offers_cycle SET offer_cycle_reward_type_id={orig['t']}, offer_cycle_reward_flat_rate={orig['f']}, "
              f"offer_cycle_reward_expiration={orig['e']} WHERE offer_cycle_id=25")
    b, a, r = result["before_charge_2"], result["after_charge_2"], result["after_refund"]
    if b:
        head = "PROBE INVALID: a reward existed before charge 2"
    elif not a:
        head = "NOT AS READ: no reward after charge 2"
    elif result["refund_call"]["status"] != 200:
        head = "reward added; REFUND FAILED, read refund_call"
    elif len(r) == len(a):
        head = "CONFIRMED: reward added on charge 2 and NOT reversed by the refund"
    else:
        head = "reward added; the refund changed the reward records"
    result["verdict"] = f"{head}. after charge 2: {a}; after refund: {r}"
    return result
