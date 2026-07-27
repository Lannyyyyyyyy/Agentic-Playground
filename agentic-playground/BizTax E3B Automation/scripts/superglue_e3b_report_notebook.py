# Databricks notebook source
# DBTITLE 1,E3B FS Customer Funnel — daily report refresh (Superglue)
# Rebuilds <REDACTED_INTERNAL_URL>
#
# What it does, end to end:
#   1. Fetches the report TEMPLATE + the 7 extraction SQL files from
#      <USER>/BizTax-Agent@master via the GHE API (private repo — needs token).
#      Single source of truth: edit SQL/template in BizTax-Agent, this job
#      picks the changes up on its next run, no notebook redeploy.
#   2. Runs q1..q7 on the cluster (spark.sql), assembles the anonymized
#      customer/appointment/call JSON exactly like scripts/refresh_e3b_report.py.
#   3. Splices the JSON between the E3B_DATA markers and publishes to
#      <USER>-agentic-playground (contents API, SHA-retry on 409).
#
# Token: Superglue Base Parameter `github_token` (delivered as lowercase env
# var) -> env GITHUB_TOKEN -> widget -> dbutils.secrets(scope="github").
# Classic GHE PAT with `repo` scope; must read BizTax-Agent + write
# <USER>-agentic-playground (both <USER> — one token covers both).

import base64
import json
import os
import re
import urllib.request
from datetime import datetime, timezone

from pyspark.sql import SparkSession

spark = SparkSession.builder.getOrCreate()
# CRITICAL: jobs clusters default to UTC; every DATE_FORMAT in the extraction
# SQL assumes PT rendering (parity with the interactive SQL Warehouse).
spark.conf.set("spark.sql.session.timeZone", "America/Los_Angeles")

GH_API = "<REDACTED_INTERNAL_URL>"
SRC_REPO = "<USER>/BizTax-Agent"           # template + SQL live here
DEST_REPO = "<USER>/<USER>-agentic-playground"
DEST_PATH = "reports/BizTax/e3b-fs-funnel/index.html"
TEMPLATE_PATH = "reports/e3b_fs_funnel/index.html"
SQL_PATHS = {n: f"scripts/sql/e3b_report_q{n}.sql" for n in range(1, 10)}
LAUNCH = "2026-06-26"
KIND_RANK = {"auth": 0, "lead-auth": 1, "contact": 2, "eng": 3}

# COMMAND ----------
# DBTITLE 1,Resolve GitHub token (Superglue Base Param -> env -> widget -> secrets)

def get_token():
    for env in ("github_token", "GITHUB_TOKEN"):
        if os.environ.get(env):
            return os.environ[env]
    try:
        import IPython
        dbu = IPython.get_ipython().user_ns.get("dbutils")
        if dbu:
            for fn in (lambda: dbu.widgets.get("github_token"),
                       lambda: dbu.widgets.get("GITHUB_TOKEN"),
                       lambda: dbu.secrets.get(scope="github", key="GITHUB_TOKEN")):
                try:
                    v = fn()
                    if v:
                        return v
                except Exception:
                    pass
    except Exception:
        pass
    raise RuntimeError("No GitHub token: set Superglue Base Parameter `github_token`")

TOKEN = get_token()

def gh(path, method="GET", body=None, raw=False):
    url = f"{GH_API}/{path}"
    headers = {"Authorization": f"token {TOKEN}",
               "Accept": "application/vnd.github.raw" if raw else "application/vnd.github+json"}
    data = json.dumps(body).encode() if body is not None else None
    req = urllib.request.Request(url, data=data, headers=headers, method=method)
    with urllib.request.urlopen(req) as r:
        out = r.read()
    return out if raw else json.loads(out or b"{}")

# COMMAND ----------
# DBTITLE 1,Fetch template + SQL from BizTax-Agent (single source of truth)

template = gh(f"repos/{SRC_REPO}/contents/{TEMPLATE_PATH}?ref=master", raw=True).decode()
sqls = {n: gh(f"repos/{SRC_REPO}/contents/{p}?ref=master", raw=True).decode()
        for n, p in SQL_PATHS.items()}
voc_summaries = {k: v for k, v in json.loads(
    gh(f"repos/{SRC_REPO}/contents/scripts/data/e3b_voc_summaries.json?ref=master", raw=True).decode()).items()
    if not k.startswith("_")}
expert_overrides = {k: v for k, v in json.loads(
    gh(f"repos/{SRC_REPO}/contents/scripts/data/e3b_expert_overrides.json?ref=master", raw=True).decode()).items()
    if not k.startswith("_")}
print(f"fetched template ({len(template)} bytes) + {len(sqls)} SQL files")

def run(n, _retry=True):
    # 2026-07-14: upstream OM "Convergence" maintenance dropped/recreated
    # custeng_commerce_orderprocess.orderv2 during our 9:00 AM window and the
    # run died on TABLE_OR_VIEW_NOT_FOUND. Wait out transient metastore blips
    # once before failing for real.
    try:
        rows = spark.sql(sqls[n]).collect()
    except Exception as ex:
        if _retry and "TABLE_OR_VIEW_NOT_FOUND" in str(ex):
            import time
            print(f"q{n}: table missing (upstream maintenance?) — retrying in 300s")
            time.sleep(300)
            return run(n, _retry=False)
        raise
    # normalize to the string-dict shape refresh_e3b_report.py gets from CSV
    return [{k: ("" if v is None else str(v)) for k, v in r.asDict().items()} for r in rows]

# COMMAND ----------
# DBTITLE 1,Build the report JSON (port of scripts/refresh_e3b_report.py::build)

def new_person(pid):
    return {"pid": pid, "auth": None, "aid": None, "paths": set(), "kind": "eng",
            "engs": [], "lead": None, "intro": None, "paid": None, "orders": 0,
            "entitled": 0, "realm": None, "elig": None, "elig_d": None,
            "expert": None, "expert_d": None, "act": None}

q1, q2, q3, q4, q5, q6, q7, q8 = (run(n) for n in range(1, 9))
# mid-rewrite guard: abort (job FAILS, published dash stays on yesterday's
# data) if the engagement universe shrank vs the live dash — CDC backfills
# rewrite the export in place and a partial read must never publish
import re as _re
try:
    _prev_html = gh(f"repos/{DEST_REPO}/contents/{DEST_PATH}", raw=True).decode()
    _m = _re.search(r'"q1_engs": (\d+)', _prev_html)
    _non_test_q1 = sum(1 for r in q1 if int(float(r["is_test"] or 0)) != 1)
    if _m and _non_test_q1 < int(_m.group(1)) - 2:
        raise RuntimeError(f"ABORT: q1 returned {_non_test_q1} non-test engagements vs "
                           f"{_m.group(1)} on the live dash — engagement export likely mid-rewrite")
except RuntimeError:
    raise
except Exception as _ex:
    print(f"shrink-guard skipped ({_ex})")
try:
    q9 = run(9)  # expert lifecycle profiles — cosmetic (type labels); never fatal
except Exception as ex:
    print(f"q9 failed ({ex}); expert type labels degrade to overrides/heuristic")
    q9 = []
elig_by_eng = {r["eng_id"]: r for r in q4}
voc_by_cc = {r["cc_id"]: r for r in q8}
profiles_by_corp = {r["corp_id"]: r["profiles"] for r in q9}
assign_by_eng = {r["eng_id"]: r for r in q5}
iv = lambda x: int(float(x)) if x not in (None, "") else 0

def attach_assignment(e):
    a = assign_by_eng.get(e["id"])
    if a:
        prof = profiles_by_corp.get(a["corp_id"])
        ov = expert_overrides.get(a["corp_id"])
        tp = (ov.split(" — ")[0] if ov
              else f"Virtual ({prof})" if prof
              else "Retail (in-store appt)" if e.get("appt") == "In-person"
              else None)
        e["exp"] = {"id": a["expert_id"], "corp": a["corp_id"], "role": a["role"],
                    "s": a["status"], "d": a["assign_date"], "tp": tp}

people, test_people, test_engs = {}, set(), 0
for r in q1:
    if iv(r["is_test"]) == 1:
        test_people.add(r["pid"]); test_engs += 1
        continue
    p = people.setdefault(r["pid"], new_person(r["pid"]))
    p["paths"].add(r["path"])
    if KIND_RANK[r["id_kind"]] < KIND_RANK[p["kind"]]:
        p["kind"] = r["id_kind"]
    if r["aid"]:
        p["aid"] = r["aid"]
    if r["auth_id"]:
        p["auth"] = r["auth_id"]
    e = {"id": r["eng_id"], "t": r["etype"], "s": r["estatus"], "p": r["path"],
         "sec": r["sec_path"], "appt": r["appt_type"] or None, "d": r["edate"],
         "bs": r["booking_status"] or None, "host": r["host_name"] or None}
    ev = elig_by_eng.get(r["eng_id"])
    if ev and ev["elig"]:
        e["elig"] = ev["elig"]; e["elig_d"] = ev["last_event_date"]
    attach_assignment(e)
    p["engs"].append(e)
    if r["etype"] == "Customer Lead":
        p["lead"] = min(p["lead"] or r["edate"], r["edate"])
    if r["etype"] == "Expert Intro":
        p["intro"] = min(p["intro"] or r["edate"], r["edate"])

by_aid = {p["aid"]: p for p in people.values() if p["aid"]}
for r in q2:
    if iv(r["is_test"]) == 1:
        continue
    p = by_aid.get(r["aid"])
    if p is None:
        p = people.setdefault("p" + r["aid"][1:], new_person("p" + r["aid"][1:]))
        p["aid"] = r["aid"]; p["paths"] = {"Unknown"}; p["kind"] = "auth"
        by_aid[r["aid"]] = p
    p["paid"] = r["paid_date"]; p["orders"] = iv(r["orders"])
    p["entitled"] = iv(r["entitled"]); p["auth"] = p["auth"] or r["auth_id"]
    p["realm"] = r["realm_id"]

for r in q3:
    p = by_aid.get(r["aid"])
    if p is None:
        continue
    e = next((e for e in p["engs"] if e["id"] == r["eng_id"]), None)
    if e is None:
        e = {"id": r["eng_id"], "t": r["etype"], "s": r["estatus"],
             "p": next(iter(p["paths"])), "sec": None, "appt": None,
             "d": r["edate"], "bs": r["booking_status"] or None,
             "host": r["host_name"] or None, "pp": 1}
        attach_assignment(e)
        p["engs"].append(e)
    else:
        e["pp"] = 1
    if r["etype"] != "Expert Intro":
        p["act"] = min(p["act"] or r["edate"], r["edate"])

out_people = []
for p in people.values():
    paths = p.pop("paths")
    p["path"] = "Both" if len(paths) > 1 else next(iter(paths))
    p["engs"].sort(key=lambda e: e["d"])
    assigns = sorted((e["exp"] | {"pp": bool(e.get("pp")), "host": e.get("host")}
                      for e in p["engs"] if e.get("exp")),
                     key=lambda a: a["d"])
    post = [a for a in assigns if p["paid"] and a["d"] >= p["paid"]]
    # prefer the customer-facing Expert-role assignment over TAX_LEAD
    # oversight; take the LATEST assignment in the pool
    pool = post or assigns
    pick = pool and (([a for a in pool if a["role"] != "TAX_LEAD"] or pool)[-1])
    if pick:
        # assignment records carry ids only — booking host is the name source
        name = pick.get("host") or next(
            (e["host"] for e in reversed(p["engs"]) if e.get("host")), None)
        p["expert"] = {"id": pick["id"], "corp": pick.get("corp"), "role": pick["role"],
                       "s": pick["s"], "d": pick["d"], "tp": pick.get("tp"),
                       "name": name, "pre": not post}
        p["expert_d"] = pick["d"]
    dates = [e["d"] for e in p["engs"]] + [d for d in (p["paid"], p["act"], p["expert_d"]) if d]
    p["first"] = min(dates) if dates else None
    out_people.append(p)
out_people.sort(key=lambda p: p["first"] or "9")

eng_to_pid = {e["id"]: p["pid"] for p in out_people for e in p["engs"]}
paid_by_pid = {p["pid"]: p["paid"] for p in out_people}
# net-2 (auth-linked) q7 rows ride non-E3B containers -> resolve by auth
auth_to_pid = {p["auth"]: p["pid"] for p in out_people if p.get("auth")}

def reason_class(actor, reason):
    # tech/test are content-derived; otherwise the logged-by actor class
    t = (reason or "").lower()
    if any(k in t for k in ("swap_assignment", "technical", "no sound", "webrtc", "system error")):
        return "tech"
    if "test" in t:
        return "test"
    return actor or None

def appt_outcome(r, call_dates):
    # best evidence first: appointment-funnel attendance > booking status >
    # CCT call evidence > unresolved past-due (see refresh_e3b_report.py)
    code = (r.get("fun_status") or "").strip()
    if r["status"] == "Cancelled" or code == "appt_deleted":
        return "Cancelled"
    if code in ("ori_agent_joined", "cur_agent_joined") or iv(r.get("fun_handled") or 0):
        return "Completed (attended)"
    if code == "customer_missed":
        return "Missed by customer"
    if code == "agent_missed_wo_backup" or iv(r.get("fun_agent_missed") or 0):
        return "Missed by expert"
    if r["status"] == "Completed":
        return "Completed (attended)"
    if not iv(r["past_due"]):
        return "Upcoming"
    if any(d >= r["appt_date"] for d in call_dates):
        return "Completed (call-verified)"
    return "Past-due — unresolved"

appts = []
for r in q6:
    pid = eng_to_pid.get(r["eng_id"])
    if pid is None:
        continue
    call_dates = [c["call_date"] for c in q7 if c["eng_id"] == r["eng_id"]]
    appts.append({"bid": r["booking_id"][-8:], "eng": r["eng_id"], "pid": pid,
                  "mode": "Virtual" if r["mode"] == "VIRTUAL" else "In-person",
                  "out": appt_outcome(r, call_dates), "fs": r["fun_status"] or None,
                  "s": r["status"], "d": r["appt_date"], "tm": r["appt_time"],
                  "bd": r["booked_date"], "past": iv(r["past_due"]),
                  "res": iv(r["rescheduled"]),
                  "cxa": r["cancel_actor"] or None, "cxr": r["cancel_reason"] or None,
                  "cxw": reason_class(r["cancel_actor"], r["cancel_reason"]),
                  "rsa": r["resched_actor"] or None, "rsr": r["resched_reason"] or None,
                  "rsw": reason_class(r["resched_actor"], r["resched_reason"]),
                  "prev": r["prev_start_dt"] or None,
                  "host": r["host_name"] or None, "city": r["location_city"] or None})

calls = []
for r in q7:
    # engagement link first (E3B universe); auth fallback for net-2 rows.
    # Test-excluded identities are absent from both maps -> dropped here.
    pid = eng_to_pid.get(r["eng_id"]) or auth_to_pid.get(r.get("auth_id") or "")
    if pid is None:
        continue
    paid = paid_by_pid.get(pid)
    post = 1 if paid and r["call_date"] >= paid else 0
    in_e3b = bool(iv(r.get("e3b_eng") or 0)) or r["eng_id"] in eng_to_pid
    on_line = bool(iv(r.get("on_e3b_line") or 0))
    ctype = ("Service call (post-paid)" if post
             else "E3B line (inbound)" if on_line and (r["direction"] or "") == "INBOUND"
             else "Lead outreach" if in_e3b and r["eng_type"] == "Customer Lead"
             else "Expert Intro" if in_e3b
             else "Other: " + (r["eng_type"] or "untracked contact"))
    if ctype.startswith("Other: "):
        # E3B customers' unrelated/pre-E3B support contacts: captured in SQL,
        # excluded from the report — only E3B-relevant conversations display
        continue
    v = voc_by_cc.get(r["cc_id"])
    vsum = voc_summaries.get(r["cc_id"])
    calls.append({"voc": vsum or ("(new call — transcript exists, summary pending agent refresh)" if v else None),
                  "vturns": iv(v["customer_turns"]) if v else 0,
                  "cc": r["cc_id"][-8:], "ask": r["ask"] or None,
                  "eng": r["eng_id"], "pid": pid, "ct": ctype,
                  "ch": r["channel"], "dir": r["direction"] or None, "q": r["queue"],
                  "agent": r["agent_name"] or None, "agent_corp": r["agent_corp"] or None,
                  "et": r["end_type"] or None, "d": r["call_date"],
                  "offered": iv(r["offered"]), "handled": iv(r["handled"]),
                  "missed": iv(r["agent_missed"]), "abandoned": iv(r["abandoned"]),
                  "hs": iv(r["handle_s"]), "tk": iv(r["talk_s"]),
                  "hd": iv(r["hold_s"]), "aw": iv(r["acw_s"]), "qs": iv(r["queue_s"])})

all_dates = [e["d"] for p in out_people for e in p["engs"]] + \
            [p[k] for p in out_people for k in ("paid", "act", "expert_d", "elig_d") if p[k]] + \
            [a["bd"] for a in appts] + [c["d"] for c in calls]
data = {
    "generated_utc": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
    "launch_date": LAUNCH,
    "data_through": max(all_dates) if all_dates else LAUNCH,
    "secs": sorted({e["sec"] for p in out_people for e in p["engs"] if e.get("sec")}),
    "people": out_people, "appts": appts, "calls": calls,
    "meta": {"people_total": len(out_people),
             "engs_total": sum(len(p["engs"]) for p in out_people),
             "appts_total": len(appts), "calls_total": len(calls),
             "q1_engs": _non_test_q1,
            "test_people_excluded": len(test_people), "test_engs_excluded": test_engs},
}
print(f"built: {data['meta']} through {data['data_through']}")

# COMMAND ----------
# DBTITLE 1,Splice + publish (SHA retry x3)

block = ('<!--E3B_DATA_START--><script id="e3b-data" type="application/json">'
         + json.dumps(data, separators=(",", ":")) + "</script><!--E3B_DATA_END-->")
html = re.sub(r"<!--E3B_DATA_START-->.*?<!--E3B_DATA_END-->", lambda _: block, template, count=1, flags=re.S)
assert block in html, "E3B_DATA markers missing from template"

content_b64 = base64.b64encode(html.encode()).decode()
published = False
for attempt in range(3):
    try:
        sha = gh(f"repos/{DEST_REPO}/contents/{DEST_PATH}").get("sha")
    except Exception:
        sha = None
    body = {"message": f"superglue refresh e3b-fs-funnel {datetime.now(timezone.utc):%Y-%m-%d %H:%MZ}",
            "content": content_b64}
    if sha:
        body["sha"] = sha
    try:
        gh(f"repos/{DEST_REPO}/contents/{DEST_PATH}", method="PUT", body=body)
        published = True
        break
    except urllib.error.HTTPError as e:
        if e.code != 409:
            raise
if not published:
    raise RuntimeError("publish failed after 3 SHA retries")
print("published: <REDACTED_INTERNAL_URL>")
