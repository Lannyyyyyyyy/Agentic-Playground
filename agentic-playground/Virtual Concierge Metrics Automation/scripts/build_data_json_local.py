#!/usr/bin/env python3
"""
Local regenerator for the VCM dashboard data.json — runs the 6 drilldown queries via
pydatalake (read-only, SSO) and assembles the same payload schema the Databricks notebook's
build_dashboard_payload() produces. Used to refresh the dashboard between Superglue runs
(e.g. right after a floor/window change) without waiting for the 8:30am cron.

Query strings + config constants are read straight from the notebook source using the AST
literal reader (no code execution) so the SQL can't drift from production. The payload-assembly
logic mirrors build_dashboard_payload() in the notebook — keep the two in sync if it changes.

Usage:
    python3 build_data_json_local.py            # writes ../../reports/.../data.json
    python3 build_data_json_local.py --stdout   # print payload to stdout, don't write
"""
import argparse, ast, datetime as dt, json, os, subprocess, sys

HERE     = os.path.dirname(os.path.abspath(__file__))
NB       = os.path.join(HERE, "virtual_concierge_metrics_notebook.py")
REPORTDIR = os.path.normpath(os.path.join(
    HERE, "..", "..", "reports", "Concierge", "virtual-concierge-metrics"))
OUT       = os.path.join(REPORTDIR, "data.json")
OUT_HTML  = os.path.join(REPORTDIR, "index.html")

# Names pulled verbatim from the notebook (constants + raw SQL strings), parsed as literals only.
WANT = {"SEASON_FLOOR", "CALENDAR_YTD_FLOOR", "Q1_COMPONENTS", "Q2_TRANSFER", "Q3_SAS",
        "Q3_SQS", "Q4_HANDOFF", "Q5_WINDOW_HANDLED", "Q6_PHONE_SETS", "DASH_METRICS",
        "DASH_PRESETS", "SAS_MARKERS", "SQS_MARKERS", "DASH_ITT", "COMP_FIELDS"}


def load_notebook_consts():
    """Read constant assignments from the notebook AST. Uses ast.literal_eval, which parses
    ONLY literals (str/num/list/dict/tuple) and cannot run code — safe for untrusted input."""
    parse_literal = ast.literal_eval
    tree = ast.parse(open(NB).read())
    ns = {}
    for node in tree.body:
        if isinstance(node, ast.Assign):
            for tgt in node.targets:
                if isinstance(tgt, ast.Name) and tgt.id in WANT:
                    ns[tgt.id] = parse_literal(node.value)
    missing = WANT - set(ns)
    if missing:
        sys.exit(f"Could not extract from notebook: {missing}")
    return ns


def floors(sql, season, cal_ytd):
    return sql.replace("{{SEASON_FLOOR}}", season).replace("{{CALENDAR_YTD_FLOOR}}", cal_ytd)


def run_sql(sql):
    # list-form subprocess (no shell) — argument is passed directly, not interpolated into a shell.
    # --limit 0 = NO row cap. pydatalake defaults to 100, which silently truncates the daily
    # component/phone-set queries (hundreds of day*site rows) and drops most of the season.
    p = subprocess.run(["pydatalake", "query", sql, "--format", "json", "--limit", "0"],
                       capture_output=True, text=True)
    s = p.stdout.find("{")
    if s == -1:
        sys.exit(f"pydatalake returned no JSON:\n{p.stdout[-1000:]}\n{p.stderr[-500:]}")
    d = json.loads(p.stdout[s:])
    if d.get("status") == "FAILED":
        sys.exit(f"QUERY FAILED:\n{d.get('error','')[:1200]}")
    return d.get("rows", [])


def num(v):
    """value -> JSON-safe float or None (drops NaN). Mirrors the notebook's _f()."""
    if v is None:
        return None
    try:
        f = float(v)
        return None if f != f else f
    except (TypeError, ValueError):
        return None


def base36(n):
    digits = "0123456789abcdefghijklmnopqrstuvwxyz"
    if n == 0:
        return "0"
    out = ""
    while n:
        out = digits[n % 36] + out; n //= 36
    return out


def build_payload(C, report_date):
    """Mirror of notebook build_dashboard_payload(), executing via pydatalake."""
    def sub(q):
        return floors(q, C["SEASON_FLOOR"], C["CALENDAR_YTD_FLOOR"])
    c   = run_sql(sub(C["Q1_COMPONENTS"]))
    t   = run_sql(sub(C["Q2_TRANSFER"]))
    sas = run_sql(sub(C["Q3_SAS"]))
    sqs = run_sql(sub(C["Q3_SQS"]))
    ho  = run_sql(sub(C["Q4_HANDOFF"]))
    wh  = run_sql(sub(C["Q5_WINDOW_HANDLED"]))
    psr = run_sql(sub(C["Q6_PHONE_SETS"]))

    COMP_FIELDS = C["COMP_FIELDS"]
    components, day_set, site_set = {}, set(), set()
    for r in c:
        d = str(r["reporting_date"]); s = str(r["site"])
        day_set.add(d); site_set.add(s)
        components.setdefault(d, {})[s] = {k: num(r.get(k)) for k in COMP_FIELDS}
    days = sorted(day_set)
    sites = (["Total"] if "Total" in site_set else []) + sorted(s for s in site_set if s != "Total")

    transfers = {}
    for r in t:
        d = str(r["reporting_date"]); dest = r["destination"]
        dest = "null" if dest is None else str(dest)
        transfers.setdefault(d, {})[dest] = num(r["n_cc"])

    markers = {"SAS": {}, "SQS": {}}
    for rows in (sas, sqs):
        for r in rows:
            fw = str(r["framework"]); d = str(r["reporting_date"]); mk = str(r["marker"])
            markers[fw].setdefault(d, {})[mk] = [num(r["numer"]), num(r["denom"])]

    handoff = {}
    for r in ho:
        handoff[str(r["reporting_date"])] = [num(r["handoff_num"]), num(r["handoff_den"])]

    window_handled = {}
    for r in wh:
        p = str(r["preset"]); s = str(r["site"]); v = num(r["handled_distinct"])
        if v is not None:
            window_handled.setdefault(p, {})[s] = int(round(v))

    uniq = sorted({str(r["customer_phone"]) for r in psr})
    pid = {p: base36(i) for i, p in enumerate(uniq)}
    phone_sets = {}
    for r in psr:
        d = str(r["reporting_date"]); s = str(r["site"])
        phone_sets.setdefault(d, {}).setdefault(s, set()).add(pid[str(r["customer_phone"])])
    phone_sets = {d: {s: sorted(ids) for s, ids in sm.items()} for d, sm in phone_sets.items()}

    return {
        "report_date": report_date,
        "generated_utc": dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "day_min": days[0] if days else report_date,
        "day_max": days[-1] if days else report_date,
        "days": days,
        "sites": sites,
        "presets": C["DASH_PRESETS"],
        "metrics": C["DASH_METRICS"],
        "targets": {"AHT": 9.4, "SQS": 85.0, "SAS": 75.0,
                    "Appt + Transfer Rate": 54.0, "Assisted Start Rate": 30.0},
        "sas_markers": C["SAS_MARKERS"],
        "sqs_markers": C["SQS_MARKERS"],
        "components": components,
        "transfers": transfers,
        "markers": markers,
        "handoff": handoff,
        "window_handled": window_handled,
        "phone_sets": phone_sets,
        "itt": C["DASH_ITT"],
    }


def render_html(payload, report_date):
    """Render index.html from the payload via the canonical renderer, then inject the
    <meta name="data-refreshed"> tag the CGCS hub freshness line parses (matches the
    notebook publish block). Returns the HTML string."""
    sys.path.insert(0, HERE)
    import render_interactive_v2
    html = render_interactive_v2.render_interactive(payload)
    tag = f'<meta name="data-refreshed" content="{report_date}">'
    if 'name="data-refreshed"' not in html[:2000]:
        html = html.replace("<head>", "<head>" + tag, 1)
    return html


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--stdout", action="store_true", help="print data.json payload, don't write files")
    ap.add_argument("--html", action="store_true", help="also regenerate index.html (inlined payload)")
    args = ap.parse_args()

    C = load_notebook_consts()
    report_date = str(dt.date.today() - dt.timedelta(days=1))
    payload = build_payload(C, report_date)

    wh_total = {p: payload["window_handled"].get(p, {}).get("Total") for p in payload["presets"]}
    print(f"Built payload: {len(payload['days'])} days "
          f"({payload['day_min']} -> {payload['day_max']}), presets={payload['presets']}",
          file=sys.stderr)
    print(f"window_handled[*][Total]: {wh_total}", file=sys.stderr)

    if args.stdout:
        print(json.dumps(payload))
        return

    with open(OUT, "w") as f:
        json.dump(payload, f, separators=(",", ":"))
    print(f"Wrote {OUT} ({os.path.getsize(OUT):,} bytes)", file=sys.stderr)

    if args.html:
        html = render_html(payload, report_date)
        with open(OUT_HTML, "w") as f:
            f.write(html)
        print(f"Wrote {OUT_HTML} ({os.path.getsize(OUT_HTML):,} bytes)", file=sys.stderr)


if __name__ == "__main__":
    main()
