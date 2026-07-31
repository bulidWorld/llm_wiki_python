import os
from pathlib import Path

import pytest
from fastapi.testclient import TestClient


TEST_ROOT = Path(__file__).resolve().parent.parent / ".test-data"
TEST_DB = TEST_ROOT / "test.db"
TEST_STORAGE = TEST_ROOT / "storage"

TEST_ROOT.mkdir(parents=True, exist_ok=True)
TEST_STORAGE.mkdir(parents=True, exist_ok=True)

os.environ["DATABASE_URL"] = f"sqlite:///{TEST_DB}"
os.environ["STORAGE_ROOT"] = str(TEST_STORAGE)
os.environ.pop("ANTHROPIC_API_KEY", None)

from app.db.init_db import init_db  # noqa: E402
from app.db.session import Base, engine  # noqa: E402
from app.main import app  # noqa: E402


@pytest.fixture()
def client() -> TestClient:
    Base.metadata.drop_all(bind=engine)
    init_db()
    with TestClient(app) as test_client:
        yield test_client
