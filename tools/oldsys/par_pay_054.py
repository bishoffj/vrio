"""PAR-PAY-054: a pending result (3-D Secure started, never completed) that nothing settles.

Code reading: the test gateway's 3DS first step (Test::init_3ds 412) returns success with response code 101 when the
order carries a redirect_url; completion needs a second call with transaction_token (order/doProcess3ds). No batch
job or callback settling pending charges was found (PAR-PAY-054).
Steps: a checkout with a redirect_url, never completed; then the process, capture and auto_capture jobs.
Reading, to test: the charge stays without a completion date and without a decline, and no job changes it; the
subscription and its next charge are recorded as they stand.
"""
import oldsys as o

OFFER, ITEM = "20", "1"


def state(order_id):
    return {
        "order": o.one(f"SELECT order_id, date_ordered, status_type_id FROM orders WHERE order_id={int(order_id)}"),
        "charges": o.sql("SELECT transaction_id, transaction_cycle AS cycle, transaction_type_id AS type, transaction_declined AS declined, "
                         "response_code AS code, date_scheduled, date_complete FROM transactions "
                         f"WHERE order_id={int(order_id)} ORDER BY transaction_id"),
        "subscriptions": o.sql(f"SELECT order_offer_id, status_type_id FROM orders_offer WHERE order_id={int(order_id)}"),
    }


def run():
    result = {"scenario": "PAR-PAY-054"}
    before = o.one("SELECT IFNULL(MAX(order_id),0) AS v FROM orders")["v"]
    try:
        o.place_order(OFFER, ITEM, extra={"redirect_url": "https://localhost/parity-3ds-return"})
        result["place"] = "returned an order"
    except RuntimeError as error:
        result["place"] = str(error)[:400]
    order = o.one(f"SELECT MAX(order_id) AS v FROM orders WHERE order_id>{int(before)}")
    if not order or not order["v"]:
        result["verdict"] = f"PROBE INVALID: no order created ({result['place']})"
        return result
    order_id = order["v"]
    result["after_checkout"] = state(order_id)
    for job in ("process", "capture", "auto_capture"):
        result[f"job_{job}"] = o.batch(job)
    result["after_jobs"] = state(order_id)

    charges = result["after_jobs"]["charges"]
    first = next((c for c in charges if c["cycle"] == "1"), None)
    if not first:
        result["verdict"] = f"PROBE INVALID: no first charge ({result['after_checkout']})"
        return result
    pending = first["date_complete"].startswith("0000") and first["declined"] == "0"
    unchanged = result["after_checkout"]["charges"] == result["after_jobs"]["charges"]
    if pending and unchanged:
        head = "CONFIRMED: the 3DS charge stays pending (no completion, no decline) and no job changed it"
    elif pending:
        head = "PENDING, BUT A JOB CHANGED SOMETHING"
    else:
        head = "NOT AS READ: the first charge was completed or declined"
    result["verdict"] = (f"{head}. First charge {first}; subscriptions {result['after_jobs']['subscriptions']}; "
                         f"order {result['after_jobs']['order']}")
    return result
