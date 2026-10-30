from fastapi import FastAPI, HTTPException, Query
from pydantic import BaseModel
from urllib.parse import urlsplit, urlunsplit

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
    parts = urlsplit(payload.url)

    scheme = parts.scheme.lower()
    host = parts.hostname or ""

    if scheme not in ("http","https"):
        raise HTTPException(
            status_code=400,
            detail="业务规则不允许，请使用http/https",
        )
    if not host:
        raise HTTPException(
            status_code=400,
            detail="请求结构不完整，域名不能为空，请重新输入",
        )

    try:
        port = parts.port
    except ValueError:
        raise HTTPException(
            status_code=400,
            detail="URL端口不合法",
        )from None


    if scheme == "https":
        default_port = 443
    elif scheme == "http":
        default_port = 80
    else:
        default_port = None

    if port is None or port == default_port:
        netloc = host
    else:
        netloc = f"{host}:{port}"

    path = parts.path or "/"

    canonical = urlunsplit(
        (scheme, netloc, path, parts.query, "")
    )

    return {
        "url_raw": payload.url,
        "url_canonical": canonical,
        "domain": host,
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
