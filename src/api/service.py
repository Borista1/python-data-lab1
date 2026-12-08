import json
import joblib
import pandas as pd
from src.api.config import paths
from src.features import derive, NUM, CAT

VERSION = "geonames-1"


class Service:
    def __init__(self):
        features, model, importance = paths()
        self.frame = (
            pd.read_parquet(features, columns=["continent", "population"])
            if features.exists()
            else None
        )
        self.model = joblib.load(model) if model.exists() else None
        self.importance = (
            json.loads(importance.read_text(encoding="utf-8"))
            if importance.exists()
            else None
        )

    def health(self):
        return dict(
            status="ready" if self.model is not None else "degraded",
            model_loaded=self.model is not None,
            rows=len(self.frame) if self.frame is not None else 0,
            model_version=VERSION,
        )

    def group(self, name):
        y = self.frame.loc[self.frame.continent.eq(name), "population"]
        if len(y):
            return dict(
                count=len(y),
                median=y.median(),
                mean=y.mean(),
                missing_share=y.isna().mean(),
            )

    def predict(self, item):
        row = derive(pd.DataFrame([item.model_dump()]))[NUM + CAT]
        return dict(prediction=float(self.model.predict(row)[0]), model_version=VERSION)
