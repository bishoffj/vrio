"""PAR-OFF-071: which notice each subscription action sends.

Code reading: pause, unpause and cancel each queue the offer's notice for that action
(Sublyticsbilling.php). Uses the seeded offer 31 ("QA Expiring Warning Responders"), which has
notices configured; compares the queued responders_events with the offer's configured ids.
Not covered: the campaign/offer/step precedence for "shipped" (needs a fulfilment run).
"""
import oldsys as o

OFFER, ITEM = "31", "1"
ACTIONS = [("pause", "order_offer/doPause", "pause_responder_id"),
           ("unpause", "order_offer/doUnpause", "unpause_responder_id"),
           ("cancel", "order_offer/doCancel", "cancel_responder_id")]


def events(order_id):
    return o.sql(f"SELECT responder_event_id, responder_id, transaction_id FROM responders_events WHERE order_id={int(order_id)} "
                 "ORDER BY responder_event_id")


def run():
    result = {"scenario": "PAR-OFF-071", "actions": {}}
    cfg = o.one(f"SELECT pause_responder_id, unpause_responder_id, cancel_responder_id, offer_pause FROM offers WHERE offer_id={OFFER}")
    result["configured"] = cfg
    try:
        order = o.place_order(OFFER, ITEM)
    except RuntimeError as e:
        result["verdict"] = f"SETUP FAILED: could not sign up to offer {OFFER}: {str(e)[:200]}"
        return result
    oo = order["order_offer_id"]
    oid = o.order_id_of(oo)
    seen = {e["responder_event_id"] for e in events(oid)}
    result["at_signup"] = events(oid)
    for name, path, col in ACTIONS:
        body = {"order_offer_id": oo}
        if name == "cancel":
            body["cancel_type_id"] = "1"
        st, resp = o.api(path, body)
        new = [e for e in events(oid) if e["responder_event_id"] not in seen]
        seen |= {e["responder_event_id"] for e in new}
        result["actions"][name] = {"status": st, "response": str(resp)[:200], "expected_responder": cfg[col],
                                   "queued": [e["responder_id"] for e in new]}
    parts = []
    for name, a in result["actions"].items():
        ok = a["expected_responder"] in a["queued"]
        parts.append(f"{name}: HTTP {a['status']}, expected notice {a['expected_responder']}, queued {a['queued'] or 'none'} "
                     f"{'MATCH' if ok else 'DIFFERENT'}")
    result["verdict"] = "; ".join(parts)
    return result
