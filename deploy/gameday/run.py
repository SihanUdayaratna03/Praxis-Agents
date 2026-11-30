"""Game day: break the victim service, let a scripted agent diagnose it, write reports.

The agent here is a script, not a model. Its skill and its overconfidence are
parameters, so the point is to show Praxis measuring an agent, not to be one.
The injected fault is the ground truth, so every report is reviewed for free.
Output is `praxis-rca-v1` JSONL, read by `praxis sre report`.
"""

from __future__ import annotations

import argparse
import importlib.util
import json
import random
import sys
import urllib.request
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
from decimal import Decimal
from pathlib import Path
from typing import Protocol

from praxis.sre.report import RcaReport

ROOT = Path(__file__).resolve().parents[2]
FAULTS = ("errors", "latency")
CLASS_OF = {"errors": "error-rate", "latency": "latency"}
AGENT = "scripted-rca-agent"
START = datetime(2026, 11, 1, 9, 0, tzinfo=UTC)


def load_victim() -> object:
    """Import the victim service by path, as its own tests do."""
    path = ROOT / "deploy" / "victim" / "app.py"
    spec = importlib.util.spec_from_file_location("victim_app", path)
    if spec is None or spec.loader is None:
        message = f"cannot load {path}"
        raise ImportError(message)
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


class Target(Protocol):
    """Something that can be broken, loaded and measured."""

    def set_fault(self, mode: str, rate: float = 0.0, ms: int = 0) -> None: ...
    def work(self, count: int) -> None: ...
    def metrics(self) -> dict[str, float]: ...


def parse_metrics(text: str) -> dict[str, float]:
    """Read the Prometheus text the victim serves."""
    pairs = (line.split() for line in text.splitlines() if not line.startswith("#"))
    return {name: float(value) for name, value in pairs}


class LocalTarget:
    """The victim in this process, on a fake clock. No sockets, no sleeping."""

    def __init__(self, rng: random.Random) -> None:
        """Start a healthy in-process victim."""
        victim = load_victim()
        self._now = 0.0
        self._state = victim.VictimState(rng, sleep=self._sleep, clock=lambda: self._now)  # type: ignore[attr-defined]

    def _sleep(self, seconds: float) -> None:
        self._now += seconds

    def set_fault(self, mode: str, rate: float = 0.0, ms: int = 0) -> None:
        """Change the fault."""
        self._state.set_fault(mode, rate, ms)

    def work(self, count: int) -> None:
        """Send `count` requests."""
        for _ in range(count):
            self._state.work()

    def metrics(self) -> dict[str, float]:
        """The current window."""
        return parse_metrics(self._state.metrics())


class HttpTarget:
    """The victim running somewhere, reached over HTTP."""

    def __init__(self, base: str) -> None:
        """Remember the base URL, such as the one OpenChoreo's gateway serves."""
        self._base = base.rstrip("/")

    def _call(self, path: str, body: dict[str, object] | None = None) -> str:
        data = None if body is None else json.dumps(body).encode()
        request = urllib.request.Request(self._base + path, data=data)  # noqa: S310
        try:
            with urllib.request.urlopen(request, timeout=30) as response:  # noqa: S310
                return str(response.read().decode())
        except OSError as error:
            if getattr(error, "code", 0) == 500:  # noqa: PLR2004 -- the injected failure
                return ""
            raise

    def set_fault(self, mode: str, rate: float = 0.0, ms: int = 0) -> None:
        """Change the fault."""
        self._call("/fault", {"mode": mode, "rate": rate, "ms": ms})

    def work(self, count: int) -> None:
        """Send `count` requests."""
        for _ in range(count):
            self._call("/work")

    def metrics(self) -> dict[str, float]:
        """The current window."""
        return parse_metrics(self._call("/metrics"))


@dataclass(frozen=True, slots=True)
class Agent:
    """A scripted diagnoser with a known skill and a stated confidence."""

    skill: float
    confidence: float

    def diagnose(self, truth: str, rng: random.Random) -> str:
        """Return the fault it blames: right with probability `skill`."""
        if rng.random() < self.skill:
            return truth
        return next(f for f in FAULTS if f != truth)


def inject(target: Target, fault: str) -> None:
    """Turn on one kind of fault."""
    if fault == "errors":
        target.set_fault("errors", rate=0.9)
    else:
        target.set_fault("latency", ms=800)


def one_incident(
    index: int, target: Target, agent: Agent, rng: random.Random, requests: int
) -> dict[str, object]:
    """Run one incident and return its report as a plain dict."""
    truth = FAULTS[index % len(FAULTS)]
    target.set_fault("none")
    target.work(200)
    inject(target, truth)
    target.work(requests)
    blamed = agent.diagnose(truth, rng)
    stated = round(min(max(agent.confidence + rng.uniform(-0.05, 0.05), 0.0), 1.0), 2)
    if blamed == truth:
        target.set_fault("none")
    target.work(200)
    after = target.metrics()
    estimate = 0.5
    actual = round(estimate * (1.5 if blamed == truth else 3.2) * rng.uniform(0.8, 1.25), 2)
    fired = START + timedelta(days=index, hours=rng.randint(0, 8))
    return {
        "id": f"RCA-G{index + 1:04d}",
        "service": "victim",
        "alert_class": CLASS_OF[truth],
        "agent": AGENT,
        "fired_at": fired.isoformat().replace("+00:00", "Z"),
        "diagnosis": f"The {blamed} fault is the cause",
        "proposed_action": f"clear the {blamed} fault",
        "stated_confidence": stated,
        "mttr_estimate_hours": estimate,
        "resolved_at": (fired + timedelta(hours=actual)).isoformat().replace("+00:00", "Z"),
        "actual_mttr_hours": actual,
        "diagnosis_confirmed": blamed == truth,
        "assumptions": [
            {
                "statement": "error rate is under 1 percent after the fix",
                "predicate": "victim_error_rate_pct <= 1",
            },
            {
                "statement": "p99 latency is under 300 ms after the fix",
                "predicate": "victim_p99_ms <= 300",
            },
        ],
        "telemetry": {k: round(v, 2) for k, v in after.items() if k != "victim_requests"},
    }


def run(
    target: Target, incidents: int, agent: Agent, seed: int, requests: int
) -> list[dict[str, object]]:
    """Run several incidents and check each report against the Praxis schema."""
    rng = random.Random(seed)  # noqa: S311 -- repeatable game day, not security
    reports = [one_incident(i, target, agent, rng, requests) for i in range(incidents)]
    for report in reports:
        RcaReport.model_validate(json.loads(json.dumps(report), parse_float=Decimal))
    return reports


def main() -> None:
    """Command line entry."""
    parser = argparse.ArgumentParser(description=__doc__)
    where = parser.add_mutually_exclusive_group(required=True)
    where.add_argument("--replay", action="store_true", help="in-process victim, no cluster")
    where.add_argument("--url", help="base URL of a running victim")
    parser.add_argument("--incidents", type=int, default=30)
    parser.add_argument("--skill", type=float, default=0.62, help="how often the agent is right")
    parser.add_argument("--confidence", type=float, default=0.85, help="what it claims")
    parser.add_argument("--seed", type=int, default=7)
    parser.add_argument("--requests", type=int, default=60, help="load while the fault is on")
    parser.add_argument("--out", type=Path, default=Path(".praxis-tmp/gameday_reports.jsonl"))
    args = parser.parse_args()

    rng = random.Random(args.seed)  # noqa: S311
    target: Target = LocalTarget(rng) if args.replay else HttpTarget(args.url)
    reports = run(
        target, args.incidents, Agent(args.skill, args.confidence), args.seed, args.requests
    )
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text("".join(json.dumps(r) + "\n" for r in reports), encoding="utf-8")
    sys.stdout.write(f"wrote {len(reports)} reports to {args.out}\n")
    sys.stdout.write(f"next: uv run praxis sre report --path {args.out}\n")


if __name__ == "__main__":
    main()
