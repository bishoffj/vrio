"""PAR-OFF-039: dunning discount and "sticky".

Code reading: (a) the retry gets the dunning cycle's percentage off; (b) with sticky on, the
next charge carries the same discount (schedule_transaction 5671; calculate_discount 7249),
and because that charge then records the dunning discount itself, it carries on to every
later charge. To confirm how long sticky lasts.
Setup (restored): dunning 1 attempt 1 gets 20% off; offer 20 uses dunning 1.
Test: sticky on. Control: sticky off (charge 3 must be full price).
Offer 20 prices: step 2 $15, step 3 $10, step 4 $5.
"""
import oldsys as o

OFFER, ITEM, DUNNING = "20", "1", "1"


def drive(sticky):
    o.sql(f"UPDATE dunnings SET dunning_discount_sticky={sticky} WHERE dunning_id={DUNNING}")
    order = o.place_order(OFFER, ITEM)
    oo = order["order_offer_id"]
    good = o.order_card(oo)
    cust = o.subscription(oo)["customer_id"]
    bad = o.add_card(cust, o.DECLINE_CARD)
    o.set_order_card(oo, bad)
    o.make_due(order["next_charge"])
    o.batch("process")
    o.set_order_card(oo, good)
    for _ in range(3):
        due = [r for r in o.charges(oo) if r["date_complete"] == "0000-00-00 00:00:00" and r["date_cancelled"] == "0000-00-00 00:00:00"]
        if not due:
            break
        o.make_due(due[-1]["transaction_id"])
        o.batch("process")
    rows = o.sql("SELECT transaction_id, transaction_cycle AS cycle, transaction_attempt AS attempt, transaction_declined AS declined, "
                 "transaction_price AS price, transaction_discount_total AS discount, transaction_total AS total, date_complete "
                 f"FROM transactions WHERE order_offer_id={int(oo)} ORDER BY transaction_id")
    return rows


def run():
    result = {"scenario": "PAR-OFF-039"}
    orig_offer = o.one(f"SELECT dunning_id FROM offers WHERE offer_id={OFFER}")["dunning_id"]
    orig_d = o.one(f"SELECT dunning_discount_sticky AS s FROM dunnings WHERE dunning_id={DUNNING}")["s"]
    orig_c = o.one(f"SELECT dunning_cycle_discount AS d FROM dunnings_cycle WHERE dunning_id={DUNNING} AND dunning_cycle_weight=1")["d"]
    try:
        o.sql(f"UPDATE offers SET dunning_id={DUNNING} WHERE offer_id={OFFER}")
        o.sql(f"UPDATE dunnings_cycle SET dunning_cycle_discount=20 WHERE dunning_id={DUNNING} AND dunning_cycle_weight=1")
        result["sticky_on"] = drive(1)
        result["sticky_off_control"] = drive(0)
    finally:
        o.sql(f"UPDATE offers SET dunning_id={orig_offer} WHERE offer_id={OFFER}")
        o.sql(f"UPDATE dunnings SET dunning_discount_sticky={orig_d} WHERE dunning_id={DUNNING}")
        o.sql(f"UPDATE dunnings_cycle SET dunning_cycle_discount={orig_c} WHERE dunning_id={DUNNING} AND dunning_cycle_weight=1")

    def line(rows):
        return ", ".join(f"c{r['cycle']}a{r['attempt']} ${r['total']} (off {r['discount']}{', declined' if r['declined']=='1' else ''})"
                         for r in rows if r["cycle"] != "1")
    on, off = result["sticky_on"], result["sticky_off_control"]
    c3_off = next((r for r in off if r["cycle"] == "3"), None)
    c3_on = next((r for r in on if r["cycle"] == "3"), None)
    c4_on = next((r for r in on if r["cycle"] == "4"), None)
    retry = next((r for r in on if r["cycle"] == "2" and r["attempt"] == "2"), None)
    if not retry or float(retry["discount"]) == 0:
        head = "PROBE CHECK: the retry got no dunning discount"
    elif c3_off and float(c3_off["discount"]) != 0:
        head = "PROBE INVALID: control (sticky off) discounted charge 3"
    elif c3_on and c4_on and float(c3_on["discount"]) > 0 and float(c4_on["discount"]) > 0:
        head = "CONFIRMED: sticky dunning discount carries on past the next charge"
    elif c3_on and float(c3_on["discount"]) > 0:
        head = "sticky discount applies to the next charge only"
    else:
        head = "NOT AS READ: sticky did not carry the discount"
    result["verdict"] = f"{head}. sticky on: {line(on)} | control: {line(off)}"
    return result
