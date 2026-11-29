"""Check each assumption in a report against the telemetry recorded after it.

Uses the same parser and evaluator as the decision monitor (ADR 0017), so an
SLO here is an assumption like any other. A metric nobody recorded is
unverifiable and is never counted as held.
"""

from __future__ import annotations

from dataclasses import dataclass
from enum import StrEnum

from praxis.predicates.evaluator import evaluate
from praxis.predicates.parser import parse
from praxis.predicates.world import WorldState
from praxis.sre.report import RcaReport


class Check(StrEnum):
    """What the telemetry said about one assumption."""

    HELD = "held"
    BREACHED = "breached"
    UNVERIFIABLE = "unverifiable"


@dataclass(frozen=True, slots=True)
class AssumptionCheck:
    """One assumption and how it came out."""

    report_id: str
    statement: str
    predicate: str
    result: Check
    reason: str = ""


def check_report(report: RcaReport) -> tuple[AssumptionCheck, ...]:
    """Evaluate every assumption of a resolved report.

    A report with no `resolved_at` has no clock to evaluate at, so each of its
    assumptions is unverifiable rather than guessed at.

    Args:
        report: The diagnosis and the telemetry recorded after it.

    Returns:
        One check per assumption, in the report's order.
    """
    if report.resolved_at is None:
        return tuple(
            AssumptionCheck(report.id, a.statement, a.predicate, Check.UNVERIFIABLE, "unresolved")
            for a in report.assumptions
        )
    world = WorldState(now=report.resolved_at, facts=report.telemetry)
    checks: list[AssumptionCheck] = []
    for spec in report.assumptions:
        verdict = evaluate(parse(spec.predicate), world)
        if verdict.holds:
            result = Check.HELD
        elif verdict.violated:
            result = Check.BREACHED
        else:
            result = Check.UNVERIFIABLE
        checks.append(
            AssumptionCheck(report.id, spec.statement, spec.predicate, result, verdict.reason)
        )
    return tuple(checks)
