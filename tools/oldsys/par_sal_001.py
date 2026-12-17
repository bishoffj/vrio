"""SAL-001: what a Sale shows for a declined renewal, through dunning, recovery and exhaustion.

Code reading (Sale_m 283): status In Dunning when the cycle's FIRST attempt declined and the LATEST attempt is
neither complete nor cancelled; Failed when the latest attempt declined; Paid otherwise once complete. The Sale's
id is the first attempt's transaction_id, so it should stay the same through retries. No field holds an amount owed.
Setup (restored): offer 20 uses dunning profile 1 (as PAR-PAY-008).
Expected from code:
  (a) control: renewal approves                         cycle 2 Sale, Paid
  (b) renewal declines, retry pending                   cycle 2 Sale, In Dunning, same sale_id as the first attempt
  (c) as (b), card replaced with an approving card, retry runs     Paid, same sale_id
  (d) as (b), every retry declines until dunning ends   Failed (or Cancelled); no field records what is still owed
"""
import oldsys as o
import sal_common as s

OFFER, ITEM, DUNNING = "20", "1", "1"
OWED_WORDS = ("balance", "owed", "due", "outstanding", "unpaid")


def renewal(card):
    order = o.place_order(OFFER, ITEM)
    sub = order["order_offer_id"]
    if card != o.APPROVE_CARD:
        o.set_order_card(sub, o.add_card(o.subscription(sub)["customer_id"], card))
    o.make_due(order["next_charge"])
    o.batch("process")
    return sub, o.order_id_of(sub)


def cycle_two(order_id):
    rows = s.sales(order_id)
    return rows if s.sales_failed(rows) else s.by_cycle(rows).get("2", [])


def first_attempt_id(order_id):
    row = o.one(f"SELECT MIN(transaction_id) AS v FROM transactions WHERE order_id={int(order_id)} AND transaction_cycle=2 "
                "AND transaction_charge=1 AND transaction_type_id IN (1,6)")
    return row["v"] if row else None


def run_retry(sub):
    pending = s.pending_charge(sub)
    if not pending:
        return False
    o.make_due(pending["transaction_id"])
    o.batch("process")
    return True


def run():
    result = {"scenario": "SAL-001"}
    original = o.one(f"SELECT IFNULL(dunning_id,'NULL') AS v FROM offers WHERE offer_id={OFFER}")["v"]
    result["original_dunning"] = original
    try:
        o.sql(f"UPDATE offers SET dunning_id={DUNNING} WHERE offer_id={OFFER}")

        sub, order_id = renewal(o.APPROVE_CARD)
        result["a_control"] = {"sub": sub, "sales": cycle_two(order_id)}

        sub, order_id = renewal(o.DECLINE_CARD)
        result["b_in_dunning"] = {"sub": sub, "first_attempt": first_attempt_id(order_id), "sales": cycle_two(order_id),
                                  "rows": s.charge_rows(order_id)}
        o.set_order_card(sub, o.add_card(o.subscription(sub)["customer_id"], o.APPROVE_CARD))
        result["c_recovered"] = {"retry_ran": run_retry(sub), "sales": cycle_two(order_id), "rows": s.charge_rows(order_id)}

        sub, order_id = renewal(o.DECLINE_CARD)
        result["d_first_attempt"] = first_attempt_id(order_id)
        retries = 0
        while retries < 8 and run_retry(sub):
            retries += 1
        result["d_exhausted"] = {"sub": sub, "retries_run": retries, "subscription": o.subscription(sub),
                                 "sales": cycle_two(order_id), "rows": s.charge_rows(order_id)}
    finally:
        o.sql(f"UPDATE offers SET dunning_id={original} WHERE offer_id={OFFER}")

    a = result["a_control"]["sales"]
    if s.sales_failed(a) or len(a) != 1 or a[0].get("status") != "Paid":
        result["verdict"] = f"PROBE INVALID: approved renewal did not list one Paid cycle 2 Sale ({a})"
        return result

    findings = ["(a) control: approved renewal lists one Paid Sale for cycle 2"]
    b = result["b_in_dunning"]
    bs = b["sales"]
    if isinstance(bs, list) and len(bs) == 1:
        same = str(bs[0].get("sale_id")) == str(b["first_attempt"])
        findings.append(f"(b) declined renewal: one Sale, status {bs[0].get('status')}, attempt {bs[0].get('current_attempt')}, "
                        f"sale_id {'is' if same else 'is NOT'} the first attempt")
    else:
        findings.append(f"(b) NOT AS READ: cycle 2 Sales {bs}")
    cs = result["c_recovered"]["sales"]
    if isinstance(cs, list) and len(cs) == 1:
        same = str(cs[0].get("sale_id")) == str(b["first_attempt"])
        findings.append(f"(c) after a new card and a retry: status {cs[0].get('status')}, sale_id "
                        f"{'unchanged' if same else 'CHANGED'}")
    else:
        findings.append(f"(c) NOT AS READ: cycle 2 Sales {cs}")
    d = result["d_exhausted"]
    ds = d["sales"]
    if isinstance(ds, list) and ds:
        keys = set(k for k in ds[0] if k != "other_keys") | set(ds[0].get("other_keys", []))
        owed = sorted(k for k in keys if any(w in k for w in OWED_WORDS))
        findings.append(f"(d) dunning ended after {d['retries_run']} retries, subscription {d['subscription']['status_type_name']}: "
                        f"Sale status {ds[0].get('status')}; fields naming an amount owed: {owed or 'none'}")
    else:
        findings.append(f"(d) NOT AS READ: cycle 2 Sales {ds}")
    result["verdict"] = " / ".join(findings)
    return result
