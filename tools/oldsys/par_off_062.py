"""PAR-OFF-062: fulfilment delay, "not on the initial shipment", the first-shipment cutoff, and a delay in hours.

Code reading (Sublyticsbilling::schedule 8050-8195):
- First shipment = the charge's date (8090). On charge 1, when the cutoff is passed (the cutoff day itself
  counts, PAR-OFF-028) AND shipping_cutoff_timeframe_next is on, the first shipment moves to the shipping
  rule's next date, or the charge rule's when there is no shipping rule (8101-8105). Without "next", a passed
  cutoff does not move the first shipment.
- A delay rule (fulfillment_delay_timeframe_id) moves every shipment's date to the rule's date counted from
  it (8156). With "not on the initial shipment" (fulfillment_delay_timeframe_disable), the first shipment of
  charge 1 uses the rule's *current-period* version instead (create_temp_timeframe current = TRUE, 8158-8161;
  timeframe_helper 399: monthday operator forced to "this month"). So for "15th of next month" it is the 15th
  of this month, and for "1st of next month" the 1st of this month, a date already past.
- A delay in hours (fulfillment_delay) is added to each shipment's date when it is stored (_shipment_id 7869).
- A recovered retry with a delay rule schedules its shipments from the original attempt (8107-8110); recorded.
- On hosts local, shakerspoon, demo, staging a "test rule" refuses to process a charge before the previous
  charge's last scheduled shipment (MY_Form_validation::transaction_can_process 4776-4789). The first run's e6
  was bypassed for that reason (charge 1's shipment delayed to the 15th of next month); e6 now backdates that
  shipment first. Production tenants other than shakerspoon do not have the rule.
- Shipments point at the line charge's transaction_charge_id (_shipment_id 7860), not its transaction_id; the
  first run (2026-12-07) looked them up by transaction_id and found none.

"Today" is the date PHP wrote on the control's signup charge (PHP Eastern, local MySQL UTC; PAR-OFF-028).
Setup (restored): offer 20 steps 1 and 2; new day-of-month timeframes copied from timeframe 33's row.
"""
import datetime

import oldsys as o

OFFER, ITEM, DUNNING = "20", "1", "1"
STEPS = (24, 25)
TEMPLATE_TIMEFRAME = 33
COLUMNS = ("charge_timeframe_id", "shipping_timeframe_id", "shipping_cutoff_timeframe_id", "shipping_cutoff_timeframe_next",
           "fulfillment_delay", "fulfillment_delay_timeframe_id", "fulfillment_delay_timeframe_disable")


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


def configure(values):
    settings = {"shipping_timeframe_id": "NULL", "shipping_cutoff_timeframe_id": "NULL", "shipping_cutoff_timeframe_next": "0",
                "fulfillment_delay": "0", "fulfillment_delay_timeframe_id": "NULL", "fulfillment_delay_timeframe_disable": "0",
                **{k: str(v) for k, v in values.items()}}
    o.sql("UPDATE offers_cycle SET " + ", ".join(f"{k}={v}" for k, v in settings.items()) +
          f" WHERE offer_cycle_id IN ({','.join(str(s) for s in STEPS)})")


def first_shipment(order_offer_id, cycle=1, attempt=None):
    charge = o.one("SELECT transaction_id, transaction_charge_id, date_complete FROM transactions "
                   f"WHERE order_offer_id={int(order_offer_id)} AND transaction_cycle={cycle} AND transaction_type_id=1 "
                   + (f"AND transaction_attempt={attempt} " if attempt else "AND transaction_declined=0 ")
                   + "ORDER BY transaction_id LIMIT 1")
    if not charge:
        return {"charge": None}
    shipment = o.one("SELECT shipment_id, transaction_charge_id, date_scheduled, date_scheduled_original FROM shipments "
                     f"WHERE transaction_charge_id={int(charge['transaction_charge_id'] or 0)} ORDER BY shipment_id LIMIT 1")
    return {"charge": charge, "shipment": shipment}


def run():
    result = {"scenario": "PAR-OFF-062"}
    original = {row["offer_cycle_id"]: row for row in o.sql(
        "SELECT offer_cycle_id, " + ", ".join(f"IFNULL({c},'NULL') AS {c}" for c in COLUMNS) +
        f" FROM offers_cycle WHERE offer_cycle_id IN ({','.join(str(s) for s in STEPS)})")}
    original_dunning = o.one(f"SELECT IFNULL(dunning_id,'NULL') AS v FROM offers WHERE offer_id={OFFER}")["v"]
    result["original"] = {"steps": original, "offer_dunning": original_dunning}
    added, expected = [], {}
    try:
        charge_rule = add_timeframe("Parity 062 first of next month", 3, 1)
        delay_first = add_timeframe("Parity 062 delay 1st of next month", 3, 1)
        delay_fifteenth = add_timeframe("Parity 062 delay 15th of next month", 3, 15)
        added += [charge_rule, delay_first, delay_fifteenth]

        configure({"charge_timeframe_id": charge_rule})
        control = o.place_order(OFFER, ITEM)
        result["e0_control"] = first_shipment(control["order_offer_id"])
        today = datetime.date.fromisoformat(result["e0_control"]["charge"]["date_complete"][:10])
        result["app_today"] = str(today)
        if not 2 <= today.day <= 27:
            result["verdict"] = "NOT RUN: needs an app date between the 2nd and the 27th"
            return result
        next_first = (today.replace(day=1) + datetime.timedelta(days=32)).replace(day=1)
        cutoff_today = add_timeframe(f"Parity 062 cutoff day {today.day}", 1, today.day)
        added.append(cutoff_today)
        expected = {
            "e0_control": today,
            "e1_delay_48_hours": today + datetime.timedelta(days=2),
            "e2_delay_rule_15th": next_first.replace(day=15),
            "e3a_not_initial_rule_1st": today.replace(day=1),
            "e3b_not_initial_rule_15th": today.replace(day=15),
            "e4_cutoff_passed_next_on": next_first,
            "e5_cutoff_passed_next_off": today,
        }
        cases = {
            "e1_delay_48_hours": {"fulfillment_delay": 48},
            "e2_delay_rule_15th": {"fulfillment_delay_timeframe_id": delay_fifteenth},
            "e3a_not_initial_rule_1st": {"fulfillment_delay_timeframe_id": delay_first, "fulfillment_delay_timeframe_disable": 1},
            "e3b_not_initial_rule_15th": {"fulfillment_delay_timeframe_id": delay_fifteenth, "fulfillment_delay_timeframe_disable": 1},
            "e4_cutoff_passed_next_on": {"shipping_cutoff_timeframe_id": cutoff_today, "shipping_cutoff_timeframe_next": 1},
            "e5_cutoff_passed_next_off": {"shipping_cutoff_timeframe_id": cutoff_today, "shipping_cutoff_timeframe_next": 0},
        }
        for name, values in cases.items():
            configure({"charge_timeframe_id": charge_rule, **values})
            order = o.place_order(OFFER, ITEM)
            result[name] = first_shipment(order["order_offer_id"])

        configure({"charge_timeframe_id": charge_rule, "fulfillment_delay_timeframe_id": delay_fifteenth})
        o.sql(f"UPDATE offers SET dunning_id={DUNNING} WHERE offer_id={OFFER}")
        order = o.place_order(OFFER, ITEM)
        order_offer_id = order["order_offer_id"]
        good = o.order_card(order_offer_id)
        bad = o.add_card(o.subscription(order_offer_id)["customer_id"], o.DECLINE_CARD)
        o.set_order_card(order_offer_id, bad)
        charge_two = o.one(f"SELECT date_scheduled FROM transactions WHERE transaction_id={int(order['next_charge'])}")
        o.sql("UPDATE shipments s JOIN transactions t ON t.transaction_charge_id=s.transaction_charge_id "
              f"SET s.date_scheduled = NOW() - INTERVAL 2 DAY WHERE t.order_offer_id={int(order_offer_id)} AND t.transaction_cycle=1")
        o.make_due(order["next_charge"])
        o.batch("process")
        o.set_order_card(order_offer_id, good)
        retry = o.one("SELECT transaction_id, date_scheduled FROM transactions "
                      f"WHERE order_offer_id={int(order_offer_id)} AND transaction_cycle=2 AND transaction_attempt=2")
        if retry:
            o.make_due(retry["transaction_id"])
            o.batch("process")
        result["e6_recovered_retry"] = {"charge_two_scheduled_at_signup": charge_two, "retry": retry,
                                        **first_shipment(order_offer_id, cycle=2, attempt=2),
                                        "all_charges": o.charges(order_offer_id), "all_shipments": o.shipments(order_offer_id)}
    finally:
        for cycle_id, row in original.items():
            o.sql("UPDATE offers_cycle SET " + ", ".join(f"{c}={row[c]}" for c in COLUMNS) + f" WHERE offer_cycle_id={cycle_id}")
        o.sql(f"UPDATE offers SET dunning_id={original_dunning} WHERE offer_id={OFFER}")
        if added:
            o.sql(f"DELETE FROM timeframes WHERE timeframe_id IN ({','.join(str(t) for t in added)})")

    if "verdict" in result:
        return result
    measured = {k: ((result.get(k) or {}).get("shipment") or {}).get("date_scheduled", "")[:10] for k in expected}
    result["expected_from_code"] = {k: str(v) for k, v in expected.items()}
    differences = [f"{k} {measured[k]} (read {expected[k]})" for k in expected if measured[k] != str(expected[k])]
    if measured["e0_control"] != str(today):
        head = "PROBE INVALID: the control's first shipment is not dated today"
    else:
        head = "ALL AS READ" if not differences else "NOT AS READ: " + " | ".join(differences)
    e6 = result.get("e6_recovered_retry") or {}
    recorded = (f"e6 retry recovered: charge 2 scheduled at signup {(e6.get('charge_two_scheduled_at_signup') or {}).get('date_scheduled')}, "
                f"retry scheduled {(e6.get('retry') or {}).get('date_scheduled')}, its shipment {(e6.get('shipment') or {}).get('date_scheduled')}")
    result["verdict"] = f"{head}. App date {today}. " + "; ".join(f"{k} {measured[k]}" for k in expected) + f". Recorded: {recorded}"
    return result
