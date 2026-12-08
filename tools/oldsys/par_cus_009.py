"""PAR-CUS-009: test cards and the rule bypass, for a saved card.

Code reading (Sublyticsbilling::test_card_bypass_rules 12094-12114): with a card number posted, the bypass comes
from the test card row with that exact number. With only a saved card posted, the bypass is read only when the
saved card is itself flagged test (card_test, set at save time by an exact match, 1787); then the first active test
card row with the same first six and last four digits decides, whatever its middle digits. So a real card cannot
bypass (the row's worry), but which row decides depends on row order, not on the card.
The rule exercised is "one per card" (valid_one_per_card 6153, order_offer_card_exists): earlier runs already
ordered offer 20 with the offline approve card, so every new order of offer 20 with it is refused unless bypassed.
Setup (restored): offer 20 one per card on, one per customer off; existing test card rows sharing the approve card's
first six and last four are switched off for the run; rows the run adds are deleted.
Run 1 (13:13) stopped on adding the exact-number row: test_cards.test_card_number is unique and the seed already
holds the approve card, so that row is reused (switched on with bypass off) and put back. Row order cannot be set
with that row seeded first, so (c) compares the two paths on the same two rows instead.
Expected from code (each a new order of offer 20; the rule is "one per card"):
  (a) control: no matching active test card row, saved card            refused, card already used
  (b) one row, same first six and last four, other middle digits, bypass on, saved card   accepted
  (c) that row plus the exact-number row with bypass off:
      saved card (first matching row decides)                          recorded: which row decided
      the card number posted (the exact row decides)                   refused
"""
import oldsys as o

OFFER, ITEM = "20", "1"
CARD = o.APPROVE_CARD
LOOKALIKE = CARD[:6] + "000000" + CARD[-4:]


def add_test_card(number, bypass, note):
    o.sql("INSERT INTO test_cards (test_card_number, test_card_bypass_rules, test_card_active, test_card_notes, "
          f"date_created, created_by, modified_by) VALUES ({number}, {int(bypass)}, 1, '{note}', NOW(), 1, 1)")
    return o.one("SELECT MAX(test_card_id) AS v FROM test_cards")["v"]


def attempt(customer_id, email, customer_card_id):
    extra = {"customer_id": customer_id, "customer_card_id": customer_card_id, "card_number": "", "card_cvv": "",
             "card_exp_month": "", "card_exp_year": "", "card_type_id": ""}
    try:
        order = o.place_order(OFFER, ITEM, email=email, extra=extra)
        return {"accepted": True, "order_offer_id": order["order_offer_id"]}
    except RuntimeError as error:
        return {"accepted": False, "error": str(error)[:400]}


def run():
    result = {"scenario": "PAR-CUS-009", "lookalike": f"{CARD[:6]}...{CARD[-4:]} (middle digits zero)"}
    offer = o.one(f"SELECT offer_one_per_card AS card, offer_one_per_customer AS customer FROM offers WHERE offer_id={OFFER}")
    rows = o.sql("SELECT test_card_id, test_card_number, test_card_active AS active, test_card_bypass_rules AS bypass "
                 f"FROM test_cards WHERE LEFT(test_card_number,6)='{CARD[:6]}' AND RIGHT(test_card_number,4)='{CARD[-4:]}'")
    result["matching_rows_before"] = rows
    exact = next((r for r in rows if r["test_card_number"] == CARD), None)
    added = []

    first = o.place_order(OFFER, ITEM)
    customer_id = o.subscription(first["order_offer_id"])["customer_id"]
    email = o.one(f"SELECT email FROM customers WHERE customer_id={int(customer_id)}")["email"]
    saved = o.order_card(first["order_offer_id"])
    result["saved_card"] = o.one("SELECT customer_card_id, card_test, customer_card_key FROM customers_card "
                                 f"WHERE customer_card_id={int(saved)}")
    if result["saved_card"]["card_test"] != "1":
        result["verdict"] = f"PROBE INVALID: the saved approve card is not flagged test ({result['saved_card']})"
        return result
    try:
        for row in rows:
            o.sql(f"UPDATE test_cards SET test_card_active=0 WHERE test_card_id={int(row['test_card_id'])}")
        o.sql(f"UPDATE offers SET offer_one_per_card=1, offer_one_per_customer=0 WHERE offer_id={OFFER}")

        result["a_control"] = attempt(customer_id, email, saved)

        lookalike = add_test_card(LOOKALIKE, 1, "parity CUS-009 lookalike")
        added.append(lookalike)
        result["b_lookalike_bypass_on"] = attempt(customer_id, email, saved)

        if exact:
            o.sql(f"UPDATE test_cards SET test_card_active=1, test_card_bypass_rules=0 WHERE test_card_id={int(exact['test_card_id'])}")
        else:
            added.append(add_test_card(CARD, 0, "parity CUS-009 exact"))
        result["c_rows"] = o.sql("SELECT test_card_id, test_card_number, test_card_bypass_rules AS bypass FROM test_cards "
                                 f"WHERE test_card_active=1 AND LEFT(test_card_number,6)='{CARD[:6]}' "
                                 f"AND RIGHT(test_card_number,4)='{CARD[-4:]}'")
        result["c_saved_card"] = attempt(customer_id, email, saved)
        try:
            order = o.place_order(OFFER, ITEM, email=email)
            result["c_card_number"] = {"accepted": True, "order_offer_id": order["order_offer_id"]}
        except RuntimeError as error:
            result["c_card_number"] = {"accepted": False, "error": str(error)[:400]}
    finally:
        for row_id in added:
            o.sql(f"DELETE FROM test_cards WHERE test_card_id={int(row_id)}")
        for row in rows:
            o.sql(f"UPDATE test_cards SET test_card_active={int(row['active'])}, test_card_bypass_rules={int(row['bypass'])} "
                  f"WHERE test_card_id={int(row['test_card_id'])}")
        o.sql(f"UPDATE offers SET offer_one_per_card={offer['card']}, offer_one_per_customer={offer['customer']} "
              f"WHERE offer_id={OFFER}")

    a = result["a_control"]
    if a["accepted"] or "already used" not in a.get("error", ""):
        result["verdict"] = f"PROBE INVALID: control was not refused as card already used ({a})"
        return result
    b = result["b_lookalike_bypass_on"]
    if not b["accepted"] and "already used" not in b.get("error", ""):
        result["verdict"] = f"PROBE INVALID: saved-card order failed for another reason ({b})"
        return result
    findings = ["(a) control refused: card already used"]
    findings.append("(b) AS READ: a row matching only first six and last four bypasses the rule for the saved card"
                    if b["accepted"] else "(b) NOT AS READ: the lookalike row did not bypass")
    c_saved, c_number = result["c_saved_card"], result["c_card_number"]
    if c_saved["accepted"] and not c_number["accepted"]:
        findings.append("(c) CONFIRMED: with the exact row (bypass off) and the lookalike (bypass on) both active, the saved "
                        "card was accepted and the same card posted by number was refused: the two paths read different rows")
    else:
        findings.append(f"(c) NOT AS READ: saved card accepted={c_saved['accepted']}, card number accepted={c_number['accepted']} "
                        "(rows in c_rows)")
    result["verdict"] = " / ".join(findings)
    return result
