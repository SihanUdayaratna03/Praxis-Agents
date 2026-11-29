---
id: ADR-0039
status: proposed
date: 2026-11-29
decision_maker: Sihan Udayaratna
impact: medium
supersedes: null
superseded_by: null
---

# 0039 — Measure an RCA agent's trust with arithmetic over reviewed reports

## Chosen

Read RCA reports through a Praxis-owned schema (`praxis-rca-v1`), check each
report's assumptions with the existing predicate evaluator, and measure the
agent's confidence and time-to-mitigate estimates with arithmetic over reports a
person has reviewed. Reuse Half B's `summarise` for the time estimates. No model
is called and nothing touches the network.

## Rejected

| Option | Why not |
| ------ | ------- |
| Read OpenChoreo's report format directly | Its export shape is not verified yet. Writing a parser against a guessed format breaks invariant 10. A mapping goes in once the real output has been read. |
| Ask a model whether a diagnosis was right | Invariant 3. Whether a diagnosis held is a person's review plus a telemetry check, not a judgement sampled from a model. |
| Write each report into the store as a decision now | Invariant 6 needs a span that contains every claim, and a report has no document to cite. That needs its own ingest design, which is the next step. |
| Fetch telemetry live in this phase | It would be a third network seam (ADR 0037). Fixtures first, so the arithmetic is tested before anything is connected. |
| Count an unmeasured metric as held | The single damaging output ADR 0017 already names. Unknown stays unknown. |

## What was known at the time

OpenChoreo's RCA agent fires on an alert rule with `triggerAiRca: true`, reads
logs, metrics and traces, and writes a report (OpenChoreo docs and a DEV
Community write-up, read 2026-11-29). Not known: the report's exact fields, how
it states confidence, if it does at all, and whether reports can be exported or
only read through the observability MCP server. The fixtures are synthetic and
say so.

## Assumptions

| # | Assumption | Predicate | Expiry condition |
| - | ---------- | --------- | ---------------- |
| 1 | A real OpenChoreo report maps onto `praxis-rca-v1` without dropping the claim or the confidence | `openchoreo_report_fields_unmapped == 0` | `on_event("the first real OpenChoreo report is read")` |
| 2 | No unmeasured metric is ever reported as held | `sre_unverifiable_counted_as_held == 0` | `when(sre_reports > 500)` |
| 3 | Reviewed reports accumulate fast enough that a group clears the minimum sample | `sre_groups_measured >= 1` | `after("2027-03-01")` |

## Consequences

**Accepted costs.** The schema is Praxis's own, so there is an adapter to write
later. A report's "right or wrong" comes from a person's review, and a team that
does not review has groups that never clear the minimum.

**Reversal cost.** Low. The package is read-only, calls nothing, and writes
nothing to the store.
