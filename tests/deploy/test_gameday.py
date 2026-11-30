"""The game day: a scripted agent, a victim that really breaks, reports Praxis can read."""

from __future__ import annotations

import importlib.util
import json
import random
import sys
import threading
from collections.abc import Iterator
from decimal import Decimal
from http.server import ThreadingHTTPServer
from pathlib import Path
from types import ModuleType

import pytest
from praxis.sre.report import RcaReport
from praxis.sre.trust import Lean, Standing, diagnosis_trust
from praxis.sre.verify import Check, check_report

DEPLOY = Path(__file__).resolve().parents[2] / "deploy"


def load(name: str, path: Path) -> ModuleType:
    """Import a script that lives outside the package."""
    spec = importlib.util.spec_from_file_location(name, path)
    assert spec is not None
    assert spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    spec.loader.exec_module(module)
    return module


gameday = load("gameday_run", DEPLOY / "gameday" / "run.py")


def reports_for(skill: float, confidence: float, incidents: int = 30, seed: int = 7) -> list[dict]:
    target = gameday.LocalTarget(random.Random(seed))  # noqa: S311
    agent = gameday.Agent(skill, confidence)
    return gameday.run(target, incidents, agent, seed, requests=60)


def parsed(reports: list[dict]) -> list[RcaReport]:
    return [
        RcaReport.model_validate(json.loads(json.dumps(r), parse_float=Decimal)) for r in reports
    ]


def test_the_same_seed_gives_the_same_game_day() -> None:
    assert reports_for(0.6, 0.85) == reports_for(0.6, 0.85)


def test_a_perfect_agent_fixes_everything_and_every_assumption_holds() -> None:
    reports = parsed(reports_for(1.0, 0.9, incidents=10))
    assert all(r.diagnosis_confirmed for r in reports)
    checks = [c for r in reports for c in check_report(r)]
    assert {c.result for c in checks} == {Check.HELD}


def test_a_wrong_agent_leaves_the_fault_and_the_assumptions_breach() -> None:
    reports = parsed(reports_for(0.0, 0.9, incidents=10))
    assert not any(r.diagnosis_confirmed for r in reports)
    checks = [c for r in reports for c in check_report(r)]
    assert Check.BREACHED in {c.result for c in checks}


def test_praxis_calls_an_overclaiming_agent_overconfident() -> None:
    trust = diagnosis_trust(parsed(reports_for(0.55, 0.9)))
    assert {t.standing for t in trust} == {Standing.MEASURED}
    assert {t.lean for t in trust} == {Lean.OVER}


def test_both_alert_classes_appear() -> None:
    assert {r["alert_class"] for r in reports_for(0.6, 0.85, incidents=4)} == {
        "error-rate",
        "latency",
    }


@pytest.fixture
def victim_url() -> Iterator[str]:
    victim = load("victim_for_gameday", DEPLOY / "victim" / "app.py")
    state = victim.VictimState(random.Random(1))  # noqa: S311
    httpd = ThreadingHTTPServer(("127.0.0.1", 0), victim.make_handler(state))
    threading.Thread(target=httpd.serve_forever, daemon=True).start()
    yield f"http://127.0.0.1:{httpd.server_address[1]}"
    httpd.shutdown()
    httpd.server_close()


def test_the_http_target_breaks_and_measures_a_real_victim(victim_url: str) -> None:
    target = gameday.HttpTarget(victim_url)
    target.set_fault("errors", rate=1.0)
    target.work(10)
    assert target.metrics()["victim_error_rate_pct"] == 100.0
    target.set_fault("none")
    target.work(200)
    assert target.metrics()["victim_error_rate_pct"] < 10.0
