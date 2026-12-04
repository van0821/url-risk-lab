from contextlib import asynccontextmanager
from fastapi import Depends, FastAPI, HTTPException, Query, Request
from sqlalchemy.exc import SQLAlchemyError
from app.database import get_db
from app.model_loader import load_model
from app.scan_service import (get_scan_detail, get_scan_history, perform_scan)
from app.schemas import ScanRequest, ScanResponse, ScanExplanationResponse
from fastapi.middleware.cors import CORSMiddleware
from app.prediction_service import build_key_features



@asynccontextmanager
async def lifespan(app:FastAPI):
    app.state.model = load_model()
    yield

app = FastAPI(title="URL Risk Lab", version="0.3.0", lifespan=lifespan)
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://127.0.0.1:5173"],
    allow_methods=["GET", "POST"],
    allow_headers=["Content-Type"],
)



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
    except ValueError as error:
        raise HTTPException(
            status_code=400,
            detail=str(error),
        ) from None
    except SQLAlchemyError:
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
