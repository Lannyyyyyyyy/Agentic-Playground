"""
TY25 STO Sheet — Concierge Daily Pull
Queries Databricks and writes yesterday's ae_concierge_sto data to Google Sheets.
"""

import json
import os
import datetime
import subprocess
import logging
import pandas as pd
import gspread
from gspread.utils import rowcol_to_a1
from databricks import sql
from google.oauth2 import service_account

# ── Config ────────────────────────────────────────────────────────────────────
DATABRICKS_HOST  = "<REDACTED_INTERNAL_HOST>"
DATABRICKS_PATH  = "/sql/1.0/warehouses/8da963fd21c39bf4"
DB_PROFILE       = "intuit-e2-<REDACTED_ID>-exploration-prd"

SHEET_URL        = "<REDACTED_GDOC_LINK>"
SHEET_TAB        = "Staging Area - LH + RC"
SHEET_RANGE      = "A4:P4"

IDPS_ENDPOINT    = "<REDACTED_INTERNAL_HOST>"
IDPS_ASSET_ID    = "<REDACTED_ID>"
IDPS_KEY         = "cgcs-gsheet-2"
SCOPES           = ["https://www.googleapis.com/auth/spreadsheets"]
SA_CACHE_PATH    = os.path.expanduser("~/.config/sto-daily/service_account.json")

logging.basicConfig(level=logging.INFO, format="%(message)s")
log = logging.getLogger(__name__)


# ── Step 1: Get Google service account credentials ────────────────────────────
def load_service_account() -> dict:
    """Load from env var (CI), local cache, or IDPS (triggers SSO browser flow)."""
    env_sa = os.environ.get("GOOGLE_SA_JSON")
    if env_sa:
        log.info("✅ Using GOOGLE_SA_JSON env var.")
        return json.loads(env_sa)

    if os.path.exists(SA_CACHE_PATH):
        log.info("✅ Using cached service account credentials.")
        with open(SA_CACHE_PATH) as f:
            return json.load(f)

    log.info("🔑 Fetching service account from IDPS (browser SSO will open)...")
    from idps_sdk import idps_client

    logging.basicConfig(level=logging.DEBUG, force=True, format="%(message)s")
    client = idps_client.IdpsClientFactory.get_instance(
        endpoint=IDPS_ENDPOINT,
        resource_asset_id=IDPS_ASSET_ID
    )
    secret = json.loads(client.get_secret(name=IDPS_KEY).get_string_value())

    os.makedirs(os.path.dirname(SA_CACHE_PATH), mode=0o700, exist_ok=True)
    with open(SA_CACHE_PATH, "w") as f:
        json.dump(secret, f)
    os.chmod(SA_CACHE_PATH, 0o600)

    log.info(f"✅ Cached credentials to {SA_CACHE_PATH}")
    return secret


# ── Step 2: Get Databricks access token ───────────────────────────────────────
def get_databricks_token() -> str:
    env_token = os.environ.get("DATABRICKS_TOKEN")
    if env_token:
        log.info("✅ Using DATABRICKS_TOKEN env var.")
        return env_token

    result = subprocess.run(
        ["/opt/homebrew/bin/databricks", "auth", "token", "--profile", DB_PROFILE],
        capture_output=True, text=True, check=True
    )
    return json.loads(result.stdout)["access_token"]


# ── Step 3: Query Databricks ──────────────────────────────────────────────────
def query_concierge(token: str) -> pd.DataFrame:
    log.info("⏳ Querying Databricks...")
    with sql.connect(
        server_hostname=DATABRICKS_HOST,
        http_path=DATABRICKS_PATH,
        access_token=token
    ) as conn:
        with conn.cursor() as cursor:
            cursor.execute("REFRESH TABLE <REDACTED_TABLE>")
            cursor.execute("""
                SELECT *
                FROM <REDACTED_TABLE>
                WHERE contact_date = date_sub(current_date(), 1)
            """)
            cols = [d[0] for d in cursor.description]
            rows = cursor.fetchall()

    df = pd.DataFrame(rows, columns=cols)
    log.info(f"✅ Query returned {len(df)} row(s), {len(df.columns)} column(s).")
    return df


# ── Step 4: Write to Google Sheets ────────────────────────────────────────────
def write_to_sheet(df: pd.DataFrame, sa_info: dict):
    log.info(f"📝 Writing to '{SHEET_TAB}' range {SHEET_RANGE}...")
    creds     = service_account.Credentials.from_service_account_info(sa_info, scopes=SCOPES)
    gc        = gspread.authorize(creds)
    sh        = gc.open_by_url(SHEET_URL)
    worksheet = sh.worksheet(SHEET_TAB)
    worksheet.batch_clear([SHEET_RANGE])

    # Convert numeric columns to integers; dates to strings; leave rest as-is
    def to_int(val):
        if isinstance(val, (datetime.date, datetime.datetime)):
            return str(val)
        try:
            return int(round(float(val)))
        except (ValueError, TypeError):
            return str(val) if val is not None else ""

    values = [[to_int(v) for v in row] for row in df.values.tolist()]
    worksheet.update(range_name=SHEET_RANGE, values=values)

    # Apply integer number format (no decimal places)
    worksheet.format(SHEET_RANGE, {"numberFormat": {"type": "NUMBER", "pattern": "0"}})
    log.info(f"✅ Written {len(values)} row(s) to {SHEET_RANGE} as integers.")


AG_TAB         = "Assisted Growth - Activate Experts"
AG_START_ROW   = 179   # first row to write (B11 → row 179)
AG_END_ROW     = 193   # last row to write  (B25 → row 193)
STAGING_SOURCE = "B11:B25"


# ── Step 5: Copy staging B11:B25 → Assisted Growth column for yesterday ───────
def copy_staging_to_ag(sa_info: dict):
    creds     = service_account.Credentials.from_service_account_info(sa_info, scopes=SCOPES)
    gc        = gspread.authorize(creds)
    sh        = gc.open_by_url(SHEET_URL)

    staging   = sh.worksheet(SHEET_TAB)
    ag        = sh.worksheet(AG_TAB)

    # 1. Read the contact_date from A4 to know which date column to target
    contact_date_str = staging.acell('A4').value          # e.g. "2026-03-19"
    contact_date     = datetime.date.fromisoformat(contact_date_str)
    date_label       = contact_date.strftime("%b %-d")    # e.g. "Mar 19"
    log.info(f"📅 Target date label: '{date_label}'")

    # 2. Find (or create) the column in row 1 matching date_label
    row1 = ag.row_values(1)
    try:
        col_idx = row1.index(date_label) + 1              # 1-based
        log.info(f"✅ Found '{date_label}' at col {col_idx} ({rowcol_to_a1(1, col_idx)[:-1]})")
    except ValueError:
        # No matching column — insert a new column after the last date column
        skip = {"", "Commentatry", "Commentary"}
        last_date_col = max(
            (i + 1 for i, v in enumerate(row1) if v.strip() and v not in skip),
            default=1
        )
        col_idx = last_date_col + 1
        # Insert a blank column at col_idx so we never overwrite existing content
        ag.spreadsheet.batch_update({"requests": [{"insertDimension": {
            "range": {"sheetId": ag.id, "dimension": "COLUMNS",
                      "startIndex": col_idx - 1, "endIndex": col_idx},
            "inheritFromBefore": True
        }}]})
        col_letter = rowcol_to_a1(1, col_idx)[:-1]
        ag.update(range_name=f"{col_letter}1", values=[[date_label]])
        log.info(f"➕ Inserted '{date_label}' at col {col_idx} ({col_letter})")

    # 3. Read B11:B25 from staging (15 values)
    src_vals = staging.get(STAGING_SOURCE)               # list of [val] rows
    flat     = [row[0] if row else "" for row in src_vals]
    log.info(f"📋 Source values (B11:B25): {flat}")

    # 4. Convert to integers where possible
    def to_int(val):
        try:
            return int(round(float(val)))
        except (ValueError, TypeError):
            return val if val else ""

    int_vals = [to_int(v) for v in flat]

    # 5. Write as a vertical range (rows 179–193, single column)
    col_letter = rowcol_to_a1(1, col_idx)[:-1]
    write_range = f"{col_letter}{AG_START_ROW}:{col_letter}{AG_END_ROW}"
    ag.batch_clear([write_range])
    ag.update(range_name=write_range, values=[[v] for v in int_vals])
    ag.format(write_range, {"numberFormat": {"type": "NUMBER", "pattern": "0"}})
    log.info(f"✅ Written {len(int_vals)} values to '{AG_TAB}' {write_range} as integers.")


# ── Main ──────────────────────────────────────────────────────────────────────
def send_failure_email(error_msg: str):
    subject = "STO Daily Run Failed"
    body    = (
        f"The TY25 STO daily script failed at "
        f"{datetime.datetime.now().strftime('%Y-%m-%d %H:%M')}.\n\nError:\n{error_msg}"
    )
    # Escape quotes so osascript doesn't choke on traceback text
    body_escaped = body.replace('"', "'").replace("\\", "/")
    script = f'''
    tell application "Mail"
        set newMsg to make new outgoing message with properties {{subject:"{subject}", content:"{body_escaped}", visible:false}}
        tell newMsg
            make new to recipient at end of to recipients with properties {{address:"<REDACTED_EMAIL>"}}
        end tell
        send newMsg
    end tell
    '''
    result = subprocess.run(["osascript", "-e", script], capture_output=True, text=True)
    if result.returncode == 0:
        log.info("📧 Failure email sent to <REDACTED_EMAIL>")
    else:
        log.warning(f"⚠️ Could not send failure email: {result.stderr.strip()}")


if __name__ == "__main__":
    try:
        sa_info = load_service_account()
        token   = get_databricks_token()
        df      = query_concierge(token)
        write_to_sheet(df, sa_info)
        copy_staging_to_ag(sa_info)
        log.info("🎉 Done.")
    except Exception as e:
        import traceback
        err = traceback.format_exc()
        log.error(f"❌ Run failed: {e}")
        send_failure_email(err)
        raise
