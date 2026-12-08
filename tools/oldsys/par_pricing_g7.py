"""Pricing group G7: tax sources and the customer balance.

Pairs (pricing-pairs.md): B1xT1, B1xT3, B1xT4, B1xT5 and the tax sources against each other. T2 (an
outside tax connection) is not runnable locally.

Code reading (Sublyticsbilling.php):
- calculate_tax 12337: a posted order_tax is used as is (12339); else a tax connection (12360); else the
  merchant account's rate when the shipping state is the account's state (12371); else the campaign's tax
  profile rate for the state and country (12384). Company setting 6 adds shipping to the taxed amount (12354).
- Signup: tax is worked out on the cart and spread over the charges BEFORE the balance and gift cards are
  taken off (_process_transaction_new 3585-3606; apply_tax 7088), so a balance does not lower tax.
- Renewals: tax is 0 when scheduled (4007) and worked out when processed (recalculate_transaction_tax 12291)
  from the merchant account the charge runs on; a posted signup tax does not carry.
- Balance: the posted apply_customer_balance is checked against the customer's unexpired completed
  "increase" rewards (valid_customer_balance 6056; Order_m::load_unexpired_reward_total 2874).

Setup (restored): offer 20 step 1 40.00 and step 2 15.00, step shipping 10.00 on both, quantity 1; order
address FL (oldsys default); campaign 1 tax profile = a new profile with an FL 10% record; merchant account
of the control order's charge set to state FL, rate 6% for case t3 only; company setting 6 for t2 only.
Expected:
  t0 no tax set up                         charge 1 tax 0.00, renewal 0.00
  t1 profile FL 10%                        charge 1 4.00 (on 40.00), renewal 1.50 (on 15.00)
  t2 t1 + company setting 6                charge 1 5.00 (on 50.00), renewal 2.50 (on 25.00)
  t3 t2 + merchant account FL 6%           charge 1 3.00 (on 50.00), renewal 1.50 (on 25.00), same account
  t4 t2 + posted order_tax 3.33            charge 1 3.33, renewal 2.50
  t5 t2 + 20.00 balance applied            charge 1 tax 5.00, balance 20.00, total 35.00 (40 + 10 + 5 - 20)
Company setting 6 is set explicitly: off for t0 and t1, on from t2 (the local copy has it on by default;
the first run restored it after t2, so t3 to t5 ran with it on, and these cases now say so).
"""
import time

import oldsys as o

OFFER, ITEM, CAMPAIGN = "20", "1", "1"
STEP_ONE, STEP_TWO = 24, 25
PROFILE_NAME = "Parity G7 tax"
STATE, COUNTRY = "FL", "US"

EXPECTED = {
    "t0_no_tax": {"tax": 0, "renewal_tax": 0},
    "t1_profile_10": {"tax": 4, "renewal_tax": 1.5},
    "t2_profile_with_shipping_taxed": {"tax": 5, "renewal_tax": 2.5},
    "t3_merchant_rate_6": {"tax": 3, "renewal_tax": 1.5},
    "t4_posted_tax": {"tax": 3.33, "renewal_tax": 2.5},
    "t5_balance_20": {"tax": 5, "balance": 20, "total": 35},
}


def charge(order_offer_id, cycle):
    return o.one("SELECT transaction_id, merchant_id, transaction_price AS price, transaction_shipping AS shipping, "
                 "transaction_tax AS tax, customer_balance_applied AS balance, transaction_total AS total, date_complete "
                 f"FROM transactions WHERE order_offer_id={int(order_offer_id)} AND transaction_cycle={cycle} "
                 "AND transaction_type_id=1 ORDER BY transaction_id DESC LIMIT 1")


def place_and_renew(extra_order=None, email=None, body_extra=None):
    if body_extra:
        original_post = o._post

        def post_with_extra(url, body):
            return original_post(url, {**body, **body_extra}) if url.endswith("order/doAddProcess") else original_post(url, body)
        o._post = post_with_extra
    try:
        order = o.place_order(OFFER, ITEM, offer_extra=extra_order, email=email)
    finally:
        if body_extra:
            o._post = original_post
    order_offer_id = order["order_offer_id"]
    first = charge(order_offer_id, 1)
    renewal_scheduled = charge(order_offer_id, 2)
    o.make_due(order["next_charge"])
    o.batch("process")
    return {"order_offer_id": order_offer_id, "charge_one": first, "renewal_scheduled": renewal_scheduled,
            "renewal_billed": charge(order_offer_id, 2)}


def run():
    result = {"scenario": "pricing G7"}
    original = {
        "steps": o.sql("SELECT offer_cycle_id, offer_cycle_price AS price, offer_cycle_shipping_price AS shipping "
                       f"FROM offers_cycle WHERE offer_cycle_id IN ({STEP_ONE},{STEP_TWO})"),
        "campaign_tax_profile": o.one(f"SELECT IFNULL(tax_profile_id,'NULL') AS v FROM campaigns WHERE campaign_id={CAMPAIGN}")["v"],
        "company_setting_6": o.one("SELECT company_setting_6 AS v FROM company WHERE company_id=1")["v"],
    }
    result["original"] = original
    profile_id, merchant, reward_id = None, None, None
    try:
        o.sql(f"UPDATE offers_cycle SET offer_cycle_price=40.00, offer_cycle_shipping_price=10.00 WHERE offer_cycle_id={STEP_ONE}")
        o.sql(f"UPDATE offers_cycle SET offer_cycle_price=15.00, offer_cycle_shipping_price=10.00 WHERE offer_cycle_id={STEP_TWO}")
        o.sql("UPDATE company SET company_setting_6=0 WHERE company_id=1")

        result["t0_no_tax"] = place_and_renew()
        merchant_id = result["t0_no_tax"]["charge_one"]["merchant_id"]
        merchant = o.one("SELECT merchant_id, IFNULL(merchant_state,'NULL') AS merchant_state, "
                         f"IFNULL(merchant_tax,'NULL') AS merchant_tax FROM merchants WHERE merchant_id={int(merchant_id)}")
        result["original"]["merchant"] = merchant
        o.sql(f"UPDATE merchants SET merchant_tax=0 WHERE merchant_id={int(merchant_id)}")

        o.sql("INSERT INTO tax_profiles (tax_profile_name, tax_profile_active, date_created, created_by, modified_by) "
              f"VALUES ('{PROFILE_NAME}', 1, NOW(), 1, 1)")
        profile_id = o.one(f"SELECT MAX(tax_profile_id) AS i FROM tax_profiles WHERE tax_profile_name='{PROFILE_NAME}'")["i"]
        o.sql("INSERT INTO tax_profiles_record (tax_profile_id, country_code, state_code, date_created, created_by, "
              f"modified_by, tax_rate) VALUES ({profile_id}, '{COUNTRY}', '{STATE}', NOW(), 1, 1, 10.00)")
        o.sql(f"UPDATE campaigns SET tax_profile_id={profile_id} WHERE campaign_id={CAMPAIGN}")

        result["t1_profile_10"] = place_and_renew()
        o.sql("UPDATE company SET company_setting_6=1 WHERE company_id=1")
        result["t2_profile_with_shipping_taxed"] = place_and_renew()

        o.sql(f"UPDATE merchants SET merchant_state='{STATE}', merchant_tax=6.00 WHERE merchant_id={int(merchant_id)}")
        result["t3_merchant_rate_6"] = place_and_renew()
        o.sql(f"UPDATE merchants SET merchant_tax=0 WHERE merchant_id={int(merchant_id)}")

        result["t4_posted_tax"] = place_and_renew(body_extra={"order_tax": "3.33"})

        email = f"parity+g7balance{int(time.time())}@vriostagingtestorder.com"
        first = o.place_order(OFFER, ITEM, email=email)
        first_order = o.order_id_of(first["order_offer_id"])
        columns = o.sql("SHOW COLUMNS FROM orders_reward")
        names = {row["Field"] for row in columns}
        values = {"order_id": first_order, "order_offer_id": first["order_offer_id"], "order_reward_total": "20.00",
                  "order_reward_total_used": "0.00", "order_reward_type": "'increase'", "date_complete": "NOW()",
                  "date_expire": "'0000-00-00 00:00:00'", "date_created": "NOW()", "created_by": "1", "modified_by": "1"}
        values = {k: v for k, v in values.items() if k in names}
        for row in columns:
            required = row["Null"] == "NO" and row["Default"] == "NULL" and "auto_increment" not in row["Extra"]
            if required and row["Field"] not in values:
                numeric = any(kind in row["Type"] for kind in ("int", "decimal", "float", "double"))
                values[row["Field"]] = "0" if numeric else "''"
        result["balance_reward_columns_filled"] = sorted(values)
        o.sql(f"INSERT INTO orders_reward ({', '.join(values)}) VALUES ({', '.join(values.values())})")
        reward_id = o.one(f"SELECT MAX(order_reward_id) AS i FROM orders_reward WHERE order_id={first_order}")["i"]
        result["t5_balance_20"] = place_and_renew(email=email, body_extra={"apply_customer_balance": "20.00"})
    finally:
        o.sql(f"UPDATE campaigns SET tax_profile_id={original['campaign_tax_profile']} WHERE campaign_id={CAMPAIGN}")
        o.sql(f"UPDATE company SET company_setting_6={original['company_setting_6']} WHERE company_id=1")
        for step in original["steps"]:
            o.sql(f"UPDATE offers_cycle SET offer_cycle_price={step['price']}, offer_cycle_shipping_price={step['shipping']} "
                  f"WHERE offer_cycle_id={step['offer_cycle_id']}")
        if merchant:
            state = "NULL" if merchant["merchant_state"] == "NULL" else f"'{merchant['merchant_state']}'"
            o.sql(f"UPDATE merchants SET merchant_state={state}, merchant_tax={merchant['merchant_tax']} "
                  f"WHERE merchant_id={merchant['merchant_id']}")
        if profile_id:
            o.sql(f"DELETE FROM tax_profiles_record WHERE tax_profile_id={profile_id}")
            o.sql(f"DELETE FROM tax_profiles WHERE tax_profile_id={profile_id}")

    differences = {}
    for name, want in EXPECTED.items():
        record = result.get(name) or {}
        first, renewal = record.get("charge_one") or {}, record.get("renewal_billed") or {}
        got = {"tax": first.get("tax"), "balance": first.get("balance"), "total": first.get("total"),
               "renewal_tax": renewal.get("tax")}
        off = [f"{k} {got[k]} (read {v})" for k, v in want.items()
               if got[k] in (None, "NULL") or abs(float(got[k]) - v) >= 0.005]
        if name == "t3_merchant_rate_6" and renewal.get("merchant_id") != first.get("merchant_id"):
            off.append(f"renewal ran on merchant {renewal.get('merchant_id')}, charge 1 on {first.get('merchant_id')}")
        if off:
            differences[name] = off
    result["differences_from_code_reading"] = differences
    result["balance_reward_row"] = reward_id
    head = ("PROBE INVALID: control t0 " + "; ".join(differences["t0_no_tax"])) if "t0_no_tax" in differences else (
        "ALL AS READ" if not differences else "NOT AS READ: " + " | ".join(f"{k}: {'; '.join(v)}" for k, v in differences.items()))

    def line(name):
        record = result.get(name) or {}
        first, renewal = record.get("charge_one") or {}, record.get("renewal_billed") or {}
        return (f"{name}: charge 1 tax {first.get('tax')} balance {first.get('balance')} total {first.get('total')}; "
                f"renewal tax {renewal.get('tax')} (scheduled {(record.get('renewal_scheduled') or {}).get('tax')})")
    result["verdict"] = head + ". " + " || ".join(line(n) for n in EXPECTED)
    return result
