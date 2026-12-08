import json
import joblib
import numpy as np
import pandas as pd
import pytest
from fastapi.testclient import TestClient
from sklearn.dummy import DummyRegressor
from src.api.main import app


@pytest.fixture
def api_env(tmp_path, monkeypatch):
    frame = tmp_path / "features.parquet"
    model = tmp_path / "model.joblib"
    importance = tmp_path / "importance.json"
    pd.DataFrame(
        {"continent": ["Europe"] * 60, "population": np.arange(60)}
    ).to_parquet(frame)
    joblib.dump(DummyRegressor().fit([[0]] * 60, np.arange(60)), model)
    importance.write_text(
        json.dumps([{"feature": str(i), "importance": 10 - i} for i in range(10)])
    )
    for key, path in [
        ("FEATURES_PATH", frame),
        ("MODEL_PATH", model),
        ("IMPORTANCE_PATH", importance),
    ]:
        monkeypatch.setenv(key, str(path))
    return model


@pytest.fixture
def client(api_env):
    with TestClient(app) as c:
        yield c
