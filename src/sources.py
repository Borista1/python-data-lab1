"""Получить три исходных CSV из выпуска проекта."""

import hashlib
from pathlib import Path
import tempfile
from urllib.request import urlretrieve
import zipfile
import shutil

URL = "https://github.com/Borista1/python-data-lab1/releases/download/datasets-v1/sources.zip"
FILES = ["geonames.csv", "worldcities.csv", "world_population.csv"]


def fetch():
    target = Path("data/raw")
    target.mkdir(parents=True, exist_ok=True)
    manifest = dict(
        line.split("  ", 1)[::-1]
        for line in Path("docs/sources.sha256").read_text().splitlines()
    )

    def correct(path):
        if not path.exists():
            return False
        with path.open("rb") as f:
            return hashlib.file_digest(f, "sha256").hexdigest() == manifest[path.name]

    if all(correct(target / name) for name in FILES):
        return
    with tempfile.TemporaryDirectory(dir=target) as tmp:
        tmp = Path(tmp)
        archive = tmp / "sources.zip"
        urlretrieve(URL, archive)
        with zipfile.ZipFile(archive) as source:
            for name in FILES:
                with source.open(name) as src, (tmp / name).open("wb") as dst:
                    shutil.copyfileobj(src, dst)
                if not correct(tmp / name):
                    raise ValueError(f"Контрольная сумма не совпала: {name}")
        for name in FILES:
            (tmp / name).replace(target / name)


if __name__ == "__main__":
    fetch()
