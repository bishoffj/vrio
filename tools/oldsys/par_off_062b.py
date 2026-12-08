"""PAR-OFF-062 follow-up: does a recovered retry get its shipment, with and without a fulfilment delay rule?

Seen in par_off_062.py e6 (2026-12-07): charge 2 declined, its retry approved and charge 3 was scheduled, but
no shipment was created for charge 2, and the application log ends at the retry's scheduling line. Shipments for
a successful charge are made in _process_result (5244) by schedule(); with a delay rule and attempt > 1,
schedule() takes the first date from set_from_date (8107-8110, 5831).
Cases: (a) no delay rule; (b) delay rule "15th of next month"; (c) a plain renewal approved first time
(control: does any renewal get a shipment on this copy?). First two runs: no renewal got a shipment, because
step 2 of offer 20 sells item 2, "QA Not Shippable" in the seed; both steps are now set to item 1, "QA Shippable". Each: decline charge 2, approve the
retry; record the batch HTTP status of both runs and every charge and shipment.
Charge 1's shipment is backdated in both, because on host `local` the "test rule"
(MY_Form_validation::transaction_can_process 4776-4789) holds a charge until the previous shipment's date.
Setup (restored): offer 20 uses dunning 1; steps 1 and 2 charge rule "1st of next month"; delay rule per case.
"""
import oldsys as o

OFFER, ITEM, DUNNING = "20", "1", "1"
STEPS = (24, 25)
TEMPLATE_TIMEFRAME = 33
COLUMNS = ("charge_timeframe_id", "fulfillment_delay_timeframe_id", "fulfillment_delay_timeframe_disable", "item_id")


def add_timeframe(name, monthday_operator, monthday_day):
    columns = [row["Field"] for row in o.sql("SHOW COLUMNS FROM timeframes")]
    new_id = int(o.one("SELECT MAX(timeframe_id) AS m FROM timeframes")["m"]) + 1
    overrides = {"timeframe_id": str(new_id), "timeframe_name": f"'{name}'", "timeframe_type": "1",
                 "timeframe_value": "3", "timeframe_monthday_operator": str(monthday_operator),
                 "timeframe_monthday_day": str(monthday_day)}
    selected = ", ".join(overrides.get(c, f"`{c}`") for c in columns)
    o.sql(f"INSERT INTO timeframes ({', '.join('`' + c + '`' for c in columns)}) "
          f"SELECT {selected} FROM timeframes WHERE timeframe_id={TEMPLATE_TIMEFRAME}")
    return new_id


def plain_renewal(charge_rule):
    o.sql(f"UPDATE offers_cycle SET charge_timeframe_id={charge_rule}, fulfillment_delay_timeframe_id=NULL, "
          f"fulfillment_delay_timeframe_disable=0, item_id=1 WHERE offer_cycle_id IN ({','.join(str(s) for s in STEPS)})")
    order = o.place_order(OFFER, ITEM)
    order_offer_id = order["order_offer_id"]
    o.sql("UPDATE shipments s JOIN transactions t ON t.transaction_charge_id=s.transaction_charge_id "
          f"SET s.date_scheduled = NOW() - INTERVAL 2 DAY WHERE t.order_offer_id={int(order_offer_id)} AND t.transaction_cycle=1")
    o.make_due(order["next_charge"])
    status = o.batch("process")
    charges = o.sql("SELECT transaction_id, transaction_charge_id, transaction_cycle AS cycle, transaction_attempt AS attempt, "
                    "transaction_declined AS declined, date_scheduled, date_complete FROM transactions "
                    f"WHERE order_offer_id={int(order_offer_id)} AND transaction_type_id=1 ORDER BY transaction_id")
    charge_two = next((c for c in charges if c["cycle"] == "2"), None)
    shipments_two = o.sql("SELECT shipment_id, date_scheduled FROM shipments "
                          f"WHERE transaction_charge_id={int(charge_two['transaction_charge_id'])}") if charge_two else []
    return {"order_offer_id": order_offer_id, "batch_status": status, "charges": charges,
            "charge_two_shipments": shipments_two, "all_shipments": o.shipments(order_offer_id)}


def case(charge_rule, delay_rule):
    o.sql(f"UPDATE offers_cycle SET charge_timeframe_id={charge_rule}, fulfillment_delay_timeframe_id={delay_rule or 'NULL'}, "
          f"fulfillment_delay_timeframe_disable=0, item_id=1 WHERE offer_cycle_id IN ({','.join(str(s) for s in STEPS)})")
    order = o.place_order(OFFER, ITEM)
    order_offer_id = order["order_offer_id"]
    o.sql("UPDATE shipments s JOIN transactions t ON t.transaction_charge_id=s.transaction_charge_id "
          f"SET s.date_scheduled = NOW() - INTERVAL 2 DAY WHERE t.order_offer_id={int(order_offer_id)} AND t.transaction_cycle=1")
    good = o.order_card(order_offer_id)
    bad = o.add_card(o.subscription(order_offer_id)["customer_id"], o.DECLINE_CARD)
    o.set_order_card(order_offer_id, bad)
    o.make_due(order["next_charge"])
    decline_status = o.batch("process")
    o.set_order_card(order_offer_id, good)
    retry = o.one("SELECT transaction_id FROM transactions "
                  f"WHERE order_offer_id={int(order_offer_id)} AND transaction_cycle=2 AND transaction_attempt=2")
    retry_status = None
    if retry:
        o.make_due(retry["transaction_id"])
        retry_status = o.batch("process")
    charges = o.sql("SELECT transaction_id, transaction_charge_id, transaction_cycle AS cycle, transaction_attempt AS attempt, "
                    "transaction_declined AS declined, date_scheduled, date_complete FROM transactions "
                    f"WHERE order_offer_id={int(order_offer_id)} AND transaction_type_id=1 ORDER BY transaction_id")
    retry_row = next((c for c in charges if c["cycle"] == "2" and c["attempt"] == "2"), None)
    retry_shipments = o.sql("SELECT shipment_id, date_scheduled, date_scheduled_original FROM shipments "
                            f"WHERE transaction_charge_id={int(retry_row['transaction_charge_id'])}") if retry_row else []
    return {"order_offer_id": order_offer_id, "batch_status": {"decline_run": decline_status, "retry_run": retry_status},
            "charges": charges, "retry_shipments": retry_shipments, "all_shipments": o.shipments(order_offer_id)}


def run():
    result = {"scenario": "PAR-OFF-062 follow-up: recovered retry shipments"}
    original = {row["offer_cycle_id"]: row for row in o.sql(
        "SELECT offer_cycle_id, " + ", ".join(f"IFNULL({c},'NULL') AS {c}" for c in COLUMNS) +
        f" FROM offers_cycle WHERE offer_cycle_id IN ({','.join(str(s) for s in STEPS)})")}
    original_dunning = o.one(f"SELECT IFNULL(dunning_id,'NULL') AS v FROM offers WHERE offer_id={OFFER}")["v"]
    result["original"] = {"steps": original, "offer_dunning": original_dunning}
    added = []
    try:
        charge_rule = add_timeframe("Parity 062b first of next month", 3, 1)
        delay_rule = add_timeframe("Parity 062b delay 15th of next month", 3, 15)
        added += [charge_rule, delay_rule]
        o.sql(f"UPDATE offers SET dunning_id={DUNNING} WHERE offer_id={OFFER}")
        result["a_control_no_delay"] = case(charge_rule, None)
        result["b_delay_rule"] = case(charge_rule, delay_rule)
        result["c_plain_renewal_approved"] = plain_renewal(charge_rule)
    finally:
        for cycle_id, row in original.items():
            o.sql("UPDATE offers_cycle SET " + ", ".join(f"{c}={row[c]}" for c in COLUMNS) + f" WHERE offer_cycle_id={cycle_id}")
        o.sql(f"UPDATE offers SET dunning_id={original_dunning} WHERE offer_id={OFFER}")
        if added:
            o.sql(f"DELETE FROM timeframes WHERE timeframe_id IN ({','.join(str(t) for t in added)})")

    def describe(record):
        retry = next((c for c in record["charges"] if c["cycle"] == "2" and c["attempt"] == "2"), {})
        charge_three = next((c for c in record["charges"] if c["cycle"] == "3"), None)
        return (f"batch {record['batch_status']}, retry {'approved' if retry.get('declined') == '0' and retry.get('date_complete', '0000')[:4] != '0000' else retry}, "
                f"charge 3 {'scheduled' if charge_three else 'missing'}, retry shipments {len(record['retry_shipments'])}")
    a, b, c = result["a_control_no_delay"], result["b_delay_rule"], result["c_plain_renewal_approved"]
    plain = f"(c) plain renewal approved first time: batch {c['batch_status']}, charge 2 shipments {len(c['charge_two_shipments'])}"
    if not c["charge_two_shipments"]:
        head = "NO SHIPMENT FOR ANY RENEWAL ON THIS COPY (plain renewal too): not a retry defect; find why locally"
    elif not a["retry_shipments"]:
        head = "NO RETRY SHIPMENT EVEN WITHOUT A DELAY RULE (control)"
    elif not b["retry_shipments"]:
        head = "RETRY SHIPMENT MISSING ONLY WITH A DELAY RULE"
    else:
        head = "BOTH RETRIES GOT A SHIPMENT (e6 not reproduced)"
    result["verdict"] = f"{head}. (a) {describe(a)} | (b) {describe(b)} | {plain}"
    return result
