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
| `Dockerfile`, `deploy/victim/` (fault-injectable service), `deploy/openchoreo/*.yaml` | Written. Victim tested in CI; CI builds both images and smoke-tests them. Applied once to a k3d cluster. See `deploy/README.md` |
| `deploy/gameday/run.py`: scripted agent, fault injection, reports for `praxis sre report` | Written and tested in CI in replay mode. Run once against the victim on a k3d cluster (16 incidents) |
| Dashboard page "Agent calibration" (`/api/sre`, plain SVG) | Written and tested in CI; seen rendering in a headless browser against the synthetic fixtures. Not looked at in a browser on a cluster. ADR 0042 |
| Reading a real OpenChoreo report | Not done. The export format is not verified (ADR 0039) |
| Running Praxis on an OpenChoreo cluster (k3d) | **Run once**, 2026-12-06, in a GitHub Codespace, OpenChoreo v1.3.4. Both pods ran, the gateway served the dashboard and API, and a 16-incident game day ran against the victim. It found one bug (dashboard assets behind the gateway prefix, fixed). Not repeated and not in CI. See `deploy/README.md` |
| `deploy/aws/terraform/`, `scripts/teardown-aws.sh` (VPC, Spot EKS, ECR, GitHub OIDC role, budget alarm) | Written. Offline checks in CI (no identifiers, no default for personal values) and `terraform fmt`/`validate` in CI. **Never applied**, `validate` has not been seen passing yet |
| Running on AWS (EKS) | Not done |

Nothing here has touched an AWS account.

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

The AWS stack is in `deploy/aws/`; see its README. Costs: the EKS control plane is
listed at $0.10 per cluster per hour (AWS EKS pricing page, read 2026-11-30), and
nodes, load balancers and volumes bill separately. Everything AWS ships with a
teardown script and a budget alarm, and nothing is applied without the owner
running it.
