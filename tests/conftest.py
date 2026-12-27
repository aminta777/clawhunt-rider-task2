"""Pytest fixtures for the ClawHunt 1807 task 2/5 MVP contract tests.

Fresh temp SQLite DB per session; the REAL backend app is served with
its DB dependency overridden to the test DB. The DATABASE_URL env var
must be set before the app is imported (engine binds at import).
"""
from __future__ import annotations

import os
import sys
from pathlib import Path

import pytest

REPO_ROOT = Path(__file__).resolve().parent.parent
for _p in (str(REPO_ROOT), str(REPO_ROOT / "backend")):
    if _p not in sys.path:
        sys.path.insert(0, _p)


@pytest.fixture(scope="session")
def test_db(tmp_path_factory):
    db_path = tmp_path_factory.mktemp("clawhunt-test-db") / "test.db"
    db_url = f"sqlite:///{db_path}"
    os.environ["DATABASE_URL"] = db_url

    from sqlalchemy import create_engine
    from sqlalchemy.orm import sessionmaker

    from backend.app.main import app
    from backend.app.database import get_db
    from backend.app.models import Base
    from backend.app.services.seed import seed_stations_and_policies

    engine = create_engine(db_url, connect_args={"check_same_thread": False})
    Base.metadata.create_all(engine)
    TestingSession = sessionmaker(bind=engine, autoflush=False, autocommit=False)
    with TestingSession() as session:
        seed_stations_and_policies(session)

    def _test_get_db():
        db = TestingSession()
        try:
            yield db
        finally:
            db.close()

    app.dependency_overrides[get_db] = _test_get_db
    yield {"engine": engine, "app": app, "db_url": db_url}


@pytest.fixture(scope="session")
def client(test_db):
    from fastapi.testclient import TestClient

    with TestClient(test_db["app"]) as c:
        yield c


@pytest.fixture(scope="session")
def db_engine(test_db):
    return test_db["engine"]
