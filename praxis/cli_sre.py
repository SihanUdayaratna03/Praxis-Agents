"""`praxis sre report`: how far to trust an RCA agent, from its reviewed history.

Reads a JSONL file of reports and makes no model call. Its own module for the
reason `praxis.cli_calibrate` is.
"""

from __future__ import annotations

from collections import Counter
from collections.abc import Sequence
from decimal import ROUND_HALF_UP, Decimal
from pathlib import Path
from typing import Annotated

import typer
from rich.console import Console
from rich.table import Table

from praxis.sre.report import RcaReport, SreError, load_reports
from praxis.sre.trust import Standing, Trust, diagnosis_trust, mttr_bias
from praxis.sre.verify import Check, check_report

console = Console()

DEFAULT_PATH = Path("docs/dogfood/sre/rca_reports.jsonl")


def sre_report(
    path: Annotated[Path, typer.Option(help="JSONL file of RCA reports.")] = DEFAULT_PATH,
) -> None:
    """Print diagnosis trust, MTTR bias and assumption outcomes."""
    try:
        reports = load_reports(path)
    except (OSError, SreError) as error:
        console.print(f"[red]Could not read {path}:[/red] {error}")
        raise typer.Exit(code=1) from error

    console.print(f"{len(reports)} reports from {path}\n")
    trust = diagnosis_trust(reports)
    console.print("[bold]Is the stated confidence right?[/bold]")
    for row in trust:
        console.print(f"  {row.sentence()}")
    _print_next(trust)

    console.print("\n[bold]Do its time-to-mitigate estimates run short?[/bold]")
    for factor in mttr_bias(reports):
        console.print(f"  {factor.describe()}")

    console.print("\n[bold]Did the assumptions hold?[/bold]")
    _print_checks(reports)


def _print_next(trust: Sequence[Trust]) -> None:
    for row in trust:
        if row.standing is Standing.MEASURED:
            console.print(
                f"  next {row.alert_class} report: show {_pct(row.calibrated)}"
                f" instead of {_pct(row.mean_stated)}"
            )


def _pct(value: Decimal | None) -> str:
    return "n/a" if value is None else f"{(value * 100).quantize(Decimal(1), ROUND_HALF_UP)}%"


def _print_checks(reports: Sequence[RcaReport]) -> None:
    checks = [c for report in reports for c in check_report(report)]
    counts = Counter(c.result for c in checks)
    table = Table("result", "count")
    for result in Check:
        table.add_row(result.value, str(counts[result]))
    console.print(table)
    console.print("  unverifiable is never counted as held.")
