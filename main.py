"""Run the connected pipeline. The Kafka Broker must already be running."""
import argparse
import contextlib
import sys

from src import analysis, api_client, cleaner, consumer, loader, producer, validator, verification
from src.config import RESULTS, prepare_folders


class Tee:
    def __init__(self, *streams):
        self.streams = streams

    def write(self, text):
        for stream in self.streams:
            stream.write(text)
        return len(text)

    def flush(self):
        for stream in self.streams:
            stream.flush()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--snapshot", action="store_true", help="Use the saved original USGS response; Kafka is still real")
    args = parser.parse_args()
    prepare_folders()
    (RESULTS / "verification.json").unlink(missing_ok=True)
    with (RESULTS / "execution.txt").open("w", encoding="utf-8") as log:
        with contextlib.redirect_stdout(Tee(sys.stdout, log)):
            print("SIS 2 | Earthquake pipeline | Tursyn Nurbolat", flush=True)
            api_client.collect(args.snapshot)
            producer.publish()
            consumer.consume()
            validator.validate()
            cleaner.clean()
            loader.load()
            analysis.analyse()
            verification.verify()


if __name__ == "__main__":
    try:
        main()
    except Exception as error:
        print(f"Pipeline stopped: {type(error).__name__}: {error}", file=sys.stderr)
        print("Check README.md. A real Kafka Broker is required at 127.0.0.1:19092.", file=sys.stderr)
        sys.exit(1)
