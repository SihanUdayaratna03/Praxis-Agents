"""The RCA report shape Praxis reads, and the loader for it.

This is Praxis's own schema (`praxis-rca-v1`), not OpenChoreo's export format.
Mapping a real OpenChoreo report onto it is the adapter work ADR 0039 defers.
"""

from __future__ import annotations

import json
from decimal import Decimal
from pathlib import Path
from typing import Annotated, Self

from pydantic import AwareDatetime, BaseModel, ConfigDict, Field, StringConstraints, model_validator

from praxis.domain.base import WorkClass
from praxis.predicates.errors import PredicateSyntaxError
from praxis.predicates.parser import parse

Name = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1)]
Probability = Annotated[Decimal, Field(ge=0, le=1, allow_inf_nan=False)]
Hours = Annotated[Decimal, Field(gt=0, allow_inf_nan=False)]
Metric = Decimal | bool | str


class SreError(ValueError):
    """A report file Praxis cannot read. The message names the line."""


class AssumptionSpec(BaseModel):
    """One claim the agent's diagnosis rests on, as a checkable predicate."""

    model_config = ConfigDict(frozen=True, extra="forbid")

    statement: Name
    predicate: Name

    @model_validator(mode="after")
    def _predicate_parses(self) -> Self:
        try:
            parse(self.predicate)
        except PredicateSyntaxError as error:
            message = f"predicate does not parse: {self.predicate!r} ({error})"
            raise ValueError(message) from error
        return self


class RcaReport(BaseModel):
    """One diagnosis, with what the agent said and what turned out to be true."""

    model_config = ConfigDict(frozen=True, extra="forbid")

    id: Name
    service: Name
    alert_class: WorkClass
    agent: Name
    fired_at: AwareDatetime
    diagnosis: Name
    proposed_action: Name
    stated_confidence: Probability
    mttr_estimate_hours: Hours
    resolved_at: AwareDatetime | None = None
    actual_mttr_hours: Hours | None = None
    diagnosis_confirmed: bool | None = None
    assumptions: tuple[AssumptionSpec, ...] = ()
    telemetry: dict[str, Metric] = Field(default_factory=dict)

    @property
    def reviewed(self) -> bool:
        """Whether a person has said if the diagnosis was right."""
        return self.diagnosis_confirmed is not None


def load_reports(path: Path) -> tuple[RcaReport, ...]:
    """Read a JSONL file of reports.

    Args:
        path: One JSON object per line. Blank lines are skipped.

    Returns:
        The reports, in file order.

    Raises:
        SreError: if a line is not valid JSON or not a valid report.
    """
    reports: list[RcaReport] = []
    for number, line in enumerate(path.read_text(encoding="utf-8").splitlines(), start=1):
        if not line.strip():
            continue
        try:
            raw = json.loads(line, parse_float=Decimal)
            reports.append(RcaReport.model_validate(raw))
        except ValueError as error:
            message = f"{path.name}:{number}: {error}"
            raise SreError(message) from error
    return tuple(reports)
