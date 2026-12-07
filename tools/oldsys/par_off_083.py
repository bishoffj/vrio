"""PAR-OFF-083 / DEF-045: offer set inactive (retired).

Code reading: renewals continue (the scheduler never checks offer status);
to confirm whether new signups are refused.
Control: with the offer active, a signup succeeds (every other scenario does this).
"""
import oldsys as o

OFFER, ITEM = "20", "1"


def run():
    result = {"scenario": "PAR-OFF-083", "defect": "DEF-045"}
    existing = o.place_order(OFFER, ITEM)
    try:
        o.sql(f"UPDATE offers SET offer_active=0 WHERE offer_id={OFFER}")
        o.make_due(existing["next_charge"])
        o.batch("process")
        rows = o.charges(existing["order_offer_id"])
        result["renewal_after_retire"] = rows
        try:
            new = o.place_order(OFFER, ITEM)
            new_rows = o.charges(new["order_offer_id"])
            paid = any(r["cycle"] == "1" and r["date_complete"] != "0000-00-00 00:00:00" and r["declined"] != "1" for r in new_rows)
            result["new_signup_charges"] = new_rows
            result["new_signup"] = f"accepted: order offer {new['order_offer_id']}, signup charge {'paid' if paid else 'NOT paid'}"
        except RuntimeError as e:
            result["new_signup"] = f"refused: {str(e)[:300]}"
    finally:
        o.sql(f"UPDATE offers SET offer_active=1 WHERE offer_id={OFFER}")
    c2 = next(r for r in rows if r["transaction_id"] == existing["next_charge"])
    renewed = c2["date_complete"] != "0000-00-00 00:00:00" and c2["declined"] != "1"
    result["verdict"] = ("renewals continue after retiring" if renewed else "renewal NOT billed after retiring") + \
                        "; new signup " + result["new_signup"]
    return result
