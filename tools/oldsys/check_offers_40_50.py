"""Read-only: where offers 40 to 50 came from, and whether they look like they lost item 1 rows.

After par_cat_030b deleted item 1, cycles 60 to 70 (offers 40 to 50, not in the QA seed) were set back to item 1, but
their own offer items, campaign items and routing rows for item 1, if any, were cascade-deleted and are in no file.
This lists, per offer: who and when created it, its campaigns, the items it lists now (offers_items), and the
campaign items now present for those campaigns. An offer whose steps sell item 1 but that lists other items and not
item 1 probably lost a row. Output: _diag/oldsys/check-offers-40-50.json
"""
import oldsys as o

OFFERS = "40,41,42,43,44,45,46,47,48,49,50"


def main():
    result = {
        "offers": o.sql("SELECT offer_id, offer_name, created_by, date_created, offer_active FROM offers "
                        f"WHERE offer_id IN ({OFFERS}) ORDER BY offer_id"),
        "creators": o.sql("SELECT id, email FROM users WHERE id IN "
                          f"(SELECT DISTINCT created_by FROM offers WHERE offer_id IN ({OFFERS}))"),
        "steps": o.sql("SELECT offer_cycle_id, offer_id, offer_cycle_weight, item_id FROM offers_cycle "
                       f"WHERE offer_id IN ({OFFERS}) ORDER BY offer_id, offer_cycle_weight"),
        "offer_items_now": o.sql(f"SELECT offer_id, item_id FROM offers_items WHERE offer_id IN ({OFFERS}) ORDER BY offer_id"),
        "offer_campaigns": o.sql("SELECT co.campaign_id, co.offer_id FROM campaigns_offers co "
                                 f"WHERE co.offer_id IN ({OFFERS}) ORDER BY co.offer_id"),
        "offers_by_creation_day": o.sql("SELECT LEFT(date_created,10) AS day, COUNT(*) AS offers, MIN(offer_id) AS first, "
                                        "MAX(offer_id) AS last FROM offers GROUP BY LEFT(date_created,10) ORDER BY day"),
    }
    path = o.write_result("check-offers-40-50", result)
    print(path)


if __name__ == "__main__":
    main()
