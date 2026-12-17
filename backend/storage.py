"""CSV storage helpers. Every other module reads/writes files only through here."""
import csv
import os
import tempfile
from pathlib import Path

import config

FARMER_FIELDS = ["farmer_id", "name", "phone", "village", "milk_type", "join_date"]
COLLECTION_FIELDS = [
    "entry_id", "farmer_id", "date", "shift", "litres",
    "fat", "snf", "rate_per_litre", "amount", "quality",
]


def write_csv(path, fields, rows):
    """Write rows safely: write to a temp file first, then replace the real file."""
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, temp_name = tempfile.mkstemp(dir=path.parent, suffix=".tmp")
    try:
        with os.fdopen(fd, "w", newline="", encoding="utf-8") as file:
            writer = csv.DictWriter(file, fieldnames=fields)
            writer.writeheader()
            writer.writerows(rows)
        os.replace(temp_name, path)
    except Exception:
        if os.path.exists(temp_name):
            os.remove(temp_name)
        raise


def read_csv(path, fields):
    """Return a list of dictionaries (all values are strings). Missing file -> []."""
    path = Path(path)
    if not path.exists():
        return []
    with open(path, newline="", encoding="utf-8") as file:
        return [{key: row.get(key, "") for key in fields} for row in csv.DictReader(file)]


def ensure_data_files():
    """Create the data folder and empty CSV files (with headers) if missing."""
    config.DATA_DIR.mkdir(parents=True, exist_ok=True)
    for path, fields in (
        (config.FARMERS_FILE, FARMER_FIELDS),
        (config.COLLECTION_FILE, COLLECTION_FIELDS),
    ):
        if not Path(path).exists():
            write_csv(path, fields, [])


def next_id(rows, key):
    """Next unique integer id for a list of row dictionaries."""
    if not rows:
        return 1
    return max(int(row[key]) for row in rows) + 1
