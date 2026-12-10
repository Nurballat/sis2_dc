# SIS 2 - Earthquake Data Pipeline

**Project owner:** Tursyn Nurbolat. Individual project.

Study worldwide earthquakes with magnitude 4.5 or higher in January 2025.
One event is one row. This is a small historical data project, not an earthquake prediction system.

USGS API → Kafka Producer → **real Kafka Broker** → Kafka Consumer → Pandera → pandas/NumPy → SQLite → EDA.

## 1. Install Python packages

Use Python 3.11-3.13. Run these commands from the project folder:

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
```

On Windows activate with `.venv\Scripts\activate` and use the Docker option below.
`requirements.txt` gives supported version ranges; `requirements-lock.txt` records the tested environment.
No API key and no SQLite server are required.

## 2. Start Kafka - choose one option

### Option A: local Java (tested on this Mac)

Install Java 17 or newer. On macOS the system Java installation is sufficient if `java -version` works.
On Linux install OpenJDK 17 using your distribution's package manager.

Terminal 1, from this project:

```bash
source .venv/bin/activate
python scripts/start_kafka.py
```

The first start downloads Apache Kafka 3.9.1 from Apache and checks its SHA-512 checksum.
Wait for the Kafka server to finish starting. Keep this terminal open. Ctrl+C stops it.
Downloaded files and Broker logs stay in the ignored `.runtime/` folder.
This project uses ports **19092 and 19093**, separate from the weather project's ports.

### Option B: Docker

Install and start Docker Desktop, then run:

```bash
docker compose up -d
docker compose logs kafka
```

Wait for the Broker to start before running Python. Stop it with `docker compose down`.
Use only one Kafka option at a time. The Docker alternative is provided but was not executed on this Mac.
The Broker is a local learning configuration with one node, one partition and replication factor 1.

## 3. Run the complete pipeline

Terminal 2, from this project:

```bash
source .venv/bin/activate
python main.py --snapshot
python -m src.verification
python -m unittest discover -s tests -v
python scripts/build_report.py
```

`--snapshot` reads the included original USGS GeoJSON response, checks its checksum,
and then sends its records through the **real Broker**. It does not simulate streaming.
This is the simplest repeatable demonstration.

For a new API request instead:

```bash
python main.py
```

USGS can revise historical events. If a new live request differs from the stored database,
the loader deliberately stops rather than silently keeping conflicting values.
Archive/rename `data/earthquakes.db` before rebuilding from a revised catalog, then rerun the full pipeline.
The raw source and collection metadata are saved before validation.

## 4. Run the stages separately

```bash
python -m src.api_client --snapshot
python -m src.producer
python -m src.consumer
python -m src.validator
python -m src.cleaner
python -m src.loader
python -m src.analysis
python -m src.verification
```

Use `python -m src.api_client` for a live API request. Always run from the project root.
Producer and Consumer are separate scripts. The Producer creates the topic
`nurbolat-earthquakes-2025`, waits for delivery acknowledgements, and records offsets.
The Consumer seeks to the first offset of that run, reads the expected number of messages,
verifies their SHA-256 hash, and stops. It raises an error after 90 seconds if incomplete.
`KAFKA_BOOTSTRAP_SERVERS` can override the default `127.0.0.1:19092`.

## 5. Output files

- `data/original_response.geojson`: unmodified API response.
- `data/raw_data.csv`, `data/consumed_data.csv`: before and after Kafka.
- `data/valid_data.csv`, `data/invalid_data.csv`: Pandera results.
- `data/test_only/`: three deliberately invalid examples, excluded from production.
- `data/cleaned_data.csv`, `data/shallow_m5_events.csv`: transformed data and a multi-condition filter.
- `data/earthquakes.db`: the final SQLite table `earthquakes`.
- `results/`: counts, errors, GroupBy, pivot, SQL verification and run identifiers.
- `figures/`: three EDA plots produced from the SQLite table.
- `report/project_report.pdf`: simple English report, with recorded execution evidence.
- `docs/explanation_ru.md`: explanation and preparation for the individual defence.

The saved dataset has 655 events. Expected result: 655 collected, published, consumed,
valid, cleaned and stored; 0 invalid real records; 3/3 invalid test records rejected;
12/12 pipeline checks passed. The loader runs twice and checks every stored value:
the second insertion adds 0 rows and the content hash stays unchanged.
No fake missing values or duplicates are inserted into the production data.

## 6. View SQLite

If the `sqlite3` command is available:

```bash
sqlite3 data/earthquakes.db < sql/verification.sql
```

Otherwise open `data/earthquakes.db` with a SQLite viewer, or use Python:

```bash
python -c "import sqlite3; c=sqlite3.connect('file:data/earthquakes.db?mode=ro', uri=True); print(c.execute('SELECT COUNT(*) FROM earthquakes').fetchone())"
```

`sql/schema.sql` uses the SQLite dialect. An MSSQL extension may show misleading warnings.

## Scope and limits

The API selects M4.5+ earthquakes only. Counts do not represent all earthquakes.
Reported magnitudes use several measurement types; comparisons are exploratory.
Depth groups are explicit project bins: <70 km, 70 to <300 km, and >=300 km.
One month cannot establish a long-term trend or predict future earthquakes.
The same connected records pass through all stages. No machine learning training is needed.
Before submission, confirm the API is available for this student's group and add the official group number.

## Sources

- [USGS event API](https://earthquake.usgs.gov/fdsnws/event/1/)
- [USGS GeoJSON fields](https://earthquake.usgs.gov/earthquakes/feed/v1.0/geojson.php)
- [Apache Kafka quick start](https://kafka.apache.org/39/getting-started/quickstart/)
- [Pandera schemas](https://pandera.readthedocs.io/en/stable/dataframe_schemas.html)
- [pandas](https://pandas.pydata.org/docs/)
- [NumPy](https://numpy.org/doc/stable/)
- [Python sqlite3](https://docs.python.org/3/library/sqlite3.html)
- [Matplotlib](https://matplotlib.org/stable/)
