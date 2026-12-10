"""6. SQLite - один файл, без отдельного сервера."""
import sqlite3

import pandas as pd

from src.common import read_json, records_hash, save_json
from src.config import CLEAN_COLUMNS, DATA, DATABASE, RESULTS, ROOT


def stored_records(connection):
    rows = connection.execute("SELECT * FROM earthquakes ORDER BY event_id").fetchall()
    return [dict(zip(CLEAN_COLUMNS, row)) for row in rows]


def load():
    # round_trip сохраняет исходные значения float при чтении сгенерированного CSV.
    frame = pd.read_csv(DATA / "cleaned_data.csv", float_precision="round_trip")
    expected = frame.sort_values("event_id").to_dict("records")
    placeholders = ",".join("?" for _ in CLEAN_COLUMNS)
    sql = f"INSERT INTO earthquakes ({','.join(CLEAN_COLUMNS)}) VALUES ({placeholders}) ON CONFLICT(event_id) DO NOTHING"
    rows = list(frame[CLEAN_COLUMNS].itertuples(index=False, name=None))
    with sqlite3.connect(DATABASE) as connection:
        connection.executescript((ROOT / "sql/schema.sql").read_text())
        before = connection.execute("SELECT COUNT(*) FROM earthquakes").fetchone()[0]
        connection.executemany(sql, rows)
        first = stored_records(connection)
        first_hash = records_hash(first)
        connection.executemany(sql, rows)
        second = stored_records(connection)
        second_hash = records_hash(second)
        unique = connection.execute("SELECT COUNT(DISTINCT event_id) FROM earthquakes").fetchone()[0]
        integrity = connection.execute("PRAGMA integrity_check").fetchone()[0]
        if first != expected or second != expected:
            raise ValueError("Database differs from the CSV. For a revised live catalog, archive the old DB and rebuild.")
        if first_hash != second_hash or len(second) != unique or integrity != "ok":
            raise AssertionError("SQLite idempotency or integrity check failed")
    summary = {"run_id": read_json(RESULTS / "cleaning.json")["run_id"], "before": before,
        "processed": len(frame), "after_first_load": len(first), "added_first_load": len(first) - before,
        "after_second_load": len(second), "added_second_load": len(second) - len(first),
        "first_content_sha256": first_hash, "second_content_sha256": second_hash,
        "all_values_match": True, "unique_ids": unique, "integrity_check": integrity}
    save_json(RESULTS / "database.json", summary)
    print(f"SQLite: {len(second)} rows; second load adds 0; all values match; integrity={integrity}", flush=True)
    return summary


if __name__ == "__main__":
    load()
