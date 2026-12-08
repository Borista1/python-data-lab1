from fastapi.testclient import TestClient
from src.api.main import app

ITEM = {
    "name": "Berlin",
    "feature_code": "PPLC",
    "iso2": "DE",
    "lat": 52.5,
    "lng": 13.4,
    "dem": 48,
}


def test_health(client):
    assert client.get("/health").json()["model_loaded"]


def test_group_stats(client):
    assert client.get("/groups/Europe/stats").json() == {
        "count": 60,
        "mean": 29.5,
        "median": 29.5,
        "missing_share": 0,
    }


def test_group_unknown(client):
    assert client.get("/groups/Unknown/stats").status_code == 404


def test_top_limit(client):
    assert len(client.get("/features/top?limit=5").json()) == 5
    assert client.get("/features/top?limit=0").status_code == 422


def test_predict_ok(client):
    response = client.post("/predict", json=ITEM)
    assert response.status_code == 200
    assert isinstance(response.json()["prediction"], float)


def test_predict_invalid(client):
    for changes in ({"lat": -100}, {"unexpected": 1}, {"dem": "буквы"}):
        assert client.post("/predict", json=ITEM | changes).status_code == 422


def test_predict_no_model(api_env):
    api_env.unlink()
    with TestClient(app) as client:
        assert not client.get("/health").json()["model_loaded"]
        assert client.post("/predict", json=ITEM).status_code == 503
