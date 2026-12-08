"""PAR-OFF-008 / DEF-004: a "loop from cycle" that no longer matches a step.

Reachable from the screens: the offer's Settings tab has "Loop From Cycle" (validated only
when the offer is saved, MY_Form_validation::valid_offer_loop_cycles 1763), and deleting a
step (Offer::doDeleteCycle 2089) renumbers the later steps with no loop check.
Code reading (schedule_transaction 5652-5660): loop length = last step - loop start + 1;
when it is 0 the modulo divides by zero, which throws on PHP 8 (production runs PHP 8.3).
Setup (restored): offer 20 (4 steps) loops from step 3; steps 3 and 4 are taken off the
offer (their offer_id moved to offer 2 for the run, because a foreign key refuses a missing offer;
equivalent for every query on offer 20), leaving 2 steps.
Also checks whether the failure stops other customers' renewals in the same run:
a control order on offer 21 is made due in the same run, after the broken one.
"""
import oldsys as o

OFFER, ITEM, OTHER_OFFER, ASIDE = "20", "1", "21", "2"


def run():
    result = {"scenario": "PAR-OFF-008", "defect": "DEF-004"}
    orig_loop = o.one(f"SELECT IFNULL(offer_loop_cycles,'NULL') AS l FROM offers WHERE offer_id={OFFER}")["l"]
    broken = o.place_order(OFFER, ITEM)
    other = o.place_order(OTHER_OFFER, ITEM)
    try:
        o.sql(f"UPDATE offers SET offer_loop_cycles=3 WHERE offer_id={OFFER}")
        o.sql(f"UPDATE offers_cycle SET offer_id={ASIDE} WHERE offer_cycle_id IN (26,27)")
        o.make_due(broken["next_charge"])
        o.make_due(other["next_charge"])
        status = o.batch("process")
        result["batch_http"] = status
        result["broken_charges"] = o.charges(broken["order_offer_id"])
        result["other_charges"] = o.charges(other["order_offer_id"])
        result["cron_activity"] = o.sql("SELECT cron_activity_type, date_start, date_complete, success, message "
                                        "FROM cron_activity WHERE cron_activity_type='process' ORDER BY cron_activity_id DESC LIMIT 1")
    finally:
        o.sql(f"UPDATE offers_cycle SET offer_id={OFFER} WHERE offer_cycle_id IN (26,27)")
        o.sql(f"UPDATE offers SET offer_loop_cycles={orig_loop} WHERE offer_id={OFFER}")
    b2 = next(r for r in result["broken_charges"] if r["transaction_id"] == broken["next_charge"])
    b3 = [r for r in result["broken_charges"] if int(r["cycle"]) >= 3]
    o2 = next(r for r in result["other_charges"] if r["transaction_id"] == other["next_charge"])
    run_row = result["cron_activity"][0] if result["cron_activity"] else {}
    result["verdict"] = (f"broken offer: charge 2 {'billed' if not b2['date_complete'].startswith('0000') else 'NOT billed'}, "
                         f"next charge {'created' if b3 else 'NOT created'}; other customer's charge in the same run "
                         f"{'billed' if not o2['date_complete'].startswith('0000') else 'NOT billed'}; batch HTTP {result['batch_http']}; "
                         f"run record: complete {run_row.get('date_complete')}, message {run_row.get('message')}")
    return result
