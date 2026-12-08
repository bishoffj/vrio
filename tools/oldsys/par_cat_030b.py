"""PAR-CAT-030 / DEF-076, shipment side: what a waiting renewal of a deleted SHIPPABLE item ships.

The first run (par_cat_030, 2026-12-08 13:13) deleted item 2, which is not shippable, so no shipment was seen.
Code reading: the renewal charge keeps its item_id; shipment creation reads the item through a join, so with the
items row gone the shipment may be skipped, made with no item details, or made with the dangling item_id.
Setup: offer 20 step 2 (offers_cycle 25) is pointed at item 1 (shippable) so the renewal ships; item 1 is then
deleted through item/doDelete. DESTRUCTIVE: the delete cascades (see par_cat_030). The script puts back the items
row and step 25's item, but the cascaded rows come back only by re-applying the QA seed afterwards
(docker/web-startup.sh 444-470; playwright/setup/seeds/data.sql holds every affected row). Runs only with
PARITY_ALLOW_ITEM_DELETE=1.
Expected from code:
  (a) control: renewal of item 1 before the delete     charged; one shipment line, item 1, QA Shippable
  (b) renewal after item 1 is deleted                   charged; recorded: shipment made or not, and what its line holds
"""
import os
import oldsys as o

OFFER, ITEM, STEP = "20", "1", "25"
COPY = "parity_cat_030b_item"


def renewal(order_offer_id):
    charge = o.one("SELECT transaction_id, item_id, transaction_total AS total, transaction_declined AS declined "
                   f"FROM transactions WHERE order_offer_id={int(order_offer_id)} AND transaction_cycle=2 "
                   "AND transaction_type_id=1 ORDER BY transaction_id DESC LIMIT 1")
    if not charge:
        return {"charge": None, "shipments": []}
    shipments = o.sql("SELECT s.shipment_id, s.shipment_status_id, s.date_scheduled, si.item_id, si.quantity, "
                      "si.shipment_item_id, i.item_name, i.item_sku FROM shipments s "
                      "LEFT JOIN shipments_items si ON si.shipment_id=s.shipment_id "
                      "LEFT JOIN items i ON i.item_id=si.item_id "
                      f"WHERE s.transaction_charge_id={int(charge['transaction_id'])} ORDER BY s.shipment_id")
    return {"charge": charge, "shipments": shipments}


def run():
    result = {"scenario": "PAR-CAT-030", "defect": "DEF-076", "part": "shippable item"}
    if os.environ.get("PARITY_ALLOW_ITEM_DELETE") != "1":
        result["verdict"] = "NOT RUN: destructive (cascades); set PARITY_ALLOW_ITEM_DELETE=1 and re-apply the QA seed after"
        return result
    if o.sql(f"SHOW TABLES LIKE '{COPY}'"):
        result["verdict"] = f"PROBE INVALID: {COPY} exists from an earlier run; restore item {ITEM} from it first"
        return result
    step_item = o.one(f"SELECT IFNULL(item_id,'NULL') AS v FROM offers_cycle WHERE offer_cycle_id={STEP}")["v"]
    result["step_item_before"] = step_item
    deleted = False
    try:
        o.sql(f"UPDATE offers_cycle SET item_id={ITEM} WHERE offer_cycle_id={STEP}")
        control = o.place_order(OFFER, ITEM)
        test = o.place_order(OFFER, ITEM)
        o.make_due(control["next_charge"])
        o.batch("process")
        result["a_control"] = renewal(control["order_offer_id"])

        o.sql(f"CREATE TABLE {COPY} AS SELECT * FROM items WHERE item_id={ITEM}")
        o.sql(f"UPDATE items SET item_image=NULL WHERE item_id={ITEM}")
        status, response = o.api("item/doDelete", {"id": ITEM})
        deleted = o.one(f"SELECT item_id FROM items WHERE item_id={ITEM}") is None
        result["delete"] = {"status": status, "response": str(response)[:200], "deleted": deleted,
                            "step_item_after_delete": o.one(f"SELECT IFNULL(item_id,'NULL') AS v FROM offers_cycle WHERE offer_cycle_id={STEP}")["v"]}
        o.make_due(test["next_charge"])
        o.batch("process")
        result["b_after_delete"] = renewal(test["order_offer_id"])
        result["b_subscription"] = o.subscription(test["order_offer_id"])
    finally:
        if o.sql(f"SHOW TABLES LIKE '{COPY}'"):
            if not o.one(f"SELECT item_id FROM items WHERE item_id={ITEM}"):
                o.sql(f"INSERT INTO items SELECT * FROM {COPY}")
            else:
                o.sql(f"UPDATE items i JOIN {COPY} c ON c.item_id=i.item_id SET i.item_image=c.item_image")
            if o.one(f"SELECT item_id FROM items WHERE item_id={ITEM}"):
                o.sql(f"DROP TABLE {COPY}")
        o.sql(f"UPDATE offers_cycle SET item_id={step_item} WHERE offer_cycle_id={STEP}")

    a = result["a_control"]
    if not a["charge"] or a["charge"]["declined"] != "0" or not any(s["item_id"] == ITEM for s in a["shipments"]):
        result["verdict"] = f"PROBE INVALID: control renewal not charged with a shipment of item {ITEM} ({a})"
        return result
    if not deleted:
        result["verdict"] = f"PROBE INVALID: item/doDelete did not remove item {ITEM} ({result['delete']})"
        return result
    b = result["b_after_delete"]
    if not b["charge"]:
        result["verdict"] = "DEF-076: no renewal charge after the delete"
        return result
    lines = [s for s in b["shipments"] if s["shipment_id"] not in (None, "NULL")]
    shown = "; ".join(f"shipment {s['shipment_id']} status {s['shipment_status_id']}: item {s['item_id']} "
                      f"name {s['item_name']} sku {s['item_sku']}" for s in lines) or "no shipment"
    result["verdict"] = (f"DEF-076 shippable: renewal after deleting item {ITEM} declined={b['charge']['declined']} "
                         f"total {b['charge']['total']} (control {a['charge']['total']}); {shown}")
    return result
