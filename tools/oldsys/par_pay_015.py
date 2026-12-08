"""PAR-PAY-015: merchant groups ("gateway pairing"), and a customer in two groups.

Code reading (Merchant_group_m::customer_merchant_group 221; Routing::route_merchants 280-472): a customer belongs to
every enabled group holding a merchant they have a sale on, declined or not. Group merchants they have no approved
sale on are forced in; the others are excluded. When every group merchant already has one, the fallback of the
first group returned ($merchant_groups[0]) decides: type 2 "use router settings" re-reads the route; anything else
ends routing ("No merchant found for customer merchant group"). Other groups' fallbacks are never read.
Setup (restored): campaign 1 on a throwaway round-robin route with merchants M1 and M2; two enabled groups A and B
(A created first), each holding M1 and M2; other enabled groups holding M1 or M2 switched off for the run.
One customer (fixed email) places every order.
Expected from code:
  order 1  no group yet                         routed to M1 or M2
  order 2  in A and B, one merchant used        forced to the other merchant
  order 3  both used; A router, B decline       routed (A's fallback read)
  order 4  both used; A decline, B router       refused (A's fallback read, B's ignored)
"""
import time
import oldsys as o

OFFER, ITEM, CAMPAIGN = "20", "1", "1"


def add_group(name, fallback, merchants):
    o.sql(f"INSERT INTO merchants_groups (merchant_group_name, merchant_group_enabled, merchant_group_fallback_type_id, "
          f"date_created, created_by, modified_by) VALUES ('{name}', 1, {int(fallback)}, NOW(), 1, 1)")
    group_id = o.one("SELECT MAX(merchant_group_id) AS v FROM merchants_groups")["v"]
    for m in merchants:
        o.sql(f"INSERT INTO merchants_groups_merchants (merchant_group_id, merchant_id, date_created, created_by, modified_by) "
              f"VALUES ({int(group_id)}, {int(m)}, NOW(), 1, 1)")
    return group_id


def order(email):
    try:
        placed = o.place_order(OFFER, ITEM, email=email)
        charge = o.charge_merchant(placed["order_offer_id"])
        return {"merchant": charge["merchant_id"], "declined": charge["declined"],
                "customer": o.subscription(placed["order_offer_id"])["customer_id"]}
    except RuntimeError as error:
        return {"refused": str(error)[:300]}


def run():
    result = {"scenario": "PAR-PAY-015"}
    merchants = o.card_merchants()
    if len(merchants) < 2:
        result["verdict"] = f"PROBE INVALID: needs two active merchants taking card type 2 (found {merchants})"
        return result
    m1, m2 = merchants[0], merchants[1]
    campaign = o.one(f"SELECT payment_type_id, IFNULL(route_id,'NULL') AS route_id FROM campaigns WHERE campaign_id={CAMPAIGN}")
    others = o.sql("SELECT DISTINCT g.merchant_group_id FROM merchants_groups g JOIN merchants_groups_merchants gm "
                   "ON gm.merchant_group_id=g.merchant_group_id "
                   f"WHERE g.merchant_group_enabled=1 AND gm.merchant_id IN ({int(m1)},{int(m2)})")
    result["original"] = {"campaign": campaign, "enabled_groups_switched_off": [g["merchant_group_id"] for g in others]}
    route_id, groups = None, []
    email = f"parity+groups{int(time.time())}@vriostagingtestorder.com"
    try:
        for g in others:
            o.sql(f"UPDATE merchants_groups SET merchant_group_enabled=0 WHERE merchant_group_id={int(g['merchant_group_id'])}")
        route_id = o.make_route(1, [m1, m2])
        o.sql(f"UPDATE campaigns SET payment_type_id=1, route_id={int(route_id)} WHERE campaign_id={CAMPAIGN}")
        group_a = add_group("parity group A", 2, [m1, m2]); groups.append(group_a)
        group_b = add_group("parity group B", 1, [m1, m2]); groups.append(group_b)
        result["groups"] = {"A": group_a, "B": group_b}
        result["order_1"] = order(email)
        result["order_2"] = order(email)
        result["order_3_A_router_B_decline"] = order(email)
        o.sql(f"UPDATE merchants_groups SET merchant_group_fallback_type_id=1 WHERE merchant_group_id={int(group_a)}")
        o.sql(f"UPDATE merchants_groups SET merchant_group_fallback_type_id=2 WHERE merchant_group_id={int(group_b)}")
        result["order_4_A_decline_B_router"] = order(email)
    finally:
        for g in groups:
            o.sql(f"DELETE FROM merchants_groups_merchants WHERE merchant_group_id={int(g)}")
            o.sql(f"DELETE FROM merchants_groups WHERE merchant_group_id={int(g)}")
        for g in others:
            o.sql(f"UPDATE merchants_groups SET merchant_group_enabled=1 WHERE merchant_group_id={int(g['merchant_group_id'])}")
        o.sql(f"UPDATE campaigns SET payment_type_id={campaign['payment_type_id']}, route_id={campaign['route_id']} "
              f"WHERE campaign_id={CAMPAIGN}")
        if route_id:
            o.drop_route(route_id)

    one, two = result["order_1"], result["order_2"]
    three, four = result["order_3_A_router_B_decline"], result["order_4_A_decline_B_router"]
    customers = {r.get("customer") for r in (one, two, three) if r.get("customer")}
    if "merchant" not in one or len(customers) != 1:
        result["verdict"] = f"PROBE INVALID: orders not placed by one customer ({one}, {two}, {three})"
        return result
    findings = [f"order 1 routed to {one['merchant']}"]
    findings.append(f"order 2 forced to the other merchant ({two.get('merchant')})" if two.get("merchant") and two["merchant"] != one["merchant"]
                    else f"order 2 NOT AS READ: {two}")
    findings.append(f"order 3 routed under A's 'router settings' ({three.get('merchant')})" if "merchant" in three
                    else f"order 3 NOT AS READ: refused ({three.get('refused', '')[:120]})")
    if "refused" in four and "merchant" in three:
        findings.append("order 4 CONFIRMED: refused under A's 'decline' although B says 'router settings': only the first group's "
                        f"fallback is read (refusal: {four['refused'][:120]})")
    else:
        findings.append(f"order 4 NOT AS READ: {four}")
    result["verdict"] = " / ".join(findings)
    return result
