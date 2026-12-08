"""PAR-REP-010 / security finding 3, on snapshot 0a3a5a6db only: whose data scope a report runs with.

Code reading: Report's constructor (24-34) and run() (238-248) take the user whose permissions scope the report
from the request: export_user_id when export is posted, user_id when graph_type_id or counter_id is posted, the
signed-in user otherwise. Permission::report_permissions (966) builds the restrictions from that user's rows
(users_campaigns and others) unless a "view as" group is in the session. report/data (API, 79-207) ends in run().
The legacy API signs in with user_id, so the counter path cannot be separated from sign-in here; the export path is
used. Vrio reports the finding fixed in newer code; that cannot be checked on this snapshot.
Setup (restored): user 2 (the legacy API user) is restricted to a campaign that has no orders, through
users_campaigns; its own rows, if any, are put back. The report is the first active report with a campaign filter
whose run returns rows unrestricted and none restricted (that pair is the control).
Expected from code:
  (a) control: user 2 unrestricted                         rows (U)
      control: user 2 restricted to the empty campaign      no rows
  (b) restricted, with export=1 and export_user_id of an unrestricted user   the same rows as U (finding 3)
"""
import json
import oldsys as o

USER = o.API_USER_ID


def report_data(report_id, filter_id, extra=None):
    status, response = o.api("report/data", {"report_id": str(report_id), "filter_by": json.dumps([int(filter_id)]),
                                             **(extra or {})})
    total, excerpt = None, str(response)[:400]
    if isinstance(response, dict):
        data = response.get("data", response)
        if isinstance(data, dict) and "total" in data:
            total = int(data["total"])
        elif "total" in response:
            total = int(response["total"])
    return {"status": status, "total": total, "excerpt": excerpt}


def run():
    result = {"scenario": "PAR-REP-010", "finding": 3, "snapshot": "0a3a5a6db"}
    own_rows = o.sql(f"SELECT campaign_id FROM users_campaigns WHERE user_id={USER}")
    empty = o.one("SELECT campaign_id FROM campaigns WHERE campaign_id NOT IN "
                  "(SELECT DISTINCT campaign_id FROM orders WHERE campaign_id IS NOT NULL) ORDER BY campaign_id LIMIT 1")
    other = o.one(f"SELECT id FROM users WHERE id<>{USER} AND active=1 AND id NOT IN (SELECT user_id FROM users_campaigns) "
                  "ORDER BY id LIMIT 1")
    if not empty or not other:
        result["verdict"] = f"PROBE INVALID: needs a campaign with no orders ({empty}) and another unrestricted user ({other})"
        return result
    result["restricted_to_campaign"] = empty["campaign_id"]
    result["export_user_id"] = other["id"]
    candidates = o.sql("SELECT rf.report_id, rf.filter_id FROM reports_filters rf JOIN filters f ON f.filter_id=rf.filter_id "
                       "JOIN reports r ON r.report_id=rf.report_id WHERE f.filter_group LIKE '%campaign_id%' "
                       "AND f.filter_group NOT LIKE '%ad_campaign%' AND r.report_active=1 ORDER BY rf.report_id LIMIT 15")
    tried = []
    try:
        o.sql(f"DELETE FROM users_campaigns WHERE user_id={USER}")
        chosen = None
        for candidate in candidates:
            o.sql(f"DELETE FROM users_campaigns WHERE user_id={USER}")
            unrestricted = report_data(candidate["report_id"], candidate["filter_id"])
            entry = {**candidate, "total": unrestricted["total"], "status": unrestricted["status"],
                     "excerpt": unrestricted["excerpt"][:150]}
            if unrestricted["total"]:
                o.sql("INSERT INTO users_campaigns (user_id, campaign_id, date_created, created_by, modified_by) "
                      f"VALUES ({USER}, {int(empty['campaign_id'])}, NOW(), 1, 1)")
                restricted = report_data(candidate["report_id"], candidate["filter_id"])
                entry["restricted_total"] = restricted["total"]
                if restricted["total"] == 0:
                    chosen, result["a_unrestricted"], result["a_restricted"] = candidate, unrestricted, restricted
                    tried.append(entry)
                    break
            tried.append(entry)
        result["reports_tried"] = tried
        if not chosen:
            result["verdict"] = ("PROBE INVALID: no campaign-filtered report returned rows unrestricted and none restricted "
                                 f"({len(tried)} tried; see reports_tried)")
            return result
        result["report"] = chosen
        result["b_export_user"] = report_data(chosen["report_id"], chosen["filter_id"],
                                              {"export": "1", "export_user_id": str(other["id"])})
    finally:
        o.sql(f"DELETE FROM users_campaigns WHERE user_id={USER}")
        for row in own_rows:
            o.sql("INSERT INTO users_campaigns (user_id, campaign_id, date_created, created_by, modified_by) "
                  f"VALUES ({USER}, {int(row['campaign_id'])}, NOW(), 1, 1)")

    u, r, b = result["a_unrestricted"], result["a_restricted"], result["b_export_user"]
    if r["total"] != 0:
        result["verdict"] = f"PROBE INVALID: the restriction did not empty the report ({r['status']}, total {r['total']})"
        return result
    if b["total"] == u["total"]:
        result["verdict"] = (f"FINDING 3 CONFIRMED on 0a3a5a6db: restricted user 2 got {b['total']} rows (unrestricted {u['total']}, "
                             f"restricted 0) by posting export=1&export_user_id={other['id']} to report/data")
    else:
        result["verdict"] = f"FINDING 3 NOT AS READ: export path returned {b['total']} rows ({b['excerpt'][:200]})"
    return result
