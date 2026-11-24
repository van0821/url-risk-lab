from uuid import uuid4

from sqlalchemy import select

from app.database import SessionLocal
from app.models import Scan


scan_id = f"orm-demo-{uuid4().hex}"

new_scan = Scan(
    scan_id=scan_id,
    url_raw="https://example.net/orm-test",
    url_canonical="https://example.net/orm-test",
    risk_score=0.42,
    label_result="normal",
    request_source="api",
    model_version="day09-orm-demo",
)

with SessionLocal.begin() as session:
    session.add(new_scan)

with SessionLocal() as session:
    saved_scan = session.scalar(
        select(Scan).where(Scan.scan_id == scan_id)
    )

if saved_scan is None:
    raise RuntimeError("ORM 插入后没有查询到记录")

print(saved_scan.scan_id)
print(saved_scan.risk_score)
print(saved_scan.label_result)
print(saved_scan.created_at)