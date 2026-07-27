#!/usr/bin/env bash
# End-to-end pipeline runner: cohort -> pull -> insights -> dashboard.
#
# Real customer data NEVER touches source control:
#   * your auth_id list lives in cohort_auth_ids.txt (gitignored)
#   * pulled returns + per-customer output land in data/ and output/ (gitignored)
#
# Usage:
#   ./run_pipeline.sh select        # 1) print a candidate cohort to review
#   ./run_pipeline.sh pull          # 2) pull TY24/TY25 detail for cohort_auth_ids.txt
#   ./run_pipeline.sh insights      # 3) build insight JSON + reports from the pull
#   ./run_pipeline.sh dashboard     # 4) render the HTML dashboard from the insights
#   ./run_pipeline.sh demo          # run the whole chain on SYNTHETIC sample data
set -euo pipefail
HERE="$(cd "$(dirname "$0")" && pwd)"
cd "$HERE"

case "${1:-demo}" in
  select)
    echo "Selecting candidate cohort (review the auth_ids, then put your chosen ones in cohort_auth_ids.txt)..."
    ./pipeline/run_sql.sh pipeline/01_select_cohort.sql table
    ;;

  pull)
    [ -f cohort_auth_ids.txt ] || { echo "Create cohort_auth_ids.txt (one auth_id per line) first."; exit 1; }
    IDS="$(grep -vE '^\s*(#|$)' cohort_auth_ids.txt | paste -sd, -)"
    [ -n "$IDS" ] || { echo "cohort_auth_ids.txt is empty."; exit 1; }
    mkdir -p data
    sed "s/__AUTH_IDS__/${IDS}/" pipeline/02_pull_returns.sql.template > /tmp/_pull.sql
    echo "Pulling TY2024+TY2025 detail for $(echo "$IDS" | tr ',' '\n' | wc -l | tr -d ' ') customers..."
    ./pipeline/run_sql.sh /tmp/_pull.sql csv 0 > data/returns.csv   # limit 0 = no row cap
    rm -f /tmp/_pull.sql
    echo "wrote data/returns.csv"
    ;;

  ingest)
    # Ingest native TaxML XML files (the real production format) -> engine CSV -> insights.
    # Usage: ./run_pipeline.sh ingest ty24.xml ty25.xml   (same auth_id across years pairs them)
    shift
    [ "$#" -ge 1 ] || { echo "Usage: ./run_pipeline.sh ingest <taxml1.xml> [taxml2.xml ...]"; exit 1; }
    mkdir -p data output
    python3 pipeline/taxml_adapter.py "$@" --csv data/returns.csv
    python3 pipeline/insight_engine.py --input data/returns.csv \
      --out-insights output/insights --out-reports output/reports
    echo "insights -> output/insights/ , reports -> output/reports/"
    ;;

  insights)
    [ -f data/returns.csv ] || { echo "Run './run_pipeline.sh pull' or 'ingest' first."; exit 1; }
    python3 pipeline/insight_engine.py --input data/returns.csv \
      --out-insights output/insights --out-reports output/reports
    ;;

  validate)
    [ -f data/returns.csv ] || { echo "Run './run_pipeline.sh insights' first."; exit 1; }
    python3 pipeline/validate_engine.py --insights output/insights \
      --strata cohort_auth_ids.txt --weights data/true_mix.csv --out output/validation_report.md
    ;;

  explain)
    # LLM explainer layer. Default backend=mock (offline). For live Opus 4.6:
    #   EXPLAINER_BACKEND=llm LLM_BASE_URL=... ./run_pipeline.sh explain
    [ -d output/insights ] || { echo "Run './run_pipeline.sh insights' first."; exit 1; }
    python3 pipeline/explain_insight.py --insights output/insights --out output/explanations
    echo "narratives -> output/explanations/"
    ;;

  dashboard)
    python3 build_html.py --insights output/insights --config config.json --out dashboard.html
    echo "open dashboard.html"
    ;;

  demo)
    echo "Running the full chain on SYNTHETIC sample data (no real returns)..."
    python3 sample_data/make_sample.py
    python3 pipeline/insight_engine.py --input sample_data/returns_sample.csv \
      --out-insights /tmp/ged_demo_insights --out-reports /tmp/ged_demo_reports
    echo "--- LLM explainer (offline mock backend) ---"
    python3 pipeline/explain_insight.py --insights /tmp/ged_demo_insights --out /tmp/ged_demo_explanations
    python3 build_html.py --insights /tmp/ged_demo_insights --config config.json --out dashboard.html
    echo ""
    echo "Demo complete. Insights, explanations, and dashboard.html generated from synthetic data."
    ;;

  *)
    echo "Usage: $0 {ingest <taxml.xml...>|select|pull|insights|validate|explain|dashboard|demo}"; exit 1 ;;
esac
