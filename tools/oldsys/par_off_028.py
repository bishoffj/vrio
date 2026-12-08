"""PAR-OFF-028: signup cutoff for a box (charge date rule plus a cutoff date rule).

Code reading (Sublyticsbilling::set_timeframe 5773-5783; timeframe_helper set_timeframe):
the cutoff is passed when the date counted from is on or after the cutoff rule's date (a string
comparison of 'Y-m-d' dates, so the cutoff day itself counts as passed). When passed, the charge rule
is worked out again from its own first date with "cutoff exceeded", which for a day-of-month rule moves
it one month on. shipping_cutoff_timeframe_next reaches the helper as $after and only writes a log line
(timeframe_helper 158; the month change there is commented out), so it should not change charge dates.

"Today" is the app's own date: the date PHP wrote on the control order's signup charge. PHP runs on
America/New_York (config.php 28, ENVIRONMENT 'developer'); the local MySQL runs on UTC (production's
clusters use US/Eastern, parameter group vrio-mysql8), so CURDATE() is wrong for several hours each evening.
First run (2026-12-07, 20:26 Eastern) used CURDATE and so shifted every cutoff by one day.

Setup (restored): new day-of-month timeframes copied from timeframe 33's row: the charge rule
"1st of next month" and cutoff rules "day N of the current month" for N = tomorrow, today, yesterday.
Offer 20 steps 24 and 25 both get the rules per case.
Expected from code, with M1 = 1st of next month and M2 = 1st of the month after:
  (a) no cutoff -> M1 (control; also gives the app date)
  (b) cutoff tomorrow -> M1        (c) cutoff today -> M2        (d) cutoff yesterday -> M2
  (e) cutoff yesterday with "next" on -> M2 (flag unused for charge dates)
"""
import datetime

import oldsys as o

OFFER, ITEM = "20", "1"
CYCLES = (24, 25)
TEMPLATE_TIMEFRAME = 33
CYCLE_COLUMNS = ("charge_timeframe_id", "shipping_cutoff_timeframe_id", "shipping_cutoff_timeframe_next")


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


def case(charge_rule, cutoff_rule, next_flag):
    cycle_list = ",".join(str(c) for c in CYCLES)
    o.sql(f"UPDATE offers_cycle SET charge_timeframe_id={charge_rule}, "
          f"shipping_cutoff_timeframe_id={cutoff_rule if cutoff_rule else 'NULL'}, "
          f"shipping_cutoff_timeframe_next={next_flag} WHERE offer_cycle_id IN ({cycle_list})")
    order = o.place_order(OFFER, ITEM)
    rows = o.charges(order["order_offer_id"])
    charge_one = next((row for row in rows if row["cycle"] == "1"), None)
    charge_two = next((row for row in rows if row["cycle"] == "2"), None)
    return {"order_offer_id": order["order_offer_id"],
            "charge_one_completed": charge_one and charge_one["date_complete"],
            "charge_two_scheduled": charge_two and charge_two["date_scheduled"]}


def first_of_month_after(day):
    return (day.replace(day=1) + datetime.timedelta(days=32)).replace(day=1)


def run():
    result = {"scenario": "PAR-OFF-028", "mysql_today": o.one("SELECT CURDATE() AS d")["d"]}
    cycle_list = ",".join(str(c) for c in CYCLES)
    original_cycles = {row["offer_cycle_id"]: row for row in o.sql(
        "SELECT offer_cycle_id, " + ", ".join(f"IFNULL({c},'NULL') AS {c}" for c in CYCLE_COLUMNS) +
        f" FROM offers_cycle WHERE offer_cycle_id IN ({cycle_list})")}
    result["original"] = original_cycles
    added = []
    try:
        charge_rule = add_timeframe("Parity 028 first of next month", 3, 1)
        added.append(charge_rule)
        result["a_no_cutoff"] = case(charge_rule, None, 0)
        today = datetime.date.fromisoformat(result["a_no_cutoff"]["charge_one_completed"][:10])
        result["app_today"] = str(today)
        if not 2 <= today.day <= 27:
            result["verdict"] = "NOT RUN: needs an app date between the 2nd and the 27th (cutoff days on both sides of today)"
            return result
        cutoff = {}
        for label, day in (("tomorrow", today.day + 1), ("today", today.day), ("yesterday", today.day - 1)):
            cutoff[label] = add_timeframe(f"Parity 028 cutoff day {day}", 1, day)
            added.append(cutoff[label])
        result["timeframes_added"] = {"charge_rule": charge_rule, **cutoff}
        result["b_cutoff_tomorrow"] = case(charge_rule, cutoff["tomorrow"], 0)
        result["c_cutoff_today"] = case(charge_rule, cutoff["today"], 0)
        result["d_cutoff_yesterday"] = case(charge_rule, cutoff["yesterday"], 0)
        result["e_cutoff_yesterday_next_on"] = case(charge_rule, cutoff["yesterday"], 1)
    finally:
        for cycle_id, row in original_cycles.items():
            o.sql("UPDATE offers_cycle SET " + ", ".join(f"{c}={row[c]}" for c in CYCLE_COLUMNS) +
                  f" WHERE offer_cycle_id={cycle_id}")
        if added:
            o.sql(f"DELETE FROM timeframes WHERE timeframe_id IN ({','.join(str(t) for t in added)})")
    first_next = first_of_month_after(today)
    first_after = first_of_month_after(first_next)
    expected = {"a_no_cutoff": first_next, "b_cutoff_tomorrow": first_next, "c_cutoff_today": first_after,
                "d_cutoff_yesterday": first_after, "e_cutoff_yesterday_next_on": first_after}
    measured = {k: (result[k]["charge_two_scheduled"] or "")[:10] for k in expected}
    result["expected_from_code"] = {k: str(v) for k, v in expected.items()}
    differences = [k for k in expected if measured[k] != str(expected[k])]
    if measured["a_no_cutoff"] != str(first_next):
        head = "PROBE INVALID: without a cutoff the charge rule did not give the 1st of next month"
    elif not differences:
        head = "AS READ: the cutoff day itself counts as passed; a passed cutoff moves charge 2 one month; 'next' changes nothing"
    else:
        head = "NOT AS READ in " + ", ".join(differences)
    result["verdict"] = f"{head}. app date {today} (MySQL {result['mysql_today']}). " + "; ".join(
        f"{k} {measured[k]}" for k in expected)
    return result
