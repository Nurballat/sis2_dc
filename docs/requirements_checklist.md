# Requirement map

| Requirement | Implementation | Saved evidence |
|---|---|---|
| Public API, >=200, dates/numbers/categories | src/api_client.py | original_response.geojson, raw_data.csv, collection.json |
| Preserve original response, retry/timeout | src/api_client.py | snapshot_source.json and its SHA-256 |
| Real Broker, topic, JSON, >=200 messages | scripts/start_kafka.py; src/producer.py, consumer.py | producer.json, consumer.json |
| Defined Consumer termination | expected count and 90-second deadline | consumer.json and content hash |
| >=5 Pandera rules, invalid rows/errors | src/validator.py | validation.json, validation_errors.csv |
| >=3 deliberately invalid examples | negative_test in validator.py | data/test_only/, negative_tests.json |
| Missing values and duplicates | src/cleaner.py | cleaning.json |
| Types, text, NumPy, multiple conditions | src/cleaner.py | cleaned_data.csv, shallow_m5_events.csv |
| GroupBy and reshaping | src/cleaner.py | depth_summary.csv, depth_magnitude_pivot.csv |
| SQLite schema, primary key and SQL | sql/schema.sql; src/loader.py | earthquakes.db, database.json |
| Load twice, count and content comparison | src/loader.py | two matching content hashes, 0 added on second load |
| EDA, dimensions, types, stats, categories | src/analysis.py reads SQLite | analysis.json, descriptive_statistics.csv, data_types.csv |
| >=3 meaningful visualizations | src/analysis.py | figures/01*, 02*, 03* |
| Connected stage verification | src/verification.py | verification.json, execution.txt |
| Separate .py modules and exact commands | main.py and README.md | no notebook required |
| PDF with all stages and actual results | scripts/build_report.py | report/project_report.pdf |

Official group number and topic availability need the student's confirmation before submission.
