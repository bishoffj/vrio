"""PAR-PAY-008 (and the one live read of PAR-PAY-002): a declined renewal with a child merchant.

Code reading (Sublyticsbilling::schedule_transaction 5478-5490; Route_m::child_merchant_id): when a renewal paid by
card type 2 declines and the offer's route (offers.route_id, which no screen sets) has exactly one row for the
charge's merchant with a child_merchant_id, a retry is created on the child merchant at the next full hour, before
the offer's dunning profile and without its stop codes. That retry is attempt 2 (_transaction_id 4031), so when it
declines and the child has no child of its own, dunning continues from step 2 (step 1 is skipped). When the
child's own row names the first merchant, the two retry each other hourly with no limit.
Setup (restored): offer 20 uses dunning 1; a throwaway route holds rows for the charge's merchant M and for a
second active merchant C; C is given M's gateway for the run, so the decline test card declines on both (only some
gateway libraries decline it; the first run's C approved it).
Expected from code:
  (a) control, offer without a route      retry attempt 2 on M (the dunning profile's step 1)
  (b) M's row names child C               retry attempt 2 on C, at a full hour
  (c) the retry on C declines, C has no row   attempt 3 from dunning step 2, or cancelled if the profile has no step 2
  (d) C's row names child M as well       C declines: attempt 3 on M at a full hour; M declines: attempt 4 on C
"""
import oldsys as o

OFFER, ITEM, DUNNING = "20", "1", "1"


def attempts(order_offer_id):
    return o.sql("SELECT transaction_id, transaction_attempt AS attempt, merchant_id, transaction_declined AS declined, "
                 "date_scheduled, MINUTE(date_scheduled) AS minute, SECOND(date_scheduled) AS second FROM transactions "
                 f"WHERE order_offer_id={int(order_offer_id)} AND transaction_cycle=2 AND transaction_type_id=1 "
                 "ORDER BY transaction_id")


def decline_charge_two():
    order = o.place_order(OFFER, ITEM)
    order_offer_id = order["order_offer_id"]
    bad = o.add_card(o.subscription(order_offer_id)["customer_id"], o.DECLINE_CARD)
    o.set_order_card(order_offer_id, bad)
    o.make_due(order["next_charge"])
    o.batch("process")
    return order_offer_id


def decline_latest(order_offer_id):
    latest = attempts(order_offer_id)[-1]
    o.make_due(latest["transaction_id"])
    o.batch("process")
    return attempts(order_offer_id)


def run():
    result = {"scenario": "PAR-PAY-008", "also": "PAR-PAY-002 live read", "defects": ["DEF-009", "DEF-050"]}
    original = {
        "offer_route": o.one(f"SELECT IFNULL(route_id,'NULL') AS v FROM offers WHERE offer_id={OFFER}")["v"],
        "offer_dunning": o.one(f"SELECT IFNULL(dunning_id,'NULL') AS v FROM offers WHERE offer_id={OFFER}")["v"],
    }
    result["original"] = original
    route_id = None
    child_gateway = None
    try:
        o.sql(f"UPDATE offers SET dunning_id={DUNNING}, route_id=NULL WHERE offer_id={OFFER}")
        result["dunning_has_step_two"] = bool(o.one(
            f"SELECT 1 AS v FROM dunnings_cycle WHERE dunning_id={DUNNING} AND dunning_cycle_weight=2 AND dunning_cycle_active=1"))

        control = decline_charge_two()
        result["a_control"] = attempts(control)
        first_merchant = result["a_control"][0]["merchant_id"]
        others = [m for m in o.card_merchants() if m != first_merchant]
        dunning_connection = o.one(f"SELECT IFNULL(dunning_connection_id,0) AS v FROM merchants WHERE merchant_id={first_merchant}")["v"]
        if not others or dunning_connection not in ("0", "NULL"):
            result["verdict"] = ("PROBE INVALID: needs a second active merchant taking card type 2, and no dunning "
                                 f"connection on merchant {first_merchant} (others: {others}; dunning connection: {dunning_connection})")
            return result
        child = others[0]
        result["merchants"] = {"M": first_merchant, "C": child}
        child_gateway = o.one(f"SELECT gateway_id AS v FROM merchants WHERE merchant_id={int(child)}")["v"]
        o.sql(f"UPDATE merchants SET gateway_id=(SELECT g FROM (SELECT gateway_id AS g FROM merchants WHERE merchant_id={int(first_merchant)}) x) "
              f"WHERE merchant_id={int(child)}")

        route_id = o.make_route(1, [first_merchant])
        o.sql(f"UPDATE routes_merchant SET child_merchant_id={int(child)} WHERE route_id={int(route_id)} AND merchant_id={int(first_merchant)}")
        o.sql(f"UPDATE offers SET route_id={int(route_id)} WHERE offer_id={OFFER}")

        with_child = decline_charge_two()
        result["b_child"] = attempts(with_child)
        result["c_child_declines"] = decline_latest(with_child)
        result["c_status"] = o.subscription(with_child)

        o.sql(f"INSERT INTO routes_merchant (route_id, merchant_id, merchant_weight, route_merchant_active, date_created, "
              f"created_by, modified_by, child_merchant_id) VALUES ({int(route_id)}, {int(child)}, 50, 1, NOW(), 1, 1, {int(first_merchant)})")
        loop = decline_charge_two()
        decline_latest(loop)
        result["d_loop"] = decline_latest(loop)
    finally:
        o.sql(f"UPDATE offers SET route_id={original['offer_route']}, dunning_id={original['offer_dunning']} WHERE offer_id={OFFER}")
        if route_id:
            o.drop_route(route_id)
        if child_gateway:
            o.sql(f"UPDATE merchants SET gateway_id={int(child_gateway)} WHERE merchant_id={int(child)}")

    def on_the_hour(row):
        return row and row["minute"] == "0" and row["second"] == "0"

    M, C = first_merchant, child
    findings, problems = [], []
    a = result["a_control"]
    if len(a) < 2 or a[1]["attempt"] != "2":
        problems.append(f"control: no retry attempt 2 from the dunning profile: {a[1:] if len(a) > 1 else 'none'}")
    b = result["b_child"]
    if len(b) >= 2 and b[1]["merchant_id"] == C and b[1]["attempt"] == "2" and on_the_hour(b[1]):
        findings.append("(b) retry attempt 2 on the child merchant at a full hour, ahead of dunning")
    else:
        findings.append(f"(b) NOT AS READ: {b[1:] if len(b) > 1 else 'no retry'}")
    # attempts 2 and 3 were made due by this script, so only the newest pending retry still shows its own schedule
    c = result["c_child_declines"]
    if result["dunning_has_step_two"]:
        ok = len(c) >= 3 and c[2]["attempt"] == "3"
        findings.append("(c) next retry is attempt 3 (dunning step 2; step 1 skipped)" if ok else f"(c) NOT AS READ: {c[2:]}")
    else:
        ok = len(c) == 2 and c[1]["declined"] == "1" and result["c_status"]["status_type_id"] == "2"
        findings.append("(c) CONFIRMED: the child's decline went to dunning step 2, which this profile lacks, so the subscription "
                        "was cancelled; dunning step 1 never ran" if ok else f"(c) NOT AS READ: {c[1:]}, status {result['c_status']}")
    d = result["d_loop"]
    pattern = [(r["attempt"], r["merchant_id"]) for r in d]
    if pattern[:4] == [("1", M), ("2", C), ("3", M), ("4", C)] and on_the_hour(d[3]):
        findings.append("(d) CONFIRMED LOOP: M and C retry each other hourly (attempts 2, 3, 4), dunning never reached")
    else:
        findings.append(f"(d) NOT AS READ: attempts {pattern}")
    head = "PROBE INVALID: " + "; ".join(problems) if problems else "RESULT"
    result["verdict"] = head + ". " + " / ".join(findings)
    return result
