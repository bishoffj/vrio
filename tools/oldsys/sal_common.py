"""Shared helpers for the Sale scenarios (par_sal_*.py). Not a scenario itself (no par_ prefix).

What a Sale is in the old system (read from code, sublytics 0a3a5a6db):
  - No sales table. Sale_m::get_all_query_new builds each Sale from `transactions`.
  - The Sale's row and id: the first charge row of an order and cycle (transaction_charge = 1, transaction_attempt = 1,
    type 1 or 6), chosen by `initial` = MIN(transaction_id) over order_id and transaction_cycle only (line 160).
  - Its status: from `tran_u`, the latest charge row for the same order and cycle, which also matches order_offer_id
    (lines 166-172), through the CASE in Sale_m 283: In Dunning, Failed, Skipped, Cancelled, Pending, Scheduled,
    Authorized, Paid. There is no refunded or charged-back status and no balance.
  - Listed by the API at sale/index (Api.php 62), filtered by ?order_id= (Search::sale, field order_id).
"""
import json
import time

import oldsys as o

NO_DATE = "0000-00-00 00:00:00"
SALE_KEYS = ("sale_id", "order_offer_id", "transaction_type_id", "status", "cycle", "current_attempt", "price",
             "total", "refund_total", "chargeback_total", "gateway_response_code")


def sales(order_id):
    """The Sales the old system lists for one order (API sale/index), newest first."""
    # Search::sale reads the filter from the query string (input->get, Search.php 2352); the API's required-field
    # check reads the body (validate_search_fields, input->post, Search.php 7570). So order_id goes in both.
    status, text = o._post(o.BASE + f"api/sale/index?order_id={int(order_id)}",
                           {"user_id": o.API_USER_ID, "user_password": o.API_PASSWORD, "order_id": str(order_id)})
    try:
        parsed = json.loads(text)
    except ValueError:
        return {"error": f"HTTP {status}: {text[:300]}"}
    data = parsed.get("data", parsed) if isinstance(parsed, dict) else parsed
    rows = data.get("sales") if isinstance(data, dict) else None
    if rows is None:
        return {"error": f"HTTP {status}: no 'sales' in response: {str(parsed)[:300]}"}
    return [{**{k: r.get(k) for k in SALE_KEYS if k in r},
             "other_keys": sorted(k for k in r if k not in SALE_KEYS)} for r in rows]


def by_cycle(rows):
    if isinstance(rows, dict):
        return {}
    out = {}
    for r in rows:
        out.setdefault(str(r.get("cycle")), []).append(r)
    return out


def place_multi(offers, card=o.APPROVE_CARD):
    """order/doAddProcess with several offers in one order; returns order_id and each line's order_offer_id."""
    body = {
        "connection_id": "1", "campaign_id": "1",
        "offers": [{"offer_id": offer, "item_id": item, "order_offer_quantity": "1"} for offer, item in offers],
        "email": f"parity+sal{int(time.time()*1000)}@vriostagingtestorder.com", "phone": "1234567890",
        "bill_fname": "John", "bill_lname": "Malone", "bill_organization": "ORG", "bill_country": "US",
        "bill_address1": "Address 1", "bill_city": "Denver", "bill_state": "FL", "bill_zipcode": "80014",
        "shipping_same": True, "shipping_profile_id": "15",
        "payment_method_id": "1", "currency_id": "1", "card_type_id": "2", "card_number": card,
        "card_cvv": "999", "card_exp_month": "12", "card_exp_year": "2029",
    }
    status, resp = o.api("order/doAddProcess", body)
    try:
        lines = resp["data"]["transaction"]["order"]["order_offers"]
        first = str(lines[0]["id"])
    except (TypeError, KeyError, IndexError):
        raise RuntimeError(f"order/doAddProcess failed ({status}): {str(resp)[:800]}")
    order_id = o.order_id_of(first)
    subs = o.sql(f"SELECT order_offer_id, offer_id FROM orders_offer WHERE order_id={int(order_id)} ORDER BY order_offer_id")
    return {"order_id": order_id, "subscriptions": subs}


def charge_rows(order_id):
    """Every charge-level row of the order (what a Sale is built from)."""
    return o.sql("SELECT transaction_id, order_offer_id, transaction_cycle AS cycle, transaction_attempt AS attempt, "
                 "transaction_type_id AS type, transaction_charge AS charge, transaction_declined AS declined, "
                 "transaction_total AS total, date_scheduled, date_complete, date_cancelled "
                 f"FROM transactions WHERE order_id={int(order_id)} AND transaction_charge=1 ORDER BY transaction_id")


def pending_charge(order_offer_id):
    row = o.one("SELECT transaction_id, transaction_cycle AS cycle, transaction_attempt AS attempt FROM transactions "
                f"WHERE order_offer_id={int(order_offer_id)} AND transaction_type_id=1 AND transaction_charge=1 "
                f"AND date_complete='{NO_DATE}' AND date_cancelled='{NO_DATE}' ORDER BY transaction_id DESC LIMIT 1")
    return row


def sales_failed(rows):
    return isinstance(rows, dict) and "error" in rows
