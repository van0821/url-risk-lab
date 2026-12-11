import json
import logging
from datetime import datetime, timezone

audit_logger = logging.getLogger("app.audit")


def log_scan_completed(
    request_id,
    scan_id,
    status_code,
    label_result,
    risk_score,
    request_source,
    model_version,
    duration_ms,
):
    event = {
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "event": "scan_completed",
        "request_id": request_id,
        "scan_id": scan_id,
        "status_code": status_code,
        "label_result": label_result,
        "risk_score": risk_score,
        "request_source": request_source,
        "model_version": model_version,
        "duration_ms": duration_ms,
    }
    audit_logger.info(json.dumps(event, ensure_ascii=False))


def log_scan_failed(
    request_id,
    status_code,
    error_type,
    duration_ms,
):
    event = {
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "event": "scan_failed",
        "request_id": request_id,
        "status_code": status_code,
        "error_type": error_type,
        "duration_ms": duration_ms,
    }
    audit_logger.info(json.dumps(event, ensure_ascii=False))


def configure_audit_logging():
    logging.basicConfig(
        level=logging.INFO,
        format="%(message)s",
    )
    audit_logger.setLevel(logging.INFO)
