"""PAR-OFF-053: change quantity and swap item on a waiting renewal.

Code reading: both cancel the waiting charge and create a new one on the same date
(change_order_offer_quantity 9850-9900; swap_order_offer_item 9601-9670); a quantity
change always creates a sale (type 1).
Item swaps are allowed only when the waiting charge's step has product type 5
(MY_Form_validation::order_offer_can_swap_item 3738-3765); offer 20's step 2 is set to 5
for the swap order and restored.
"""
import oldsys as o

OFFER, ITEM, SWAP_ITEM = "20", "1", "3"


def waiting(oo):
    return [r for r in o.charges(oo) if r["date_complete"] == "0000-00-00 00:00:00"]


def run():
    result = {"scenario": "PAR-OFF-053"}
    q = o.place_order(OFFER, ITEM)
    before_q = o.one(f"SELECT date_scheduled FROM transactions WHERE transaction_id={q['next_charge']}")["date_scheduled"]
    st, resp = o.api("order_offer/doChangeQuantity", {"order_offer_id": q["order_offer_id"], "order_offer_quantity": "2"})
    result["quantity_call"] = {"status": st, "response": str(resp)[:400]}
    orig_pt = o.one("SELECT offer_cycle_product_type_id AS pt FROM offers_cycle WHERE offer_cycle_id=25")["pt"]
    o.sql("UPDATE offers_cycle SET offer_cycle_product_type_id=5 WHERE offer_cycle_id=25")
    try:
        s = o.place_order(OFFER, ITEM)
    except Exception:
        o.sql(f"UPDATE offers_cycle SET offer_cycle_product_type_id={orig_pt} WHERE offer_cycle_id=25")
        raise
    before_s = o.one(f"SELECT date_scheduled FROM transactions WHERE transaction_id={s['next_charge']}")["date_scheduled"]
    try:
        st, resp = o.api("order_offer/doSwapItem", {"order_offer_id": s["order_offer_id"], "item_id": SWAP_ITEM})
    finally:
        o.sql(f"UPDATE offers_cycle SET offer_cycle_product_type_id={orig_pt} WHERE offer_cycle_id=25")
    result["swap_call"] = {"status": st, "response": str(resp)[:400]}
    qr, sr = o.charges(q["order_offer_id"]), o.charges(s["order_offer_id"])
    result.update({"quantity_charges": qr, "swap_charges": sr})

    def describe(rows, old_id, old_date):
        old = next(r for r in rows if r["transaction_id"] == old_id)
        new = [r for r in rows if int(r["transaction_id"]) > int(old_id) and r["date_complete"] == "0000-00-00 00:00:00"
               and r["date_cancelled"] == "0000-00-00 00:00:00"]
        cancelled = old["date_cancelled"] != "0000-00-00 00:00:00"
        if not new:
            return f"old charge {'cancelled' if cancelled else 'kept'}, no new charge"
        n = new[-1]
        return (f"old charge {'cancelled' if cancelled else 'kept'}; new charge type {n['type']}, ${n['total']}, "
                f"date {'same' if n['date_scheduled'] == old_date else n['date_scheduled'] + ' (was ' + old_date + ')'}")

    result["verdict"] = ("quantity 2: " + describe(qr, q["next_charge"], before_q) +
                         " | swap to item 3: " + describe(sr, s["next_charge"], before_s))
    return result
