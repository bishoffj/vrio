"""Pricing leftovers H1 (signup side): P1xP4, P3xP4, P11 (recorded), D6xP10, D7xS1, S2xT5, S3xT5, L1xP8.

Code reading:
- Offer_m::update_offer_cycle_price 393-407: with a variation chosen and no step-variation price, a step price
  of 0 falls to the variation's price, and when that is falsy, to the item's price. The variation price is
  DECIMAL(10,2) and nullable: NULL is falsy (falls to the item, 15.00), a stored 0.00 comes back as "0.00",
  which PHP treats as set (bills 0.00).
- Override of the initial item (Sublyticsbilling 2626, 2698-2702; update_offer_cycle_price 409): sets the
  charge's item; the price path is not read closely, so h2 is recorded, not predicted.
- Flat code, offer-level: discount x quantity (format_discounts 7578), on every charge when recurring.
- Offer-level shipping code: flat x quantity, capped at the step's own shipping (format_discount_shipping 7637).
- Tax with company setting 6: shipping added to the taxed amount (calculate_tax 12354), whatever its source.
- Staff price edit (controllers/Transaction.php editTransaction 2032): the posted price is compared with the
  per-unit floor, not floor x quantity; a lower price is replaced by the per-unit floor (DEF-023).

Setup (restored): see each case; tax profile FL 10% and company setting 6 on for h5 and h6 only.
"""
import oldsys as o

OFFER, CAMPAIGN = "20", "1"
STEP_ONE, STEP_TWO = 24, 25
RED_SMALL = [{"item_option_id": "1", "item_option_value_id": "1"},
             {"item_option_id": "2", "item_option_value_id": "4"}]
FREE_PROFILE, TIER_PROFILE = "15", "3"
TAX_NAME = "Parity H1 tax"


def rows(order_offer_id):
    return o.sql("SELECT transaction_id, transaction_cycle AS cycle, item_id, transaction_price AS price, "
                 "transaction_discount_total AS discount, discount_cycle_total AS code, transaction_shipping AS shipping, "
                 "transaction_tax AS tax, transaction_total AS total, date_complete FROM transactions "
                 f"WHERE order_offer_id={int(order_offer_id)} AND transaction_type_id=1 "
                 "AND date_cancelled='0000-00-00 00:00:00' ORDER BY transaction_id")


def pick(all_rows, cycle):
    found = [r for r in all_rows if r["cycle"] == str(cycle)]
    return found[-1] if found else None


def place(item="1", quantity=1, offer_extra=None, profile=FREE_PROFILE, renew=True):
    order = o.place_order(OFFER, item, quantity=str(quantity), offer_extra=offer_extra, shipping_profile_id=profile)
    order_offer_id = order["order_offer_id"]
    record = {"order_offer_id": order_offer_id, "next_charge": order["next_charge"]}
    if renew:
        o.make_due(order["next_charge"])
        o.batch("process")
    all_rows = rows(order_offer_id)
    record.update({"charge_one": pick(all_rows, 1), "charge_two": pick(all_rows, 2)})
    return record


def run():
    result = {"scenario": "pricing leftovers H1"}
    original = {
        "steps": o.sql("SELECT offer_cycle_id, offer_cycle_price AS price, offer_cycle_shipping_price AS shipping, "
                       "IFNULL(item_id,'NULL') AS item, offer_cycle_price_minimum AS floor "
                       f"FROM offers_cycle WHERE offer_cycle_id IN ({STEP_ONE},{STEP_TWO})"),
        "variation_one_price": o.one("SELECT IFNULL(items_option_variation_price,'NULL') AS v FROM items_options_variations "
                                     "WHERE items_option_variation_id=1")["v"],
        "campaign_tax_profile": o.one(f"SELECT IFNULL(tax_profile_id,'NULL') AS v FROM campaigns WHERE campaign_id={CAMPAIGN}")["v"],
        "company_setting_6": o.one("SELECT company_setting_6 AS v FROM company WHERE company_id=1")["v"],
        "tiers": o.sql(f"SELECT * FROM shipping_profiles_config WHERE shipping_profile_id={TIER_PROFILE}"),
        "campaign_flag": o.one(f"SELECT campaign_shipping_profile_recurring AS v FROM campaigns WHERE campaign_id={CAMPAIGN}")["v"],
    }
    result["original"] = original
    tax_profile_id = None

    def steps(price_one, price_two, shipping=0, item="1", floor=0):
        o.sql(f"UPDATE offers_cycle SET offer_cycle_price={price_one}, offer_cycle_shipping_price={shipping}, item_id={item}, "
              f"offer_cycle_price_minimum={floor} WHERE offer_cycle_id={STEP_ONE}")
        o.sql(f"UPDATE offers_cycle SET offer_cycle_price={price_two}, offer_cycle_shipping_price={shipping}, item_id={item}, "
              f"offer_cycle_price_minimum={floor} WHERE offer_cycle_id={STEP_TWO}")
    try:
        o.sql("UPDATE company SET company_setting_6=0 WHERE company_id=1")
        o.sql(f"UPDATE campaigns SET campaign_shipping_profile_recurring=0 WHERE campaign_id={CAMPAIGN}")

        steps("0.00", "0.00", item="6")
        o.sql("DELETE FROM offers_cycle_variations_price WHERE items_option_variation_id=1 "
              f"AND offer_cycle_id IN ({STEP_ONE},{STEP_TWO})")
        o.sql("UPDATE items_options_variations SET items_option_variation_price=NULL WHERE items_option_variation_id=1")
        result["h1a_zero_step_null_variation"] = place(item="6", offer_extra={"order_offer_item_options": RED_SMALL})
        o.sql("UPDATE items_options_variations SET items_option_variation_price=0.00 WHERE items_option_variation_id=1")
        result["h1b_zero_step_zero_variation"] = place(item="6", offer_extra={"order_offer_item_options": RED_SMALL})
        o.sql(f"UPDATE items_options_variations SET items_option_variation_price={original['variation_one_price']} "
              "WHERE items_option_variation_id=1")

        steps("20.00", "15.00")
        result["h2_override_initial_item_2"] = place(offer_extra={"override_initial_item_id": "2"})

        steps("20.00", "15.00")
        result["h3_flat_code_quantity_3"] = place(quantity=3, offer_extra={"discount_code": "QARECURRINGOFFERFLAT"})

        steps("20.00", "15.00", shipping="5.00")
        result["h4_offer_shipping_code_step_shipping"] = place(quantity=2, offer_extra={"discount_code": "10ShippingRecurringOffer"})

        o.sql("INSERT INTO tax_profiles (tax_profile_name, tax_profile_active, date_created, created_by, modified_by) "
              f"VALUES ('{TAX_NAME}', 1, NOW(), 1, 1)")
        tax_profile_id = o.one(f"SELECT MAX(tax_profile_id) AS i FROM tax_profiles WHERE tax_profile_name='{TAX_NAME}'")["i"]
        o.sql("INSERT INTO tax_profiles_record (tax_profile_id, country_code, state_code, date_created, created_by, "
              f"modified_by, tax_rate) VALUES ({tax_profile_id}, 'US', 'FL', NOW(), 1, 1, 10.00)")
        o.sql(f"UPDATE campaigns SET tax_profile_id={tax_profile_id} WHERE campaign_id={CAMPAIGN}")
        o.sql("UPDATE company SET company_setting_6=1 WHERE company_id=1")
        steps("40.00", "15.00")
        result["h5_tax_on_posted_shipping"] = place(offer_extra={"order_offer_shipping": "7.00"}, renew=False)
        o.sql(f"DELETE FROM shipping_profiles_config WHERE shipping_profile_id={TIER_PROFILE}")
        o.sql("INSERT INTO shipping_profiles_config (shipping_profile_id, shipping_profile_config_type_id, "
              "shipping_profile_config_min, shipping_profile_config_price, shipping_profile_config_active, "
              f"date_created, created_by, modified_by) VALUES ({TIER_PROFILE}, 1, 0, 10, 0, NOW(), 1, 1)")
        result["h6_tax_on_profile_shipping"] = place(profile=TIER_PROFILE, renew=False)
        o.sql(f"UPDATE campaigns SET tax_profile_id={original['campaign_tax_profile']} WHERE campaign_id={CAMPAIGN}")
        o.sql("UPDATE company SET company_setting_6=0 WHERE company_id=1")

        steps("20.00", "15.00", floor="12.00")
        for name, price in (("h7_staff_edit_30", "30.00"), ("h7_staff_edit_10", "10.00")):
            record = place(quantity=3, renew=False)
            status, response = o.api("transaction/doChangePrice", {
                "transaction_id": record["next_charge"], "transaction_price": price,
                "transaction_shipping": "0.00", "transaction_notes": "parity H1"})
            record["call"] = {"status": status, "response": str(response)[:300]}
            record["charge_two_after_edit"] = pick(rows(record["order_offer_id"]), 2)
            result[name] = record
    finally:
        for s in original["steps"]:
            o.sql(f"UPDATE offers_cycle SET offer_cycle_price={s['price']}, offer_cycle_shipping_price={s['shipping']}, "
                  f"item_id={s['item']}, offer_cycle_price_minimum={s['floor']} WHERE offer_cycle_id={s['offer_cycle_id']}")
        o.sql(f"UPDATE items_options_variations SET items_option_variation_price={original['variation_one_price']} "
              "WHERE items_option_variation_id=1")
        o.sql(f"UPDATE campaigns SET tax_profile_id={original['campaign_tax_profile']}, "
              f"campaign_shipping_profile_recurring={original['campaign_flag']} WHERE campaign_id={CAMPAIGN}")
        o.sql(f"UPDATE company SET company_setting_6={original['company_setting_6']} WHERE company_id=1")
        o.sql(f"DELETE FROM shipping_profiles_config WHERE shipping_profile_id={TIER_PROFILE}")
        for row in original["tiers"]:
            columns = ", ".join(f"`{c}`" for c in row)
            values = ", ".join("NULL" if v == "NULL" else "'" + v.replace("'", "''") + "'" for v in row.values())
            o.sql(f"INSERT INTO shipping_profiles_config ({columns}) VALUES ({values})")
        if tax_profile_id:
            o.sql(f"DELETE FROM tax_profiles_record WHERE tax_profile_id={tax_profile_id}")
            o.sql(f"DELETE FROM tax_profiles WHERE tax_profile_id={tax_profile_id}")

    expected = {
        ("h1a_zero_step_null_variation", "charge_one", "price"): 15.00,
        ("h1a_zero_step_null_variation", "charge_two", "price"): 15.00,
        ("h1b_zero_step_zero_variation", "charge_one", "price"): 0.00,
        ("h1b_zero_step_zero_variation", "charge_two", "price"): 0.00,
        ("h3_flat_code_quantity_3", "charge_one", "code"): 15.00,
        ("h3_flat_code_quantity_3", "charge_two", "code"): 15.00,
        ("h4_offer_shipping_code_step_shipping", "charge_one", "shipping"): 0.00,
        ("h5_tax_on_posted_shipping", "charge_one", "tax"): 4.70,
        ("h6_tax_on_profile_shipping", "charge_one", "tax"): 5.00,
        ("h7_staff_edit_30", "charge_two_after_edit", "price"): 30.00,
        ("h7_staff_edit_10", "charge_two_after_edit", "price"): 12.00,
    }
    differences = []
    for (case, key, column), want in expected.items():
        got = ((result.get(case) or {}).get(key) or {}).get(column)
        if got in (None, "NULL") or abs(float(got) - want) >= 0.005:
            differences.append(f"{case} {key} {column} {got} (read {want:.2f})")
    result["expected_from_code"] = {f"{c} {k} {col}": v for (c, k, col), v in expected.items()}
    result["differences_from_code_reading"] = differences
    override = result.get("h2_override_initial_item_2") or {}
    recorded = (f"h2 override item 2: charge 1 item {(override.get('charge_one') or {}).get('item_id')} price "
                f"{(override.get('charge_one') or {}).get('price')}, renewal item {(override.get('charge_two') or {}).get('item_id')} "
                f"price {(override.get('charge_two') or {}).get('price')}")
    head = "ALL AS READ" if not differences else "NOT AS READ: " + " | ".join(differences)
    summary = "; ".join(f"{c} {k} {col} {((result.get(c) or {}).get(k) or {}).get(col)}" for (c, k, col) in expected)
    result["verdict"] = f"{head}. {summary}. Recorded: {recorded}"
    return result
