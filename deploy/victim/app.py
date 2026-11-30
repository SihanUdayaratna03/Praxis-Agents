"""A tiny service you can break on purpose, for the game day.

Standard library only. `POST /fault` turns on errors or latency, `GET /work`
is the thing that fails, and `GET /metrics` reports the two numbers Praxis's
assumptions are written against: `victim_error_rate_pct` and `victim_p99_ms`.
"""

from __future__ import annotations

import json
import math
import os
import random
import threading
import time
from collections import deque
from collections.abc import Callable
from dataclasses import dataclass
from http import HTTPStatus
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

WINDOW = 200
"""How many recent requests the metrics are computed over."""

MAX_LATENCY_MS = 5000
"""A fault can slow a request, never hang it."""

MODES = ("none", "errors", "latency")


@dataclass(frozen=True, slots=True)
class Fault:
    """What is currently wrong with the service."""

    mode: str = "none"
    rate: float = 0.0
    ms: int = 0


class VictimState:
    """The fault and the recent request history. Thread-safe."""

    def __init__(
        self,
        rng: random.Random | None = None,
        sleep: Callable[[float], None] = time.sleep,
        clock: Callable[[], float] = time.perf_counter,
    ) -> None:
        """Start healthy, with an empty history."""
        self._lock = threading.Lock()
        self._fault = Fault()
        self._seen: deque[tuple[bool, float]] = deque(maxlen=WINDOW)
        self._rng = rng or random.Random()  # noqa: S311 -- fault dice, not security
        self._sleep = sleep
        self._clock = clock

    @property
    def fault(self) -> Fault:
        """The fault in force."""
        with self._lock:
            return self._fault

    def set_fault(self, mode: str, rate: float = 0.0, ms: int = 0) -> Fault:
        """Replace the fault.

        Raises:
            ValueError: on an unknown mode or an out-of-range value.
        """
        if mode not in MODES:
            message = f"mode must be one of {MODES}, got {mode!r}"
            raise ValueError(message)
        if not 0.0 <= rate <= 1.0:
            message = "rate must be between 0 and 1"
            raise ValueError(message)
        if not 0 <= ms <= MAX_LATENCY_MS:
            message = f"ms must be between 0 and {MAX_LATENCY_MS}"
            raise ValueError(message)
        with self._lock:
            self._fault = Fault(mode, rate, ms)
            return self._fault

    def work(self) -> int:
        """Handle one request and return its status code."""
        fault = self.fault
        started = self._clock()
        if fault.mode == "latency":
            self._sleep(fault.ms / 1000)
        failed = fault.mode == "errors" and self._rng.random() < fault.rate
        elapsed_ms = (self._clock() - started) * 1000
        with self._lock:
            self._seen.append((failed, elapsed_ms))
        return 500 if failed else 200

    def metrics(self) -> str:
        """Prometheus text format for the recent window."""
        with self._lock:
            seen = list(self._seen)
        count = len(seen)
        errors = sum(1 for failed, _ in seen if failed)
        error_pct = 100 * errors / count if count else 0.0
        times = sorted(ms for _, ms in seen)
        p99 = times[max(math.ceil(0.99 * count) - 1, 0)] if count else 0.0
        return (
            "# TYPE victim_requests gauge\n"
            f"victim_requests {count}\n"
            "# TYPE victim_error_rate_pct gauge\n"
            f"victim_error_rate_pct {error_pct:.2f}\n"
            "# TYPE victim_p99_ms gauge\n"
            f"victim_p99_ms {p99:.1f}\n"
        )


def make_handler(state: VictimState) -> type[BaseHTTPRequestHandler]:
    """Bind a request handler class to one state object."""

    class Handler(BaseHTTPRequestHandler):
        def _send(self, code: int, body: str, kind: str = "text/plain") -> None:
            data = body.encode()
            self.send_response(code)
            self.send_header("Content-Type", kind)
            self.send_header("Content-Length", str(len(data)))
            self.end_headers()
            self.wfile.write(data)

        def do_GET(self) -> None:
            if self.path == "/healthz":
                self._send(200, "ok\n")
            elif self.path == "/work":
                code = state.work()
                self._send(
                    code, "failed\n" if code == HTTPStatus.INTERNAL_SERVER_ERROR else "done\n"
                )
            elif self.path == "/metrics":
                self._send(200, state.metrics())
            elif self.path == "/fault":
                self._send(200, json.dumps(_fault(state)), "application/json")
            else:
                self._send(404, "not found\n")

        def do_POST(self) -> None:
            if self.path != "/fault":
                self._send(404, "not found\n")
                return
            try:
                size = int(self.headers.get("Content-Length", "0"))
                body = json.loads(self.rfile.read(size) or b"{}")
                state.set_fault(
                    str(body.get("mode", "none")),
                    float(body.get("rate", 0.0)),
                    int(body.get("ms", 0)),
                )
            except (ValueError, TypeError) as error:
                self._send(400, f"{error}\n")
                return
            self._send(200, json.dumps(_fault(state)), "application/json")

        def log_message(self, format: str, *args: object) -> None:  # noqa: A002, ARG002
            return

    return Handler


def _fault(state: VictimState) -> dict[str, object]:
    fault = state.fault
    return {"mode": fault.mode, "rate": fault.rate, "ms": fault.ms}


def main() -> None:
    """Serve on `PORT` (default 8080)."""
    port = int(os.environ.get("PORT", "8080"))
    server = ThreadingHTTPServer(("0.0.0.0", port), make_handler(VictimState()))  # noqa: S104
    server.serve_forever()


if __name__ == "__main__":
    main()
