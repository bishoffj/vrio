"""PAR-OFF-077 / DEF-043: gift subscriptions.

Code reading: "giftable" on the offer only controls the storefront; the API accepts a gift on
any offer (DEF-043). (a) A gift subscription does not ship while it has a gift date (8067).
Not covered here: the claim through checkout (needs the storefront flow).
Setup (restored): offer 20 offer_giftable=0. Control: the same order without the gift ships.
"""
import datetime
import oldsys as o

OFFER, ITEM = "20", "1"


def run():
    result = {"scenario": "PAR-OFF-077", "defect": "DEF-043"}
    orig = o.one(f"SELECT IFNULL(offer_giftable,0) AS g FROM offers WHERE offer_id={OFFER}")["g"]
    gift_date = (datetime.date.today() + datetime.timedelta(days=14)).isoformat()
    try:
        o.sql(f"UPDATE offers SET offer_giftable=0 WHERE offer_id={OFFER}")
        try:
            g = o.place_order(OFFER, ITEM, offer_extra={"is_gift": "1", "gift_date": gift_date,
                                                        "gift_name": "Probe Recipient", "gift_email": "gift@vriostagingtestorder.com"})
            sub = o.one(f"SELECT is_gift, gift_date FROM orders_offer WHERE order_offer_id={g['order_offer_id']}")
            result["gift"] = {"accepted": True, "subscription": sub, "shipments": o.shipments(g["order_offer_id"]),
                              "charges": o.charges(g["order_offer_id"])}
        except RuntimeError as e:
            result["gift"] = {"accepted": False, "error": str(e)[:300]}
        ctrl = o.place_order(OFFER, ITEM)
        result["control_shipments"] = o.shipments(ctrl["order_offer_id"])
    finally:
        o.sql(f"UPDATE offers SET offer_giftable={orig} WHERE offer_id={OFFER}")
    g = result["gift"]
    if not result["control_shipments"]:
        result["verdict"] = "PROBE INVALID: the control order created no shipment"
    elif not g["accepted"]:
        result["verdict"] = f"DEF-043 NOT AS READ: gift on a non-giftable offer refused ({g['error'][:120]})"
    else:
        paid = any(r["cycle"] == "1" and not r["date_complete"].startswith("0000") for r in g["charges"])
        result["verdict"] = (f"DEF-043 CONFIRMED: API accepted a gift on a non-giftable offer (is_gift {g['subscription']['is_gift']}, "
                             f"gift date {g['subscription']['gift_date']}), charge 1 {'paid' if paid else 'not paid'}; "
                             f"shipments while gift-dated: {len(g['shipments'])} (control: {len(result['control_shipments'])})")
    return result
