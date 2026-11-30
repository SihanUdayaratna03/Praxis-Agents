"""`/api/sre` over the shipped fixtures and over a broken file.

The page must show a refusal as a refusal, and a missing file as an answer.
"""

from __future__ import annotations

from collections.abc import Iterator
from pathlib import Path

import pytest
from fastapi.testclient import TestClient
from praxis.store.repository import Repository
from praxis.web.server import create_app

REPORTS = Path(__file__).resolve().parents[2] / "docs" / "dogfood" / "sre" / "rca_reports.jsonl"


def client_for(repository: Repository, path: Path) -> TestClient:
    return TestClient(create_app(repository, provider="mock", sre_reports=path))


@pytest.fixture
def sre_client(repository: Repository) -> Iterator[TestClient]:
    with client_for(repository, REPORTS) as test_client:
        yield test_client


def test_the_fixtures_come_back_grouped_and_checked(sre_client: TestClient):
    body = sre_client.get("/api/sre").json()
    assert body["available"] is True
    assert len(body["incidents"]) == 14
    assert body["groups"]
    assert sum(body["outcomes"].values()) == sum(len(i["checks"]) for i in body["incidents"])


def test_a_group_with_too_few_reviews_has_no_number(sre_client: TestClient):
    groups = sre_client.get("/api/sre").json()["groups"]
    for group in groups:
        if group["reviewed"] < 5:
            assert group["measured"] is False
            assert group["hit_rate"] is None
        else:
            assert group["measured"] is True


def test_a_missing_file_is_an_answer_not_an_error(repository: Repository, tmp_path: Path):
    with client_for(repository, tmp_path / "nope.jsonl") as test_client:
        response = test_client.get("/api/sre")
    assert response.status_code == 200
    assert response.json()["available"] is False
    assert response.json()["source"] == "nope.jsonl"


def test_a_broken_file_is_an_answer_not_an_error(repository: Repository, tmp_path: Path):
    bad = tmp_path / "bad.jsonl"
    bad.write_text("{not json\n", encoding="utf-8")
    with client_for(repository, bad) as test_client:
        body = test_client.get("/api/sre").json()
    assert body["available"] is False
    assert body["error"]


def test_the_endpoint_only_reads(sre_client: TestClient):
    assert sre_client.post("/api/sre").status_code == 405
