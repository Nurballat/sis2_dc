"""1. Скачать реальные события USGS и сохранить исходный ответ."""
import argparse
import hashlib
import time
import uuid
from datetime import datetime, timezone

import pandas as pd
import requests

from src.common import read_json, records_hash, save_json
from src.config import API_URL, DATA, PARAMETERS, RAW_COLUMNS, RESULTS, prepare_folders


def collect(snapshot=False):
    prepare_folders()
    original = DATA / "original_response.geojson"
    if snapshot:
        # Повторная демонстрация использует настоящий сохранённый ответ API.
        response_data = read_json(original)
        saved = read_json(RESULTS / "snapshot_source.json")
        if hashlib.sha256(original.read_bytes()).hexdigest() != saved["sha256"]:
            raise ValueError("Saved USGS response has changed")
    else:
        for attempt in range(3):
            try:
                response = requests.get(API_URL, params=PARAMETERS, timeout=(10, 60))
                response.raise_for_status()
                response_data = response.json()
                if response_data.get("type") != "FeatureCollection":
                    raise ValueError("USGS did not return a GeoJSON FeatureCollection")
                break
            except (requests.RequestException, ValueError) as error:
                if attempt == 2:
                    raise RuntimeError("USGS request failed after 3 attempts") from error
                time.sleep(attempt + 1)
        original.write_bytes(response.content)
        saved = {"url": response.url, "parameters": PARAMETERS,
                 "retrieved_utc": datetime.now(timezone.utc).isoformat(),
                 "sha256": hashlib.sha256(response.content).hexdigest()}
        save_json(RESULTS / "snapshot_source.json", saved)

    features = response_data["features"]
    if len(features) != response_data["metadata"]["count"] or len(features) < 200:
        raise ValueError("Need at least 200 events and matching USGS metadata")
    records = []
    for feature in features:
        p = feature["properties"]
        lon, lat, depth = feature["geometry"]["coordinates"]
        moment = datetime.fromtimestamp(p["time"] / 1000, timezone.utc)
        records.append({"event_id": feature["id"],
            "time_utc": moment.isoformat(timespec="milliseconds").replace("+00:00", "Z"),
            "place": p["place"], "magnitude": p["mag"], "depth_km": depth,
            "latitude": lat, "longitude": lon, "mag_type": p["magType"], "status": p["status"]})
    save_json(DATA / "raw_data.json", records)
    pd.DataFrame(records, columns=RAW_COLUMNS).to_csv(DATA / "raw_data.csv", index=False)
    summary = {"run_id": str(uuid.uuid4()), "collected": len(records),
               "mode": "saved_api_snapshot" if snapshot else "live_api_request",
               "records_sha256": records_hash(records), "source": saved}
    save_json(RESULTS / "collection.json", summary)
    print(f"API: {len(records)} real earthquake records ({summary['mode']})", flush=True)
    return summary


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--snapshot", action="store_true")
    collect(parser.parse_args().snapshot)
