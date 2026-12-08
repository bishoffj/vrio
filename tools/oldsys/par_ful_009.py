"""PAR-FUL-009: staff skip and unskip a shipment, and the step's "skippable" setting.

Code reading (corrects the matrix row, which says the staff path ignores the setting): shipment/doSkip
(Shipment.php 1147) validates the shipment_skip form, whose shipment_id rule is shipment_can_skip
(Fields.php 61892; MY_Form_validation 6027-6079). That rule refuses when the shipment is not the order's next
pending shipment (scheduled after now, not posted, fetched, completed, skipped, cancelled or declined), or when any
item's step has offer_cycle_shipment_skippable off. doSkip is the same method for staff and for customer tokens
(add_api_method "api_token"), so there is no staff override.
Setup (restored): offer 20 step 1 (offers_cycle 24) prepaid: 3 shipments per charge, 30 days apart. Shipment 1 is
scheduled now, so shipment 2 is the next pending shipment.
Expected from code:
  (a) control: skippable on, staff skip shipment 2, then unskip    skipped, then unskipped
  (b) skippable on, staff skip shipment 3 (not the next one)         refused
  (c) skippable off, staff skip shipment 2                           refused (the row's reading would accept it)
"""
import oldsys as o

OFFER, ITEM, STEP = "20", "1", "24"


def state(shipment_id):
    return o.one("SELECT shipment_id, shipment_status_id, date_scheduled, date_skip, skip_type_id "
                 f"FROM shipments WHERE shipment_id={int(shipment_id)}")


def skipped(row):
    return not (row["date_skip"] or "0000").startswith("0000")


def skip(shipment_id):
    status, response = o.api("shipment/doSkip", {"shipment_id": shipment_id, "skip_type_id": "",
                                                 "shipment_notes": "parity FUL-009"})
    return {"status": status, "response": str(response)[:300], "after": state(shipment_id)}


def unskip(shipment_id):
    status, response = o.api("shipment/doUnskip", {"shipment_id": shipment_id, "shipment_notes": "parity FUL-009"})
    return {"status": status, "response": str(response)[:300], "after": state(shipment_id)}


def live_shipments(order_offer_id):
    return [s for s in o.shipments(order_offer_id) if (s["date_cancel"] or "0000").startswith("0000")]


def run():
    result = {"scenario": "PAR-FUL-009"}
    orig = o.one("SELECT offer_cycle_multiple_shipments AS m, offer_cycle_multiple_shipments_count AS c, "
                 "offer_cycle_multiple_shipments_interval AS i, offer_cycle_shipment_skippable AS s "
                 f"FROM offers_cycle WHERE offer_cycle_id={STEP}")
    result["original_step"] = orig
    try:
        o.sql("UPDATE offers_cycle SET offer_cycle_multiple_shipments=1, offer_cycle_multiple_shipments_count=3, "
              f"offer_cycle_multiple_shipments_interval=30, offer_cycle_shipment_skippable=1 WHERE offer_cycle_id={STEP}")
        first = o.place_order(OFFER, ITEM)
        second = o.place_order(OFFER, ITEM)
        one_ships = live_shipments(first["order_offer_id"])
        two_ships = live_shipments(second["order_offer_id"])
        result["shipments_first"] = one_ships
        result["shipments_second"] = two_ships
        if len(one_ships) < 3 or len(two_ships) < 3:
            result["verdict"] = f"PROBE INVALID: expected 3 prepaid shipments per order, found {len(one_ships)} and {len(two_ships)}"
            return result

        a_skip = skip(one_ships[1]["shipment_id"])
        a_unskip = unskip(one_ships[1]["shipment_id"]) if skipped(a_skip["after"]) else None
        result["a_control"] = {"skip": a_skip, "unskip": a_unskip}
        result["b_not_next"] = skip(one_ships[2]["shipment_id"])

        o.sql(f"UPDATE offers_cycle SET offer_cycle_shipment_skippable=0 WHERE offer_cycle_id={STEP}")
        result["c_not_skippable"] = skip(two_ships[1]["shipment_id"])
    finally:
        o.sql(f"UPDATE offers_cycle SET offer_cycle_multiple_shipments={orig['m']}, "
              f"offer_cycle_multiple_shipments_count={orig['c']}, offer_cycle_multiple_shipments_interval={orig['i']}, "
              f"offer_cycle_shipment_skippable={orig['s']} WHERE offer_cycle_id={STEP}")
        for key in ("b_not_next", "c_not_skippable"):
            probe = result.get(key)
            if probe and skipped(probe["after"]):
                unskip(probe["after"]["shipment_id"])

    a = result["a_control"]
    if not skipped(a["skip"]["after"]):
        result["verdict"] = f"PROBE INVALID: control skip refused ({a['skip']['response']})"
        return result
    if not a["unskip"] or skipped(a["unskip"]["after"]):
        result["verdict"] = f"PROBE INVALID: control unskip did not reverse the skip ({a['unskip']})"
        return result

    findings = ["(a) control: skippable step, next shipment skipped and unskipped"]
    b = result["b_not_next"]
    findings.append("(b) AS READ: a shipment that is not the next one is refused" if not skipped(b["after"])
                    else f"(b) NOT AS READ: shipment 3 was skipped ({b['response']})")
    c = result["c_not_skippable"]
    if not skipped(c["after"]):
        findings.append("(c) ROW CORRECTED: staff skip is refused when the step is not skippable; no staff override "
                        f"({c['response'][:120]})")
    else:
        findings.append("(c) ROW AS WRITTEN: staff skip ignored the step's skippable setting")
    result["verdict"] = " / ".join(findings)
    return result
