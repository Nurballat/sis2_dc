"""4. Pandera отделяет плохие строки до основной обработки."""
import numbers

import numpy as np
import pandas as pd
import pandera.pandas as pa

from src.common import read_json, save_json
from src.config import DATA, RAW_COLUMNS, RESULTS


def number(low, high):
    # bool не должен считаться числом; NaN и бесконечность запрещены.
    return pa.Column(checks=[
        pa.Check(lambda s: s.map(lambda v: isinstance(v, numbers.Real)
                 and not isinstance(v, (bool, np.bool_)) and np.isfinite(v)), name="finite_number"),
        pa.Check(lambda s: pd.to_numeric(s, errors="coerce").between(low, high), name=f"range_{low}_{high}")])


def schema():
    return pa.DataFrameSchema({
        "event_id": pa.Column(str, pa.Check.str_matches(r"^[A-Za-z0-9_-]+$")),
        "time_utc": pa.Column(str, checks=[
            pa.Check.str_matches(r"^2025-01-\d{2}T\d{2}:\d{2}:\d{2}\.\d{3}Z$"),
            pa.Check(lambda s: pd.to_datetime(s, format="%Y-%m-%dT%H:%M:%S.%fZ", utc=True, errors="coerce").between(
                pd.Timestamp("2025-01-01", tz="UTC"), pd.Timestamp("2025-02-01", tz="UTC"),
                inclusive="left"), name="valid_January_2025_UTC")]),
        "place": pa.Column(str, nullable=True),
        "magnitude": number(4.5, 10), "depth_km": number(-10, 800),
        "latitude": number(-90, 90), "longitude": number(-180, 180),
        "mag_type": pa.Column(str, pa.Check.isin(["mb", "mww", "mwr", "mw", "ml", "mwc", "mwb", "ms", "md", "mwp", "me", "mfa", "mh"])),
        "status": pa.Column(str, pa.Check.isin(["reviewed", "automatic"])),
    }, strict=True)


def split_valid(frame):
    frame = frame.reset_index(drop=True).copy()
    if set(frame.columns) != set(RAW_COLUMNS):
        raise ValueError("Required raw columns are missing or unexpected columns exist")
    try:
        schema().validate(frame, lazy=True)
        errors = pd.DataFrame(columns=["schema_context", "column", "check", "check_number", "failure_case", "index"])
        bad_rows = []
    except pa.errors.SchemaErrors as error:
        errors = error.failure_cases
        if errors["index"].isna().any():
            raise ValueError(f"Dataset-level error: {errors.to_string()}") from error
        bad_rows = sorted(set(errors["index"].astype(int)))
    return frame.drop(index=bad_rows).copy(), frame.loc[bad_rows].copy(), errors


def negative_test(frame):
    # Это отдельный тест, а не подмена реальных данных.
    test = frame.head(3).copy().reset_index(drop=True)
    test.loc[0, "magnitude"] = -2
    test.loc[1, "time_utc"] = "2025-01-99T12:00:00.000Z"
    test.loc[2, "latitude"] = 150
    valid, invalid, errors = split_valid(test)
    test.to_csv(DATA / "test_only/invalid_examples.csv", index=False)
    errors.to_csv(DATA / "test_only/detected_errors.csv", index=False)
    if len(invalid) != 3 or len(valid) != 0:
        raise AssertionError("All three deliberately invalid rows must be rejected")
    save_json(RESULTS / "negative_tests.json", {"created": 3, "rejected": len(invalid),
        "excluded_from_database": True, "cases": ["negative magnitude", "impossible date", "latitude out of range"]})


def validate():
    frame = pd.DataFrame(read_json(DATA / "consumed_data.json"), columns=RAW_COLUMNS)
    valid, invalid, errors = split_valid(frame)
    valid.to_csv(DATA / "valid_data.csv", index=False)
    invalid.to_csv(DATA / "invalid_data.csv", index=False)
    errors.to_csv(RESULTS / "validation_errors.csv", index=False)
    negative_test(frame)
    result = {"run_id": read_json(RESULTS / "consumer.json")["run_id"],
        "received": len(frame), "valid": len(valid), "invalid": len(invalid),
        "missing_values": {k: int(v) for k, v in frame.isna().sum().items()}}
    save_json(RESULTS / "validation.json", result)
    print(f"Pandera: {len(valid)} valid, {len(invalid)} invalid; negative tests 3/3 rejected", flush=True)
    return valid


if __name__ == "__main__":
    validate()
