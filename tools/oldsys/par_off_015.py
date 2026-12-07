"""PAR-OFF-015 / DEF-002: a step marked inactive on a live offer.

Code reading: the renewal step lookup (Offer_m::offer_cycle_load_last 697) ignores
offer_cycle_active, so an inactive step still bills on renewal; signup filters
inactive steps (2781). To confirm: which step signup bills when step 1 is inactive.

Offer 20 steps: 1 $20, 2 $15, 3 $10, 4 $5 (offer_cycle_id 24-27). The next charge is
created at signup, so the step is switched off before the order is placed.
(a) step 2 inactive: the scheduled charge 2 and what the renewal bills.
(b) step 1 inactive: what signup bills.
Control: all steps active: charge 1 $20, charge 2 $15.
"""
import oldsys as o

OFFER, ITEM = "20", "1"


def summary(oo):
    return [{k: r[k] for k in ("transaction_id", "cycle", "total", "declined", "date_complete")} for r in o.charges(oo)]


def run():
    result = {"scenario": "PAR-OFF-015", "defect": "DEF-002"}
    try:
        ctrl = o.place_order(OFFER, ITEM)
        result["control"] = summary(ctrl["order_offer_id"])

        o.sql("UPDATE offers_cycle SET offer_cycle_active=0 WHERE offer_cycle_id=25")
        a = o.place_order(OFFER, ITEM)
        o.make_due(a["next_charge"])
        o.batch("process")
        result["a_step2_inactive"] = summary(a["order_offer_id"])
        o.sql("UPDATE offers_cycle SET offer_cycle_active=1 WHERE offer_cycle_id=25")

        o.sql("UPDATE offers_cycle SET offer_cycle_active=0 WHERE offer_cycle_id=24")
        try:
            b = o.place_order(OFFER, ITEM)
            result["b_step1_inactive"] = summary(b["order_offer_id"])
        except RuntimeError as e:
            result["b_step1_inactive"] = f"signup refused: {e}"
    finally:
        o.sql("UPDATE offers_cycle SET offer_cycle_active=1 WHERE offer_cycle_id IN (24,25)")

    ctrl_ok = [r["total"] for r in result["control"]][:2] == ["20.00", "15.00"]
    a_rows = result["a_step2_inactive"]
    c2 = next((r for r in a_rows if r["cycle"] == "2"), None)
    if not ctrl_ok:
        result["verdict"] = "PROBE INVALID: control did not bill $20 then schedule $15"
    elif c2 and c2["total"] == "15.00" and c2["date_complete"] != "0000-00-00 00:00:00" and c2["declined"] != "1":
        result["verdict"] = "DEF-002 CONFIRMED: inactive step 2 still billed $15 on renewal"
    elif c2:
        result["verdict"] = f"DEF-002 NOT AS READ: charge 2 total {c2['total']}, complete {c2['date_complete']}"
    else:
        result["verdict"] = "DEF-002 NOT AS READ: no charge 2 was scheduled"
    b = result["b_step1_inactive"]
    result["verdict"] += "; step 1 inactive at signup: " + (
        b if isinstance(b, str) else "signup billed " + ", ".join(f"cycle {r['cycle']} ${r['total']}" for r in b))
    return result
