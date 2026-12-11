import time
from contextlib import asynccontextmanager
from uuid import uuid4

from fastapi import Depends, FastAPI, HTTPException, Query, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from sqlalchemy.exc import SQLAlchemyError

from app.audit import (
    configure_audit_logging,
    log_scan_completed,
    log_scan_failed,
)
from app.database import get_db
from app.model_loader import load_model
from app.prediction_service import build_key_features
from app.rate_limit import check_rate_limit, reset_rate_limit
from app.scan_service import get_scan_detail, get_scan_history, perform_scan
from app.schemas import ScanExplanationResponse, ScanRequest, ScanResponse

@asynccontextmanager
async def lifespan(app: FastAPI):
    configure_audit_logging()
    reset_rate_limit()
    app.state.model = load_model()
    yield


MAX_REQUEST_BODY_BYTES = 16 * 1024
app = FastAPI(title="URL Risk Lab", version="0.3.0", lifespan=lifespan)


@app.middleware("http")
async def limit_request_body_size(request: Request, call_next):
    content_length = request.headers.get("content-length")

    if content_length is not None:
        try:
            size = int(content_length)
        except ValueError:
            return JSONResponse(
                status_code=400,
                content={"detail": "Content-Length 不合法"},
            )

        if size > MAX_REQUEST_BODY_BYTES:
            return JSONResponse(
                status_code=413,
                content={"detail": "请求体过大，最多 16 KiB"},
            )

    return await call_next(request)


@app.middleware("http")
async def enforce_scan_rate_limit(request: Request, call_next):
    if request.method == "POST" and request.url.path == "/api/scan":
        client_key = request.client.host if request.client else "unknown"
        allowed, retry_after = check_rate_limit(client_key)

        if not allowed:
            return JSONResponse(
                status_code=429,
                headers={"Retry-After": str(retry_after)},
                content={"detail": "请求过于频繁，请稍后再试"},
            )

    return await call_next(request)


app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://127.0.0.1:5173"],
    allow_methods=["GET", "POST"],
    allow_headers=["Content-Type"],
)


@app.middleware("http")
async def add_request_id(request: Request, call_next):
    request_id = f"req-{uuid4().hex}"
    request.state.request_id = request_id

    response = await call_next(request)
    response.headers["X-Request-ID"] = request_id
    return response


@app.get("/health")
def health_check():
    return {"status": "ok"}


@app.get("/api/ping")
def ping():
    return {"message": "pong"}


@app.post("/api/scan", response_model=ScanExplanationResponse)
def post_scan(
    payload: ScanRequest,
    request: Request,
    session=Depends(get_db),
):
    started_at = time.perf_counter()
    try:
        saved_scan = perform_scan(
            session=session,
            model=request.app.state.model,
            raw_url=payload.url,
        )
        key_features = build_key_features(
            request.app.state.model,
            saved_scan.url_canonical,
        )

        duration_ms = int((time.perf_counter() - started_at) * 1000)

        log_scan_completed(
            request_id=request.state.request_id,
            scan_id=saved_scan.scan_id,
            status_code=200,
            label_result=saved_scan.label_result,
            risk_score=saved_scan.risk_score,
            request_source=saved_scan.request_source,
            model_version=saved_scan.model_version,
            duration_ms=duration_ms,
        )
    except ValueError as error:
        duration_ms = int((time.perf_counter() - started_at) * 1000)
        log_scan_failed(
            request_id=request.state.request_id,
            status_code=400,
            error_type="invalid_url",
            duration_ms=duration_ms,
        )
        raise HTTPException(
            status_code=400,
            detail=str(error),
        ) from None
    except SQLAlchemyError:
        duration_ms = int((time.perf_counter() - started_at) * 1000)
        log_scan_failed(
            request_id=request.state.request_id,
            status_code=503,
            error_type="database_write",
            duration_ms=duration_ms,
        )
        raise HTTPException(
            status_code=503,
            detail="扫描结果保存失败，请稍后重试",
        ) from None

    return ScanExplanationResponse(
        scan_id=saved_scan.scan_id,
        url_raw=saved_scan.url_raw,
        url_canonical=saved_scan.url_canonical,
        risk_score=saved_scan.risk_score,
        label_result=saved_scan.label_result,
        request_source=saved_scan.request_source,
        model_version=saved_scan.model_version,
        created_at=saved_scan.created_at,
        key_features=key_features,
    )


@app.get("/api/scans", response_model=list[ScanResponse])
def get_scans(
    limit: int = Query(default=2, ge=1, le=10),
    offset: int = Query(default=0, ge=0),
    session=Depends(get_db),
):
    try:
        return get_scan_history(session, limit, offset)
    except SQLAlchemyError:
        raise HTTPException(
            status_code=503,
            detail="扫描历史查询失败，请稍后重试",
        ) from None


@app.get("/api/scans/{scan_id}", response_model=ScanResponse)
def get_scan(scan_id: str, session=Depends(get_db)):
    try:
        scan = get_scan_detail(session, scan_id)
    except SQLAlchemyError:
        raise HTTPException(
            status_code=503,
            detail="扫描记录查询失败，请稍后重试",
        ) from None

    if scan is None:
        raise HTTPException(
            status_code=404,
            detail="扫描记录不存在",
        )

    return scan
