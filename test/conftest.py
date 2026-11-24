from datetime import datetime, timezone

import pytest
from fastapi.testclient import TestClient

from app.database import get_db
from app.main import app


class FakeSession:
    def add(self, scan):
        pass

    def commit(self):
        pass

    def refresh(self, scan):
        scan.created_at = datetime.now(timezone.utc)

    def rollback(self):
        pass

    def close(self):
        pass


@pytest.fixture
def client():
    def override_get_db():
        yield FakeSession()

    app.dependency_overrides[get_db] = override_get_db

    with TestClient(
        app,
        raise_server_exceptions=False,
    ) as test_client:
        yield test_client

    app.dependency_overrides.clear()