"""The victim service: faults turn on, show up in the metrics, and turn off."""

from __future__ import annotations

import importlib.util
import json
import random
import sys
import threading
import urllib.error
import urllib.request
from collections.abc import Iterator
from http.server import ThreadingHTTPServer
from pathlib import Path
from types import ModuleType

import pytest

APP = Path(__file__).resolve().parents[2] / "deploy" / "victim" / "app.py"


def load() -> ModuleType:
    """Import the service by path; it lives outside the package on purpose."""
    spec = importlib.util.spec_from_file_location("victim_app", APP)
    assert spec is not None
    assert spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


victim = load()


def seeded() -> random.Random:
    return random.Random(1)  # noqa: S311 -- a repeatable fault, not security


class Clock:
    """A fake clock that a fake sleep moves forward."""

    def __init__(self) -> None:
        self.now = 0.0

    def __call__(self) -> float:
        return self.now

    def sleep(self, seconds: float) -> None:
        self.now += seconds


def metrics_of(state: object) -> dict[str, float]:
    lines = state.metrics().splitlines()  # type: ignore[attr-defined]
    return {k: float(v) for k, v in (ln.split() for ln in lines if not ln.startswith("#"))}


def test_a_healthy_service_has_no_errors() -> None:
    state = victim.VictimState(seeded())
    assert {state.work() for _ in range(50)} == {200}
    assert metrics_of(state)["victim_error_rate_pct"] == 0.0


def test_an_error_fault_raises_the_error_rate() -> None:
    state = victim.VictimState(seeded())
    state.set_fault("errors", rate=1.0)
    assert {state.work() for _ in range(20)} == {500}
    assert metrics_of(state)["victim_error_rate_pct"] == 100.0


def test_a_latency_fault_raises_p99() -> None:
    clock = Clock()
    state = victim.VictimState(seeded(), sleep=clock.sleep, clock=clock)
    state.set_fault("latency", ms=900)
    for _ in range(10):
        state.work()
    assert metrics_of(state)["victim_p99_ms"] == pytest.approx(900.0)


def test_clearing_the_fault_stops_new_errors() -> None:
    state = victim.VictimState(seeded())
    state.set_fault("errors", rate=1.0)
    state.work()
    state.set_fault("none")
    assert state.work() == 200


@pytest.mark.parametrize(
    ("mode", "rate", "ms"),
    [("melt", 0.0, 0), ("errors", 1.5, 0), ("latency", 0.0, 999999)],
)
def test_a_bad_fault_is_refused(mode: str, rate: float, ms: int) -> None:
    with pytest.raises(ValueError, match="must be"):
        victim.VictimState().set_fault(mode, rate, ms)


@pytest.fixture
def server() -> Iterator[str]:
    state = victim.VictimState(seeded())
    httpd = ThreadingHTTPServer(("127.0.0.1", 0), victim.make_handler(state))
    thread = threading.Thread(target=httpd.serve_forever, daemon=True)
    thread.start()
    yield f"http://127.0.0.1:{httpd.server_address[1]}"
    httpd.shutdown()
    httpd.server_close()


def post(url: str, payload: dict[str, object]) -> int:
    request = urllib.request.Request(  # noqa: S310 -- loopback test server
        url, data=json.dumps(payload).encode(), method="POST"
    )
    try:
        with urllib.request.urlopen(request) as response:  # noqa: S310
            return int(response.status)
    except urllib.error.HTTPError as error:
        return error.code


def get(url: str) -> tuple[int, str]:
    try:
        with urllib.request.urlopen(url) as response:  # noqa: S310
            return int(response.status), response.read().decode()
    except urllib.error.HTTPError as error:
        return error.code, error.read().decode()


def test_the_http_round_trip(server: str) -> None:
    assert get(f"{server}/healthz") == (200, "ok\n")
    assert get(f"{server}/work")[0] == 200
    assert post(f"{server}/fault", {"mode": "errors", "rate": 1.0}) == 200
    assert get(f"{server}/work")[0] == 500
    assert "victim_error_rate_pct 50.00" in get(f"{server}/metrics")[1]
    assert get(f"{server}/healthz")[0] == 200
    assert get(f"{server}/fault")[1] == json.dumps({"mode": "errors", "rate": 1.0, "ms": 0})
    assert get(f"{server}/nope")[0] == 404
    assert post(f"{server}/fault", {"mode": "melt"}) == 400
