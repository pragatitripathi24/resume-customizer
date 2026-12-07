"""Shared fixtures. Environment is set before the app is imported."""

import os

os.environ.setdefault("GEMINI_API_KEY", "")
os.environ.setdefault("GEMINI_MODEL", "gemini-3.8-flash")
os.environ.setdefault("FRONTEND_URL", "http://localhost:3000")
os.environ.setdefault("MAX_FILE_SIZE_MB", "10")
os.environ.setdefault("RATE_LIMIT_PER_MINUTE", "1000")

import pytest
from fastapi.testclient import TestClient

from app.config import get_settings
from app.core.rate_limit import reset_rate_limits
from app.main import app


@pytest.fixture(autouse=True)
def _reset_limits():
    reset_rate_limits()
    get_settings.cache_clear()
    yield
    reset_rate_limits()
    get_settings.cache_clear()


@pytest.fixture
def client():
    return TestClient(app, raise_server_exceptions=False)
