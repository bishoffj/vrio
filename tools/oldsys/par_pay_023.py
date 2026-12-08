"""PAR-PAY-023 / DEF-054: a volume route with a merchant that has no processing limit.

Code reading (Routing::volume 633-690; Route_m::get_route_merchants 573): candidates are merchants whose limit is not
enforced or whose month-to-date revenue is below the limit. Volume routing weights each by its remaining limit
(limit minus month-to-date revenue). A merchant with no limit has a remainder of 0 (or less), so its weight is 0:
it is a candidate that is never picked. When no candidate has a limit, the total remainder is 0 and every order is
refused with "No volume remaining on payment router".
Setup (restored): campaign 1 switched to a throwaway volume route with merchants A and B; their limits, enforcement
flag and month-to-date revenue set per case.
Expected from code (10 orders per case):
  (a) control: both limits 100000, revenue 0       both A and B are picked
  (b) B has no limit (NULL, not enforced)          B is never picked
  (c) neither has a limit                          every order refused, "No volume remaining"
"""
import oldsys as o

OFFER, ITEM, CAMPAIGN, ORDERS = "20", "1", "1", 10
FIELDS = ("merchant_processing_limit", "merchant_processing_inforce", "merchant_mtd_revenue")


def set_limit(merchant_id, limit, enforced):
    value = "NULL" if limit is None else limit
    o.sql(f"UPDATE merchants SET merchant_processing_limit={value}, merchant_processing_inforce={enforced}, "
          f"merchant_mtd_revenue=0 WHERE merchant_id={int(merchant_id)}")


def place(count):
    picked, refused = [], []
    for _ in range(count):
        try:
            order = o.place_order(OFFER, ITEM)
            picked.append(o.charge_merchant(order["order_offer_id"])["merchant_id"])
        except RuntimeError as error:
            refused.append(str(error)[:200])
    return {"picked": picked, "refused": refused}


def run():
    result = {"scenario": "PAR-PAY-023", "defect": "DEF-054"}
    merchants = o.card_merchants()
    if len(merchants) < 2:
        result["verdict"] = f"PROBE INVALID: needs two active merchants taking card type 2 (found {merchants})"
        return result
    a_id, b_id = merchants[0], merchants[1]
    result["merchants"] = {"A": a_id, "B": b_id}
    saved = {m: o.one(f"SELECT {', '.join('IFNULL(%s,%s) AS %s' % (f, chr(39) + 'NULL' + chr(39), f) for f in FIELDS)} "
                      f"FROM merchants WHERE merchant_id={int(m)}") for m in (a_id, b_id)}
    campaign = o.one(f"SELECT payment_type_id, IFNULL(route_id,'NULL') AS route_id FROM campaigns WHERE campaign_id={CAMPAIGN}")
    result["original"] = {"merchants": saved, "campaign": campaign}
    route_id = None
    try:
        route_id = o.make_route(2, [a_id, b_id])
        o.sql(f"UPDATE campaigns SET payment_type_id=1, route_id={int(route_id)} WHERE campaign_id={CAMPAIGN}")
        set_limit(a_id, "100000", 1); set_limit(b_id, "100000", 1)
        result["a_control"] = place(ORDERS)
        set_limit(a_id, "100000", 1); set_limit(b_id, None, 0)
        result["b_no_limit_on_B"] = place(ORDERS)
        set_limit(a_id, None, 0); set_limit(b_id, None, 0)
        result["c_no_limits"] = place(ORDERS)
    finally:
        o.sql(f"UPDATE campaigns SET payment_type_id={campaign['payment_type_id']}, route_id={campaign['route_id']} "
              f"WHERE campaign_id={CAMPAIGN}")
        for m, row in saved.items():
            o.sql(f"UPDATE merchants SET " + ", ".join(f"{f}={row[f]}" for f in FIELDS) + f" WHERE merchant_id={int(m)}")
        if route_id:
            o.drop_route(route_id)

    a, b, c = result["a_control"], result["b_no_limit_on_B"], result["c_no_limits"]
    if a["refused"] or set(a["picked"]) != {a_id, b_id}:
        result["verdict"] = (f"PROBE INVALID: control did not spread across A and B "
                             f"(picked {sorted(set(a['picked']))}, refused {len(a['refused'])}: {a['refused'][:1]})")
        return result
    findings = ["(a) control: both merchants picked"]
    if b["picked"] and b_id not in b["picked"] and not b["refused"]:
        findings.append(f"(b) DEF-054 CONFIRMED: B with no limit was never picked in {ORDERS} orders")
    else:
        findings.append(f"(b) NOT AS READ: picked {b['picked']}, refused {b['refused'][:1]}")
    if len(c["refused"]) == ORDERS and all("volume" in r.lower() for r in c["refused"]):
        findings.append(f"(c) DEF-054 CONFIRMED: with no limits set, all {ORDERS} orders refused for no volume remaining")
    else:
        findings.append(f"(c) NOT AS READ: picked {c['picked']}, refused {c['refused'][:2]}")
    result["verdict"] = " / ".join(findings)
    return result
