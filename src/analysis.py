"""7. EDA читает таблицу SQLite, а не несвязанный пример данных."""
import sqlite3

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd

from src.common import save_json
from src.config import DATABASE, FIGURES, RESULTS


def analyse():
    with sqlite3.connect(f"file:{DATABASE}?mode=ro", uri=True) as connection:
        frame = pd.read_sql_query("SELECT * FROM earthquakes ORDER BY time_utc, event_id", connection)
    frame.describe().to_csv(RESULTS / "descriptive_statistics.csv")
    frame.dtypes.astype(str).rename("dtype").to_csv(RESULTS / "data_types.csv")
    frame["mag_type"].value_counts().rename("events").to_csv(RESULTS / "magnitude_types.csv")
    daily = frame.groupby("date").size().reindex(
        pd.date_range("2025-01-01", "2025-01-31").strftime("%Y-%m-%d"), fill_value=0)
    daily.rename("events").to_csv(RESULTS / "daily_counts.csv")
    colors = ["#22577a", "#38a3a5", "#d4a373"]
    plt.rcParams.update({"font.size": 10, "axes.spines.top": False, "axes.spines.right": False})
    counts = frame["magnitude_group"].value_counts().reindex(["4.5-4.9", "5.0-5.9", "6.0+"], fill_value=0)
    fig, ax = plt.subplots(figsize=(8, 4))
    bars = ax.bar(counts.index, counts.values, color=colors)
    ax.bar_label(bars, padding=3)
    ax.set(title="Earthquakes by magnitude group | January 2025", xlabel="Magnitude group", ylabel="Number of events")
    ax.set_ylim(0, max(counts) * 1.15)
    fig.tight_layout(); fig.savefig(FIGURES / "01_magnitude_groups.png", dpi=160); plt.close(fig)
    fig, ax = plt.subplots(figsize=(8, 4))
    ax.plot(range(1, 32), daily.values, marker="o", markersize=4, color=colors[0])
    ax.set(title="Daily earthquake counts | M4.5+ worldwide", xlabel="Day of January 2025 (UTC)", ylabel="Number of events", xticks=[1, 5, 10, 15, 20, 25, 31])
    ax.grid(axis="y", alpha=0.2)
    fig.tight_layout(); fig.savefig(FIGURES / "02_daily_counts.png", dpi=160); plt.close(fig)
    fig, ax = plt.subplots(figsize=(8, 4))
    for group, color in zip(["Shallow", "Intermediate", "Deep"], colors):
        part = frame[frame["depth_group"] == group]
        ax.scatter(part["depth_km"], part["magnitude"], s=20, alpha=0.65, color=color, label=group)
    ax.set(title="Depth and magnitude | M4.5+ earthquakes", xlabel="Depth (km)", ylabel="Reported magnitude")
    ax.legend(title="Depth group")
    fig.tight_layout(); fig.savefig(FIGURES / "03_depth_magnitude.png", dpi=160); plt.close(fig)
    strongest = frame.sort_values(["magnitude", "event_id"], ascending=[False, True]).iloc[0]
    result = {"rows": len(frame), "columns": len(frame.columns),
        "mean_magnitude": float(frame["magnitude"].mean()), "median_depth_km": float(frame["depth_km"].median()),
        "depth_counts": {k: int(v) for k, v in frame["depth_group"].value_counts().items()},
        "magnitude_counts": {k: int(v) for k, v in counts.items()},
        "busiest_date": str(daily.idxmax()), "busiest_day_events": int(daily.max()),
        "depth_magnitude_correlation": float(frame["depth_km"].corr(frame["magnitude"])),
        "strongest": {k: strongest[k] for k in ["event_id", "date", "place", "magnitude", "depth_km"]}}
    save_json(RESULTS / "analysis.json", result)
    print(f"EDA: 3 figures from SQLite; mean magnitude={result['mean_magnitude']:.2f}; busiest date={result['busiest_date']}", flush=True)
    return result


if __name__ == "__main__":
    analyse()
