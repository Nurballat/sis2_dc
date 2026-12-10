"""Все пути считаются от проекта: код работает после переноса папки."""
import os
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / "data"
RESULTS = ROOT / "results"
FIGURES = ROOT / "figures"
DATABASE = DATA / "earthquakes.db"
API_URL = "https://earthquake.usgs.gov/fdsnws/event/1/query"
PARAMETERS = {
    "format": "geojson", "starttime": "2025-01-01T00:00:00",
    "endtime": "2025-01-31T23:59:59.999", "minmagnitude": 4.5,
    "eventtype": "earthquake", "orderby": "time-asc",
}
BROKER = os.getenv("KAFKA_BOOTSTRAP_SERVERS", "127.0.0.1:19092")
TOPIC = "nurbolat-earthquakes-2025"
RAW_COLUMNS = ["event_id", "time_utc", "place", "magnitude", "depth_km",
               "latitude", "longitude", "mag_type", "status"]
CLEAN_COLUMNS = RAW_COLUMNS + ["date", "day", "depth_group", "magnitude_group", "is_strong"]


def prepare_folders():
    for folder in [DATA, DATA / "test_only", RESULTS, FIGURES, ROOT / "report/evidence"]:
        folder.mkdir(parents=True, exist_ok=True)
