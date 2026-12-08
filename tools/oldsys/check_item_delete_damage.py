"""Read-only check after par_cat_030 (run 2026-12-08 13:13): what deleting item 2 took with it.

items(item_id) is referenced with ON DELETE CASCADE by products_item, discounts_items, campaigns_items,
offers_items, items_swaps, items_tags, items_cost_history, routes_merchants_items, reward_profiles_items,
items_links and connection item maps (vrio_4140), and with ON DELETE SET NULL by offers_cycle.item_id
(docker/mysql/vrio_latest.sql 4170). par_cat_030 put back only the items row. This script changes nothing; it
lists what now refers to item 2, the offer steps with no item, and what the revision tables say used to refer to it.
Usage: check_item_delete_damage.py [item id, default 2]
Output: _diag/oldsys/check-item-delete-damage.json (item 2) or check-item-delete-damage-<id>.json
"""
import sys
import oldsys as o

ITEM = int(sys.argv[1]) if len(sys.argv) > 1 else 2
TABLES = ["products_item", "discounts_items", "campaigns_items", "offers_items", "items_swaps", "items_tags",
          "items_cost_history", "routes_merchants_items", "reward_profiles_items", "items_links"]


def safe(statement):
    try:
        return o.sql(statement)
    except RuntimeError as error:
        return [{"error": str(error).splitlines()[1] if "\n" in str(error) else str(error)}]


def main():
    result = {"item_row": o.one(f"SELECT item_id, item_name, item_sku FROM items WHERE item_id={ITEM}")}
    result["rows_now_referring_to_item"] = {t: safe(f"SELECT COUNT(*) AS n FROM {t} WHERE item_id={ITEM}") for t in TABLES}
    result["offer_steps_with_no_item"] = safe("SELECT offer_cycle_id, offer_id, offer_cycle_weight FROM offers_cycle "
                                              "WHERE item_id IS NULL ORDER BY offer_id, offer_cycle_weight")
    result["offer_steps_whose_last_revision_named_item"] = safe(
        "SELECT r.offer_cycle_id, r.item_id AS revision_item_id, c.item_id AS current_item_id FROM offers_cycle_revision r "
        "JOIN (SELECT offer_cycle_id, MAX(offer_cycle_revision_id) AS m FROM offers_cycle_revision GROUP BY offer_cycle_id) x "
        "ON x.m=r.offer_cycle_revision_id JOIN offers_cycle c ON c.offer_cycle_id=r.offer_cycle_id "
        f"WHERE r.item_id={ITEM}")
    result["revision_tables_naming_item"] = {
        t: safe(f"SELECT COUNT(*) AS n FROM {t} WHERE item_id={ITEM}")
        for t in ["items_swaps_revision", "items_cost_history_revision"]}
    result["item"] = ITEM
    result["seed_offer_steps_for_item"] = "compare with REPLACE INTO offers_cycle in playwright/setup/seeds/data.sql"
    path = o.write_result("check-item-delete-damage" + ("" if ITEM == 2 else f"-{ITEM}"), result)
    print(path)


if __name__ == "__main__":
    main()
