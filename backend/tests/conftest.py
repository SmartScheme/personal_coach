import pytest

from app.core.config import settings


@pytest.fixture(autouse=True)
def production_like_settings(monkeypatch):
    """Testlar ildizdagi .env ga bog'liq bo'lmasin: auth bypass o'chiq, webhook siri aniq."""
    monkeypatch.setattr(settings, "ENVIRONMENT", "production")
    monkeypatch.setattr(settings, "WEBHOOK_SECRET", "test-secret")
