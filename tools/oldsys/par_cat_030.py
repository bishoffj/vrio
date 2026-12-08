"""PAR-CAT-030 / DEF-076: deleting an item that a subscription's renewals use.

Code reading: item/doDelete (Item.php, API method) removes the item's image from storage, then deletes the items row
outright (Item_m::delete 203) with no check of offer steps, subscriptions, charges or shipments. Offer steps and
charges join items with LEFT JOIN (Offer_m 271, Transaction_m 86), so a renewal still runs. To confirm: what the
renewal charge and its shipment then carry.
Setup (restored): the item the renewal sells is found from a control renewal. Its row is copied to the table
parity_cat_030_item, its image column blanked (so the delete leaves the stored image alone), deleted through
item/doDelete, and put back from the copy (same item_id, image restored) at the end.
Expected from code:
  (a) control: renewal of offer 20 before the delete     approved; charge and shipment name item X
  (b) renewal of a second subscription after X is deleted  still approved; charge and shipment keep item_id X with
                                                           no item name or SKU behind it (DEF-076)
DESTRUCTIVE (found on the first run, 2026-12-08 13:13): items(item_id) is referenced with ON DELETE SET NULL by
offers_cycle and ON DELETE CASCADE by about ten tables, so the delete strips the item from offer steps, campaigns,
bundles and discounts, and putting the items row back restores none of it. The script runs only with
PARITY_ALLOW_ITEM_DELETE=1 set, on a local copy that is rebuilt afterwards.
"""
import os
import oldsys as o

OFFER, ITEM = "20", "1"
COPY = "parity_cat_030_item"


def renewal(order_offer_id):
    charge = o.one("SELECT transaction_id, item_id, transaction_total AS total, transaction_declined AS declined, "
                   "date_complete FROM transactions "
                   f"WHERE order_offer_id={int(order_offer_id)} AND transaction_cycle=2 AND transaction_type_id=1 "
                   "ORDER BY transaction_id DESC LIMIT 1")
    if not charge:
        return {"charge": None}
    lines = o.sql("SELECT si.shipment_id, si.item_id, si.quantity, i.item_name, i.item_sku FROM shipments_items si "
                  f"LEFT JOIN items i ON i.item_id=si.item_id WHERE si.transaction_id={int(charge['transaction_id'])}")
    named = o.one(f"SELECT item_name, item_sku FROM items WHERE item_id={int(charge['item_id'])}") if charge["item_id"] not in (None, "NULL") else None
    return {"charge": charge, "charge_item_row": named, "shipment_lines": lines}


def run():
    result = {"scenario": "PAR-CAT-030", "defect": "DEF-076"}
    if os.environ.get("PARITY_ALLOW_ITEM_DELETE") != "1":
        result["verdict"] = "NOT RUN: destructive (cascades); set PARITY_ALLOW_ITEM_DELETE=1 on a copy to be rebuilt"
        return result
    if o.sql(f"SHOW TABLES LIKE '{COPY}'"):
        result["verdict"] = f"PROBE INVALID: {COPY} exists from an earlier run; put the item back from it before re-running"
        return result

    control = o.place_order(OFFER, ITEM)
    test = o.place_order(OFFER, ITEM)
    o.make_due(control["next_charge"])
    o.batch("process")
    result["a_control"] = renewal(control["order_offer_id"])
    charge = result["a_control"]["charge"]
    if not charge or charge["declined"] != "0" or charge["item_id"] in (None, "NULL", "0"):
        result["verdict"] = f"PROBE INVALID: control renewal not approved with an item ({result['a_control']})"
        return result
    item_id = int(charge["item_id"])
    result["renewal_item"] = o.one(f"SELECT item_id, item_name, item_sku, item_image FROM items WHERE item_id={item_id}")

    deleted = False
    try:
        o.sql(f"CREATE TABLE {COPY} AS SELECT * FROM items WHERE item_id={item_id}")
        o.sql(f"UPDATE items SET item_image=NULL WHERE item_id={item_id}")
        status, response = o.api("item/doDelete", {"id": str(item_id)})
        result["delete"] = {"status": status, "response": str(response)[:300],
                            "row_left": o.one(f"SELECT item_id FROM items WHERE item_id={item_id}")}
        deleted = result["delete"]["row_left"] is None
        o.make_due(test["next_charge"])
        o.batch("process")
        result["b_after_delete"] = renewal(test["order_offer_id"])
        result["b_subscription"] = o.subscription(test["order_offer_id"])
    finally:
        if not o.one(f"SELECT item_id FROM items WHERE item_id={item_id}"):
            o.sql(f"INSERT INTO items SELECT * FROM {COPY}")
        else:
            o.sql(f"UPDATE items i JOIN {COPY} c ON c.item_id=i.item_id SET i.item_image=c.item_image")
        if o.one(f"SELECT item_id FROM items WHERE item_id={item_id}"):
            o.sql(f"DROP TABLE {COPY}")
        result["restored"] = o.one(f"SELECT item_id, item_name, item_sku, item_image FROM items WHERE item_id={item_id}")

    if not deleted:
        result["verdict"] = f"PROBE INVALID: item/doDelete did not remove the row ({result['delete']})"
        return result
    b = result["b_after_delete"]
    if not b["charge"]:
        result["verdict"] = "DEF-076 NOT AS READ: no renewal charge after the delete (renewals stopped)"
        return result
    lines = b["shipment_lines"]
    result["verdict"] = (
        f"DEF-076: renewal after deleting item {item_id} declined={b['charge']['declined']}, total {b['charge']['total']} "
        f"(control {charge['total']}); charge item_id {b['charge']['item_id']} with item row "
        f"{'missing' if b['charge_item_row'] is None else 'present'}; shipment lines {len(lines)} "
        f"({', '.join(str(l['item_id']) + ':' + str(l['item_name']) for l in lines) or 'none'})")
    if b["charge"]["declined"] == "0" and b["charge_item_row"] is None:
        result["verdict"] = "CONFIRMED " + result["verdict"]
    return result
