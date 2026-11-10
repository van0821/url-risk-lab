from urllib.parse import urlsplit

from fastapi import FastAPI, HTTPException, Query
from pydantic import BaseModel

from app.url_utils import normalize_url


class ScanRequest(BaseModel):
    url: str


app = FastAPI(title="URL Risk Lab", version="0.1.0")


@app.get("/health")
def health_check():
    return {"status": "ok"}


@app.get("/api/ping")
def ping():
    return {"message": "pong"}


@app.post("/api/scan")
def post_scan(payload: ScanRequest):
    try:
        canonical = normalize_url(payload.url)
    except ValueError as error:
        raise HTTPException(
            status_code=400,
            detail=str(error),
        ) from None

    domain = urlsplit(canonical).hostname or ""

    return {
        "url_raw": payload.url,
        "url_canonical": canonical,
        "domain": domain,
        "url_length": len(canonical),
        "risk_score": 0.2,
        "label": "safe",
    }


@app.get("/api/scans")
def get_scans(limit: int = Query(default=2, ge=1, le=10)):
    scans = [
        {"id": "get_scan_001",
         "risk_score": 0.4,
         "label": "safe",
         "top_features": [
             {
                 "name": "url_length",
                 "impact": 0.8
             }
         ],
         },
        {"id": "get_scan_002",
         "risk_score": 0.6,
         "label": "safe",
         "top_features": [
             {
                 "name": "having_IP",
                 "impact": 0.7
             }
         ],
         }
    ]

    return scans[:limit]
