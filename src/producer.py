"""2. Producer отправляет каждую строку в настоящий Kafka Broker."""
import json

from kafka import KafkaProducer
from kafka.admin import KafkaAdminClient, NewTopic
from kafka.errors import TopicAlreadyExistsError

from src.common import read_json, records_hash, save_json
from src.config import BROKER, DATA, RESULTS, TOPIC


def publish():
    source = read_json(RESULTS / "collection.json")
    records = read_json(DATA / "raw_data.json")
    if len(records) != source["collected"] or records_hash(records) != source["records_sha256"]:
        raise ValueError("Raw data differs from the collection result")
    admin = KafkaAdminClient(bootstrap_servers=BROKER, api_version_auto_timeout_ms=8000)
    try:
        try:
            admin.create_topics([NewTopic(TOPIC, num_partitions=1, replication_factor=1)])
        except TopicAlreadyExistsError:
            pass
        topic = admin.describe_topics([TOPIC])[0]
        if len(topic["partitions"]) != 1:
            raise ValueError("This small project expects one Kafka partition")
    finally:
        admin.close()
    producer = KafkaProducer(bootstrap_servers=BROKER, acks="all", retries=3,
        max_block_ms=10000, request_timeout_ms=10000, api_version_auto_timeout_ms=8000,
        value_serializer=lambda item: json.dumps(item, ensure_ascii=False, allow_nan=False).encode("utf-8"))
    offsets = []
    try:
        for record in records:
            message = {"run_id": source["run_id"], "record": record}
            result = producer.send(TOPIC, partition=0, key=record["event_id"].encode(), value=message).get(timeout=20)
            offsets.append(result.offset)
        producer.flush(timeout=20)
    finally:
        producer.close(timeout=10)
    summary = {"run_id": source["run_id"], "published": len(offsets), "topic": TOPIC,
               "broker": BROKER, "partition": 0, "first_offset": offsets[0], "last_offset": offsets[-1],
               "records_sha256": records_hash(records)}
    save_json(RESULTS / "producer.json", summary)
    print(f"Kafka Producer: acknowledged {len(offsets)} messages; offsets {offsets[0]}..{offsets[-1]}", flush=True)
    return summary


if __name__ == "__main__":
    publish()
