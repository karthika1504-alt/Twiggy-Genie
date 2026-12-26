"""Shared pytest fixtures for Twiggy Genie unit, integration, and security tests."""

from __future__ import annotations

import sys
from pathlib import Path
import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

BACKEND_ROOT = Path(__file__).resolve().parents[1] / "backend"
if str(BACKEND_ROOT) not in sys.path:
    sys.path.insert(0, str(BACKEND_ROOT))

from app.db.base import Base
from app.db.seed import seed_database


@pytest.fixture()
def db_session():
    """Isolated in-memory SQLite session seeded with the exact R001-R120 / D0001-D3000 dataset."""
    engine = create_engine("sqlite:///:memory:", future=True)
    Base.metadata.create_all(bind=engine)
    TestingSession = sessionmaker(bind=engine, autoflush=False, autocommit=False, expire_on_commit=False)
    with TestingSession() as session:
        seed_database(session)
        yield session
    engine.dispose()
