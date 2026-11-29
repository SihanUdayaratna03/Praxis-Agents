# SRE fixtures

`rca_reports.jsonl` is **synthetic**. Fourteen made-up incidents, written to
exercise the checks, not recorded from any real system and not in
OpenChoreo's own export format. The schema is Praxis's (`praxis-rca-v1`, see
`praxis/sre/report.py`).

The set is built to hit the cases that matter:

- `error-rate` has 8 reviewed reports, so it gets a number. The agent is
  overconfident there.
- `latency` has 4 and `saturation` has 2, so both refuse.
- RCA-0005 and RCA-0013 have an assumption whose metric was never recorded, so
  it comes out unverifiable rather than held.
- RCA-0014 is unresolved and unreviewed.
