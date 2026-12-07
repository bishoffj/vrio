"""PAR-OFF-021: hour of day for the next charge (offer_cycle_trigger_hour).

Code reading (schedule_transaction 5556-5596): -1 hour of the original order; -2 hour of
the last successful charge; -3..-7 "hours after": last charge's hour plus (|code| - 1) after
charge 1, (|code| - 2) after later charges; a positive number is a fixed hour; 0 is midnight.
The step being scheduled supplies the code, so offer 20's steps 2 and 3 get the code.
Records, per code, the scheduled time of charge 2 (scheduled at signup) and of charge 3
(scheduled when charge 2 is billed). Restored afterwards.
"""
import oldsys as o

OFFER, ITEM = "20", "1"
CODES = ["0", "-1", "-2", "-3", "-4", "-5", "-6", "-7", "10"]


def hour(ts):
    return ts[11:16] if ts and ts[0] != "0" else ts


def run():
    result = {"scenario": "PAR-OFF-021", "codes": {}}
    orig = {r["offer_cycle_id"]: r["h"] for r in o.sql(
        "SELECT offer_cycle_id, offer_cycle_trigger_hour AS h FROM offers_cycle WHERE offer_cycle_id IN (24,25,26)")}
    try:
        for code in CODES:
            o.sql(f"UPDATE offers_cycle SET offer_cycle_trigger_hour='{code}' WHERE offer_cycle_id IN (25,26)")
            order = o.place_order(OFFER, ITEM)
            rows = o.charges(order["order_offer_id"])
            c1 = next(r for r in rows if r["cycle"] == "1")
            c2 = next(r for r in rows if r["cycle"] == "2")
            o.make_due(c2["transaction_id"])
            c2_due = o.one(f"SELECT date_scheduled FROM transactions WHERE transaction_id={c2['transaction_id']}")["date_scheduled"]
            o.batch("process")
            c3 = next((r for r in o.charges(order["order_offer_id"]) if r["cycle"] == "3"), None)
            result["codes"][code] = {
                "signup_at": c1["date_complete"], "charge2_scheduled": c2["date_scheduled"],
                "charge2_was_due_at": c2_due, "charge3_scheduled": c3["date_scheduled"] if c3 else None}
        # Which step supplies the code at signup? Set it on step 1 only.
        o.sql("UPDATE offers_cycle SET offer_cycle_trigger_hour='0' WHERE offer_cycle_id IN (25,26)")
        result["step1_only"] = {}
        for code in ["10", "-4"]:
            o.sql(f"UPDATE offers_cycle SET offer_cycle_trigger_hour='{code}' WHERE offer_cycle_id=24")
            order = o.place_order(OFFER, ITEM)
            c2 = next(r for r in o.charges(order["order_offer_id"]) if r["cycle"] == "2")
            result["step1_only"][code] = c2["date_scheduled"]
    finally:
        o.sql(f"UPDATE offers_cycle SET offer_cycle_trigger_hour='{orig.get('24', '0')}' WHERE offer_cycle_id=24")
        for cid, h in orig.items():
            o.sql(f"UPDATE offers_cycle SET offer_cycle_trigger_hour='{h}' WHERE offer_cycle_id={cid}")
    parts = []
    for code, r in result["codes"].items():
        parts.append(f"{code}: signup {hour(r['signup_at'])} -> charge 2 at {hour(r['charge2_scheduled'])}; "
                     f"charge 2 due {hour(r['charge2_was_due_at'])} -> charge 3 at {hour(r['charge3_scheduled'])}")
    parts.append("code on step 1 only: " + ", ".join(f"{c} -> charge 2 at {hour(t)}" for c, t in result.get("step1_only", {}).items()))
    result["verdict"] = "RECORDED (compare with the reading in the docstring): " + " ; ".join(parts)
    return result
