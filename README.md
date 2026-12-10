# SIS 2 - Earthquake Data Pipeline

**Project owner:** Tursyn Nurbolat. Individual project.

Study worldwide earthquakes with magnitude 4.5 or higher in January 2025.
One event is one row. This is a small historical data project, not an earthquake prediction system.

USGS API → Kafka Producer → **real Kafka Broker** → Kafka Consumer → Pandera → pandas/NumPy → SQLite → EDA.


## Output files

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


## Sources

- [USGS event API](https://earthquake.usgs.gov/fdsnws/event/1/)
- [USGS GeoJSON fields](https://earthquake.usgs.gov/earthquakes/feed/v1.0/geojson.php)
- [Apache Kafka quick start](https://kafka.apache.org/39/getting-started/quickstart/)
- [Pandera schemas](https://pandera.readthedocs.io/en/stable/dataframe_schemas.html)
- [pandas](https://pandas.pydata.org/docs/)
- [NumPy](https://numpy.org/doc/stable/)
- [Python sqlite3](https://docs.python.org/3/library/sqlite3.html)
- [Matplotlib](https://matplotlib.org/stable/)
