"""PAR-TEN-002 / DEF-072: with "Always Store Discount" on, a discount code limited to another offer.

Code reading (Discount_m::discount_offer_by_code 592-623): when company_setting_1 is on, the lookup drops every
restriction (global flag, the code's offers and items, and the active-offer and active-item checks) and matches
the code alone, so a code limited to one offer is found for any offer. To confirm: that no later check refuses it.
Setup (restored): the local code QA10OFFONETIME made non-global and linked to offer X only (not offer 20); its
item links removed for the run; company setting 1 set per case.
Expected from code:
  (a) control: setting off, code linked to offer 20     applied on offer 20
  (b) setting off, code linked to offer X only          not applied on offer 20
  (c) setting on, code linked to offer X only           applied on offer 20 (DEF-072)
"""
import oldsys as o

OFFER, ITEM, CODE = "20", "1", "QA10OFFONETIME"


def code_discount(code_value):
    try:
        order = o.place_order(OFFER, ITEM, offer_extra={"discount_code": code_value})
    except RuntimeError as error:
        return {"refused": str(error)[:300]}
    row = o.one("SELECT discount_cycle_total AS code, transaction_discount_total AS discount, transaction_total AS total "
                f"FROM transactions WHERE order_offer_id={int(order['order_offer_id'])} AND transaction_cycle=1 "
                "AND transaction_type_id=1 ORDER BY transaction_id LIMIT 1")
    stored = o.one(f"SELECT IFNULL(discount_id,'NULL') AS discount_id, IFNULL(discount_apply,'NULL') AS discount_apply "
                   f"FROM orders_offer WHERE order_offer_id={int(order['order_offer_id'])}")
    return {"charge": row, "subscription": stored}


def applied(record):
    charge = record.get("charge")
    return bool(charge) and float(charge["code"] or 0) > 0


def run():
    result = {"scenario": "PAR-TEN-002", "defect": "DEF-072"}
    discount = o.one(f"SELECT discount_id, discount_global, discount_active FROM discounts WHERE discount_code='{CODE}' LIMIT 1")
    other = o.one(f"SELECT offer_id FROM offers WHERE offer_active=1 AND offer_id<>{OFFER} ORDER BY offer_id LIMIT 1")
    if not discount or not other:
        result["verdict"] = f"PROBE INVALID: needs the code {CODE} and a second active offer ({discount}, {other})"
        return result
    discount_id = discount["discount_id"]
    links = o.sql(f"SELECT discount_offer_id, offer_id, date_created, created_by, modified_by FROM discounts_offers WHERE discount_id={int(discount_id)}")
    item_links = o.sql(f"SELECT * FROM discounts_items WHERE discount_id={int(discount_id)}")
    setting = o.one("SELECT company_setting_1 AS v FROM company WHERE company_id=1")["v"]
    result["original"] = {"discount": discount, "links": links, "item_links": item_links, "setting": setting}

    def link_only(offer_id):
        o.sql(f"DELETE FROM discounts_offers WHERE discount_id={int(discount_id)}")
        o.sql(f"INSERT INTO discounts_offers (discount_id, offer_id, date_created, created_by, modified_by) "
              f"VALUES ({int(discount_id)}, {int(offer_id)}, NOW(), 1, 1)")

    try:
        o.sql(f"UPDATE discounts SET discount_global=0, discount_active=1 WHERE discount_id={int(discount_id)}")
        o.sql(f"DELETE FROM discounts_items WHERE discount_id={int(discount_id)}")
        o.sql("UPDATE company SET company_setting_1=0 WHERE company_id=1")
        link_only(OFFER)
        result["a_control"] = code_discount(CODE)
        link_only(other["offer_id"])
        result["b_other_offer_setting_off"] = code_discount(CODE)
        o.sql("UPDATE company SET company_setting_1=1 WHERE company_id=1")
        result["c_other_offer_setting_on"] = code_discount(CODE)
    finally:
        o.sql(f"UPDATE company SET company_setting_1={int(setting)} WHERE company_id=1")
        o.sql(f"UPDATE discounts SET discount_global={int(discount['discount_global'])}, discount_active={int(discount['discount_active'])} "
              f"WHERE discount_id={int(discount_id)}")
        o.sql(f"DELETE FROM discounts_offers WHERE discount_id={int(discount_id)}")
        for link in links:
            o.sql(f"INSERT INTO discounts_offers (discount_offer_id, discount_id, offer_id, date_created, created_by, modified_by) "
                  f"VALUES ({int(link['discount_offer_id'])}, {int(discount_id)}, {int(link['offer_id'])}, '{link['date_created']}', "
                  f"{int(link['created_by'])}, {int(link['modified_by'])})")
        for row in item_links:
            columns = ", ".join(row.keys())
            values = ", ".join("NULL" if v == "NULL" else "'" + v.replace("'", "''") + "'" for v in row.values())
            o.sql(f"INSERT INTO discounts_items ({columns}) VALUES ({values})")

    a, b, c = result["a_control"], result["b_other_offer_setting_off"], result["c_other_offer_setting_on"]
    if not applied(a):
        result["verdict"] = f"PROBE INVALID: the control did not apply the code ({a})"
        return result
    findings = [f"(a) control: code applied on offer 20 ({a['charge']['code']})"]
    findings.append("(b) as read: a code limited to another offer is not applied with the setting off"
                    if not applied(b) else f"(b) NOT AS READ: applied anyway ({b})")
    findings.append(f"(c) DEF-072 CONFIRMED: with the setting on, the code limited to offer {other['offer_id']} was applied on offer 20 ({c['charge']['code']})"
                    if applied(c) else f"(c) NOT AS READ: not applied ({c})")
    result["verdict"] = " / ".join(findings)
    return result
