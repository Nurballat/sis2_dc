"""Start a real single-node Kafka 3.9.1 Broker locally (Java 17+, macOS/Linux)."""
import hashlib
import os
from pathlib import Path
import shutil
import signal
import socket
import subprocess
import tarfile
import urllib.request
import uuid

ROOT = Path(__file__).resolve().parent.parent
RUNTIME = ROOT / ".runtime"
VERSION = "3.9.1"
NAME = f"kafka_2.13-{VERSION}"
URL = f"https://archive.apache.org/dist/kafka/{VERSION}/{NAME}.tgz"


def download_kafka():
    home = RUNTIME / NAME
    if home.exists():
        return home
    archive = RUNTIME / f"{NAME}.tgz"
    print("Downloading the official Apache Kafka distribution...", flush=True)
    urllib.request.urlretrieve(URL, archive)
    with urllib.request.urlopen(URL + ".sha512", timeout=60) as response:
        checksum_text = response.read().decode()
    actual = hashlib.sha512(archive.read_bytes()).hexdigest()
    # Apache checksum files may contain a filename and upper-case hex digits.
    compact = "".join(c for c in checksum_text.split(":")[-1] if c in "0123456789abcdefABCDEF").lower()
    if actual not in compact and actual not in checksum_text.lower():
        raise ValueError("Apache Kafka SHA-512 checksum mismatch")
    with tarfile.open(archive) as package:
        package.extractall(RUNTIME, filter="data")
    archive.unlink()
    return home


def main():
    java = shutil.which("java")
    if not java:
        raise RuntimeError("Install Java 17 or newer; see README.md")
    java_info = subprocess.run([java, "-version"], capture_output=True, text=True)
    print(java_info.stderr.splitlines()[0], flush=True)
    with socket.socket() as test:
        if test.connect_ex(("127.0.0.1", 19092)) == 0:
            raise RuntimeError("Port 19092 is already in use. Check whether this project's Broker is running.")
    RUNTIME.mkdir(exist_ok=True)
    home = download_kafka()
    config = RUNTIME / "server.properties"
    logs = RUNTIME / "kafka-data"
    config.write_text(f"""process.roles=broker,controller
node.id=1
controller.quorum.voters=1@127.0.0.1:19093
listeners=PLAINTEXT://127.0.0.1:19092,CONTROLLER://127.0.0.1:19093
advertised.listeners=PLAINTEXT://127.0.0.1:19092
listener.security.protocol.map=CONTROLLER:PLAINTEXT,PLAINTEXT:PLAINTEXT
controller.listener.names=CONTROLLER
inter.broker.listener.name=PLAINTEXT
log.dirs={logs}
num.partitions=1
offsets.topic.replication.factor=1
transaction.state.log.replication.factor=1
transaction.state.log.min.isr=1
group.initial.rebalance.delay.ms=0
""")
    # Вызываем Java списком аргументов: shell-скрипты Kafka ломают путь с пробелом
    # в имени папки Data Collect. Никакие файлы Kafka менять не нужно.
    command = [java, "-Xms256M", "-Xmx512M",
               f"-Dlog4j.configuration={(home / 'config/log4j.properties').as_uri()}",
               f"-Dkafka.logs.dir={RUNTIME / 'broker-logs'}", "-cp", str(home / "libs/*")]
    if not (logs / "meta.properties").exists():
        cluster_id = __import__("base64").urlsafe_b64encode(uuid.uuid4().bytes).decode().rstrip("=")
        subprocess.run(command + ["kafka.tools.StorageTool", "format", "-t", cluster_id,
                        "-c", str(config)], check=True)
    print("Starting real Kafka at 127.0.0.1:19092. Keep this terminal open; Ctrl+C stops it.", flush=True)
    process = subprocess.Popen(command + ["kafka.Kafka", str(config)])
    (RUNTIME / "broker.pid").write_text(str(process.pid))
    try:
        result = process.wait()
        if result != 0:
            raise RuntimeError(f"Kafka exited with code {result}")
    except KeyboardInterrupt:
        process.send_signal(signal.SIGINT)
        process.wait(timeout=30)
        print("Kafka stopped.")
    finally:
        (RUNTIME / "broker.pid").unlink(missing_ok=True)


if __name__ == "__main__":
    main()
