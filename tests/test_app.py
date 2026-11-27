import pytest
from fastapi.testclient import TestClient

import src.app as app_module
from src.train import train


@pytest.fixture
def client(tmp_path, monkeypatch):
    train(str(tmp_path))
    monkeypatch.setenv("MODEL_PATH", str(tmp_path / "model.joblib"))
    app_module._model = None
    return TestClient(app_module.app)


def test_health(client):
    assert client.get("/health").json() == {"status": "ok"}


def test_predict_setosa(client):
    r = client.post("/predict", json={"features": [5.1, 3.5, 1.4, 0.2]})
    assert r.status_code == 200
    assert r.json()["class_name"] == "setosa"


def test_predict_invalid_input(client):
    r = client.post("/predict", json={"features": [1, 2]})
    assert r.status_code == 422
