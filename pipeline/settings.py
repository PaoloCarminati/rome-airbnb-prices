"""Paths and settings shared by every step."""
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parent.parent
RAW_FILE = ROOT / "data" / "raw" / "listings.csv.gz"
DATABASE = ROOT / "data" / "rome_prices.duckdb"
SQL = ROOT / "sql"
RESULTS = ROOT / "results"
IMAGES = ROOT / "images"


def load_yaml(name):
    with open(ROOT / name, encoding="utf-8") as file:
        return yaml.safe_load(file)
