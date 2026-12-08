from pathlib import Path
import numpy as np
import pandas as pd
import pyarrow.parquet as pq

CLEAN = Path("data/processed/clean.parquet")
FEATURES = CLEAN.with_name("features.parquet")
RAW = ["name", "lat", "lng", "dem", "feature_code", "iso2"]
NUM = [
    "lat",
    "lng",
    "dem",
    "name_length",
    "words",
    "digits",
    "hyphen",
    "ascii_name",
    "north",
    "east",
    "abs_lat",
    "sin_lat",
    "cos_lat",
    "sin_lng",
    "cos_lng",
    "administrative",
]
CAT = ["feature_code", "iso2"]


def derive(frame):
    d = frame.copy()
    names = d.name.fillna("")
    d["name_length"] = names.str.len()
    d["words"] = names.str.split().str.len()
    d["digits"] = names.str.count(r"\d")
    d["hyphen"] = names.str.contains("-").astype(int)
    d["ascii_name"] = names.map(str.isascii).astype(int)
    d["north"] = d.lat.ge(0).astype(int)
    d["east"] = d.lng.ge(0).astype(int)
    d["abs_lat"] = d.lat.abs()
    for col in ("lat", "lng"):
        radians = np.deg2rad(d[col])
        d["sin_" + col] = np.sin(radians)
        d["cos_" + col] = np.cos(radians)
    d["administrative"] = d.feature_code.str.startswith(("PPLA", "PPLC")).astype(int)
    return d


def build(limit=30000):
    rng = np.random.default_rng(42)
    saved = pd.DataFrame()
    count = 0
    for batch in pq.ParquetFile(CLEAN).iter_batches(batch_size=125000):
        d = batch.to_pandas()
        d = d.loc[d.feature_class.eq("P") & d.population.gt(0)].copy()
        count += len(d)
        d["priority"] = rng.random(len(d))
        saved = pd.concat([saved, d]).nsmallest(limit, "priority")
    d = derive(saved.drop(columns="priority").reset_index(drop=True))
    dates = d.modified.dt
    d["year"] = dates.year
    d["month"] = dates.month
    d["weekday"] = dates.dayofweek
    d["weekend"] = dates.dayofweek.ge(5)
    d["days_since_1990"] = (d.modified - pd.Timestamp("1990-01-01")).dt.days
    country_groups = d.groupby("iso2")
    d["country_count"] = country_groups.id.transform("size")
    d["country_freq"] = d.country_count / len(d)
    d["country_dem_median"] = country_groups.dem.transform("median")
    d["dem_delta"] = d.dem - d.country_dem_median
    d["saint_name"] = d.name.str.contains(r"(?i)\b(?:san|saint|santa)\b", regex=True)
    d["river_name"] = d.name.str.contains(r"(?i)\b(?:river|rio|río)\b", regex=True)
    d.to_parquet(FEATURES, index=False)
    print(
        f"Пунктов с известным положительным населением {count:,}; в выборке {len(d):,}"
    )
    return d


if __name__ == "__main__":
    build()
