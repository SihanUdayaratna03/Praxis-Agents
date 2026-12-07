   # Praxis

[![CI](https://github.com/SihanUdayaratna03/Praxis-Agents/actions/workflows/ci.yml/badge.svg)](https://github.com/SihanUdayaratna03/Praxis-Agents/actions/workflows/ci.yml)
![Python 3.12](https://img.shields.io/badge/python-3.12-3776ab)
![No API key needed](https://img.shields.io/badge/API%20key-not%20needed-0d8b7d)
[![MIT licence](https://img.shields.io/badge/licence-MIT-16233f)](LICENSE)

[Quickstart](#quickstart--from-a-clean-clone-to-a-real-finding) ·
[Architecture](#architecture) ·
[Runs on OpenChoreo](#runs-on-openchoreo) ·
[State](#state) ·
[Going deeper](#going-deeper)

**Decisions and estimates are the same kind of object, so Praxis makes them
argue with each other.** A decision is captured with the assumptions it rests
on, each compiled into a predicate that expires; every quantified
forward-looking claim is logged as a prediction and scored when reality arrives.
Because most decision assumptions *are* estimates in disguise, calibration data
can invalidate a decision, and a missed estimate can be traced forward to every
decision that leaned on it.

Nothing else in the toolchain asks the question this makes possible: *given how
wrong this person usually is about this kind of work, is this decision still
standing on solid ground?*

> **Also:** the same idea pointed at an AI SRE agent. Praxis checks what the agent
> claimed against what happened, and measures how far to trust the next report.
> See [Runs on OpenChoreo](#runs-on-openchoreo), with what is verified and what
> is not.

---

## Quickstart — from a clean clone to a real finding

No API key, no account, no network after the install. `PRAXIS_LLM_PROVIDER=mock`
is the default and the primary path, not a fallback — CI runs on it too.

```bash
git clone https://github.com/SihanUdayaratna03/Praxis-Agents.git && cd Praxis-Agents
uv sync --all-groups          # fetches Python 3.12 and every dependency
uv run praxis init            # create the store
uv run praxis demo seed       # load Praxis's own history into it
```

`praxis demo seed` reads this repository's own `docs/adr/` and `docs/dogfood/` —
41 architecture decisions, the 164 assumptions they rest on, and 13 phase
estimates with their outcomes. It writes 669 records and runs the monitor:

```
164 predicate(s) evaluated against docs/dogfood/facts.json — 1 breached
  The predicate `segmenter_f1 - paragraph_floor_f1 >= 0.05` evaluated false
  against the facts this run was given, so the assumption "Block grouping
  extracts better than the deterministic paragraph floor" no longer holds.
  Resting on it: D-0011.
```

**That is a real finding about this repository, not a fixture.** ADR 0011 chose
learned segmentation over a paragraph grid and staked the choice on a number
nobody could measure yet. The eval harness later measured it: both approaches
scored an identical F1 of 0.1250, a difference of 0.0000 against a required
0.05, and the decision resting on it is now flagged for review by the system it
is part of. The write-up is in
[`docs/reports/phase-10.md`](docs/reports/phase-10.md).

Then look at it:

```bash
uv run praxis serve           # http://127.0.0.1:8000
```

Eight read-only views over the same store: the decisions and what each assumes,
assumption health, the calibration lens, the review queue, the append-only audit
trail. The API declares no HTTP method but `GET`, and a test asserts it.

```bash
uv run praxis calibrate       # what this project's estimates say about its author
uv run praxis doctor          # verify the install needs no credentials
uv run praxis config          # resolved settings and the model routing table
```


That prints, on a fresh seed (an excerpt):

```
praxis calibrate: OK
  groups     5 read, 1 with enough history
  findings   1 raised, 0 revised, 0 already standing
  backtest   0.3333 of 3 corrections landed closer (mean log error 0.2552 -> 0.4367)
  model      0 calls -- every component here is arithmetic
    claude-opus-5: agent-implementation work is 1.5305x over, n=8, confidence=0.4476
    claude-opus-5 / scaffolding: n=2, 2 estimates, 2 resolved
```

**Four refusals beside one answer is the product working, not failing.**
`BiasDetective` will not state a factor below five resolved outcomes and there
is no override —
[ADR 0024](docs/adr/0024-dispersion-widens-the-band-and-only-n-refuses.md).

Structured logs go to stderr, so `2>/dev/null` gives you the tables alone.

**Where the store goes.** One per user by default, not one per checkout —
`%LOCALAPPDATA%\praxis` on Windows, `~/.local/share/praxis` elsewhere — so two
clones share it
([ADR 0010](docs/adr/0010-store-location-under-a-syncing-filesystem.md) explains
why it is deliberately not the working directory). Seeding a store that already
holds decisions is **refused**, not repeated, because the store is append-only.
Point `PRAXIS_DATA_DIR` at an empty directory, or `cp .env.example .env` to keep
one store per checkout.

---

## Architecture

Ingestion verifies, both halves read the store, and the fusion layer is the only
component that needs both.

![Praxis pipeline as a 3D transit map: sources, ingestion, a fork into provenance and calibration, fusion, governance and the read-only dashboard, above the provider seam and the append-only store](docs/assets/architecture/system.webp)

The same flow with every agent named:

```mermaid
flowchart TB
    SRC["sources — md, txt, json"] --> ING

    subgraph ING["Ingestion"]
        direction LR
        SA["SourceAdapter"] --> SEG["SegmenterAgent"] --> VER["VerifierAgent<br/>every claim cites a real span"]
    end

    ING --> A
    ING --> B

    subgraph A["Half A — provenance"]
        direction TB
        A1["DecisionScout<br/>DecisionStructurer"]
        A2["AssumptionExtractor<br/>AssumptionFormalizer"]
        A3["AssumptionMonitor<br/>ContradictionDetector"]
        A1 --> A2 --> A3
    end

    subgraph B["Half B — calibration"]
        direction TB
        B1["EstimateExtractor<br/>WorkClassifier"]
        B2["OutcomeMatcher"]
        B3["BiasDetective · ScoringAgent<br/>arithmetic, never a model"]
        B1 --> B2 --> B3
    end

    A --> F
    B --> F

    subgraph F["Fusion layer"]
        direction LR
        FB["FusionBridge"]
        CA["CollateralAgent"]
        RT["ReviewTriageAgent"]
    end

    F --> G["Governance — ChallengerAgent, CuratorAgent, AbstentionGate"]
    G --> W["Dashboard · read-only GET"]

    STORE[("Store — SQLite, append-only<br/>every change a new version + AuditEvent")]
    SEAM["Provider seam<br/>mock · anthropic · replay"]

    ING <--> STORE
    A <--> STORE
    B <--> STORE
    F <--> STORE
    G <--> STORE
    W --> STORE

    ING <--> SEAM
    A <--> SEAM
    B <--> SEAM
```

The store and the provider seam are the spine: nothing enters the store without
passing `VerifierAgent`, and nothing reaches a model except through
`LLMProvider`. Full detail in [`ARCHITECTURE.md`](ARCHITECTURE.md).

### The fusion mechanism

The judgement is made once, early, and written down as an edge; everything after
it is arithmetic. A finding is raised **only if the verdict flipped** — the raw
estimate satisfied the predicate and the calibrated one violates it.

```mermaid
flowchart LR
    D["Decision"] -- assumes --> AS["Assumption"]
    AS -- estimated_as --> E["Estimate"]

    AS -- "compiled by<br/>AssumptionFormalizer" --> P["migration_weeks &lt;= 6"]
    E -- "(owner, work_class)" --> BD["BiasDetective<br/>one indexed read<br/>+ arithmetic"]

    HIST[("calibration history —<br/>resolved outcomes<br/>in that work class")] --> BD
    BD -- "factor, n, band, confidence<br/>refuses below n = 5" --> MUL["raw × factor"]

    P --> EV{"evaluate twice:<br/>raw, then calibrated"}
    MUL --> EV
    EV -- "verdict FLIPPED" --> SD["StaleDecision<br/>a projection, never a breach"]
    EV -- "merely corrected" --> NOP["nothing filed"]

    OUT["Outcome misses"] --> CA["CollateralAgent<br/>walks the impact DAG back"] --> D
```

Two properties keep it honest: only `praxis.predicates` — a total three-valued
evaluator — can reach a violation, so no model can declare a breach
([ADR 0019](docs/adr/0019-only-arithmetic-can-breach-and-writes-happen-on-change.md));
and a calibrated flip is filed as a `StaleDecision`, never an
`AssumptionBreach`, because nothing has been measured yet
([ADR 0028](docs/adr/0028-a-projection-is-not-a-breach.md)). The mechanism, the
refusals and what is *not* built are set out in
[`docs/FUSION.md`](docs/FUSION.md).

---

## Runs with no API key, by design

| Provider | Use |
| -------- | --- |
| `mock` *(default)* | Deterministic, offline, zero credentials. Drives the full pipeline, test suite, eval harness, CLI and dashboard. |
| `anthropic` | Live models. |
| `replay` | Replays recorded responses from fixture files. |

Switching is one environment variable: `PRAXIS_LLM_PROVIDER=mock | anthropic |
replay`. This is not a workaround for a missing key. Agent systems are only
testable if the model layer is swappable and reproducible: deterministic replay
is what lets CI assert on agent behaviour, what makes evaluation results
comparable between commits, and what makes a bug reproducible rather than
anecdotal.

Offline, the extraction numbers measure the plumbing rather than a model, and
the reports say so beneath their own tables.

---

## State

| | |
| --- | --- |
| Tests | **3498 passed**, coverage **98.59%** (gate 85%) |
| ADRs | **41**, each written in Praxis's own schema |
| ADR predicates that parse | 163 of 164 — **0.9939** |
| Store schema | version 4 |
| Demo store | 669 records, 1 breach |

Run the checks exactly as CI does:

```bash
uv run ruff check . && uv run ruff format --check .
uv run mypy                   # strict, over praxis/
uv run pytest
```

### The extraction pipeline, on a synthetic corpus

To watch the agents read documents rather than seed from committed history:

```bash
export PRAXIS_DATA_DIR=.praxis-corpus                # a second store, not the demo's
uv run praxis init
uv run praxis corpus generate .praxis-tmp/corpus     # 82 documents + answer key
uv run praxis ingest .praxis-tmp/corpus/documents    # documents -> verified spans
uv run praxis extract                                # spans -> decisions, assumptions, estimates
uv run praxis eval .praxis-tmp/corpus                # grade it against the key
uv run praxis eval .praxis-tmp/corpus --ablate       # and rung by rung
```

`--ablate` grades seven cumulative rungs, each in a store of its own, so every
component's contribution is a row rather than an assertion.

---

## Runs on OpenChoreo

<img src="docs/assets/openchoreo-logo.png" alt="OpenChoreo" height="56">

> OpenChoreo's SRE agent tells you the likely root cause. Praxis tells you how
> often that agent has been right, and how much to trust the next one.

[OpenChoreo](https://openchoreo.dev) is an open-source Kubernetes developer
platform whose RCA agent writes a root-cause report with a stated confidence.
Praxis treats that report as an AI decision with claims: it checks each claim
against the telemetry that followed, then measures how often the agent's stated
confidence held up. Groups with fewer than five reviewed reports get no number.
Praxis is not affiliated with or endorsed by OpenChoreo or Choreo Labs. The logo above
is theirs and is shown only to say what Praxis runs on.

![Praxis on OpenChoreo in 3D: victim service, scripted agent, report, assumption checks, review and trust inside a k3d cluster, the calibration page, and the AWS stack marked as never applied](docs/assets/architecture/platform.webp)

![The trust loop in 3D: agent report, assumption checks, review and trust, which weighs the next report, with the k3d game day figures of 83% said against 75% right](docs/assets/architecture/loop.webp)

```bash
uv run python deploy/gameday/run.py --replay   # scripted agent, fault injection, no cluster
uv run praxis sre report --path .praxis-tmp/gameday_reports.jsonl
uv run praxis serve                            # dashboard, page "Agent calibration"
```

| What | State |
| ---- | ----- |
| Report checks, trust arithmetic, game day in replay mode, dashboard page | Verified in CI on **synthetic** fixtures |
| Container images, OpenChoreo manifests | Built and smoke-tested in CI. **Run once** on a k3d cluster (OpenChoreo v1.3.4, 2026-12-06): both pods ran, the gateway served the dashboard and API, and a 16-incident game day was scored. Not repeated and not in CI |
| AWS Terraform | Written. **Never applied** to any AWS account |
| A real OpenChoreo RCA report | **Not done.** The agent in the loop is scripted |

The k3d game day scored 16 incidents against a scripted agent: it stated 83%
confidence on average and was right 75% of the time. That shows the pipeline
working end to end. It is not a finding about any real agent.

Details, costs and teardown are in [`docs/PLATFORM.md`](docs/PLATFORM.md).

---

## Repository layout

```
praxis/          library and CLI (the only place typed business logic lives)
  agents/        every agent, and the arithmetic ones that must never call a model
  config/        settings loader and the single source of truth for model IDs
  corpus/        the synthetic corpus generator and its machine-gradeable key
  demo/          seeding a store from this repository's own committed history
  domain/        the records, typed ids, spans and edge types
  eval/          the harness, the metrics and the ablation ladder
  ingest/        adapters, segmentation and the citation verifier
  llm/           the provider interface: mock, anthropic, replay, and the traces
  monitor/       evaluating assumptions against facts, and what a breach is
  obs/           structured logging
  predicates/    the small total predicate language: lexer, parser, evaluator
  prompts/       prompts as versioned stored artefacts
  store/         SQLite schema, migrations, repository, append-only audit trail
  web/           the read-only FastAPI layer and the dashboard it serves
tests/           pytest + hypothesis
deploy/          Dockerfile targets, OpenChoreo manifests, the game day driver, AWS Terraform
scripts/         the diagram renderer and the AWS teardown script
docs/adr/        architecture decision records, written in Praxis's own schema
docs/reports/    one report per phase: what shipped, what the metrics said
docs/dogfood/    Praxis's predictions about its own construction, and the facts
```

---

## Going deeper

| | |
| --- | --- |
| [`docs/PITCH.md`](docs/PITCH.md) | Twenty minutes: the demo, the four things worth looking at, and what is not true yet |
| [`ARCHITECTURE.md`](ARCHITECTURE.md) | Every component, what is built, and the data model |
| [`docs/PLATFORM.md`](docs/PLATFORM.md) | Praxis on OpenChoreo and AWS: how far to trust an AI SRE agent, and what is verified where |
| [`deploy/README.md`](deploy/README.md) | Running it on a cluster: the k3d steps, the game day, and what is still unknown |
| [`docs/FUSION.md`](docs/FUSION.md) | The claim the product exists to make, and what is not built |
| [`docs/adr/`](docs/adr/) | 41 decisions with their assumptions, predicates and expiry conditions |
| [`docs/reports/`](docs/reports/) | What each phase delivered and what the metrics said |
| [`BACKLOG.md`](BACKLOG.md) | Known work, with the reason it was deferred |

---

## License

MIT — see [LICENSE](LICENSE).
