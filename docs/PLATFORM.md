# Praxis on OpenChoreo: incident memory

OpenChoreo's RCA agent writes a root-cause report when an alert rule with
`triggerAiRca: true` fires. That report is an agent's decision with claims.
Praxis checks the claims against what happened next and measures how often the
agent's stated confidence held up.

> OpenChoreo's SRE agent tells you the likely root cause. Praxis tells you how
> often that agent has been right, and how much to trust the next one.

## What exists

| Piece | State |
| ----- | ----- |
| `praxis/sre/` report model, assumption checks, trust arithmetic | Written and tested in CI (fixtures only) |
| `praxis sre report` | Written and tested in CI |
| Fixtures in `docs/dogfood/sre/` | **Synthetic.** Not recorded from any real system |
| `Dockerfile`, `deploy/victim/` (fault-injectable service), `deploy/openchoreo/*.yaml` | Written. Victim tested in CI; CI builds both images and smoke-tests them. Not yet applied to a cluster. See `deploy/README.md` |
| `deploy/gameday/run.py`: scripted agent, fault injection, reports for `praxis sre report` | Written and tested in CI in replay mode. Not yet run against a cluster |
| Reading a real OpenChoreo report | Not done. The export format is not verified (ADR 0039) |
| Running Praxis on an OpenChoreo cluster (k3d) | Not done |
| Running on AWS (EKS) | Not done |

Nothing here has touched a cluster or an AWS account.

## How it works

1. A report is read through Praxis's own schema (`praxis-rca-v1`).
2. Each assumption is a predicate in the language from ADR 0017, evaluated
   against telemetry recorded after the incident. The result is held, breached
   or unverifiable. A metric nobody recorded is never held.
3. Reviewed reports (a person said right or wrong) are grouped by agent and
   alert class. With 5 or more, Praxis states hit rate, mean stated confidence,
   the gap and a Brier score. Below 5 it prints no number, as Half B does.
4. Time-to-mitigate estimates go through Half B's `summarise` unchanged.

```
uv run praxis sre report
```

This measures an agent's diagnoses against later telemetry and review. It does
not prove what caused an incident.

## Next

OpenChoreo and AWS steps are in `docs/reports/NEXT.md` once agreed. Costs: an EKS
cluster bills by the hour, so anything AWS ships with a teardown script and a
budget alarm, and nothing is applied without the owner running it.
