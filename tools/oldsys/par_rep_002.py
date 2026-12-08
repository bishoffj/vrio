"""PAR-REP-002 / security finding 9: a report's index hint reaches the SQL as stored.

Code reading: Rep_m::check_index (2464-2479) returns ' FORCE INDEX(' . report_force_index . ')' and the report
models append it to the FROM table (for example get_orders 1110-1113, 'orders o1'.$index). The hint is not among
the fields Report::pin_structural_fields pins, and Report::_validate_report_inputs (874) checks posted values, not
stored ones. Saving the hint through the staff edit screen is not an API method (Report.php 18-20 lists run, data,
filters), so this probe writes the stored value with SQL: it shows what a stored hint does, not that the form saves
it. The form part goes to the staff browser session with PAR-ORD-058.
Probe value: PRIMARY) JOIN (SELECT 1 parity_probe) pp ON (1 (46 characters; the column holds 50), which closes the hint and adds a
harmless join that changes no rows. Executed statements are read from MySQL's general log, switched on for the run.
Setup (restored): the chosen report's report_force_index and report_ignore_index; general_log and log_output.
Expected from code:
  (a) control: hint PRIMARY                 the executed SQL contains FORCE INDEX(PRIMARY); the report returns rows
  (b) hint carrying the marker join          the executed SQL contains the join as written, and the report runs
"""
import json
import time
import oldsys as o

PAYLOAD = "PRIMARY) JOIN (SELECT 1 parity_probe) pp ON (1"  # the column is varchar(50) (migration subcrm_111)


def sql_text(value):
    return "NULL" if value in (None, "NULL") else "'" + value.replace("\\", "\\\\").replace("'", "''") + "'"


def report_data(report_id, filter_id):
    status, response = o.api("report/data", {"report_id": str(report_id), "filter_by": json.dumps([int(filter_id)])})
    total = None
    if isinstance(response, dict):
        data = response.get("data", response)
        if isinstance(data, dict) and "total" in data:
            total = int(data["total"])
    return {"status": status, "total": total, "excerpt": str(response)[:300]}


def logged(since, needle):
    rows = o.sql("SELECT argument FROM mysql.general_log WHERE event_time >= "
                 f"'{since}' AND argument LIKE {sql_text('%' + needle + '%')} AND argument NOT LIKE '%general_log%' "
                 "ORDER BY event_time DESC LIMIT 1")
    if not rows:
        return None
    text = rows[0]["argument"]
    at = text.find(needle)
    return text[max(0, at - 200): at + len(needle) + 200]


def run():
    result = {"scenario": "PAR-REP-002", "finding": 9}
    settings = o.one("SELECT @@GLOBAL.general_log AS general_log, @@GLOBAL.log_output AS log_output")
    result["mysql_settings"] = settings
    candidates = o.sql("SELECT r.report_id, MIN(rf.filter_id) AS filter_id, r.report_force_index, r.report_ignore_index "
                       "FROM reports r JOIN reports_filters rf ON rf.report_id=r.report_id WHERE r.report_active=1 "
                       "GROUP BY r.report_id ORDER BY r.report_id LIMIT 8")
    tried, chosen, current = [], None, None
    try:
        o.sql("SET GLOBAL log_output='TABLE'")
        o.sql("SET GLOBAL general_log=1")
        for candidate in candidates:
            current = candidate
            o.sql(f"UPDATE reports SET report_force_index='PRIMARY', report_ignore_index=NULL WHERE report_id={int(candidate['report_id'])}")
            since = o.one("SELECT NOW(6) AS v")["v"]
            time.sleep(1)
            control = report_data(candidate["report_id"], candidate["filter_id"])
            control["sql"] = logged(since, "FORCE INDEX(PRIMARY)")
            o.sql(f"UPDATE reports SET report_force_index={sql_text(candidate['report_force_index'])}, "
                  f"report_ignore_index={sql_text(candidate['report_ignore_index'])} WHERE report_id={int(candidate['report_id'])}")
            current = None
            tried.append({"report_id": candidate["report_id"], "status": control["status"], "total": control["total"],
                          "hint_in_sql": control["sql"] is not None})
            if control["sql"] and control["status"] == 200:
                chosen, result["a_control"] = candidate, control
                break
        result["reports_tried"] = tried
        if chosen:
            current = chosen
            result["report_id"] = chosen["report_id"]
            o.sql(f"UPDATE reports SET report_force_index={sql_text(PAYLOAD)}, report_ignore_index=NULL "
                  f"WHERE report_id={int(chosen['report_id'])}")
            since = o.one("SELECT NOW(6) AS v")["v"]
            time.sleep(1)
            probe = report_data(chosen["report_id"], chosen["filter_id"])
            probe["sql"] = logged(since, "parity_probe")
            result["b_marker"] = probe
    finally:
        if current:
            o.sql(f"UPDATE reports SET report_force_index={sql_text(current['report_force_index'])}, "
                  f"report_ignore_index={sql_text(current['report_ignore_index'])} WHERE report_id={int(current['report_id'])}")
        o.sql(f"SET GLOBAL general_log={1 if settings['general_log'] == '1' else 0}")
        o.sql(f"SET GLOBAL log_output={sql_text(settings['log_output'])}")

    if not chosen:
        result["verdict"] = "PROBE INVALID: no active report put a stored FORCE INDEX(PRIMARY) into its SQL"
        return result
    b = result["b_marker"]
    if b["sql"] and "JOIN (SELECT 1 parity_probe) pp" in b["sql"]:
        ran = b["status"] == 200 and b["total"] is not None
        result["verdict"] = ("FINDING 9 CONFIRMED (stored value): the hint was written into the SQL as stored, closing the "
                             f"FORCE INDEX and adding a join; the report {'ran and returned ' + str(b['total']) + ' rows' if ran else 'failed: ' + b['excerpt'][:150]}")
    elif b["sql"]:
        result["verdict"] = f"FINDING 9 NOT AS READ: the hint reached the SQL altered: {b['sql'][:300]}"
    else:
        result["verdict"] = f"FINDING 9 NOT AS READ: the marker did not reach any executed statement ({b['excerpt'][:150]})"
    return result
