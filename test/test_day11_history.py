from datetime import datetime, timezone

import pytest
from sqlalchemy.dialects import postgresql
from sqlalchemy.exc import SQLAlchemyError

from app.models import Scan
from app.scan_repository import get_scan, list_scans


def make_scan(scan_id="scan-test-001"):
    return Scan(
        scan_id=scan_id,
        url_raw="https://example.com/",
        url_canonical="https://example.com/",
        risk_score=0.004339,
        label_result="normal",
        request_source="api",
        model_version="day06-random-forest-v1",
        created_at=datetime(2026, 11, 21, 10, 0, tzinfo=timezone.utc),
    )


def test_empty_history_returns_200_and_empty_list(client, monkeypatch):
    monkeypatch.setattr(
        "app.main.get_scan_history",
        lambda session, limit, offset: [],
    )

    response = client.get("/api/scans")

    assert response.status_code == 200
    assert response.json() == []


def test_history_forwards_limit_and_offset(client, monkeypatch):
    captured = {}

    def fake_get_scan_history(session, limit, offset):
        captured["limit"] = limit
        captured["offset"] = offset
        return []

    monkeypatch.setattr(
        "app.main.get_scan_history",
        fake_get_scan_history,
    )

    response = client.get(
        "/api/scans",
        params={"limit": 5, "offset": 10},
    )

    assert response.status_code == 200
    assert captured == {"limit": 5, "offset": 10}


def test_negative_offset_returns_422(client):
    response = client.get(
        "/api/scans",
        params={"offset": -1},
    )

    assert response.status_code == 422
    assert response.json()["detail"][0]["loc"] == ["query", "offset"]


def test_existing_scan_detail_returns_200(client, monkeypatch):
    scan = make_scan()
    monkeypatch.setattr(
        "app.main.get_scan_detail",
        lambda session, scan_id: scan,
    )

    response = client.get("/api/scans/scan-test-001")

    assert response.status_code == 200
    assert response.json()["scan_id"] == "scan-test-001"


def test_scan_detail_serializes_naive_utc_timestamp_with_offset(client, monkeypatch):
    scan = make_scan()
    scan.created_at = datetime(2026, 11, 21, 10, 0)
    monkeypatch.setattr(
        "app.main.get_scan_detail",
        lambda session, scan_id: scan,
    )

    response = client.get("/api/scans/scan-test-001")

    assert response.status_code == 200
    assert response.json()["created_at"] == "2026-11-21T10:00:00+00:00"


def test_missing_scan_detail_returns_404(client, monkeypatch):
    monkeypatch.setattr(
        "app.main.get_scan_detail",
        lambda session, scan_id: None,
    )

    response = client.get("/api/scans/scan-does-not-exist")

    assert response.status_code == 404
    assert response.json()["detail"] == "扫描记录不存在"


def test_history_database_error_returns_503(client, monkeypatch):
    def raise_database_error(session, limit, offset):
        raise SQLAlchemyError("database unavailable")

    monkeypatch.setattr(
        "app.main.get_scan_history",
        raise_database_error,
    )

    response = client.get("/api/scans")

    assert response.status_code == 503
    assert response.json()["detail"] == "扫描历史查询失败，请稍后重试"


def test_detail_database_error_returns_503(client, monkeypatch):
    def raise_database_error(session, scan_id):
        raise SQLAlchemyError("database unavailable")

    monkeypatch.setattr(
        "app.main.get_scan_detail",
        raise_database_error,
    )

    response = client.get("/api/scans/scan-001")

    assert response.status_code == 503
    assert response.json()["detail"] == "扫描记录查询失败，请稍后重试"


class FakeScalarResult:
    def __init__(self, rows):
        self.rows = rows

    def all(self):
        return self.rows


class RecordingSession:
    def __init__(self, rows=None):
        self.rows = rows or []
        self.statement = None
        self.get_call = None

    def scalars(self, statement):
        self.statement = statement
        return FakeScalarResult(self.rows)

    def get(self, model, scan_id):
        self.get_call = (model, scan_id)
        return self.rows[0] if self.rows else None


def test_list_scans_builds_ordered_paginated_query():
    session = RecordingSession()

    result = list_scans(session, limit=2, offset=4)
    sql = str(
        session.statement.compile(
            dialect=postgresql.dialect(),
            compile_kwargs={"literal_binds": True},
        )
    )

    assert result == []
    assert "ORDER BY scans.created_at DESC, scans.scan_id DESC" in sql
    assert "LIMIT 2 OFFSET 4" in sql


def test_get_scan_queries_by_primary_key():
    expected = make_scan()
    session = RecordingSession(rows=[expected])

    result = get_scan(session, "scan-test-001")

    assert result is expected
    assert session.get_call == (Scan, "scan-test-001")
