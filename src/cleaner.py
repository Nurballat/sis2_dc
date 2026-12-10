"""5. Простые преобразования pandas и NumPy."""
import numpy as np
import pandas as pd

from src.common import read_json, save_json
from src.config import CLEAN_COLUMNS, DATA, RESULTS


def clean():
    frame = pd.read_csv(DATA / "valid_data.csv")
    before = len(frame)
    duplicates = int(frame.duplicated("event_id").sum())
    frame = frame.drop_duplicates("event_id").copy()
    missing_places = int(frame["place"].isna().sum())
    frame["place"] = frame["place"].fillna("Unknown location").str.strip().str.replace(r"\s+", " ", regex=True)
    frame.loc[frame["place"].eq(""), "place"] = "Unknown location"
    frame["mag_type"] = frame["mag_type"].str.strip().str.upper()
    frame["status"] = frame["status"].str.strip().str.lower()
    for column in ["magnitude", "depth_km", "latitude", "longitude"]:
        frame[column] = pd.to_numeric(frame[column], errors="raise")
    moment = pd.to_datetime(frame["time_utc"], utc=True, errors="raise")
    frame["date"] = moment.dt.strftime("%Y-%m-%d")
    frame["day"] = moment.dt.day
    # Учебные группы: <70 км, 70..<300 км, >=300 км.
    frame["depth_group"] = np.select([frame["depth_km"] < 70, frame["depth_km"] < 300],
                                      ["Shallow", "Intermediate"], default="Deep")
    frame["magnitude_group"] = np.select([frame["magnitude"] < 5, frame["magnitude"] < 6],
                                          ["4.5-4.9", "5.0-5.9"], default="6.0+")
    frame["is_strong"] = np.where(frame["magnitude"] >= 6, 1, 0)
    frame = frame[CLEAN_COLUMNS].sort_values(["time_utc", "event_id"]).reset_index(drop=True)
    if frame.empty or frame.isna().any().any():
        raise ValueError("The cleaned dataset must be non-empty and contain no missing values")
    frame.to_csv(DATA / "cleaned_data.csv", index=False)
    selected = frame[(frame["magnitude"] >= 5) & (frame["depth_km"] < 70)]
    selected.to_csv(DATA / "shallow_m5_events.csv", index=False)
    frame.groupby("depth_group").agg(events=("event_id", "count"),
        mean_magnitude=("magnitude", "mean"), max_magnitude=("magnitude", "max"),
        mean_depth_km=("depth_km", "mean")).to_csv(RESULTS / "depth_summary.csv")
    frame.pivot_table(index="depth_group", columns="magnitude_group", values="event_id",
        aggfunc="count", fill_value=0).to_csv(RESULTS / "depth_magnitude_pivot.csv")
    result = {"run_id": read_json(RESULTS / "validation.json")["run_id"],
        "before": before, "duplicates_removed": duplicates, "missing_places_filled": missing_places,
        "after": len(frame), "shallow_m5_events": len(selected), "missing_after": int(frame.isna().sum().sum())}
    save_json(RESULTS / "cleaning.json", result)
    print(f"Cleaning: {len(frame)} rows; duplicates removed={duplicates}; shallow M5+={len(selected)}", flush=True)
    return frame


if __name__ == "__main__":
    clean()
