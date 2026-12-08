"""DEF-083 (narrowed 2026-12-08), case 2: an alert after an earlier dispute, with "Alert Management" on.

JB 2026-12-08: an alert recorded with "no refund" means the money went back outside Vrio, and counting it is
intended. What remains of DEF-083 is an alert where no money moved anywhere but the alert still counts.
Code reading (sublytics 0a3a5a6db, Sublyticsbilling::alert from 10514): when company_setting_8 ("Alert Management")
is on, the refund is requested, and the charge already has a chargeback or alert child (types 4, 5), the refund is
bypassed (around 10524, note "Refund was bypassed because transaction already had a dispute") and the result is set
to success; the alert row's completion date is set at the end whatever happened (around 10655), and
Transaction_m::get_refund_total (2138) counts completed type 5 rows. With the setting off, a second dispute on the
charge is refused (seen in par_dis_alerts case D).
Setup (restored): company_setting_8 as found; Midigator hosts pointed at 127.0.0.1 in the web container and the
customer connection's transaction_chargeback_level raised to 3 for the run, as par_dis_alerts does. Each case uses a
fresh charge of offer 20.
Expected from code ("counted" mirrors get_refund_total):
  (a) control: setting on, no earlier dispute, alert with refund on       accepted; counted = charge total, once
  (b) control: setting off, chargeback first, then alert with refund on    refused; counted = the chargeback only
  (c) test: setting on, chargeback first, then alert with refund on        accepted, refund bypassed; counted twice
"""
import oldsys as o
import par_dis_alerts as d


def chargeback(charge_id, total, case):
    status, response = o.api("transaction/doChargeback", {
        "transaction_id": charge_id, "chargeback_amount": f"{total:.2f}", "date_chargeback": d.now_sql(),
        "chargeback_code": "parity", "chargeback_case_id": case, "chargeback_reference_id": case,
        "cancel_all_customer_order_offer": "0", "cancel_active_shipment": "0", "transaction_notes": f"parity {case}"})
    return {"status": status, "response": str(response)[:300]}


def drive(setting, with_chargeback, case):
    o.sql(f"UPDATE company SET company_setting_8={int(setting)} WHERE company_id=1")
    order_offer_id, charge_id, total = d.new_charge()
    record = {"setting_8": setting, "order_offer_id": order_offer_id, "charge": charge_id, "charge_total": total}
    if with_chargeback:
        record["chargeback"] = chargeback(charge_id, total, case + "-cb")
        record["counted_after_chargeback"] = d.counted_as_returned(order_offer_id)
    record["alert"] = d.api_alert(charge_id, total, "1", case)
    record["rows"] = d.money_rows(order_offer_id)
    record["counted"] = d.counted_as_returned(order_offer_id)
    return record


def alert_rows(record):
    return [r for r in record["rows"] if r["type"] == "5"]


def run():
    result = {"scenario": "DEF-083 case 2", "defect": "DEF-083"}
    container = d.web_container()
    original = o.one("SELECT company_setting_8 AS v FROM company WHERE company_id=1")["v"]
    result["company_setting_8_was"] = original
    hosts_changed, level = False, None
    try:
        line = "127.0.0.1 " + " ".join(d.BLOCKED)
        saved = d.in_container(container, f"cp /etc/hosts /tmp/hosts.parity && printf '{line}\\n' >> /etc/hosts")
        hosts_changed = saved.returncode == 0
        checks = {h: d.in_container(container, f"getent hosts {h} || grep -w {h} /etc/hosts").stdout for h in d.BLOCKED}
        if not hosts_changed or not all("127.0.0.1" in v for v in checks.values()):
            raise RuntimeError(f"outside hosts not blocked in {container}; refusing to post ({saved.stderr} {checks})")
        probe, _, _ = d.new_charge()
        table, key, key_value = d.level_holder(probe)
        was = o.one(f"SELECT transaction_chargeback_level AS v FROM {table} WHERE {key}={int(key_value)}")["v"]
        level = (table, key, key_value, was)
        if was in (None, "NULL") or int(was) < 3:
            o.sql(f"UPDATE {table} SET transaction_chargeback_level=3 WHERE {key}={int(key_value)}")
        result["a_control_first_alert"] = drive(1, False, "parity-083b-a")
        result["b_control_setting_off"] = drive(0, True, "parity-083b-b")
        result["c_setting_on_after_chargeback"] = drive(1, True, "parity-083b-c")
    finally:
        o.sql(f"UPDATE company SET company_setting_8={'NULL' if original in (None, 'NULL') else int(original)} WHERE company_id=1")
        if level:
            table, key, key_value, was = level
            o.sql(f"UPDATE {table} SET transaction_chargeback_level={'NULL' if was in (None, 'NULL') else int(was)} "
                  f"WHERE {key}={int(key_value)}")
        if hosts_changed:
            d.in_container(container, "cat /tmp/hosts.parity > /etc/hosts")
        result["company_setting_8_after"] = o.one("SELECT company_setting_8 AS v FROM company WHERE company_id=1")["v"]

    a, b, c = result["a_control_first_alert"], result["b_control_setting_off"], result["c_setting_on_after_chargeback"]
    problems = []
    if a["counted"] != a["charge_total"] or len(alert_rows(a)) != 1:
        problems.append(f"(a) first alert did not count the charge once (counted {a['counted']}, alert rows {alert_rows(a)})")
    if b.get("counted_after_chargeback") != b["charge_total"]:
        problems.append(f"(b) chargeback did not count the charge ({b.get('counted_after_chargeback')})")
    elif alert_rows(b) or b["counted"] != b["charge_total"]:
        problems.append(f"(b) with the setting off the second dispute was not refused (counted {b['counted']}, {b['alert']})")
    if c.get("counted_after_chargeback") != c["charge_total"]:
        problems.append(f"(c) chargeback did not count the charge ({c.get('counted_after_chargeback')})")
    if problems:
        result["verdict"] = "PROBE INVALID: " + "; ".join(problems)
        return result
    bypassed = any("bypassed" in (r["notes"] or "").lower() for r in alert_rows(c))
    if alert_rows(c) and c["counted"] > c["charge_total"]:
        result["verdict"] = (f"DEF-083 case 2 CONFIRMED: with Alert Management on, an alert after a chargeback was accepted "
                             f"with its refund bypassed ({'note present' if bypassed else 'no bypass note'}) and counted again: "
                             f"{c['counted']:.2f} counted as returned on a {c['charge_total']:.2f} charge "
                             f"(controls: first alert {a['counted']:.2f}; setting off, second dispute refused, {b['counted']:.2f})")
    else:
        result["verdict"] = f"DEF-083 case 2 NOT AS READ: counted {c['counted']} on {c['charge_total']} ({c['alert']})"
    return result
