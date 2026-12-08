"""Экспорт очищенных данных в отдельную учебную базу."""

import argparse
from contextlib import closing
import io
import os
from pathlib import Path
import sqlite3
import time

import pandas as pd
import pyarrow.parquet as pq

TABLES = {
    "continents": ["continent"],
    "countries": [
        "iso2",
        "iso3",
        "country",
        "continent",
        "area",
        "country_population",
        "catalog_cities",
    ],
    "places": [
        "id",
        "name",
        "lat",
        "lng",
        "feature_class",
        "feature_code",
        "iso2",
        "population",
        "dem",
        "timezone",
        "modified",
    ],
}


def load(connection, parquet, postgres):
    start = time.perf_counter()
    cur = connection.cursor()
    schema = Path(
        "sql/schema_postgres.sql" if postgres else "sql/schema_sqlite.sql"
    ).read_text(encoding="utf-8")
    for statement in schema.split(";"):
        if statement.strip():
            cur.execute(statement)
    # Обновляем только выделенные таблицы учебной схемы в одной транзакции.
    for table in reversed(TABLES):
        cur.execute(f"DELETE FROM {table}")
    known = {"continents": set(), "countries": set()}
    for batch in pq.ParquetFile(parquet).iter_batches(batch_size=100000):
        d = batch.to_pandas()
        d["iso2"] = d.iso2.replace("", None)
        d["modified"] = d.modified.dt.strftime("%Y-%m-%d")
        for table, cols in TABLES.items():
            part = d[cols]
            if table in known:
                key = cols[0]
                part = part.loc[
                    part[key].notna() & ~part[key].isin(known[table])
                ].drop_duplicates(key)
                known[table].update(part[key])
            if part.empty:
                continue
            if postgres:
                buf = io.StringIO()
                part.to_csv(buf, index=False, header=False, na_rep=r"\N")
                buf.seek(0)
                cur.copy_expert(
                    f"COPY {table} FROM STDIN WITH (FORMAT CSV, NULL '\\N')", buf
                )
            else:
                records = (
                    part.astype(object)
                    .where(part.notna(), None)
                    .itertuples(index=False, name=None)
                )
                cur.executemany(
                    f"INSERT INTO {table} VALUES ({','.join('?' for _ in cols)})",
                    records,
                )
    cur.execute("CREATE INDEX IF NOT EXISTS places_population ON places(population)")
    cur.execute("SELECT COUNT(*), COUNT(DISTINCT iso2), MAX(population) FROM places")
    print("Строки, коды стран, максимум населения:", cur.fetchone())
    cur.execute(
        "SELECT c.continent, COUNT(*) FROM places p JOIN countries c ON p.iso2=c.iso2 GROUP BY c.continent ORDER BY COUNT(*) DESC"
    )
    print("Объекты по континентам:", cur.fetchall())
    connection.commit()
    print("Загрузка и контроль, с:", round(time.perf_counter() - start, 2))


def load_to_sqlite(
    clean_parquet_path="data/processed/clean.parquet",
    sqlite_path="data/processed/geonames.db",
):
    with closing(sqlite3.connect(sqlite_path)) as conn:
        conn.execute("PRAGMA foreign_keys=ON")
        load(conn, clean_parquet_path, False)


def load_to_postgres(clean_parquet_path="data/processed/clean.parquet"):
    import psycopg2
    from dotenv import load_dotenv

    load_dotenv()
    with closing(
        psycopg2.connect(
            dbname=os.getenv("PG_DB", "postgres"),
            user=os.getenv("PG_USER", "postgres"),
            password=os.getenv("PG_PASSWORD"),
            host=os.getenv("PG_HOST", "localhost"),
            port=os.getenv("PG_PORT", "5432"),
        )
    ) as conn:
        with conn.cursor() as cur:
            cur.execute("CREATE SCHEMA IF NOT EXISTS python_geo_lab")
            cur.execute("SET search_path TO python_geo_lab")
        load(conn, clean_parquet_path, True)


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--postgres", action="store_true")
    args = p.parse_args()
    (load_to_postgres if args.postgres else load_to_sqlite)()
