from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy import select
from app.models import Scan

def save_scan(session, scan):
    try:
        session.add(scan)
        session.commit()
        session.refresh(scan)
        return scan
    except SQLAlchemyError:
        session.rollback()
        raise

def list_scans(session, limit, offset):
    statement = (
        select(Scan)
        .order_by(Scan.created_at.desc(), Scan.scan_id.desc())
        .offset(offset)
        .limit(limit)
    )

    return session.scalars(statement).all()

def get_scan(session, scan_id):
    return session.get(Scan, scan_id)
