"""Real public EU procurement awards (TED) in their own DuckDB file.

Kept apart from the simulated ERP warehouse: a separate table, schema and database, so
the synthetic queries and their tests never see it, and the TED playground never sees them.
"""

from __future__ import annotations

import json
from pathlib import Path

import duckdb
import pandas as pd

from scsql.db import SQL_DIR
from scsql.questions import Question, load_questions

DATA_DIR = SQL_DIR.parent / "data"
SNAPSHOT = DATA_DIR / "ted_deu_industrial_awards.csv"
META = DATA_DIR / "ted_deu_industrial_awards.meta.json"
TABLE = "ted_public_awards"
CPV_LABELS = {"31": "Electrical machinery and equipment", "34": "Transport equipment", "42": "Industrial machinery"}


def snapshot_meta() -> dict[str, object]:
    return json.loads(META.read_text(encoding="utf-8"))


def build_ted(path: str | Path = ":memory:", csv_path: Path = SNAPSHOT) -> duckdb.DuckDBPyConnection:
    """Create ted_public_awards and load the snapshot. Empty values stay NULL."""
    df = pd.read_csv(csv_path, dtype=str, keep_default_na=False).replace("", None)
    con = duckdb.connect(str(path))
    con.execute((SQL_DIR / "ted_schema.sql").read_text(encoding="utf-8"))
    con.register("staging", df)
    columns = ", ".join(df.columns)
    con.execute(f"INSERT INTO {TABLE} ({columns}) SELECT {columns} FROM staging")
    con.unregister("staging")
    return con


def build_ted_file(path: str | Path) -> Path:
    """Build the TED database into a file and close it, for read-only use later."""
    path = Path(path)
    path.unlink(missing_ok=True)
    build_ted(path).close()
    return path


def load_ted_questions() -> list[Question]:
    return load_questions("ted_queries")
