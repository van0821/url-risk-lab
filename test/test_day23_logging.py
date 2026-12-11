import json
import logging
from datetime import datetime

def test_successful_scan_emits_audit_event(client, caplog):
    with caplog.at_level(logging.INFO, logger="app.audit"):
        response = client.post(
            "/api/scan",
            json={"url": "https://example.com/day23-log"},
        )

    events = [
        json.loads(record.message)
        for record in caplog.records
        if record.name == "app.audit"
    ]

    assert response.status_code == 200
    assert len(events) == 1

    event = events[0]
    assert event["event"] == "scan_completed"
    assert event["request_id"] == response.headers["X-Request-ID"]
    assert event["scan_id"] == response.json()["scan_id"]

def test_health_response_includes_request_id(client):
    response = client.get("/health")

    request_id = response.headers.get("X-Request-ID")
    assert request_id is not None
    assert request_id.startswith("req-")

def test_oversized_body_response_includes_request_id(client):
    response = client.post(
        "/api/scan",
        json={
            "url": "https://example.com/",
            "padding": "a" * (20 * 1024),
        },
    )

    assert response.status_code == 413
    assert response.headers["X-Request-ID"].startswith("req-")

def test_scan_audit_event_contains_safe_metadata(client, caplog):
    raw_url = "https://example.com/day23-private?token=url-secret"
    authorization = "Bearer authorization-secret"
    cookie = "session=cookie-secret"

    with caplog.at_level(logging.INFO, logger="app.audit"):
        response = client.post(
            "/api/scan",
            json={"url": raw_url},
            headers={
                "Authorization": authorization,
                "Cookie": cookie,
            },
        )

    records = [
        record
        for record in caplog.records
        if record.name == "app.audit"
    ]
    assert len(records) == 1

    event = json.loads(records[0].message)
    expected_fields = {
        "timestamp",
        "event",
        "request_id",
        "scan_id",
        "status_code",
        "label_result",
        "risk_score",
        "request_source",
        "model_version",
        "duration_ms",
    }

    assert set(event) == expected_fields
    assert event["event"] == "scan_completed"
    assert event["status_code"] == 200
    assert event["request_source"] == "api"
    assert event["duration_ms"] >= 0
    assert datetime.fromisoformat(event["timestamp"]).tzinfo is not None

    serialized_event = json.dumps(event, ensure_ascii=False)
    assert raw_url not in serialized_event
    assert "url-secret" not in serialized_event
    assert authorization not in serialized_event
    assert cookie not in serialized_event
    assert "url_raw" not in event
    assert "url_canonical" not in event

def test_failed_scan_emits_safe_audit_event(client, caplog):
    raw_url = "ftp://example.com/private?token=failure-secret"
    authorization = "Bearer failure-authorization"
    cookie = "session=failure-cookie"

    with caplog.at_level(logging.INFO, logger="app.audit"):
        response = client.post(
            "/api/scan",
            json={"url": raw_url},
            headers={
                "Authorization": authorization,
                "Cookie": cookie,
            },
        )

    assert response.status_code == 400

    records = [
        record
        for record in caplog.records
        if record.name == "app.audit"
    ]
    assert len(records) == 1

    event = json.loads(records[0].message)
    expected_fields = {
        "timestamp",
        "event",
        "request_id",
        "status_code",
        "error_type",
        "duration_ms",
    }

    assert set(event) == expected_fields
    assert event["event"] == "scan_failed"
    assert event["request_id"] == response.headers["X-Request-ID"]
    assert event["status_code"] == 400
    assert event["error_type"] == "invalid_url"
    assert event["duration_ms"] >= 0

    serialized_event = json.dumps(event, ensure_ascii=False)
    assert raw_url not in serialized_event
    assert "failure-secret" not in serialized_event
    assert authorization not in serialized_event
    assert cookie not in serialized_event

from sqlalchemy.exc import SQLAlchemyError


def test_database_failure_emits_safe_audit_event(
    client,
    caplog,
    monkeypatch,
):
    raw_url = "https://example.com/day23-db-failure?token=db-secret"

    def fake_perform_scan(*args, **kwargs):
        raise SQLAlchemyError("password=database-secret")

    monkeypatch.setattr(
        "app.main.perform_scan",
        fake_perform_scan,
    )

    with caplog.at_level(logging.INFO, logger="app.audit"):
        response = client.post(
            "/api/scan",
            json={"url": raw_url},
        )

    assert response.status_code == 503

    records = [
        record
        for record in caplog.records
        if record.name == "app.audit"
    ]
    assert len(records) == 1

    event = json.loads(records[0].message)
    assert set(event) == {
        "timestamp",
        "event",
        "request_id",
        "status_code",
        "error_type",
        "duration_ms",
    }
    assert event["event"] == "scan_failed"
    assert event["request_id"] == response.headers["X-Request-ID"]
    assert event["status_code"] == 503
    assert event["error_type"] == "database_write"
    assert event["duration_ms"] >= 0

    serialized_event = json.dumps(event, ensure_ascii=False)
    assert raw_url not in serialized_event
    assert "db-secret" not in serialized_event
    assert "database-secret" not in serialized_event

def test_audit_logger_is_enabled_at_info_level(client):
    audit_logger = logging.getLogger("app.audit")
    assert audit_logger.isEnabledFor(logging.INFO)
