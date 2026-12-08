"""Потоковая сборка таблицы географических объектов из трёх CSV."""

import argparse
from contextlib import closing
from pathlib import Path
import tempfile
import sqlite3


import pandas as pd
import pyarrow as pa
import pyarrow.parquet as pq

from src import config
from src.cleaning import valid_places, enrich_places

FIELDS = {
    "geonameid": "id",
    "name": "name",
    "latitude": "lat",
    "longitude": "lng",
    "feature class": "feature_class",
    "feature code": "feature_code",
    "population": "population",
    "country code": "iso2",
    "modification date": "modified",
    "dem": "dem",
    "timezone": "timezone",
}


def countries(cities_path, population_path):
    cities = pd.read_csv(cities_path, sep=";", keep_default_na=False)
    mapping = cities[["iso2", "iso3"]].drop_duplicates()
    counts = cities.groupby("iso2").size().rename("catalog_cities")
    pop = pd.read_csv(population_path, sep=";", keep_default_na=False).rename(
        columns={
            "CCA3": "iso3",
            "Country/Territory": "country",
            "Continent": "continent",
            "Area (km²)": "area",
            "2022 Population": "country_population",
        }
    )
    return (
        mapping.join(counts, on="iso2")
        .merge(
            pop[["iso3", "country", "continent", "area", "country_population"]],
            on="iso3",
            how="left",
            validate="one_to_one",
        )
        .set_index("iso2")
    )


def run_pipeline(input_path, cities_path, pop_path, output_path, sample=False):
    reference = countries(cities_path, pop_path)
    output = Path(output_path)
    output.parent.mkdir(parents=True, exist_ok=True)
    total = retained = unmatched = 0
    with tempfile.TemporaryDirectory(dir=output.parent) as tmp:
        staged = Path(tmp) / "clean.parquet"
        with closing(sqlite3.connect(Path(tmp) / "ids.db")) as seen:
            seen.execute("CREATE TABLE ids (id INTEGER PRIMARY KEY)")
            writer = None
            try:
                for chunk in pd.read_csv(
                    input_path,
                    chunksize=150_000,
                    usecols=list(FIELDS),
                    dtype=str,
                    keep_default_na=False,
                    nrows=5000 if sample else None,
                ):
                    total += len(chunk)
                    d = valid_places(chunk, FIELDS)
                    seen.execute("CREATE TEMP TABLE batch (id INTEGER PRIMARY KEY)")
                    seen.executemany(
                        "INSERT INTO batch VALUES (?)", ((int(x),) for x in d.id)
                    )
                    duplicates = [
                        x[0]
                        for x in seen.execute(
                            "SELECT id FROM batch WHERE id IN (SELECT id FROM ids)"
                        )
                    ]
                    d = d.loc[~d.id.isin(duplicates)].copy()
                    seen.execute("INSERT OR IGNORE INTO ids SELECT id FROM batch")
                    seen.execute("DROP TABLE batch")
                    d = enrich_places(d, reference)
                    unmatched += int(d.continent.isna().sum())
                    table = pa.Table.from_pandas(d, preserve_index=False)
                    if writer is None:
                        writer = pq.ParquetWriter(
                            staged, table.schema, compression="zstd"
                        )
                    writer.write_table(table)
                    retained += len(d)
            finally:
                if writer:
                    writer.close()
        staged.replace(output)
    print(
        f"Исходных строк {total:,}; сохранено {retained:,}; без континента {unmatched:,}"
    )
    return total, retained, unmatched


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--input", default=config.RAW_GEONAMES)
    p.add_argument("--cities", default=config.RAW_CITIES)
    p.add_argument("--pop", default=config.RAW_POPULATION)
    p.add_argument("--output")
    p.add_argument("--sample", action="store_true")
    args = p.parse_args()
    run_pipeline(
        args.input,
        args.cities,
        args.pop,
        args.output
        or ("data/interim/demo.parquet" if args.sample else config.CLEAN_PARQUET),
        args.sample,
    )
