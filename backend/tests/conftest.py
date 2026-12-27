"""Pytest fixtures providing an isolated seeded SQLite test DB and FastAPI TestClient."""

from __future__ import annotations

import os
import sys
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

PROJECT_ROOT = Path(__file__).resolve().parents[2]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

# Configure isolated test DB BEFORE importing app modules
TEST_DB = PROJECT_ROOT / "backend" / "tests" / "_test_twiggy.db"
if TEST_DB.exists():
    TEST_DB.unlink()
os.environ["DATABASE_URL"] = f"sqlite:///{TEST_DB.as_posix()}"
os.environ["SECRET_KEY"] = "test-secret-key-at-least-32-characters-long!"
os.environ["APP_ENV"] = "test"
os.environ["GEMINI_API_KEY"] = ""
os.environ["RATE_LIMIT_PER_MINUTE"] = "1000"

from backend.app.database import SessionLocal, init_db  # noqa: E402
from backend.app.main import app  # noqa: E402
from backend.pipeline.seed_database import seed_database  # noqa: E402


@pytest.fixture(scope="session", autouse=True)
def _setup_test_db():
    init_db()
    with SessionLocal() as db:
        seed_database(db, include_demo_users=True)
    yield
    if TEST_DB.exists():
        try:
            TEST_DB.unlink()
        except OSError:
            pass


@pytest.fixture(scope="session")
def client(_setup_test_db):
    with TestClient(app) as tc:
        yield tc


@pytest.fixture()
def db_session():
    with SessionLocal() as db:
        yield db


def auth_headers(client: TestClient, email: str, password: str) -> dict[str, str]:
    resp = client.post("/api/auth/login", json={"email": email, "password": password})
    assert resp.status_code == 200, resp.text
    token = resp.json()["access_token"]
    return {"Authorization": f"Bearer {token}"}
