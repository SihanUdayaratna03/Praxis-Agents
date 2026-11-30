"""The Terraform is public, so it must carry no identifiers and no cost traps."""

from __future__ import annotations

import re
from pathlib import Path

import praxis

REPO = Path(praxis.__file__).resolve().parent.parent
TF = REPO / "deploy" / "aws" / "terraform"
FILES = sorted([*TF.glob("*.tf"), *TF.glob("*.example"), REPO / "scripts/teardown-aws.sh"])


def test_no_account_ids_or_real_addresses():
    """A 12-digit id, a concrete ARN or an e-mail would leak into a public repo."""
    for path in FILES:
        text = path.read_text(encoding="utf-8")
        assert not re.search(r"\b\d{12}\b", text), path.name
        assert not re.search(r"arn:aws:[a-z0-9-]+:[a-z0-9-]*:\d+:", text), path.name
        emails = re.findall(r"[\w.+-]+@[\w-]+\.[\w.]+", text)
        assert all(e.endswith("@example.com") for e in emails), path.name


def test_the_three_personal_variables_have_no_default():
    """Region, API allow-list and budget address are the user's, never ours."""
    text = (TF / "variables.tf").read_text(encoding="utf-8")
    for name in ("region", "api_allowed_cidrs", "budget_email", "github_repository"):
        block = re.search(rf'variable "{name}" \{{(.*?)\n\}}', text, re.DOTALL)
        assert block is not None, name
        assert "default" not in block.group(1), name


def test_the_api_is_never_open_to_the_world_by_default():
    text = (TF / "variables.tf").read_text(encoding="utf-8")
    assert "0.0.0.0/0" not in text


def test_a_budget_alarm_and_a_teardown_ship_with_the_cluster():
    assert "aws_budgets_budget" in (TF / "budget.tf").read_text(encoding="utf-8")
    script = (REPO / "scripts" / "teardown-aws.sh").read_text(encoding="utf-8")
    assert script.index("LoadBalancer") < script.index("destroy")


def test_nodes_are_spot_and_no_static_keys_exist():
    eks = (TF / "eks.tf").read_text(encoding="utf-8")
    assert 'capacity_type  = "SPOT"' in eks
    assert "aws_iam_access_key" not in "".join(p.read_text(encoding="utf-8") for p in FILES)
