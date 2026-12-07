"""PAR-OFF-027 / DEF-020: billing that starts on delivery, a staff extension, and no delivery.

Code reading: with the "delivered" trigger the next charge is created undated (5590) and the
billing job skips undated charges (get_scheduled 577). (a) On delivery the date becomes
delivery + step length, at the step's hour (Ship.php 1166-1175). (b) The staff extension value
replaces the length rather than adding to it (1169). (c) Never delivered: never billed.
The trigger is read from the step just charged (as the hour is, PAR-OFF-021), so offer 20
step 1 gets trigger type 2 and length 10. The extension is the charge's
transaction_deliver_extend_value (set by the staff date form; set directly here). Restored.
"""
import datetime
import oldsys as o

OFFER, ITEM = "20", "1"


def deliver(oo):
    ship = next((s for s in o.shipments(oo) if s["date_cancel"].startswith("0000")), None)
    if not ship:
        return "no shipment"
    today = datetime.date.today().isoformat()
    s1 = o.api("shipment/doTracking", {"shipment_id": ship["shipment_id"], "shipment_tracking_id": "probe",
                                        "carrier_id": "1", "date_complete": today})
    s2 = o.api("shipment/doDeliver", {"shipment_id": ship["shipment_id"], "date_deliver": today})
    return {"shipped": s1[0], "delivered": s2[0], "deliver_response": str(s2[1])[:300]}


def c2(oo):
    return next((r for r in o.charges(oo) if r["cycle"] == "2"), None)


def run():
    result = {"scenario": "PAR-OFF-027", "defect": "DEF-020"}
    orig = o.one("SELECT offer_cycle_trigger_type_id AS t, offer_cycle_length AS l, IFNULL(charge_timeframe_id,'NULL') AS tf "
                 "FROM offers_cycle WHERE offer_cycle_id=24")
    try:
        # A charge date rule (charge_timeframe_id) takes priority over the trigger (5584-5590), so clear it.
        o.sql("UPDATE offers_cycle SET offer_cycle_trigger_type_id=2, offer_cycle_length=10, charge_timeframe_id=NULL WHERE offer_cycle_id=24")
        a, b, c = (o.place_order(OFFER, ITEM) for _ in range(3))
        result["undated_at_signup"] = [c2(x["order_offer_id"])["date_scheduled"] for x in (a, b, c)]
        o.sql(f"UPDATE transactions SET transaction_deliver_extend_value=5 WHERE transaction_id={c2(b['order_offer_id'])['transaction_id']}")
        result["a_deliver"] = deliver(a["order_offer_id"])
        result["b_deliver"] = deliver(b["order_offer_id"])
        o.batch("process")
        result["a_charge2"] = c2(a["order_offer_id"])
        result["b_charge2_extend5"] = c2(b["order_offer_id"])
        result["c_charge2_never_delivered"] = c2(c["order_offer_id"])
    finally:
        o.sql(f"UPDATE offers_cycle SET offer_cycle_trigger_type_id={orig['t']}, offer_cycle_length={orig['l']}, "
              f"charge_timeframe_id={orig['tf']} WHERE offer_cycle_id=24")
    today = datetime.date.today()
    exp = lambda d: (today + datetime.timedelta(days=d)).isoformat()
    a2, b2, c2r = result["a_charge2"], result["b_charge2_extend5"], result["c_charge2_never_delivered"]
    result["original_step1"] = orig
    result["verdict"] = (f"RECORDED. undated at signup: {result['undated_at_signup']}; "
                         f"(a) delivered today, length 10: charge 2 {a2['date_scheduled']} (today+10 = {exp(10)}); "
                         f"(b) extension 5: {b2['date_scheduled']} (replace = {exp(5)}, add = {exp(15)}); "
                         f"(c) not delivered: {c2r['date_scheduled']}, billed {'yes' if not c2r['date_complete'].startswith('0000') else 'no'}")
    return result
