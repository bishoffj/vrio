"""PAR-OFF-010 / DEF-001 on the running old system.

Staff marks charge 2 "final"; that charge declines; does the retry keep "final"?
Code reading (Sublyticsbilling.php 4032-4033): the retry takes the step's final
flag, not the charge's, so the staff "final" is lost and billing continues.

Control: a second order with charge 2 marked final and approved must complete
with no charge 3. If the control fails, the probe is invalid and says so.

Setup it changes and restores: offer 20 ("QA Looping Cycle") gets the seeded
dunning profile 1 (one retry after one day) for the run. "Mark final" is the
staff-screen button Transaction::doMarkFinal (Transaction.php 2255), which only
edits transaction_final; the probe sets the same column.
"""
import sys
import oldsys as o

OFFER, ITEM, DUNNING = "20", "1", "1"


def main():
    result = run()
    path = o.write_result("par-off-010", result)
    print(result.get("verdict", "stopped early"))
    print(f"details: {path}")


def run():
    result = {"scenario": "PAR-OFF-010", "defect": "DEF-001", "steps": []}
    log = result["steps"].append

    d = o.one(f"SELECT d.dunning_active, c.dunning_cycle_length, c.dunning_cycle_active FROM dunnings d "
              f"JOIN dunnings_cycle c ON c.dunning_id=d.dunning_id WHERE d.dunning_id={DUNNING} AND c.dunning_cycle_weight=1")
    if not d or d["dunning_active"] != "1" or d["dunning_cycle_active"] != "1":
        sys.exit(f"Seeded dunning profile {DUNNING} is missing or inactive: {d}")
    original = o.one(f"SELECT dunning_id FROM offers WHERE offer_id={OFFER}")["dunning_id"]
    o.sql(f"UPDATE offers SET dunning_id={DUNNING} WHERE offer_id={OFFER}")
    log(f"offer {OFFER}: dunning_id {original} -> {DUNNING} for the run")
    try:
        test = o.place_order(OFFER, ITEM)
        ctrl = o.place_order(OFFER, ITEM)
        log({"test_order": test, "control_order": ctrl})
        t2, c2 = test["next_charge"], ctrl["next_charge"]

        cust = o.subscription(test["order_offer_id"])["customer_id"]
        order_id = o.one(f"SELECT order_id FROM orders_offer WHERE order_offer_id={test['order_offer_id']}")["order_id"]
        approve_card = o.one(f"SELECT customer_card_id FROM orders WHERE order_id={order_id}")["customer_card_id"]
        decline_card = o.add_card(cust, o.DECLINE_CARD)
        # A renewal pays with the ORDER's card (Transaction_m::transaction_for_process 1982), not the charge's.
        o.sql(f"UPDATE orders SET customer_card_id={decline_card} WHERE order_id={order_id}")
        o.sql(f"UPDATE transactions SET transaction_final=1 WHERE transaction_id={t2}")
        o.sql(f"UPDATE transactions SET transaction_final=1 WHERE transaction_id={c2}")
        o.make_due(t2)
        o.make_due(c2)
        log(f"charge {t2} (test): final=1, order {order_id} on decline card {decline_card}; charge {c2} (control): final=1, approve card; both due")

        log({"batch_process_1": o.batch("process")})
        ctrl_rows = o.charges(ctrl["order_offer_id"])
        ctrl_sub = o.subscription(ctrl["order_offer_id"])
        test_rows = o.charges(test["order_offer_id"])
        result["control"] = {"charges": ctrl_rows, "subscription": ctrl_sub}

        c2_row = next(r for r in ctrl_rows if r["transaction_id"] == c2)
        ctrl_ok = (c2_row["date_complete"] != "0000-00-00 00:00:00" and c2_row["declined"] in ("0", "NULL")
                   and not any(int(r["cycle"]) >= 3 for r in ctrl_rows) and ctrl_sub["status_type_name"] == "Complete")
        result["control_ok"] = ctrl_ok

        t2_row = next(r for r in test_rows if r["transaction_id"] == t2)
        if t2_row["declined"] != "1":
            result["verdict"] = "SETUP FAILED: charge 2 did not decline; read 'after_decline'"
            result["after_decline"] = {"charges": test_rows}
            return result
        retry = next((r for r in test_rows if int(r["transaction_id"]) > int(t2) and r["cycle"] == "2"), None)
        result["after_decline"] = {"charges": test_rows, "charge_2": t2_row, "retry": retry}

        if retry:
            o.sql(f"UPDATE orders SET customer_card_id={approve_card} WHERE order_id={order_id}")
            o.make_due(retry["transaction_id"])
            log(f"retry {retry['transaction_id']}: order back on approve card {approve_card}, due")
            log({"batch_process_2": o.batch("process")})
        final_rows = o.charges(test["order_offer_id"])
        final_sub = o.subscription(test["order_offer_id"])
        result["after_retry"] = {"charges": final_rows, "subscription": final_sub}

        cycle3 = [r for r in final_rows if int(r["cycle"]) >= 3]
        if not ctrl_ok:
            verdict = "PROBE INVALID: the control (final, approved) did not complete cleanly; read 'control'"
        elif not retry:
            verdict = "NO RETRY CREATED: read 'after_decline' (dunning or routing took another path)"
        elif retry["final"] == "0" and cycle3:
            verdict = "DEF-001 CONFIRMED: the retry dropped the staff 'final' and billing continued to charge 3"
        elif retry["final"] == "1" and not cycle3 and final_sub["status_type_name"] == "Complete":
            verdict = "DEF-001 NOT REPRODUCED: the retry kept 'final' and the subscription completed"
        else:
            verdict = "UNEXPECTED: read the record"
        result["verdict"] = verdict
    finally:
        o.sql(f"UPDATE offers SET dunning_id={original} WHERE offer_id={OFFER}")
        log(f"offer {OFFER}: dunning_id restored to {original}")
    return result


if __name__ == "__main__":
    main()
