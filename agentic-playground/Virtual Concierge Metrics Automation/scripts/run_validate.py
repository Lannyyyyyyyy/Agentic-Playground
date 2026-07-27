#!/usr/bin/env python3
"""
Validate virtual_concierge_metrics.sql against the live lake (read-only, via pydatalake).

pydatalake is read-only (can't run CREATE TABLE), so this extracts the SELECT body from
the .sql file, wraps it as a CTE, and runs it filtered to a chosen window/site.

Usage:
    python3 run_validate.py                       # Yesterday / Total
    python3 run_validate.py --window YTD --site FH
    python3 run_validate.py --all                 # every window x Total

Requires: pydatalake on PATH (SSO-authenticated locally).
"""
import argparse, json, subprocess, sys, os

SQL_PATH = os.path.join(os.path.dirname(__file__), "..", "sql", "virtual_concierge_metrics.sql")


def build_runnable(window, site):
    sql = open(SQL_PATH).read()
    i = sql.find("WITH\nparams")
    j = sql.rfind("\n);")
    inner = sql[i:j].rstrip()                    # WITH <ctes> <final UNION ALL SELECT>
    # split the trailing two-part UNION SELECT off the CTE block
    k_franchise = inner.rfind("\nSELECT DATE_SUB")
    k_funnel = inner.rfind("\nSELECT DATE_SUB", 0, k_franchise)
    ctes = inner[:k_funnel].rstrip()             # ends at the last CTE's ")"
    union = inner[k_funnel:].strip()             # the two UNION-ed SELECTs
    return (
        ctes + "\n, out_all AS (\n" + union + "\n)\n"
        "SELECT window_label, site, metric_name, metric_value FROM out_all "
        f"WHERE window_label='{window}' AND site='{site}' ORDER BY metric_name"
    )


def run(query):
    p = subprocess.run(["pydatalake", "query", query, "--format", "json"],
                       capture_output=True, text=True)
    out = p.stdout
    s = out.find("{")
    if s == -1:
        print("No JSON returned:\n", out[-800:]); sys.exit(1)
    d = json.loads(out[s:])
    if d.get("status") == "FAILED":
        print("QUERY FAILED:\n", d["error"][:600]); sys.exit(1)
    return d.get("rows", [])


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--window", default="Yesterday", choices=["Yesterday", "Last 7 Days", "YTD"])
    ap.add_argument("--site", default="Total", choices=["Total", "FH", "ORL", "SD"])
    ap.add_argument("--all", action="store_true", help="run all 3 windows for Total")
    args = ap.parse_args()

    combos = ([("Yesterday", "Total"), ("Last 7 Days", "Total"), ("YTD", "Total")]
              if args.all else [(args.window, args.site)])
    for window, site in combos:
        print(f"\n=== {window} / {site} ===")
        for r in run(build_runnable(window, site)):
            print(f"  {r['metric_name']:26} {r['metric_value']}")


if __name__ == "__main__":
    main()
