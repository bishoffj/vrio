"""PAR-PAY-051 / DEF-059: staff retry of a declined renewal, naming a merchant account.

Code reading (sale/doReprocess -> Sublyticsbilling::reprocess 4242-4360): for a subscription charge, the charge is
re-created by schedule_transaction, the named merchant is written straight onto it, and it is charged at once with
process(). The pre-charge checks of transaction_can_process are not run, so a switched-off merchant is used. A
success on a cancelled subscription reactivates it.
Setup (restored): offer 20 with no dunning profile, so a declined renewal cancels the subscription; for (b) a
second merchant X is switched off for the run.
Expected from code:
  (a) control: retry naming the charge's own merchant M   approved on M, subscription reactivated
  (b) retry naming merchant X while X is switched off     approved on X (DEF-059: no check)
"""
import oldsys as o

OFFER, ITEM = "20", "1"


def latest_charge(order_offer_id):
    return o.one("SELECT transaction_id, merchant_id, transaction_declined AS declined, date_complete FROM transactions "
                 f"WHERE order_offer_id={int(order_offer_id)} AND transaction_cycle=2 AND transaction_type_id=1 "
                 "ORDER BY transaction_id DESC LIMIT 1")


def drive(merchant_id):
    order = o.place_order(OFFER, ITEM)
    order_offer_id = order["order_offer_id"]
    good = o.order_card(order_offer_id)
    bad = o.add_card(o.subscription(order_offer_id)["customer_id"], o.DECLINE_CARD)
    o.set_order_card(order_offer_id, bad)
    o.make_due(order["next_charge"])
    o.batch("process")
    declined = latest_charge(order_offer_id)
    record = {"declined_charge": declined, "status_after_decline": o.subscription(order_offer_id)}
    o.set_order_card(order_offer_id, good)
    status, response = o.api("sale/doReprocess", {"sale_id": declined["transaction_id"], "merchant_id": merchant_id})
    record["reprocess"] = {"status": status, "response": str(response)[:300]}
    record["retry"] = latest_charge(order_offer_id)
    record["status_after_retry"] = o.subscription(order_offer_id)
    return record


def run():
    result = {"scenario": "PAR-PAY-051", "defect": "DEF-059"}
    original_dunning = o.one(f"SELECT IFNULL(dunning_id,'NULL') AS v FROM offers WHERE offer_id={OFFER}")["v"]
    merchants = o.card_merchants()
    if len(merchants) < 2:
        result["verdict"] = f"PROBE INVALID: needs two active merchants taking card type 2 (found {merchants})"
        return result
    switched_off = None
    try:
        o.sql(f"UPDATE offers SET dunning_id=NULL WHERE offer_id={OFFER}")
        probe = o.place_order(OFFER, ITEM)
        own = o.charge_merchant(probe["order_offer_id"])["merchant_id"]
        other = next(m for m in merchants if m != own)
        result["merchants"] = {"M": own, "X": other}
        result["a_control"] = drive(own)
        o.sql(f"UPDATE merchants SET merchant_active=0 WHERE merchant_id={int(other)}")
        switched_off = other
        result["b_switched_off"] = drive(other)
    finally:
        if switched_off:
            o.sql(f"UPDATE merchants SET merchant_active=1 WHERE merchant_id={int(switched_off)}")
        o.sql(f"UPDATE offers SET dunning_id={original_dunning} WHERE offer_id={OFFER}")

    a, b = result["a_control"], result["b_switched_off"]
    problems = []
    if a["status_after_decline"]["status_type_id"] != "2":
        problems.append(f"control: subscription not cancelled after the decline ({a['status_after_decline']})")
    if not a["retry"] or a["retry"]["declined"] != "0" or a["retry"]["transaction_id"] == a["declined_charge"]["transaction_id"]:
        problems.append(f"control: staff retry not approved ({a['reprocess']})")
    if problems:
        result["verdict"] = "PROBE INVALID: " + "; ".join(problems)
        return result
    findings = [f"(a) control approved on M; subscription status after retry {a['status_after_retry']['status_type_id']} "
                f"({'reactivated' if a['status_after_retry']['status_type_id'] != '2' else 'still cancelled'})"]
    retry = b["retry"]
    if retry and retry["merchant_id"] == result["merchants"]["X"] and retry["declined"] == "0":
        findings.append("(b) DEF-059 CONFIRMED: the retry was charged and approved on the switched-off merchant")
    else:
        findings.append(f"(b) NOT AS READ: {b['reprocess']}; retry {retry}")
    result["verdict"] = " / ".join(findings)
    return result
