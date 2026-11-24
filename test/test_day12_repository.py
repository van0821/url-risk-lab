from app.scan_repository import save_scan
import pytest
from sqlalchemy.exc import SQLAlchemyError

class RecordingSession:
    def __init__(self):
        self.calls = []

    def add(self, scan):
        # 记录 add
        self.calls.append(("add", scan))

    def commit(self):
        # 记录 commit
        self.calls.append(("commit",))

    def refresh(self, scan):
        # 记录 refresh
        self.calls.append(("refresh", scan))

    def rollback(self):
        self.calls.append(("rollback",))

class FailingCommitSession(RecordingSession):
    def __init__(self):
        super().__init__()
        self.error = SQLAlchemyError("commit failed")

    def commit(self):
        self.calls.append(("commit",))
        raise self.error

def test_save_scan_success_order():
    session = RecordingSession()
    scan = object()

    result = save_scan(session, scan)


    assert result is scan
    assert session.calls == [
        ("add", scan),
        ("commit",),
        ("refresh", scan),
    ]

def test_save_scan_rolls_back_and_reraises_on_commit_error():
    session = FailingCommitSession()
    scan = object()

    with pytest.raises(SQLAlchemyError) as exc_info:
        save_scan(session, scan)

    assert exc_info.value is session.error
    assert session.calls == [
        ("add", scan),
        ("commit", ),
        ("rollback", ),
    ]
