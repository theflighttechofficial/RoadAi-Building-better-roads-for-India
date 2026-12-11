"""Shared test fixtures."""

from __future__ import annotations

import pytest
from fastapi.testclient import TestClient

from bumpahead.server.app import create_app


@pytest.fixture
def db_path(tmp_path):
    """A fresh SQLite file per test."""
    return tmp_path / "test.db"


@pytest.fixture
def client(db_path):
    """API client on a fresh database."""
    with TestClient(create_app(db_path)) as c:
        yield c
