---
id: ADR-0040
status: proposed
date: 2026-11-30
decision_maker: Sihan Udayaratna
impact: medium
supersedes: null
superseded_by: null
---

# 0040 — Run Praxis on OpenChoreo as one replica, with the mock provider

## Chosen

Package the dashboard as a container image and describe it to OpenChoreo as a
`Component` plus a `Workload` of type `deployment/service` with one replica. The
image uses the mock provider, runs as a non-root user, and seeds a demo store on
first start. A small standard-library service next to it is the thing the game
day breaks.

## Rejected

| Option | Why not |
| ------ | ------- |
| Several replicas | The store is one SQLite file with one writer (ADR 0003). Two pods would mean two copies that disagree. |
| A live provider in the cluster | Needs a key, which invariant 1 rules out, and costs money for no new evidence. |
| The victim as part of the `praxis` package | It would put a second server inside the package whose network seams ADR 0037 names. It lives in `deploy/` instead. |
| A Project resource of our own | Its shape is not read from the docs yet. Both components use the `default` project the install creates. |

## What was known at the time

The OpenChoreo v1.3.x docs show `Component` and `Workload` shapes for a prebuilt
image, and the install guide runs on k3d and on EKS (read 2026-11-30). Not
known: whether the gateway's path prefix breaks the dashboard's root-relative
links, which `parameters` the `deployment/service` type accepts, and how to give
the pod a persistent volume.

## Assumptions

| # | Assumption | Predicate | Expiry condition |
| - | ---------- | --------- | ---------------- |
| 1 | The dashboard works behind the OpenChoreo gateway prefix | `dashboard_assets_fail_behind_prefix == 0` | `on_event("the first k3d run")` |
| 2 | One replica is enough for a demo | `deployed_replicas <= 1` | `when(store_writers > 1)` |
| 3 | The image never needs a credential | `image_credentials_required == 0` | `when(llm_providers_in_image > 1)` |

## Consequences

**Accepted costs.** The demo store resets when the pod restarts. A path-prefix
problem, if there is one, needs a base-path option in the dashboard.

**Reversal cost.** Low. These are files in `deploy/` and a Dockerfile; nothing in
the package changes.
