import pytest
from fastapi.testclient import TestClient

from app.main import app

# Lifespan (DB/bot) ishga tushmaydi: `with` ishlatilmaydi. Auth DB'ga tushishdan oldin rad etadi.
client = TestClient(app)

PROTECTED = [
    ("GET", "/api/v1/users/profile"),
    ("GET", "/api/v1/users/archetypes"),
    ("POST", "/api/v1/users/update-settings"),
    ("GET", "/api/v1/workouts/today"),
    ("GET", "/api/v1/workouts/heatmap"),
    ("POST", "/api/v1/workouts/swap?current_weight=100&current_eq=barbell&target_eq=dumbbell"),
    ("GET", "/api/v1/nutrition/today"),
    ("GET", "/api/v1/nutrition/fridge-recipe?ingredients=egg"),
    ("GET", "/api/v1/arena/status"),
    ("GET", "/api/v1/coach/students"),
    ("GET", "/api/v1/workouts/modes"),
    ("GET", "/api/v1/payments/config"),
    ("POST", "/api/v1/payments/stars/invoice"),
]


@pytest.mark.parametrize("method,path", PROTECTED)
def test_requires_init_data(method, path):
    assert client.request(method, path).status_code == 401


@pytest.mark.parametrize("method,path", PROTECTED[:3])
def test_tg_id_bypass_is_off_outside_development(method, path):
    sep = "&" if "?" in path else "?"
    assert client.request(method, f"{path}{sep}tg_id=1").status_code == 401


def test_forged_init_data_is_rejected():
    r = client.get("/api/v1/users/profile", headers={"X-Telegram-Init-Data": "user=%7B%22id%22%3A1%7D&hash=deadbeef"})
    assert r.status_code == 401


def test_open_stars_activation_endpoint_is_gone():
    assert client.post("/api/v1/payments/stars/success?tg_id=1").status_code == 404


def test_webhook_rejects_missing_secret():
    assert client.post("/webhook/telegram", json={}).status_code == 403


def test_openapi_builds():
    # /openapi.json is served only in development, so build the schema directly.
    assert app.openapi()["paths"]
