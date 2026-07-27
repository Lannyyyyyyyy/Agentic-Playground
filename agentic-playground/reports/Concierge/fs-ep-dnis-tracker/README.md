# FS-EP Campaign DNIS Tracker — <REDACTED_PHONE>

Daily inbound call-volume tracker for campaign number **<REDACTED_PHONE>**, routing to the main
Full Service queue **`<REDACTED_QUEUE>`**.

**Live report:** <REDACTED_INTERNAL_URL>

## What it shows

| Section | Content |
|---|---|
| KPI tiles | Campaign totals since launch: calls, handled, abandoned, handle rate, ASA, AHT |
| Campaign calls per day | Daily IB contacts dialing the campaign DNIS (all queues) |
| Queue context | `<REDACTED_QUEUE>` total daily inbound with campaign overlay + share |
| Misroute panel | Auto-appears if campaign calls land in any queue ≠ `<REDACTED_QUEUE>` |
| Daily detail tables | Campaign daily + queue baseline reference |

## Data definition

- **Source:** `<REDACTED_TABLE>` (replacement for deprecating `rpt_cct_interactions`), T-1 fresh
- **Campaign scope:** `dnis_str = '<REDACTED_PHONE>'` and `leg_direction_str = 'INBOUND'`, from 2026-07-01, across **all** queues so routing errors are visible
- **Queue context:** `queue_name_str = '<REDACTED_QUEUE>'` inbound, trailing 28 days
- **Contacts** = `COUNT(DISTINCT cc_id)`; **handled** = `customer_handled_flag`; **abandoned** = `abandon_flag` (queue-leg); **ASA** = avg `queue_seconds_dur_nbr` over offered; **AHT** = `customer_handle_seconds_dur_nbr` ÷ handled (talk+hold+ACW)
- Dates are PT (`contact_start_pst_date`). Note: for this queue `initiated_type_str` is `'VOICE'` — direction lives in `leg_direction_str`.

## Refresh

```bash
./refresh_data.sh            # re-query + republish data.json
./refresh_data.sh --dry-run  # build data.json.preview locally, no push
```

Requires `pydatalake` (authed) and `gh` (<REDACTED_INTERNAL_HOST>). Only `data.json` changes on
refresh — the HTML/JS/CSS are static and data-driven, including the pre-launch empty state,
the live state, and the misroute warning.

## Files

- `index.html` / `styles.css` / `app.js` — static report shell (no build step, vanilla SVG charts)
- `data.json` — the only file that changes on refresh
- `refresh_data.sh` — queries + shrink guard + SHA-retry publish

Built 2026-07-26 · owner: <USER>
