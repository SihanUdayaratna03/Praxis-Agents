"""`/api/sre`: how far to trust an RCA agent, from a reports file.

Read-only like the rest of the API. It reads a JSONL file, not the store, and a
missing or broken file is an answer (`available: false`), not a server error.
The maths is `praxis.sre`; nothing here computes a statistic. ADR 0042.
"""

from __future__ import annotations

from datetime import datetime
from decimal import Decimal
from pathlib import Path

from fastapi import APIRouter, Request
from pydantic import BaseModel

from praxis.agents.bias import MINIMUM_SAMPLE
from praxis.sre.report import RcaReport, SreError, load_reports
from praxis.sre.trust import Trust, diagnosis_trust, mttr_bias
from praxis.sre.verify import AssumptionCheck, Check, check_report
from praxis.web import payloads

router = APIRouter(prefix="/api")


class CheckOut(BaseModel):
    """One assumption and how the telemetry judged it."""

    statement: str
    predicate: str
    result: str
    reason: str


class IncidentOut(BaseModel):
    """One report, as the incident list shows it."""

    id: str
    service: str
    alert_class: str
    agent: str
    fired_at: datetime
    diagnosis: str
    stated_confidence: Decimal
    confirmed: bool | None
    mttr_estimate_hours: Decimal
    actual_mttr_hours: Decimal | None
    checks: list[CheckOut]


class GroupOut(BaseModel):
    """One agent on one class of alert."""

    agent: str
    alert_class: str
    reports: int
    reviewed: int
    measured: bool
    hit_rate: Decimal | None
    mean_stated: Decimal | None
    gap: Decimal | None
    brier: Decimal | None
    lean: str | None
    sentence: str
    mttr: payloads.FactorOut | None


class SreOut(BaseModel):
    """Everything the Agent calibration page draws."""

    available: bool
    source: str
    error: str | None
    minimum_sample: int
    groups: list[GroupOut]
    incidents: list[IncidentOut]
    outcomes: dict[str, int]


def _empty(source: str, error: str) -> SreOut:
    return SreOut(
        available=False,
        source=source,
        error=error,
        minimum_sample=MINIMUM_SAMPLE,
        groups=[],
        incidents=[],
        outcomes={},
    )


def _group_out(trust: Trust, mttr: payloads.FactorOut | None) -> GroupOut:
    return GroupOut(
        agent=trust.agent,
        alert_class=trust.alert_class,
        reports=trust.reports,
        reviewed=trust.reviewed,
        measured=trust.hit_rate is not None,
        hit_rate=trust.hit_rate,
        mean_stated=trust.mean_stated,
        gap=trust.gap,
        brier=trust.brier,
        lean=trust.lean.value if trust.lean else None,
        sentence=trust.sentence(),
        mttr=mttr,
    )


def _incident_out(report: RcaReport, checks: tuple[AssumptionCheck, ...]) -> IncidentOut:
    return IncidentOut(
        id=report.id,
        service=report.service,
        alert_class=report.alert_class,
        agent=report.agent,
        fired_at=report.fired_at,
        diagnosis=report.diagnosis,
        stated_confidence=report.stated_confidence,
        confirmed=report.diagnosis_confirmed,
        mttr_estimate_hours=report.mttr_estimate_hours,
        actual_mttr_hours=report.actual_mttr_hours,
        checks=[
            CheckOut(statement=c.statement, predicate=c.predicate, result=c.result.value,
                     reason=c.reason)
            for c in checks
        ],
    )  # fmt: skip


@router.get("/sre")
def sre(request: Request) -> SreOut:
    """Trust, MTTR bias and assumption outcomes for the configured reports file."""
    path: Path = request.app.state.sre_reports
    source = path.name
    try:
        reports = load_reports(path)
    except (OSError, SreError) as error:
        return _empty(source, str(error))

    mttr = {(f.group.owner, f.group.work_class): payloads.factor_out(f) for f in mttr_bias(reports)}
    checked = [(r, check_report(r)) for r in reports]
    counts = {c.value: 0 for c in Check}
    for _, checks in checked:
        for check in checks:
            counts[check.result.value] += 1
    return SreOut(
        available=True,
        source=source,
        error=None,
        minimum_sample=MINIMUM_SAMPLE,
        groups=[
            _group_out(t, mttr.get((t.agent, t.alert_class))) for t in diagnosis_trust(reports)
        ],
        incidents=[_incident_out(r, checks) for r, checks in checked],
        outcomes=counts,
    )
