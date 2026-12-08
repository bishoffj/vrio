"""PAR-CAT-008: monthly linked items, and who reads them.

Code reading (corrects the matrix row, which says no billing or shipping code reads the link): the shipment item
list (shipment_item/index, an API method in Api.php 64, and its export, Batch.php 3651) selects the item name,
description, additional description and image as IF(linked_item.item_id, linked item, item) (Fields::shipment_item
60646-60698), and Shipment_item_search_m 169-172 joins the item linked to the shipment's item for the month and
year of the shipment's scheduled date. So the list and its export, and anything that reads them, show this
month's linked item in place of the item the customer bought. The shipment record itself keeps the bought item.
Setup (restored): one order of offer 20 / item 1; a link from item 1 to another active item dated in the month of
the order's shipment, then removed.
Expected from code:
  (a) control: shipment item list with no link        item 1's own name
  (b) the same list with this month's link             the linked item's name; shipments_items still holds item 1
"""
import json
import oldsys as o

OFFER, ITEM = "20", "1"


def item_list(shipment_id):
    status, text = o._post(o.BASE + f"api/shipment_item/index?shipment_id={int(shipment_id)}",
                           {"user_id": o.API_USER_ID, "user_password": o.API_PASSWORD})
    try:
        parsed = json.loads(text)
    except ValueError:
        parsed = text
    return {"status": status, "raw": str(parsed)[:6000]}


def run():
    result = {"scenario": "PAR-CAT-008"}
    own = o.one(f"SELECT item_id, item_name FROM items WHERE item_id={ITEM}")
    other = o.one(f"SELECT item_id, item_name FROM items WHERE item_active=1 AND item_id<>{ITEM} "
                  f"AND item_name<>'' AND LOCATE(item_name, '{own['item_name']}')=0 "
                  f"AND LOCATE('{own['item_name']}', item_name)=0 ORDER BY item_id LIMIT 1")
    if not other:
        result["verdict"] = "PROBE INVALID: needs a second active item with a different name"
        return result
    result["items"] = {"bought": own, "linked": other}
    order = o.place_order(OFFER, ITEM)
    ships = o.shipments(order["order_offer_id"])
    if not ships:
        result["verdict"] = "PROBE INVALID: the order made no shipment"
        return result
    shipment_id = ships[0]["shipment_id"]
    result["shipment"] = ships[0]
    result["a_control"] = item_list(shipment_id)

    link_id = None
    try:
        o.sql("INSERT INTO items_links (item_id, link_item_id, item_link_date, date_created, created_by, modified_by) "
              f"SELECT {ITEM}, '{other['item_id']}', DATE(date_scheduled), NOW(), 1, 1 FROM shipments "
              f"WHERE shipment_id={int(shipment_id)}")
        link_id = o.one("SELECT MAX(item_link_id) AS v FROM items_links")["v"]
        result["link"] = o.one(f"SELECT * FROM items_links WHERE item_link_id={int(link_id)}")
        result["b_linked"] = item_list(shipment_id)
        result["b_shipment_items_table"] = o.sql(
            f"SELECT shipment_item_id, item_id FROM shipments_items WHERE shipment_id={int(shipment_id)}")
    finally:
        if link_id:
            o.sql(f"DELETE FROM items_links WHERE item_link_id={int(link_id)}")

    a, b = result["a_control"]["raw"], result["b_linked"]["raw"]
    if own["item_name"] not in a or other["item_name"] in a:
        result["verdict"] = f"PROBE INVALID: control list does not show item {ITEM}'s name alone ({result['a_control']['status']})"
        return result
    stored = {r["item_id"] for r in result["b_shipment_items_table"]}
    if other["item_name"] in b:
        result["verdict"] = (f"ROW CORRECTED: the shipment item list shows this month's linked item "
                             f"'{other['item_name']}' for a shipment of item {ITEM}; the shipment row still holds {sorted(stored)}")
    else:
        result["verdict"] = "ROW AS WRITTEN: the shipment item list ignored the monthly link"
    return result
