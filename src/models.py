from pathlib import Path
import json
import joblib
import numpy as np
import pandas as pd
from sklearn.compose import ColumnTransformer, TransformedTargetRegressor
from sklearn.ensemble import (
    HistGradientBoostingClassifier,
    HistGradientBoostingRegressor,
)
from sklearn.dummy import DummyClassifier, DummyRegressor
from sklearn.impute import SimpleImputer
from sklearn.inspection import permutation_importance
from sklearn.linear_model import LogisticRegression, Ridge
from sklearn.metrics import f1_score, mean_absolute_error
from sklearn.model_selection import GroupShuffleSplit
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import OneHotEncoder, StandardScaler
from src.features import FEATURES, NUM, CAT

MODELS = Path("models")


def pipeline(estimator):
    transform = ColumnTransformer(
        [
            (
                "numeric",
                make_pipeline(SimpleImputer(strategy="median"), StandardScaler()),
                NUM,
            ),
            (
                "category",
                OneHotEncoder(
                    handle_unknown="ignore", max_categories=32, sparse_output=False
                ),
                CAT,
            ),
        ]
    )
    return make_pipeline(transform, estimator)


def train(d):
    MODELS.mkdir(exist_ok=True)
    split = GroupShuffleSplit(n_splits=1, test_size=0.2, random_state=42)
    train_idx, test_idx = next(split.split(d, groups=d.iso2))
    train, test = d.iloc[train_idx], d.iloc[test_idx]
    X, hold = train[NUM + CAT], test[NUM + CAT]
    metrics = []
    for task, candidates in [
        (
            "regressor",
            [
                ("baseline", DummyRegressor(strategy="median")),
                ("ridge", Ridge()),
                ("gradient", HistGradientBoostingRegressor(random_state=42)),
            ],
        ),
        (
            "classifier",
            [
                ("baseline", DummyClassifier(strategy="most_frequent")),
                ("logistic", LogisticRegression(max_iter=500)),
                ("gradient", HistGradientBoostingClassifier(random_state=42)),
            ],
        ),
    ]:
        regression = task == "regressor"
        y = (
            train.population.astype(float)
            if regression
            else train.population.ge(10000).astype(int)
        )
        actual = (
            test.population.astype(float)
            if regression
            else test.population.ge(10000).astype(int)
        )
        for label, est in candidates:
            model = pipeline(
                TransformedTargetRegressor(
                    regressor=est, func=np.log1p, inverse_func=np.expm1
                )
                if regression
                else est
            )
            model.fit(X, y)
            pred = model.predict(hold)
            score = (
                mean_absolute_error(actual, pred)
                if regression
                else f1_score(actual, pred, average="macro")
            )
            metrics.append(
                {
                    "task": task,
                    "model": label,
                    "metric": "MAE" if regression else "F1 macro",
                    "value": score,
                }
            )
        # Градиентный бустинг выбран до просмотра тестовых метрик.
        joblib.dump(model, MODELS / f"{task}.joblib")
        if regression:
            subset = hold.sample(min(2000, len(hold)), random_state=42)
            importance = permutation_importance(
                model,
                subset,
                actual.loc[subset.index],
                scoring="neg_mean_absolute_error",
                n_repeats=3,
                random_state=42,
            )
            ranking = sorted(
                zip(hold.columns, importance.importances_mean),
                key=lambda pair: -pair[1],
            )[:10]
            (MODELS / "importance.json").write_text(
                json.dumps([{"feature": k, "importance": v} for k, v in ranking]),
                encoding="utf-8",
            )
            errors = test[["name", "continent", "population"]].assign(
                prediction=pred, error=abs(actual - pred)
            )
            print(
                "Наибольшие ошибки\n",
                errors.nlargest(5, "error").to_string(index=False),
            )
            print("MAE по континентам\n", errors.groupby("continent").error.mean())
    print("Строк в обучении / контроле:", len(train), len(test))
    scores = pd.DataFrame(metrics)
    scores.to_csv(MODELS / "metrics.csv", index=False)
    return scores


if __name__ == "__main__":
    print(train(pd.read_parquet(FEATURES)).to_string(index=False))
