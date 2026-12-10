"""8. Сопоставить результаты всех этапов и проверить финальную базу."""
import sqlite3

import pandas as pd

from src.common import read_json, records_hash, save_json
from src.config import DATABASE, DATA, RESULTS
from src.loader import stored_records


def verify():
    stages = {name: read_json(RESULTS / f"{name}.json") for name in
              ["collection", "producer", "consumer", "validation", "cleaning", "database"]}
    c, p, r, v, cl, db = [stages[n] for n in stages]
    with sqlite3.connect(f"file:{DATABASE}?mode=ro", uri=True) as connection:
        stored = stored_records(connection)
        integrity = connection.execute("PRAGMA integrity_check").fetchone()[0]
    expected = pd.read_csv(DATA / "cleaned_data.csv", float_precision="round_trip").sort_values("event_id").to_dict("records")
    tests = read_json(RESULTS / "negative_tests.json")
    checks = {
        "at_least_200_records": c["collected"] >= 200,
        "same_run_id": len({s["run_id"] for s in stages.values()}) == 1,
        "kafka_counts_match": c["collected"] == p["published"] == r["consumed"],
        "kafka_contents_match": c["records_sha256"] == p["records_sha256"] == r["records_sha256"],
        "validation_counts_balance": v["received"] == r["consumed"] == v["valid"] + v["invalid"],
        "cleaning_counts_balance": v["valid"] == cl["before"] == cl["after"] + cl["duplicates_removed"],
        "stored_count_matches": cl["after"] == db["after_first_load"] == db["after_second_load"] == len(stored),
        "database_has_unique_ids": len({row["event_id"] for row in stored}) == len(stored),
        "database_all_values_match_csv": expected == stored,
        "database_unchanged_after_second_load": db["added_second_load"] == 0 and db["first_content_sha256"] == db["second_content_sha256"] == records_hash(stored),
        "sqlite_integrity_ok": integrity == "ok",
        "three_negative_tests_detected": tests["created"] == tests["rejected"] == 3 and tests["excluded_from_database"],
    }
    result = {"run_id": c["run_id"], "checks": checks, "passed": sum(checks.values()), "total": len(checks),
        "counts": {"collected": c["collected"], "published": p["published"], "consumed": r["consumed"],
        "valid": v["valid"], "invalid": v["invalid"], "cleaned": cl["after"], "stored": len(stored)}}
    save_json(RESULTS / "verification.json", result)
    if not all(checks.values()):
        raise AssertionError(f"Failed checks: {[name for name, passed in checks.items() if not passed]}")
    print(f"VERIFIED: {result['passed']}/{result['total']} checks passed", flush=True)
    print("Counts: " + ", ".join(f"{k}={v}" for k, v in result["counts"].items()), flush=True)
    return result


if __name__ == "__main__":
    verify()
