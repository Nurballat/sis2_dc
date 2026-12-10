"""3. Consumer читает текущий запуск и останавливается по числу сообщений."""
import json
import time

import pandas as pd
from kafka import KafkaConsumer, TopicPartition

from src.common import read_json, records_hash, save_json
from src.config import BROKER, DATA, RAW_COLUMNS, RESULTS


def consume():
    sent = read_json(RESULTS / "producer.json")
    consumer = KafkaConsumer(bootstrap_servers=BROKER, enable_auto_commit=False,
        group_id=None, api_version_auto_timeout_ms=8000,
        value_deserializer=lambda item: json.loads(item.decode("utf-8")))
    records = []
    offsets = []
    try:
        partition = TopicPartition(sent["topic"], 0)
        consumer.assign([partition])
        consumer.seek(partition, sent["first_offset"])
        deadline = time.monotonic() + 90
        while len(records) < sent["published"] and time.monotonic() < deadline:
            for messages in consumer.poll(timeout_ms=1000).values():
                for message in messages:
                    if message.offset > sent["last_offset"]:
                        continue
                    if message.value["run_id"] != sent["run_id"]:
                        raise ValueError("Unexpected run in the current Kafka offset range")
                    records.append(message.value["record"])
                    offsets.append(message.offset)
    finally:
        consumer.close()
    if len(records) != sent["published"]:
        raise TimeoutError(f"Received {len(records)} of {sent['published']} messages within 90 seconds")
    if len(set(offsets)) != len(offsets) or records_hash(records) != sent["records_sha256"]:
        raise ValueError("Kafka record contents or offsets do not match the Producer")
    save_json(DATA / "consumed_data.json", records)
    pd.DataFrame(records, columns=RAW_COLUMNS).to_csv(DATA / "consumed_data.csv", index=False)
    summary = {"run_id": sent["run_id"], "consumed": len(records), "hash_matches": True,
               "records_sha256": records_hash(records), "first_offset": offsets[0], "last_offset": offsets[-1]}
    save_json(RESULTS / "consumer.json", summary)
    print(f"Kafka Consumer: received {len(records)} messages; SHA-256 matches", flush=True)
    return summary


if __name__ == "__main__":
    consume()
