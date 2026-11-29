"""The SRE checks: loading, assumption outcomes, and the refusal rule.

Two properties carry the weight. A group under the minimum sample never gets a
number, and a metric nobody recorded is never reported as held.
"""

from __future__ import annotations

import json
from datetime import UTC, datetime, timedelta
from decimal import Decimal
from pathlib import Path

import pytest
from hypothesis import given
from hypothesis import strategies as st
from praxis.agents.bias import MINIMUM_SAMPLE, BiasVerdict
from praxis.cli import app
from praxis.sre.report import AssumptionSpec, RcaReport, SreError, load_reports
from praxis.sre.trust import Lean, Standing, diagnosis_trust, mttr_bias
from praxis.sre.verify import Check, check_report
from typer.testing import CliRunner

FIXTURES = Path(__file__).resolve().parents[2] / "docs" / "dogfood" / "sre" / "rca_reports.jsonl"
T0 = datetime(2026, 10, 1, 9, 0, tzinfo=UTC)


def make(  # noqa: PLR0913
    index: int = 1,
    *,
    confidence: str = "0.8",
    confirmed: bool | None = True,
    est: str = "0.5",
    actual: str | None = "1.0",
    predicate: str = "err <= 1",
    telemetry: dict[str, Decimal] | None = None,
) -> RcaReport:
    """One report, with only the fields a test cares about."""
    resolved = None if actual is None else T0 + timedelta(hours=float(actual))
    return RcaReport(
        id=f"RCA-{index:04d}",
        service="checkout",
        alert_class="error-rate",
        agent="agent-a",
        fired_at=T0,
        diagnosis="something broke",
        proposed_action="roll back",
        stated_confidence=Decimal(confidence),
        mttr_estimate_hours=Decimal(est),
        resolved_at=resolved,
        actual_mttr_hours=None if actual is None else Decimal(actual),
        diagnosis_confirmed=confirmed,
        assumptions=(AssumptionSpec(statement="errors clear", predicate=predicate),),
        telemetry={"err": Decimal("0.4")} if telemetry is None else telemetry,
    )


def test_fixtures_load_and_every_predicate_parses() -> None:
    reports = load_reports(FIXTURES)
    assert len(reports) == 14
    assert {r.agent for r in reports} == {"openchoreo-rca-agent"}


def test_a_bad_line_names_the_line(tmp_path: Path) -> None:
    path = tmp_path / "bad.jsonl"
    path.write_text('{"id": "RCA-1"}\n', encoding="utf-8")
    with pytest.raises(SreError, match=r"bad\.jsonl:1"):
        load_reports(path)


def test_a_predicate_that_does_not_parse_is_refused_at_load() -> None:
    with pytest.raises(ValueError, match="does not parse"):
        AssumptionSpec(statement="x", predicate="err <=")


def test_held_breached_and_unverifiable() -> None:
    assert check_report(make())[0].result is Check.HELD
    assert check_report(make(telemetry={"err": Decimal(5)}))[0].result is Check.BREACHED
    assert check_report(make(telemetry={}))[0].result is Check.UNVERIFIABLE


def test_an_unresolved_report_is_unverifiable_not_held() -> None:
    assert check_report(make(actual=None))[0].result is Check.UNVERIFIABLE


def test_the_fixture_error_rate_group_is_overconfident() -> None:
    trust = {t.alert_class: t for t in diagnosis_trust(load_reports(FIXTURES))}
    error_rate = trust["error-rate"]
    assert error_rate.standing is Standing.MEASURED
    assert error_rate.reviewed == 8
    assert error_rate.hit_rate == Decimal("0.6250")
    assert error_rate.lean is Lean.OVER
    assert trust["latency"].standing is Standing.INSUFFICIENT_SAMPLE
    assert trust["latency"].hit_rate is None


def test_unreviewed_reports_are_not_in_the_denominator() -> None:
    reports = [make(i, confirmed=True) for i in range(1, 6)] + [make(9, confirmed=None)]
    (row,) = diagnosis_trust(reports)
    assert (row.reports, row.reviewed) == (6, 5)


def test_mttr_bias_uses_half_b_and_refuses_when_short() -> None:
    reports = load_reports(FIXTURES)
    by_class = {f.group.work_class: f for f in mttr_bias(reports)}
    assert by_class["error-rate"].verdict is BiasVerdict.MEASURED
    assert by_class["error-rate"].factor is not None
    assert by_class["error-rate"].factor > Decimal(1)
    assert by_class["latency"].factor is None


@given(
    outcomes=st.lists(st.booleans(), min_size=0, max_size=12),
    confidences=st.lists(st.integers(min_value=0, max_value=100), min_size=12, max_size=12),
)
def test_no_number_below_the_minimum_sample(outcomes: list[bool], confidences: list[int]) -> None:
    reports = [
        make(i, confidence=str(Decimal(confidences[i - 1]) / 100), confirmed=ok)
        for i, ok in enumerate(outcomes, start=1)
    ]
    for row in diagnosis_trust(reports):
        if row.reviewed < MINIMUM_SAMPLE:
            assert row.hit_rate is None
            assert row.brier is None
            assert row.calibrated is None
        else:
            assert row.hit_rate is not None
            assert Decimal(0) <= row.hit_rate <= Decimal(1)
            assert row.brier is not None
            assert Decimal(0) <= row.brier <= Decimal(1)


@given(st.dictionaries(st.sampled_from(["a", "b", "c"]), st.integers(0, 9), max_size=3))
def test_an_unrecorded_metric_is_never_held(telemetry: dict[str, int]) -> None:
    report = make(predicate="err <= 1", telemetry={k: Decimal(v) for k, v in telemetry.items()})
    assert check_report(report)[0].result is Check.UNVERIFIABLE


def test_the_report_command_prints_the_numbers() -> None:
    result = CliRunner().invoke(app, ["sre", "report", "--path", str(FIXTURES)])
    assert result.exit_code == 0
    assert "overconfident" in result.output
    assert "no number" in result.output
    assert "unverifiable is never counted as held" in result.output


def test_the_report_command_says_why_a_file_cannot_be_read(tmp_path: Path) -> None:
    result = CliRunner().invoke(app, ["sre", "report", "--path", str(tmp_path / "nope.jsonl")])
    assert result.exit_code == 1
    assert "Could not read" in result.output
    assert "Traceback" not in result.output


def test_a_fixture_line_is_plain_json() -> None:
    for line in FIXTURES.read_text(encoding="utf-8").splitlines():
        assert json.loads(line)["id"].startswith("RCA-")
