---
id: ADR-0042
status: proposed
date: 2026-11-30
decision_maker: Sihan Udayaratna
impact: low
supersedes: null
superseded_by: null
---

# 0042 — The Agent calibration page reads a reports file, not the store

## Chosen

Add `GET /api/sre` and one dashboard view, "Agent calibration". The handler loads
a JSONL file of RCA reports with `praxis.sre`, which does all the arithmetic, and
returns trust per agent and alert class, MTTR bias, and each incident with its
assumption outcomes. The view draws a stated-confidence-against-hit-rate diagram
in plain SVG and a table. The file defaults to `docs/dogfood/sre/rca_reports.jsonl`
and is set with `praxis serve --sre-reports` or `PRAXIS_SRE_REPORTS`. A missing or
broken file returns `available: false`, not a server error.

## Rejected

| Option | Why not |
| ------ | ------- |
| Write reports into the store | The store is append-only with one writer (ADR 0003). The reports are a replayable input, not decisions Praxis made. |
| Compute the figures in the browser | Calibration is arithmetic with a minimum sample. It lives once, in Python, with its property tests (ADR 0039). |
| A charting library | No build step and no CDN (ADR 0036). One diagram is a few lines of SVG. |

## What was known at the time

The reports are synthetic (`docs/dogfood/sre/README.md`) and so is the game day
that can write more. The page has been seen rendering in a headless browser against
those files. It has not been seen on a cluster behind the OpenChoreo gateway.

## Assumptions

| # | Assumption | Predicate | Expiry condition |
| - | ---------- | --------- | ---------------- |
| 1 | The page never writes to the store or the reports file | `sre_endpoint_writes == 0` | `when(sre_endpoint_methods > 1)` |
| 2 | A bad reports file never makes the API return a 5xx | `sre_api_5xx_on_bad_file == 0` | `on_event("a real OpenChoreo report format is supported")` |
| 3 | One reports file is enough for the demo | `reports_files_in_use <= 1` | `when(agents_compared > 1)` |

## Consequences

**Accepted costs.** The page shows what the file says. Pointing it at real reports
needs the ingest adapter, which waits on the verified report format (BACKLOG).

**Reversal cost.** Low. One router, one script and one stylesheet block.
