from pathlib import Path
import os


def paths():
    return [
        Path(os.getenv(key, default))
        for key, default in [
            ("FEATURES_PATH", "data/processed/features.parquet"),
            ("MODEL_PATH", "models/regressor.joblib"),
            ("IMPORTANCE_PATH", "models/importance.json"),
        ]
    ]
