"""PAR-ORD-058: bulk reactivate of subscriptions whose expiry date has passed (staff screen, two steps).

Code reading (sublytics 0a3a5a6db): MY_Form_validation::order_offer_reactivate refuses a subscription whose offer
has an expiry period (offers.expired_timeframe_id) and whose date_expiration is past, unless reset_expiration is
posted, but only when $_POST['order_offer_id'] is set. The single action (order_offer/doReactivate) posts it; the
bulk screen (Bulk_update::reactivate and doReactivate) posts a list of ids, so the check is skipped and
reactivate_order_offer goes ahead. The other checks (connection level, valid card, status 2, 3 or 10, offer active)
run on both paths.
Steps:
  python3 tools/oldsys/par_ord_058.py setup   offer 20 gets an expiry period; two orders; both expiry dates set in the
                                              past; both cancelled through the API; control: single reactivate of A
                                              without reset_expiration (expect refused). Writes the ids.
  (Claude bulk-reactivates B from the subscriptions screen in the built-in browser.)
  python3 tools/oldsys/par_ord_058.py check   records B's status, expiry date and waiting charge; runs the expire job
                                              and records B again; puts offer 20's expiry period back.
Output: _diag/oldsys/par-ord-058.json (setup and check write into the same record).
"""
import json
import sys

import oldsys as o

OFFER, ITEM = "20", "1"
PAST = "2026-11-01 00:00:00"


def state(order_offer_id):
    row = o.one("SELECT oo.order_offer_id, oo.status_type_id, st.status_type_name, oo.date_expiration, oo.date_cancel "
                "FROM orders_offer oo LEFT JOIN status_type st ON st.status_type_id=oo.status_type_id "
                f"WHERE oo.order_offer_id={int(order_offer_id)}")
    row["waiting_charges"] = o.sql("SELECT transaction_id, transaction_cycle AS cycle, date_scheduled, date_cancelled "
                                   f"FROM transactions WHERE order_offer_id={int(order_offer_id)} AND transaction_type_id=1 "
                                   "AND date_complete='0000-00-00 00:00:00' ORDER BY transaction_id")
    return row


def load():
    path = o.DIAG / "par-ord-058.json"
    return json.loads(path.read_text()) if path.exists() else {}


def setup():
    record = {"scenario": "PAR-ORD-058", "part": "bulk reactivate past expiry"}
    if load().get("setup") and not load().get("check"):
        raise SystemExit("setup already ran and check has not; run check first (it restores offer 20)")
    original = o.one(f"SELECT IFNULL(expired_timeframe_id,'NULL') AS v FROM offers WHERE offer_id={OFFER}")["v"]
    timeframe = o.one("SELECT timeframe_id FROM timeframes ORDER BY timeframe_id LIMIT 1")["timeframe_id"]
    record["setup"] = {"offer_expired_timeframe_was": original, "timeframe_used": timeframe}
    o.write_result("par-ord-058", record)
    o.sql(f"UPDATE offers SET expired_timeframe_id={int(timeframe)} WHERE offer_id={OFFER}")
    a = o.place_order(OFFER, ITEM)["order_offer_id"]
    b = o.place_order(OFFER, ITEM)["order_offer_id"]
    for oo in (a, b):
        o.sql(f"UPDATE orders_offer SET date_expiration='{PAST}' WHERE order_offer_id={int(oo)}")
        status, response = o.api("order_offer/doCancel", {"order_offer_id": oo, "cancel_type_id": "1",
                                                          "order_offer_notes": "parity ORD-058 setup"})
        record["setup"][f"cancel_{oo}"] = {"status": status, "response": str(response)[:200]}
    record["setup"]["a"], record["setup"]["b"] = a, b
    record["setup"]["a_before"], record["setup"]["b_before"] = state(a), state(b)
    status, response = o.api("order_offer/doReactivate", {"order_offer_id": a, "order_offer_notes": "parity ORD-058 control"})
    record["setup"]["a_single_reactivate"] = {"status": status, "response": str(response)[:300], "after": state(a)}
    refused = record["setup"]["a_single_reactivate"]["after"]["status_type_id"] != "1" and "expiration" in str(response).lower()
    cancelled = record["setup"]["b_before"]["status_type_id"] == "2"
    record["setup"]["verdict"] = ("ready: control refused the single reactivate for the past expiry date; bulk-reactivate "
                                  f"subscription {b}" if refused and cancelled else
                                  f"PROBE INVALID: control refused={refused}, B cancelled={cancelled}; run check to restore")
    o.write_result("par-ord-058", record)
    print(record["setup"]["verdict"])


def check():
    record = load()
    if not record.get("setup"):
        raise SystemExit("run setup first")
    b = record["setup"]["b"]
    record["check"] = {"b_after_bulk": state(b),
                       "bulk_records": o.sql("SELECT r.bulk_update_record_id, r.bulk_update_id, r.bulk_update_record_result AS result, "
                                             "LEFT(r.bulk_update_record_message,160) AS message FROM bulk_updates_records r "
                                             f"WHERE r.bulk_update_record_object_id={int(b)} ORDER BY r.bulk_update_record_id")}
    record["check"]["expire_job"] = o.batch("expire")
    record["check"]["b_after_expire_job"] = state(b)
    original = record["setup"]["offer_expired_timeframe_was"]
    o.sql(f"UPDATE offers SET expired_timeframe_id={'NULL' if original in (None, 'NULL') else int(original)} WHERE offer_id={OFFER}")
    record["check"]["offer_expired_timeframe_after"] = o.one(
        f"SELECT IFNULL(expired_timeframe_id,'NULL') AS v FROM offers WHERE offer_id={OFFER}")["v"]
    after = record["check"]["b_after_bulk"]
    if record["setup"]["verdict"].startswith("PROBE INVALID"):
        record["verdict"] = record["setup"]["verdict"] + " (restored)"
    elif after["status_type_id"] == "1":
        record["verdict"] = (f"CONFIRMED: bulk reactivate made subscription {b} active with its expiry date still {after['date_expiration']} "
                             f"(single reactivate of A refused); after the expire job: {record['check']['b_after_expire_job']['status_type_name']}")
    else:
        record["verdict"] = f"NOT AS READ: after bulk reactivate B is {after['status_type_name']}"
    o.write_result("par-ord-058", record)
    print(record["verdict"])


def run():
    return {"scenario": "PAR-ORD-058", "verdict": "NOT RUN: two steps around a browser action; use setup, then check"}


if __name__ == "__main__":
    {"setup": setup, "check": check}.get(sys.argv[1] if len(sys.argv) > 1 else "", lambda: print(__doc__))()
