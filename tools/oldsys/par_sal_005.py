"""SAL-005: a refund, then a chargeback, on a paid Sale. Does the Sale show either?

Code reading: the Sale status CASE (Sale_m 283) has no refunded or charged-back value; refunds, voids and
chargebacks are child rows (types 2-5) joined as `t5`, the FIRST successful one only (Sale_m 203). So the status
should stay Paid, and at most the first money-back row shows.
Calls as PAR-DIS alerts case B: transaction/doRefund, then transaction/doChargeback on the charge row.
Expected from code:
  (a) control: checkout Sale Paid
  (b) after a partial refund of 1.00            status Paid; a refund field may show 1.00
  (c) after a full chargeback                   status Paid; the chargeback is not shown (t5 keeps the refund)
"""
import datetime

import oldsys as o
import sal_common as s

OFFER, ITEM = "20", "1"


def cycle_one(order_id):
    rows = s.sales(order_id)
    return rows if s.sales_failed(rows) else s.by_cycle(rows).get("1", [])


def changed(before, after):
    if not before or not after:
        return {}
    b, a = before[0], after[0]
    return {k: (b.get(k), a.get(k)) for k in set(b) | set(a) if k != "other_keys" and b.get(k) != a.get(k)}


def run():
    result = {"scenario": "SAL-005"}
    order = o.place_order(OFFER, ITEM)
    order_id = o.order_id_of(order["order_offer_id"])
    charge = o.one("SELECT transaction_id, transaction_total AS total FROM transactions "
                   f"WHERE order_id={int(order_id)} AND transaction_charge=1 AND transaction_declined=0 "
                   f"AND transaction_type_id IN (1,7) AND date_complete <> '{s.NO_DATE}' ORDER BY transaction_id LIMIT 1")
    result["charge"] = charge
    result["a_paid"] = cycle_one(order_id)
    if not charge or s.sales_failed(result["a_paid"]) or len(result["a_paid"]) != 1 or result["a_paid"][0].get("status") != "Paid":
        result["verdict"] = f"PROBE INVALID: no paid checkout Sale ({result['a_paid']}, charge {charge})"
        return result

    status, response = o.api("transaction/doRefund", {"transaction_id": charge["transaction_id"], "refund_amount": "1.00",
                                                      "transaction_notes": "parity SAL-005 refund"})
    result["refund_call"] = {"status": status, "response": str(response)[:300]}
    result["b_refunded"] = cycle_one(order_id)

    now = datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    status, response = o.api("transaction/doChargeback", {
        "transaction_id": charge["transaction_id"], "chargeback_amount": f"{float(charge['total']):.2f}", "date_chargeback": now,
        "chargeback_code": "parity", "chargeback_case_id": "parity-sal-005", "chargeback_reference_id": "parity-sal-005",
        "cancel_all_customer_order_offer": "0", "cancel_active_shipment": "0", "transaction_notes": "parity SAL-005 chargeback"})
    result["chargeback_call"] = {"status": status, "response": str(response)[:300]}
    result["c_charged_back"] = cycle_one(order_id)
    result["money_rows"] = o.sql("SELECT transaction_id, transaction_parent_id AS parent, transaction_type_id AS type, "
                                 "transaction_total AS total, transaction_declined AS declined FROM transactions "
                                 f"WHERE order_id={int(order_id)} AND transaction_type_id IN (2,3,4,5) ORDER BY transaction_id")

    if len(result["money_rows"]) < 2:
        result["verdict"] = (f"PROBE INVALID: expected a refund row and a chargeback row, found {result['money_rows']} "
                             f"(refund {result['refund_call']['response'][:100]}; chargeback {result['chargeback_call']['response'][:100]})")
        return result
    b, c = result["b_refunded"], result["c_charged_back"]
    result["verdict"] = (f"(a) control: Paid / (b) after a 1.00 refund: status {b[0].get('status') if b else None}, "
                         f"changed {changed(result['a_paid'], b) or 'nothing'} / (c) after a full chargeback: status "
                         f"{c[0].get('status') if c else None}, changed since (b) {changed(b, c) or 'nothing'}")
    return result
