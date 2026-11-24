from uuid import uuid4

from app.model_loader import MODEL_VERSION
from app.models import Scan
from app.prediction_service import predict_url
from app.scan_repository import get_scan, list_scans, save_scan
from app.url_utils import normalize_url


def perform_scan(session, model, raw_url):
    canonical_url = normalize_url(raw_url)
    risk_score, label_result = predict_url(
        model,
        canonical_url,
    )

    scan = Scan(
        scan_id=f"scan-{uuid4().hex}",
        url_raw=raw_url,
        url_canonical=canonical_url,
        risk_score=risk_score,
        label_result=label_result,
        request_source="api",
        model_version=MODEL_VERSION,
    )

    return save_scan(session, scan)

def get_scan_history(session, limit, offset):
    return list_scans(session, limit, offset)

def get_scan_detail(session, scan_id):
    return get_scan(session, scan_id)
