"""How far to trust an RCA agent: arithmetic over its reviewed history.

Two questions, both answered with plain arithmetic and never a model
(invariant 3). Did its stated confidence match how often it was right, and did
its time-to-mitigate estimates run short? The second reuses Half B unchanged.
A group below `MINIMUM_SAMPLE` reviewed reports gets no number, as in ADR 0024.
"""

from __future__ import annotations

from collections import defaultdict
from collections.abc import Sequence
from dataclasses import dataclass
from decimal import ROUND_HALF_UP, Decimal
from enum import StrEnum
from typing import Final

from praxis.agents.bias import MINIMUM_SAMPLE, CalibrationFactor, CalibrationGroup, summarise
from praxis.domain.enums import MatchQuality, Unit
from praxis.sre.report import RcaReport
from praxis.store.reports import CalibrationRow

NEUTRAL_GAP: Final = Decimal("0.05")
"""Stated confidence within this of the hit rate counts as calibrated."""

CLOSE_RATIO: Final = (Decimal("0.75"), Decimal("1.33"))
"""An MTTR estimate within this ratio of the actual is a close one."""

_FOUR: Final = Decimal("0.0001")


class Standing(StrEnum):
    """Whether an agent's confidence can be corrected yet."""

    MEASURED = "measured"
    INSUFFICIENT_SAMPLE = "insufficient_sample"


class Lean(StrEnum):
    """Which way stated confidence is off."""

    OVER = "overconfident"
    UNDER = "underconfident"
    NONE = "calibrated"


@dataclass(frozen=True, slots=True)
class Trust:
    """One agent's record on one class of alert.

    Attributes:
        agent: Who diagnosed.
        alert_class: What kind of alert.
        reports: Every report in the group.
        reviewed: Those a person has marked right or wrong. The denominator.
        standing: Whether the numbers below exist.
        hit_rate: Share of reviewed diagnoses that were right.
        mean_stated: Average stated confidence over the reviewed ones.
        gap: `mean_stated - hit_rate`. Positive means overconfident.
        brier: Mean squared error of stated confidence against the outcome.
        lean: The gap in words.
    """

    agent: str
    alert_class: str
    reports: int
    reviewed: int
    standing: Standing
    hit_rate: Decimal | None = None
    mean_stated: Decimal | None = None
    gap: Decimal | None = None
    brier: Decimal | None = None
    lean: Lean | None = None

    @property
    def calibrated(self) -> Decimal | None:
        """The confidence to show next time, or `None` while the sample is short."""
        return self.hit_rate

    def sentence(self) -> str:
        """The one line the report prints for this group."""
        head = f"{self.agent} / {self.alert_class}"
        if self.standing is not Standing.MEASURED:
            short = MINIMUM_SAMPLE - self.reviewed
            return f"{head}: {self.reviewed} reviewed, {short} short of {MINIMUM_SAMPLE}, no number"
        return (
            f"{head}: stated {_pct(self.mean_stated)}, right {_pct(self.hit_rate)}, "
            f"{self.lean}, n={self.reviewed}"
        )


def _pct(value: Decimal | None) -> str:
    return "n/a" if value is None else f"{(value * 100).quantize(Decimal(1), ROUND_HALF_UP)}%"


def diagnosis_trust(reports: Sequence[RcaReport]) -> tuple[Trust, ...]:
    """Group reports by agent and alert class and measure each group.

    Args:
        reports: Every report, reviewed or not.

    Returns:
        One `Trust` per group, sorted by agent then class.
    """
    groups: dict[tuple[str, str], list[RcaReport]] = defaultdict(list)
    for report in reports:
        groups[(report.agent, report.alert_class)].append(report)
    return tuple(_trust_of(key, rows) for key, rows in sorted(groups.items()))


def _trust_of(key: tuple[str, str], rows: list[RcaReport]) -> Trust:
    reviewed = [r for r in rows if r.diagnosis_confirmed is not None]
    agent, alert_class = key
    if len(reviewed) < MINIMUM_SAMPLE:
        return Trust(agent, alert_class, len(rows), len(reviewed), Standing.INSUFFICIENT_SAMPLE)
    n = Decimal(len(reviewed))
    outcomes = [Decimal(int(bool(r.diagnosis_confirmed))) for r in reviewed]
    hit_rate = (sum(outcomes) / n).quantize(_FOUR)
    mean_stated = (sum(r.stated_confidence for r in reviewed) / n).quantize(_FOUR)
    brier = (
        sum((r.stated_confidence - o) ** 2 for r, o in zip(reviewed, outcomes, strict=True)) / n
    ).quantize(_FOUR)
    gap = mean_stated - hit_rate
    lean = Lean.OVER if gap > NEUTRAL_GAP else Lean.UNDER if gap < -NEUTRAL_GAP else Lean.NONE
    return Trust(
        agent, alert_class, len(rows), len(reviewed), Standing.MEASURED,
        hit_rate, mean_stated, gap, brier, lean,
    )  # fmt: skip


def mttr_bias(reports: Sequence[RcaReport]) -> tuple[CalibrationFactor, ...]:
    """Half B's calibration factor, per agent and alert class, for MTTR estimates."""
    groups: dict[tuple[str, str], list[CalibrationRow]] = defaultdict(list)
    for report in reports:
        groups[(report.agent, report.alert_class)].append(_row_of(report))
    return tuple(
        summarise(CalibrationGroup(owner=agent, work_class=alert_class), rows)
        for (agent, alert_class), rows in sorted(groups.items())
    )


def _row_of(report: RcaReport) -> CalibrationRow:
    actual = report.actual_mttr_hours
    low, high = CLOSE_RATIO
    if actual is None:
        quality = MatchQuality.UNRESOLVED
    elif low <= actual / report.mttr_estimate_hours <= high:
        quality = MatchQuality.CLOSE
    else:
        quality = MatchQuality.MISS
    return CalibrationRow(
        estimate_id=report.id,
        owner=report.agent,
        work_class=report.alert_class,
        unit=Unit.HOURS,
        subject=report.diagnosis,
        estimated_active=report.mttr_estimate_hours,
        estimated_blocked=Decimal(0),
        outcome_id=f"{report.id}-outcome",
        actual_active=actual,
        actual_blocked=None if actual is None else Decimal(0),
        match_quality=quality,
    )
