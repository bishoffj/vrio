"""PAR-CAT-020: referral programmes: renewals, refunds and chargebacks of the referred order.

Code reading: after every approved sale or capture (Sublyticsbilling::process 4704-4710, renewals included)
RewardUtil::apply_order_reward_profile (202) records an action for the referrer when the order carries a referral
token of another customer and that customer has no OTHER placed order with the token. store_reward_profile_action
(637-680) first looks for an action with the same profile, referrer and order, so a renewal of the same order adds
nothing. No code removes an action: a refunded or charged-back referred order keeps its action.
Setup (restored): a referral profile (type 1, no offer or item limits, one tier at threshold 99 so no claim is made)
attached to campaign 1, and a token for a referrer customer. Everything added is deleted at the end; the orders stay.
Expected from code:
  (a) control: referred customer A's first order with the token    1 action for the referrer, on A's order
      control: the referrer orders with their own token           no action
  (b) A's renewal approved                                        still 1 action for A's order
  (c) A places a second order with the token                       no new action
  (d) A's first charge refunded in full                           A's action stays
  (e) referred customer B's order, then charged back in full       B's action stays
"""
import time
import oldsys as o

OFFER, ITEM, CAMPAIGN = "20", "1", "1"


def actions(profile_id):
    return o.sql("SELECT reward_profile_action_id, customer_id, order_id, reward_profile_claim_id FROM reward_profiles_actions "
                 f"WHERE reward_profile_id={int(profile_id)} ORDER BY reward_profile_action_id")


def sale_row(order_offer_id):
    return o.one("SELECT transaction_id, transaction_total AS total FROM transactions WHERE transaction_charge=1 "
                 f"AND transaction_cycle=1 AND order_id={int(o.order_id_of(order_offer_id))} ORDER BY transaction_id LIMIT 1")


def customer_of(order_offer_id):
    return o.subscription(order_offer_id)["customer_id"]


def run():
    result = {"scenario": "PAR-CAT-020"}
    token = f"paritycat020{int(time.time())}"
    profile_id = None
    try:
        referrer_order = o.place_order(OFFER, ITEM)
        referrer = customer_of(referrer_order["order_offer_id"])
        referrer_email = o.one(f"SELECT email FROM customers WHERE customer_id={int(referrer)}")["email"]

        o.sql("INSERT INTO reward_profiles (reward_profile_name, reward_profile_type_id, reward_profile_one_per_customer, "
              "reward_profile_active, date_created, created_by, modified_by) "
              "VALUES ('parity CAT-020 referral', 1, 0, 1, NOW(), 1, 1)")
        profile_id = o.one("SELECT MAX(reward_profile_id) AS v FROM reward_profiles")["v"]
        o.sql("INSERT INTO reward_profiles_cycle (reward_profile_id, reward_profile_cycle_type_id, reward_profile_cycle_threshold, "
              f"reward_profile_cycle_active, date_created, created_by, modified_by) VALUES ({int(profile_id)}, 1, 99, 1, NOW(), 1, 1)")
        o.sql("INSERT INTO campaigns_reward_profiles (campaign_id, reward_profile_id, date_created, created_by, modified_by) "
              f"VALUES ({CAMPAIGN}, {int(profile_id)}, NOW(), 1, 1)")
        o.sql("INSERT INTO reward_profiles_customer_tokens (reward_profile_id, customer_id, token, date_created, created_by, modified_by) "
              f"VALUES ({int(profile_id)}, {int(referrer)}, '{token}', NOW(), 1, 1)")
        referred = {"referral_token": token}

        a_order = o.place_order(OFFER, ITEM, extra=referred)
        a_customer = customer_of(a_order["order_offer_id"])
        a_order_id = o.order_id_of(a_order["order_offer_id"])
        result["a_referred_first_order"] = {"order_id": a_order_id, "customer": a_customer,
                                            "order_token": o.one(f"SELECT referral_token FROM orders WHERE order_id={int(a_order_id)}"),
                                            "actions": actions(profile_id)}
        o.place_order(OFFER, ITEM, email=referrer_email, extra=referred)
        result["a_self_referral"] = {"actions": actions(profile_id)}

        o.make_due(a_order["next_charge"])
        o.batch("process")
        renewal = o.one("SELECT transaction_id, transaction_declined AS declined FROM transactions "
                        f"WHERE order_offer_id={int(a_order['order_offer_id'])} AND transaction_cycle=2 AND transaction_type_id=1 "
                        "ORDER BY transaction_id DESC LIMIT 1")
        result["b_renewal"] = {"charge": renewal, "actions": actions(profile_id)}

        a_email = o.one(f"SELECT email FROM customers WHERE customer_id={int(a_customer)}")["email"]
        second = o.place_order(OFFER, ITEM, email=a_email, extra=referred)
        result["c_second_order"] = {"order_id": o.order_id_of(second["order_offer_id"]),
                                    "same_customer": customer_of(second["order_offer_id"]) == a_customer,
                                    "actions": actions(profile_id)}

        sale = sale_row(a_order["order_offer_id"])
        status, response = o.api("transaction/doRefund", {"transaction_id": sale["transaction_id"], "refund_amount": sale["total"],
                                                          "transaction_notes": "parity CAT-020"})
        result["d_refund"] = {"call": {"status": status, "response": str(response)[:200]}, "actions": actions(profile_id)}

        b_order = o.place_order(OFFER, ITEM, extra=referred)
        b_sale = sale_row(b_order["order_offer_id"])
        after_b = actions(profile_id)
        status, response = o.api("transaction/doChargeback", {
            "transaction_id": b_sale["transaction_id"], "chargeback_amount": b_sale["total"],
            "date_chargeback": time.strftime("%Y-%m-%d"), "chargeback_code": "parity", "chargeback_case_id": "parity-cat-020",
            "chargeback_reference_id": "parity-cat-020", "cancel_all_customer_order_offer": "0", "cancel_active_shipment": "0",
            "transaction_notes": "parity CAT-020"})
        result["e_chargeback"] = {"order_id": o.order_id_of(b_order["order_offer_id"]), "actions_after_order": after_b,
                                  "call": {"status": status, "response": str(response)[:200]}, "actions": actions(profile_id)}
    finally:
        if profile_id:
            o.sql(f"DELETE FROM reward_profiles_actions WHERE reward_profile_id={int(profile_id)}")
            o.sql(f"DELETE FROM reward_profiles_customer_tokens WHERE reward_profile_id={int(profile_id)}")
            o.sql(f"DELETE FROM campaigns_reward_profiles WHERE reward_profile_id={int(profile_id)}")
            o.sql(f"DELETE FROM reward_profiles_cycle WHERE reward_profile_id={int(profile_id)}")
            o.sql(f"DELETE FROM reward_profiles WHERE reward_profile_id={int(profile_id)}")

    a = result["a_referred_first_order"]
    a_actions = [x for x in a["actions"] if x["order_id"] == str(a["order_id"]) and x["customer_id"] == str(referrer)]
    if len(a["actions"]) != 1 or len(a_actions) != 1:
        result["verdict"] = f"PROBE INVALID: the referred first order did not add exactly one action for the referrer ({a['actions']})"
        return result
    if len(result["a_self_referral"]["actions"]) != 1:
        result["verdict"] = f"PROBE INVALID: the referrer's own order changed the actions ({result['a_self_referral']['actions']})"
        return result
    findings = ["(a) control: one action for the referred first order; none for self-referral"]
    b = result["b_renewal"]
    if not b["charge"] or b["charge"]["declined"] != "0":
        findings.append(f"(b) NOT RUN: renewal not approved ({b['charge']})")
    else:
        findings.append("(b) AS READ: renewal added no action" if len(b["actions"]) == 1
                        else f"(b) NOT AS READ: renewal changed actions to {len(b['actions'])}")
    c = result["c_second_order"]
    findings.append(("(c) AS READ: second order with the token added no action" if len(c["actions"]) == 1
                     else f"(c) NOT AS READ: {len(c['actions'])} actions") + f" (same customer: {c['same_customer']})")
    d = result["d_refund"]
    findings.append("(d) AS READ: the action stays after a full refund"
                    if any(x["order_id"] == str(a["order_id"]) for x in d["actions"]) else "(d) NOT AS READ: refund removed the action")
    e = result["e_chargeback"]
    b_kept = [x for x in e["actions"] if x["order_id"] == str(e["order_id"])]
    if not [x for x in e["actions_after_order"] if x["order_id"] == str(e["order_id"])]:
        findings.append("(e) NOT RUN: B's order added no action")
    else:
        findings.append("(e) AS READ: the action stays after a full chargeback" if b_kept
                        else "(e) NOT AS READ: chargeback removed the action")
    result["verdict"] = " / ".join(findings)
    return result
