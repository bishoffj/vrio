"""PAR-OFF-016 / DEF-007: "authorise the first renewal" on the signup step.

Code reading: read only at signup, on the signup step; it authorises step 2's price with
step 2's final flag cleared (3444-3466, 3455); the scheduler later captures from the highest
step at or below charge 3, keeping charge number 2 (5206-5218, 5649). With step 2 final,
the flag still authorises and the final is dropped, so (b) "does nothing" differently.
Not testable locally: what a capture does once the real hold has expired (test cards fake it).
Records every charge after signup and after one renewal run, (a) step 2 not final, (b) final.
Setup (restored): offer 20 step 1 offer_cycle_auth_next_charge=1; for (b) step 2 final.
"""
import oldsys as o

OFFER, ITEM = "20", "1"


def snapshot(oo):
    return o.sql("SELECT transaction_id, transaction_cycle AS cycle, transaction_type_id AS type, transaction_final AS final, "
                 "transaction_total AS total, transaction_parent_id AS parent, date_scheduled, date_complete, date_cancelled "
                 f"FROM transactions WHERE order_offer_id={int(oo)} ORDER BY transaction_id")


def drive():
    order = o.place_order(OFFER, ITEM)
    oo = order["order_offer_id"]
    at_signup = snapshot(oo)
    for r in at_signup:
        if r["date_complete"].startswith("0000") and r["date_cancelled"].startswith("0000") and not r["date_scheduled"].startswith("0000"):
            o.make_due(r["transaction_id"])
    o.batch("process")
    after = snapshot(oo)
    sub = o.subscription(oo)["status_type_name"]
    return {"at_signup": at_signup, "after_renewal_run": after, "status": sub}


def run():
    result = {"scenario": "PAR-OFF-016", "defect": "DEF-007"}
    orig = {r["offer_cycle_id"]: r for r in o.sql(
        "SELECT offer_cycle_id, offer_cycle_auth_next_charge AS a, offer_cycle_final AS f FROM offers_cycle WHERE offer_cycle_id IN (24,25)")}
    try:
        o.sql("UPDATE offers_cycle SET offer_cycle_auth_next_charge=1 WHERE offer_cycle_id=24")
        result["a_step2_not_final"] = drive()
        o.sql("UPDATE offers_cycle SET offer_cycle_final=1 WHERE offer_cycle_id=25")
        result["b_step2_final"] = drive()
    finally:
        for cid, r in orig.items():
            o.sql(f"UPDATE offers_cycle SET offer_cycle_auth_next_charge={r['a']}, offer_cycle_final={r['f']} WHERE offer_cycle_id={cid}")

    def line(rows):
        return ", ".join(f"#{r['transaction_id']} c{r['cycle']} type {r['type']} ${r['total']} final {r['final']}"
                         f"{' done' if not r['date_complete'].startswith('0000') else ''}"
                         f"{' cancelled' if not r['date_cancelled'].startswith('0000') else ''}" for r in rows)
    a, b = result["a_step2_not_final"], result["b_step2_final"]
    result["verdict"] = (f"RECORDED. (a) signup: {line(a['at_signup'])} -> after run: {line(a['after_renewal_run'])}, {a['status']} | "
                         f"(b) signup: {line(b['at_signup'])} -> after run: {line(b['after_renewal_run'])}, {b['status']}")
    return result
