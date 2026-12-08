"""Drive the old system (Sublytics) running locally in Docker.

Read-only on the code; writes only to the local stack's database and API.
Uses the seeded legacy API user (id 2) and the offline test cards, which never
reach a gateway (each gateway library fakes the response for them).
"""
import json
import pathlib
import ssl
import subprocess
import urllib.request

BASE = "https://localhost/"
API_USER_ID = "2"
API_PASSWORD = "vriolegacyapi"
MYSQL_CONTAINER = "sublytics-mysql-crm2"
DIAG = pathlib.Path(__file__).resolve().parents[2] / "_diag" / "oldsys"

APPROVE_CARD = "4111222233334444"
DECLINE_CARD = "4111222233335555"

_CTX = ssl.create_default_context()
_CTX.check_hostname = False
_CTX.verify_mode = ssl.CERT_NONE


def _post(url, body):
    req = urllib.request.Request(url, data=json.dumps(body).encode(), method="POST",
                                 headers={"Content-Type": "application/json"})
    try:
        with urllib.request.urlopen(req, context=_CTX, timeout=180) as r:
            return r.status, r.read().decode()
    except urllib.error.HTTPError as e:
        return e.code, e.read().decode()


def api(path, body):
    """POST to the API with the legacy user's credentials; returns (status, parsed or raw)."""
    status, text = _post(BASE + "api/" + path, {"user_id": API_USER_ID, "user_password": API_PASSWORD, **body})
    try:
        return status, json.loads(text)
    except ValueError:
        return status, text


def batch(job):
    """Run one batch job the way cron does (development passes the internal check)."""
    status, text = _post(BASE + "batch/" + job, {})
    return status


def sql(statement):
    """Run SQL in the local MySQL container; returns a list of dicts (empty for writes)."""
    out = subprocess.run(
        ["docker", "exec", MYSQL_CONTAINER, "mysql", "-uroot", "-proot", "vrio_crm", "-B", "-e", statement],
        capture_output=True, text=True)
    if out.returncode != 0:
        raise RuntimeError(f"SQL failed: {out.stderr.strip()}\n{statement}")
    lines = [l for l in out.stdout.splitlines() if l]
    if not lines:
        return []
    head = lines[0].split("\t")
    return [dict(zip(head, l.split("\t"))) for l in lines[1:]]


def one(statement):
    rows = sql(statement)
    return rows[0] if rows else None


def place_order(offer_id, item_id, card=APPROVE_CARD, campaign_id="1", connection_id="1",
                shipping_profile_id="15", quantity="1", offer_extra=None, email=None, extra=None):
    """order/doAddProcess with the body Vrio's own suite uses (helpers/bodyData/order.js)."""
    import time
    body = {
        "connection_id": connection_id, "campaign_id": campaign_id,
        "offers": [{"offer_id": offer_id, "item_id": item_id, "order_offer_quantity": quantity, **(offer_extra or {})}],
        "email": email or f"parity+{int(time.time()*1000)}@vriostagingtestorder.com", "phone": "1234567890",
        "bill_fname": "John", "bill_lname": "Malone", "bill_organization": "ORG", "bill_country": "US",
        "bill_address1": "Address 1", "bill_city": "Denver", "bill_state": "FL", "bill_zipcode": "80014",
        "shipping_same": True, "shipping_profile_id": shipping_profile_id,
        "payment_method_id": "1", "currency_id": "1", "card_type_id": "2", "card_number": card,
        "card_cvv": "999", "card_exp_month": "12", "card_exp_year": "2029",
        **(extra or {}),
    }
    status, resp = api("order/doAddProcess", body)
    try:
        oo = resp["data"]["transaction"]["order"]["order_offers"][0]
        return {"status": status, "order_offer_id": str(oo["id"]), "next_charge": str(oo["next_recurring_charge"])}
    except (TypeError, KeyError, IndexError):
        raise RuntimeError(f"order/doAddProcess failed ({status}): {str(resp)[:800]}")


def add_card(customer_id, card):
    status, resp = api("customer/doAddCard", {"customer_id": customer_id, "card_type_id": "2", "card_number": card,
                                              "card_cvv": "999", "card_exp_month": "12", "card_exp_year": "2029"})
    row = one(f"SELECT customer_card_id, card_last_4 FROM customers_card WHERE customer_id={int(customer_id)} "
              f"ORDER BY customer_card_id DESC LIMIT 1")
    if not row or row["card_last_4"] != card[-4:]:
        raise RuntimeError(f"customer/doAddCard did not store the card ({status}): {str(resp)[:800]}")
    return row["customer_card_id"]


def charges(order_offer_id):
    return sql(
        "SELECT transaction_id, transaction_cycle AS cycle, transaction_attempt AS attempt, transaction_type_id AS type, "
        "transaction_final AS final, transaction_declined AS declined, transaction_shipping AS shipping, transaction_total AS total, customer_card_id AS card, "
        "date_scheduled, date_complete, date_cancelled "
        f"FROM transactions WHERE order_offer_id={int(order_offer_id)} ORDER BY transaction_id")


def subscription(order_offer_id):
    return one("SELECT oo.order_offer_id, oo.status_type_id, st.status_type_name, o.customer_id "
               "FROM orders_offer oo JOIN orders o ON o.order_id=oo.order_id "
               "LEFT JOIN status_type st ON st.status_type_id=oo.status_type_id "
               f"WHERE oo.order_offer_id={int(order_offer_id)}")


def make_due(transaction_id):
    sql(f"UPDATE transactions SET date_scheduled = NOW() - INTERVAL 1 DAY WHERE transaction_id={int(transaction_id)}")


def write_result(name, result):
    DIAG.mkdir(parents=True, exist_ok=True)
    path = DIAG / f"{name}.json"
    path.write_text(json.dumps(result, indent=2, default=str))
    return path


def order_id_of(order_offer_id):
    return one(f"SELECT order_id FROM orders_offer WHERE order_offer_id={int(order_offer_id)}")["order_id"]


def set_order_card(order_offer_id, customer_card_id):
    """Renewals pay with the ORDER's card (Transaction_m::transaction_for_process 1982)."""
    sql(f"UPDATE orders SET customer_card_id={int(customer_card_id)} WHERE order_id={order_id_of(order_offer_id)}")


def order_card(order_offer_id):
    return one(f"SELECT customer_card_id FROM orders WHERE order_id={order_id_of(order_offer_id)}")["customer_card_id"]


SHIP_KEYS = ("shipment_id", "transaction_charge_id", "shipment_parent_id", "shipment_parent_type_id", "shipment_status_id",
             "date_scheduled", "date_scheduled_original", "date_cancel", "date_skip")


def shipments(order_offer_id):
    rows = sql(f"SELECT * FROM shipments WHERE order_id={order_id_of(order_offer_id)} ORDER BY shipment_id")
    return [{k: r.get(k) for k in SHIP_KEYS} for r in rows]


def card_merchants():
    """Active merchant accounts that take payment method 1 and card type 2 (what place_order sends)."""
    return [r["merchant_id"] for r in sql(
        "SELECT m.merchant_id FROM merchants m "
        "JOIN merchants_payment_methods p ON p.merchant_id=m.merchant_id AND p.payment_method_id=1 "
        "JOIN merchants_card_type c ON c.merchant_id=m.merchant_id AND c.card_type_id=2 "
        "WHERE m.merchant_active=1 GROUP BY m.merchant_id ORDER BY m.merchant_id")]


def charge_merchant(order_offer_id, cycle="1"):
    row = one(f"SELECT merchant_id, currency_id, transaction_declined AS declined FROM transactions "
              f"WHERE order_offer_id={int(order_offer_id)} AND transaction_cycle={int(cycle)} "
              f"AND transaction_type_id=1 ORDER BY transaction_id LIMIT 1")
    return row


def make_route(route_type_id, merchant_ids, currency_id=None, name="parity route"):
    """A throwaway route (type 1 round robin, 2 volume, 3 weight) with one active row per merchant."""
    currency = int(currency_id) if currency_id else "NULL"
    sql(f"INSERT INTO routes (route_name, route_type_id, route_active, date_created, created_by, modified_by, currency_id) "
        f"VALUES ('{name}', {int(route_type_id)}, 1, NOW(), 1, 1, {currency})")
    route_id = one("SELECT MAX(route_id) AS v FROM routes")["v"]
    for merchant_id in merchant_ids:
        sql(f"INSERT INTO routes_merchant (route_id, merchant_id, merchant_weight, route_merchant_active, date_created, "
            f"created_by, modified_by) VALUES ({int(route_id)}, {int(merchant_id)}, 50, 1, NOW(), 1, 1)")
    return route_id


def drop_route(route_id):
    sql(f"DELETE FROM routes_merchant WHERE route_id={int(route_id)}")
    sql(f"DELETE FROM routes WHERE route_id={int(route_id)}")
