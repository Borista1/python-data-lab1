from pathlib import Path
from statistics import median
from time import perf_counter
import pandas as pd
import polars as pl
from src import config
from src.io_utils import read_csv_auto


def timing(call):
    samples = []
    for _ in range(3):
        start = perf_counter()
        call()
        samples.append(perf_counter() - start)
    return median(samples)


def compare():
    frame = pd.read_csv(config.SAMPLE_CSV, keep_default_na=False, low_memory=False)
    typed = frame.copy()
    for col in ["feature class", "feature code", "country code", "admin1 code"]:
        typed[col] = typed[col].astype("category")
    print(
        "Память по столбцам, байты\n",
        pd.DataFrame(
            {
                "до": frame.memory_usage(deep=True),
                "после": typed.memory_usage(deep=True),
            }
        ),
    )
    paths = [Path(config.INTERIM_PARQUET), Path(config.TYPED_PARQUET)]
    rows = []
    for df, path in zip([frame, typed], paths):
        df.to_parquet(path, index=False)
        rows.append(
            [
                path.stat().st_size / 2**20,
                df.memory_usage(deep=True).sum() / 2**20,
                timing(lambda: pd.read_parquet(path)),
                timing(
                    lambda: df.groupby(
                        "feature code", observed=True
                    ).population.median()
                ),
                len(df.select_dtypes("category").columns),
            ]
        )
    optimization = pd.DataFrame(
        rows,
        index=["до", "после"],
        columns=["диск МиБ", "память МиБ", "чтение с", "группировка с", "категории"],
    ).T
    path = paths[0]
    pf = pl.read_parquet(path)
    ref = (
        pd.read_csv(config.RAW_CITIES, sep=";", keep_default_na=False)[["iso2", "iso3"]]
        .drop_duplicates()
        .rename(columns={"iso2": "country code"})
    )
    pr = pl.from_pandas(ref)
    key = "feature code"
    tasks = [
        ("чтение", lambda: pd.read_parquet(path), lambda: pl.read_parquet(path)),
        (
            "фильтр",
            lambda: frame[frame.population > 0],
            lambda: pf.filter(pl.col("population") > 0),
        ),
        (
            "группировка",
            lambda: frame.groupby(key).population.median(),
            lambda: pf.group_by(key).agg(pl.col("population").median()),
        ),
        (
            "сортировка",
            lambda: frame.sort_values("population"),
            lambda: pf.sort("population"),
        ),
        (
            "соединение",
            lambda: frame.merge(ref, on="country code", how="left"),
            lambda: pf.join(pr, on="country code", how="left"),
        ),
        (
            "цепочка",
            lambda: frame[frame.population > 0]
            .groupby(key)
            .population.median()
            .sort_values(),
            lambda: pl.scan_parquet(path)
            .filter(pl.col("population") > 0)
            .group_by(key)
            .agg(pl.col("population").median())
            .sort("population")
            .collect(),
        ),
    ]
    times = pd.DataFrame(
        [(name, timing(a), timing(b)) for name, a, b in tasks],
        columns=["операция", "pandas, с", "polars, с"],
    ).set_index("операция")
    times["отношение"] = times.iloc[:, 0] / times.iloc[:, 1]
    return optimization, times
