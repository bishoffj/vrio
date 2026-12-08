"""PAR-TEN-008 / DEF-074, local half: a renewal job lock left set on the tenant record.

Code reading: Batch::process (Batch.php 189-264) loads company 1 and calls check_status (1318-1352). If
batch_process_running is 1 it logs, emails Vrio's notifications address and stops (die), before save_activity, so
no cron_activity row records the skipped run. The flag is cleared only at the end of a run that started (263).
Nothing else clears it (connection fetch flags only, Appprocess.php 518), so a run that dies part way stops every
later renewal run. How production operations clear it is the runbook question for Drew.
Setup (restored): company 1's batch_process_running set to 1 for the test, then back to its original value.
Expected from code:
  (a) flag 1, one due renewal, two process runs     not charged; flag still 1; no new cron_activity row for process
  (b) control: flag 0, the same renewal, one run    charged; flag back to 0; one new cron_activity row
"""
import oldsys as o

OFFER, ITEM = "20", "1"


def charge(transaction_id):
    return o.one("SELECT transaction_id, transaction_declined AS declined, date_complete FROM transactions "
                 f"WHERE transaction_id={int(transaction_id)}")


def flag():
    return o.one("SELECT batch_process_running AS v FROM company WHERE company_id=1")["v"]


def process_runs():
    return int(o.one("SELECT COUNT(*) AS v FROM cron_activity WHERE cron_activity_type='process'")["v"])


def run():
    result = {"scenario": "PAR-TEN-008", "defect": "DEF-074"}
    original = flag()
    result["original_flag"] = original
    if original != "0":
        result["verdict"] = f"PROBE INVALID: batch_process_running is already {original}; a real lock may be held"
        return result
    order = o.place_order(OFFER, ITEM)
    due = order["next_charge"]
    try:
        o.make_due(due)
        o.sql("UPDATE company SET batch_process_running=1 WHERE company_id=1")
        before = process_runs()
        statuses = [o.batch("process"), o.batch("process")]
        result["a_locked"] = {"http": statuses, "charge": charge(due), "flag_after": flag(),
                              "new_process_activity_rows": process_runs() - before}
    finally:
        o.sql(f"UPDATE company SET batch_process_running={int(original)} WHERE company_id=1")
    before = process_runs()
    status = o.batch("process")
    result["b_control"] = {"http": status, "charge": charge(due), "flag_after": flag(),
                           "new_process_activity_rows": process_runs() - before}

    b = result["b_control"]
    if b["charge"]["date_complete"].startswith("0000") or b["flag_after"] != "0":
        result["verdict"] = f"PROBE INVALID: control run did not charge the renewal or left the flag set ({b})"
        return result
    a = result["a_locked"]
    held = a["charge"]["date_complete"].startswith("0000") and a["flag_after"] == "1"
    if held:
        result["verdict"] = (f"DEF-074 CONFIRMED (local): with the flag set two renewal runs did nothing and the flag stayed set; "
                             f"{a['new_process_activity_rows']} cron_activity rows recorded the skipped runs; "
                             "control charged the same renewal once cleared")
    else:
        result["verdict"] = f"DEF-074 NOT AS READ: locked runs charged={not a['charge']['date_complete'].startswith('0000')}, flag {a['flag_after']}"
    return result
