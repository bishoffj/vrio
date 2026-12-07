"""PAR-OFF-041 / DEF-025: renewal shipping with step shipping, quantity and the campaign flag.

Code reading (_campaign_shipping 3393-3437): step shipping is multiplied by quantity only
when the campaign's "recurring shipping profile" flag is on and the product type is 1, 2 or 5.
(b) flag off: returns before multiplying, so the renewal carries 5.00 although signup charged 10.00.
(c) other product type: returns at once, same effect.
Setup (restored): offer 20 steps 1 and 2 get step shipping 5.00; quantity 2; campaign 1 flag set per case;
shipping profile 15 (free) so the profile adds nothing.
"""
import oldsys as o

OFFER, ITEM, CAMPAIGN = "20", "1", "1"


def case(flag, product_type):
    o.sql(f"UPDATE campaigns SET campaign_shipping_profile_recurring={flag} WHERE campaign_id={CAMPAIGN}")
    o.sql(f"UPDATE offers_cycle SET offer_cycle_product_type_id={product_type} WHERE offer_cycle_id=25")
    order = o.place_order(OFFER, ITEM, quantity="2")
    scheduled = {r["cycle"]: r["shipping"] for r in o.charges(order["order_offer_id"])}
    o.make_due(order["next_charge"])
    o.batch("process")
    after = {r["cycle"]: r["shipping"] for r in o.charges(order["order_offer_id"])
             if r["transaction_id"] == order["next_charge"] or r["cycle"] == "1"}
    return {"signup_shipping": scheduled.get("1"), "renewal_shipping_scheduled": scheduled.get("2"),
            "renewal_shipping_billed": after.get("2")}


def run():
    result = {"scenario": "PAR-OFF-041", "defect": "DEF-025"}
    orig = o.one(f"SELECT campaign_shipping_profile_recurring AS f FROM campaigns WHERE campaign_id={CAMPAIGN}")["f"]
    cyc = {r["offer_cycle_id"]: r for r in o.sql(
        "SELECT offer_cycle_id, offer_cycle_shipping_price AS sp, offer_cycle_product_type_id AS pt FROM offers_cycle "
        "WHERE offer_cycle_id IN (24,25)")}
    result["original"] = {"campaign_flag": orig, "cycles": cyc}
    try:
        o.sql("UPDATE offers_cycle SET offer_cycle_shipping_price=5.00 WHERE offer_cycle_id IN (24,25)")
        result["a_flag_on"] = case(1, cyc["25"]["pt"])
        result["b_flag_off"] = case(0, cyc["25"]["pt"])
        result["c_flag_on_other_type"] = case(1, 3)
    finally:
        o.sql(f"UPDATE campaigns SET campaign_shipping_profile_recurring={orig} WHERE campaign_id={CAMPAIGN}")
        for cid, r in cyc.items():
            o.sql(f"UPDATE offers_cycle SET offer_cycle_shipping_price={r['sp']}, offer_cycle_product_type_id={r['pt']} "
                  f"WHERE offer_cycle_id={cid}")
    a, b, c = result["a_flag_on"], result["b_flag_off"], result["c_flag_on_other_type"]
    fmt = lambda x: f"signup {x['signup_shipping']}, renewal scheduled {x['renewal_shipping_scheduled']}, billed {x['renewal_shipping_billed']}"
    if a["renewal_shipping_billed"] != "10.00":
        head = "PROBE CHECK: flag on did not give 10.00 on renewal"
    elif b["renewal_shipping_billed"] == "5.00" and b["signup_shipping"] == "10.00":
        head = "DEF-025 CONFIRMED (b)"
    else:
        head = "DEF-025 (b) NOT AS READ"
    result["verdict"] = f"{head}: (a) {fmt(a)}; (b) {fmt(b)}; (c) {fmt(c)}"
    return result
