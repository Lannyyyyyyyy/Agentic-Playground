---
type: sql-pattern
status: current
last_updated: 2026-04-10
links:
  - "[[data-pipeline]]"
  - "[[mece-overview]]"
---

# Splunk — Top of Funnel (IVR/IVA)

This query captures **all inbound calls** to AE Concierge, including those that never reached the queue (dropped in IVR/IVA). This is the layer ABOVE the concierge master_lh table.

## Splunk Query

```
index=aws_connect_prd AWSContactTraceRecordFormatVersion Attributes.intuCustomerPromptSelection=* InitiationMethod=INBOUND
| dedup ContactId
```

## What This Captures
- Every inbound contact that hit the AWS Connect instance
- `intuCustomerPromptSelection` = the IVR/IVA prompt the customer selected
- Deduped by `ContactId` (one row per unique call)
- Includes calls that:
  - Reached concierge queue and were handled (also in master_lh)
  - Reached queue but abandoned before being handled
  - Dropped during IVR/IVA before ever reaching a queue
  - Were routed elsewhere by IVR/IVA logic

## Why This Matters
The master_lh table only sees calls that **reached concierge queues**. This Splunk query shows the full top-of-funnel volume, revealing:
- **IVR/IVA drop-off rate** — how many customers enter the system but never reach a concierge
- **IVR/IVA routing logic** — `intuCustomerPromptSelection` shows what path the customer took
- **True demand** — total inbound attempts, not just handled or offered

## Relationship to master_lh
```
Splunk (all inbound contacts)
  └── IVR/IVA filtering
       ├── Dropped / abandoned in IVR → NOT in master_lh
       ├── Routed to non-concierge queue → NOT in master_lh
       └── Reached concierge queue → IN master_lh (cc_inbound CTE via DNIS match)
```

## Performance Notes

1. **This is a Splunk query, not SQL** — performance is governed by Splunk index retention and search concurrency, not Databricks.
2. **Dedup by ContactId** — essential. Without it, multi-leg calls create duplicate rows. The `| dedup ContactId` is the Splunk equivalent of SQL's `SELECT DISTINCT`.
3. **Time range matters:** Always specify an explicit time range in Splunk (e.g., `earliest=-24h latest=now`) to avoid scanning the full index. The default "All Time" search can be very slow.
4. **Consider Splunk saved search:** If this query runs daily, save it as a Splunk scheduled search and export results to a CSV or Databricks table for faster downstream access.

## Key Fields to Extract from Splunk

| Field | Purpose |
|-------|---------|
| `ContactId` | Unique call identifier |
| `Attributes.intuCustomerPromptSelection` | IVR/IVA prompt selection (routing path) |
| `InitiationMethod` | INBOUND (filter value) |
| `Queue.Name` | Which queue the call was routed to (if any) |
| `Agent.ConnectedToAgentTimestamp` | When agent picked up (NULL if never connected) |
| `DisconnectTimestamp` | When call ended |
| `DisconnectReason` | Why call ended (CUSTOMER_DISCONNECT, AGENT_DISCONNECT, etc.) |

## IVR/IVA Context
(TODO: Search Slack for concierge IVA/IVR discussions and populate)
- What happens in the IVR/IVA flow before queue
- How routing decisions are made
- Whether IVR/IVA affects which concierge_type the customer reaches

## Related Nodes
- [[data-pipeline]] — master_lh pipeline (downstream of this)
- [[mece-overview]] — MECE funnel starts after call reaches concierge
