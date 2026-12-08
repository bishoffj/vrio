"""Dispute alerts on the old system: DEF-083, DEF-084, RDR overlap, and security finding 13.

Partners such as Chargeblast record alerts through the public API (transaction/doAlert) with merchant-issued
credentials, so the API path is the main case. The connection path uses Optimalalerts (Card Insight), which checks
no GUID or signature. Midigator (DEF-082) is closed as a business and not run.

Code reading (sublytics 0a3a5a6db):
- Sublyticsbilling::alert (10514) always writes an alert row (type 5) with the alert amount and a completion date;
  Transaction_m::get_refund_total (2138) counts it, refund or not (DEF-083).
- alert() cancels the subscription via cancel_order_offer, which cancels shipments of UNPAID charges only (8969);
  connection handlers never cancel the disputed charge's pending shipment; the API does only with
  cancel_active_shipment (DEF-084).
- A second alert on the same charge is refused ("alert already processed") when company setting 8 is off, or
  recorded with its refund bypassed when it is on.
- Optimalalerts::process_webhooks (459) requires only event_guid; its provider fetch is commented out (410), so a
  webhook with an order id and amount is processed (security finding 13).

Safety: Midigator's hostnames are pointed at 127.0.0.1 inside the web container for the run (the script refuses to
post anything unless that is in place). Card Insight is NOT blocked: the Optimalalerts path tested here makes no call
to it (its provider fetch is commented out, 410), and blocking it could push local test checkouts onto the fallback
route if Card Insight is set up as an outside router. Restored afterwards: hosts file, step price, chargeback
level, the test connection.

Cases (expected from code), each with a control:
  B  API alert with refund off, then a refund, then a chargeback   counted as refunded; refund refused; counted again
                                                                  control: a refund on a fresh charge succeeds
  C  Optimalalerts prevention on a charge with an unposted shipment   shipment not cancelled
                                                                  control: API alert with cancel_active_shipment cancels it
  D  API "RDR" alert (refund off), then an Optimalalerts prevention on the same charge
                                                                  second refused or its refund bypassed; never refunded
  F13 the Optimalalerts webhook carries no GUID or signature and is stored and processed
"""
import datetime
import subprocess
import uuid

import oldsys as o

OFFER, ITEM = "20", "1"
CONNECTION_NAME = "parity alerts (local only)"
BLOCKED = ["api.midigator.com", "api-sandbox.midigator.com"]
NO_DATE = "0000-00-00 00:00:00"


def web_container():
    names = subprocess.run(["docker", "ps", "--format", "{{.Names}}"], capture_output=True, text=True).stdout.split()
    hits = [n for n in names if "sublytics" in n and "web" in n]
    if len(hits) != 1:
        raise RuntimeError(f"cannot pick the web container from {names}")
    return hits[0]


def in_container(container, command):
    return subprocess.run(["docker", "exec", container, "sh", "-c", command], capture_output=True, text=True)


def now_iso():
    return datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def now_sql():
    return datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")


def money_rows(order_offer_id):
    """Refund, void, chargeback and alert rows of the order (they hang off the charge row, not the subscription)."""
    return o.sql("SELECT transaction_id, transaction_parent_id AS parent, transaction_type_id AS type, "
                 "transaction_total AS total, transaction_declined AS declined, date_complete, "
                 "LEFT(transaction_notes, 160) AS notes "
                 f"FROM transactions WHERE order_id={int(o.order_id_of(order_offer_id))} AND transaction_type_id IN (2,3,4,5) "
                 "ORDER BY transaction_id")


def counted_as_returned(order_offer_id):
    """Mirror of get_refund_total: types 2 to 5, completed, not declined."""
    return round(sum(float(r["total"]) for r in money_rows(order_offer_id)
                     if r["date_complete"] != NO_DATE and r["declined"] == "0"), 2)


def first_charge(order_offer_id):
    """The charge row (transaction_charge = 1) of the order: the only row alerts, chargebacks and shipments use."""
    row = o.one("SELECT transaction_id, transaction_total AS total FROM transactions "
                f"WHERE order_id={int(o.order_id_of(order_offer_id))} AND transaction_charge=1 AND transaction_declined=0 "
                f"AND transaction_type_id IN (1,7) AND date_complete <> '{NO_DATE}' ORDER BY transaction_id LIMIT 1")
    if not row:
        raise RuntimeError(f"no completed charge row for subscription {order_offer_id}")
    return row


def new_charge():
    order = o.place_order(OFFER, ITEM)
    charge = first_charge(order["order_offer_id"])
    return order["order_offer_id"], charge["transaction_id"], float(charge["total"])


def api_alert(charge_id, total, refund, case, cancel_shipment="0", code="parity"):
    status, response = o.api("transaction/doAlert", {
        "transaction_id": charge_id, "refund_transaction": refund, "amount": f"{total:.2f}", "date": now_sql(),
        "code": code, "alert_case_id": case, "cancel_all_customer_order_offer": "0",
        "cancel_active_shipment": cancel_shipment, "transaction_notes": f"parity {case}"})
    return {"status": status, "response": str(response)[:300]}


def provider_alert(connection_id, charge_id, amount, tag):
    payload = {"event_guid": str(uuid.uuid4()), "order_id": int(charge_id), "prevention_guid": f"pre_parity_{tag}",
               "prevention_type": "ethoca", "prevention_timestamp": now_iso(), "amount": amount, "arn": "parity"}
    status, text = o._post(o.BASE + f"webhook/prevention_match/{connection_id}", payload)
    return {"status": status, "response": text[:200]}


def run_chargebacks_job():
    o.sql("UPDATE company SET cb_process_running=0 WHERE company_id=1")
    return o.batch("chargebacks")


def unposted_shipments(order_offer_id, charge_id):
    return [s for s in o.shipments(order_offer_id) if s["transaction_charge_id"] == str(charge_id)
            and s["date_cancel"] in (None, NO_DATE)]


def level_holder(order_offer_id):
    """Where transaction_chargeback_level lives for this customer's connection (read through customers.connection_id)."""
    tables = {r["TABLE_NAME"] for r in o.sql("SELECT TABLE_NAME FROM information_schema.COLUMNS WHERE "
                                               "TABLE_SCHEMA='vrio_crm' AND COLUMN_NAME='transaction_chargeback_level'")}
    customer_connection = o.one(f"SELECT connection_id FROM customers WHERE customer_id="
                                f"{int(o.subscription(order_offer_id)['customer_id'])}")["connection_id"]
    if "connections" in tables:
        return "connections", "connection_id", customer_connection
    if "connection_type" in tables:
        type_id = o.one(f"SELECT connection_type_id FROM connections WHERE connection_id={int(customer_connection)}")["connection_type_id"]
        return "connection_type", "connection_type_id", type_id
    raise RuntimeError(f"transaction_chargeback_level found in {tables}")


def case_b():
    record = {}
    order_offer_id, charge_id, total = new_charge()
    status, response = o.api("transaction/doRefund", {"transaction_id": charge_id, "refund_amount": "1.00",
                                                      "transaction_notes": "parity B control"})
    record["control_refund"] = {"order_offer_id": order_offer_id, "status": status, "response": str(response)[:300],
                                "counted_as_returned": counted_as_returned(order_offer_id)}
    order_offer_id, charge_id, total = new_charge()
    step = {"order_offer_id": order_offer_id, "charge": charge_id, "charge_total": total}
    step["alert"] = api_alert(charge_id, total, "0", "parity-b")
    step["after_alert_counted_as_returned"] = counted_as_returned(order_offer_id)
    status, response = o.api("transaction/doRefund", {"transaction_id": charge_id, "refund_amount": "1.00",
                                                      "transaction_notes": "parity B refund after alert"})
    step["refund_after_alert"] = {"status": status, "response": str(response)[:300]}
    status, response = o.api("transaction/doChargeback", {
        "transaction_id": charge_id, "chargeback_amount": f"{total:.2f}", "date_chargeback": now_sql(),
        "chargeback_code": "parity", "chargeback_case_id": "parity-b", "chargeback_reference_id": "parity-b",
        "cancel_all_customer_order_offer": "0", "cancel_active_shipment": "0", "transaction_notes": "parity B chargeback"})
    step["chargeback_after_alert"] = {"status": status, "response": str(response)[:300]}
    step["rows"] = money_rows(order_offer_id)
    step["final_counted_as_returned"] = counted_as_returned(order_offer_id)
    record["alert_no_refund"] = step
    return record


def case_c(connection_id):
    record = {}
    order_offer_id, charge_id, total = new_charge()
    before = unposted_shipments(order_offer_id, charge_id)
    alert = api_alert(charge_id, total, "1", "parity-c0", cancel_shipment="1")
    record["control_api_alert_cancel_shipment"] = {"order_offer_id": order_offer_id, "unposted_before": len(before),
                                                   "alert": alert, "rows": money_rows(order_offer_id),
                                                   "unposted_after": len(unposted_shipments(order_offer_id, charge_id))}
    order_offer_id, charge_id, total = new_charge()
    before = unposted_shipments(order_offer_id, charge_id)
    sent = provider_alert(connection_id, charge_id, total, "c")
    run_chargebacks_job()
    record["provider_alert"] = {"order_offer_id": order_offer_id, "charge": charge_id, "unposted_before": len(before),
                                "webhook": sent, "rows": money_rows(order_offer_id),
                                "unposted_after": len(unposted_shipments(order_offer_id, charge_id)),
                                "shipments": o.shipments(order_offer_id)}
    return record


def case_d(connection_id):
    order_offer_id, charge_id, total = new_charge()
    rdr = api_alert(charge_id, total, "0", "parity-d-rdr", code="RDR")
    after_rdr = money_rows(order_offer_id)
    second = provider_alert(connection_id, charge_id, total, "d")
    run_chargebacks_job()
    return {"order_offer_id": order_offer_id, "charge": charge_id, "charge_total": total, "rdr_api": rdr,
            "rows_after_rdr": after_rdr, "prevention_webhook": second, "rows_after_both": money_rows(order_offer_id),
            "counted_as_returned": counted_as_returned(order_offer_id)}


def alert_rows(rows):
    return [r for r in rows if r["type"] == "5"]


def verdicts(result):
    lines = []
    b = result["B"]
    step = b["alert_no_refund"]
    if "success': true" not in b["control_refund"]["response"].lower() or b["control_refund"]["counted_as_returned"] < 0.995:
        lines.append(f"B PROBE INVALID: the control refund did not go through ({b['control_refund']['response'][:120]})")
    elif not alert_rows(step["rows"]):
        lines.append(f"B PROBE INVALID: the API alert left no alert row ({step['alert']['response'][:120]})")
    elif step["after_alert_counted_as_returned"] >= step["charge_total"] - 0.005:
        lines.append(f"B DEF-083 CONFIRMED: an alert with refund off counts {step['after_alert_counted_as_returned']} as returned; "
                     f"refund after it: {step['refund_after_alert']['response'][:90]}; chargeback after it: "
                     f"{step['chargeback_after_alert']['response'][:90]}; total counted {step['final_counted_as_returned']} "
                     f"on a {step['charge_total']:.2f} charge")
    else:
        lines.append(f"B NOT AS READ: counted {step['after_alert_counted_as_returned']} after the alert")
    c = result["C"]
    control, provider = c["control_api_alert_cancel_shipment"], c["provider_alert"]
    if control["unposted_before"] == 0 or provider["unposted_before"] == 0:
        lines.append("C PROBE INVALID: the order made no unposted shipment on its charge")
    elif not alert_rows(control["rows"]) or control["unposted_after"] != 0:
        lines.append(f"C PROBE INVALID: the API alert with cancel_active_shipment did not cancel ({control['alert']['response'][:120]})")
    elif not alert_rows(provider["rows"]):
        lines.append("C PROBE INVALID: the Optimalalerts alert was not processed")
    elif provider["unposted_after"] == provider["unposted_before"]:
        lines.append("C DEF-084 CONFIRMED: after an Optimalalerts alert the disputed charge's shipment is still unposted")
    else:
        lines.append(f"C NOT AS READ: unposted shipments {provider['unposted_before']} -> {provider['unposted_after']}")
    d = result["D"]
    first, both = alert_rows(d["rows_after_rdr"]), alert_rows(d["rows_after_both"])
    if not first:
        lines.append(f"D PROBE INVALID: the API RDR alert left no alert row ({d['rdr_api']['response'][:120]})")
    elif len(both) == 1:
        lines.append("D AS READ: the second alert was refused (setting 8 off); no second refund")
    elif len(both) == 2 and "bypass" in (both[1]["notes"] or "").lower():
        lines.append("D AS READ: the second alert was recorded with its refund bypassed (setting 8 on)")
    else:
        lines.append(f"D NOT AS READ (possible double credit): alert rows {both}")
    hooks = result.get("webhooks", [])
    processed = [w["processed"] for w in hooks]
    if hooks and all(p == "1" for p in processed) and alert_rows(provider["rows"]):
        lines.append("F13 CONFIRMED LOCALLY: Optimalalerts webhooks with no GUID or signature were stored and processed into alerts")
    else:
        lines.append(f"F13 NOT SHOWN: processed flags {processed}")
    return lines


def run():
    result = {"scenario": "dispute alerts", "defects": ["DEF-083", "DEF-084"], "security_finding": 13}
    container = web_container()
    step = o.one(f"SELECT offer_cycle_id, offer_cycle_price FROM offers_cycle WHERE offer_id={OFFER} "
                 "ORDER BY offer_cycle_weight LIMIT 1")
    kind = o.one("SELECT connection_type_id AS id, connection_type_category_id AS category FROM connection_type "
                 "WHERE LOWER(connection_type_class)='optimalalerts'")
    if not kind:
        raise RuntimeError("no Optimalalerts connection type in connection_type")
    result["optimalalerts_type"] = kind
    result["company_setting_8"] = o.one("SELECT company_setting_8 AS v FROM company WHERE company_id=1")["v"]
    connection_id, level, hosts_changed = None, None, False
    try:
        line = "127.0.0.1 " + " ".join(BLOCKED)
        saved = in_container(container, f"cp /etc/hosts /tmp/hosts.parity && printf '{line}\\n' >> /etc/hosts")
        hosts_changed = saved.returncode == 0
        checks = {h: in_container(container, f"getent hosts {h} || grep -w {h} /etc/hosts").stdout for h in BLOCKED}
        if not hosts_changed or not all("127.0.0.1" in v for v in checks.values()):
            raise RuntimeError(f"outside hosts not blocked in {container}; refusing to post ({saved.stderr} {checks})")
        result["outside_hosts_blocked"] = sorted(BLOCKED)
        o.sql(f"UPDATE offers_cycle SET offer_cycle_price=50.00 WHERE offer_cycle_id={int(step['offer_cycle_id'])}")
        o.sql("INSERT INTO connections (connection_type_id, connection_name, connection_active, date_created, "
              f"created_by, modified_by) VALUES ({int(kind['id'])}, '{CONNECTION_NAME}', 1, NOW(), 1, 1)")
        connection_id = o.one(f"SELECT MAX(connection_id) AS id FROM connections WHERE connection_name='{CONNECTION_NAME}'")["id"]
        probe_order, _, _ = new_charge()
        table, key, key_value = level_holder(probe_order)
        was = o.one(f"SELECT transaction_chargeback_level AS v FROM {table} WHERE {key}={int(key_value)}")["v"]
        level = (table, key, key_value, was)
        result["chargeback_level"] = {"table": table, "key": key_value, "was": was}
        if was in (None, "NULL") or int(was) < 3:
            o.sql(f"UPDATE {table} SET transaction_chargeback_level=3 WHERE {key}={int(key_value)}")
        result["B"] = case_b()
        result["C"] = case_c(connection_id)
        result["D"] = case_d(connection_id)
        result["webhooks"] = o.sql("SELECT webhook_id, webhook_type_id AS type, processed FROM webhooks "
                                   f"WHERE connection_id={int(connection_id)} ORDER BY webhook_id")
    finally:
        if level:
            table, key, key_value, was = level
            o.sql(f"UPDATE {table} SET transaction_chargeback_level={'NULL' if was in (None, 'NULL') else int(was)} "
                  f"WHERE {key}={int(key_value)}")
        if connection_id:
            o.sql(f"UPDATE webhooks SET processed=1 WHERE connection_id={int(connection_id)}")
            o.sql(f"DELETE FROM connections WHERE connection_id={int(connection_id)}")
        o.sql(f"UPDATE offers_cycle SET offer_cycle_price={step['offer_cycle_price']} "
              f"WHERE offer_cycle_id={int(step['offer_cycle_id'])}")
        if hosts_changed:
            in_container(container, "cat /tmp/hosts.parity > /etc/hosts")
    result["verdict"] = " | ".join(verdicts(result))
    return result
