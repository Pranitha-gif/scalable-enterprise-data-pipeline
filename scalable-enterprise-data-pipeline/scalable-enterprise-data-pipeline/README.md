# Scalable Enterprise Data Pipeline

A simple, dependency-free (Python standard library only) base project showing the core
patterns of a scalable enterprise batch pipeline: **Extract → Transform → Validate →
Load → Aggregate**, in a Bronze/Silver/Gold style.

## Architecture

```
data/raw/*.csv ──► Extract (chunked streaming)
                      │
                      ▼   parallel, one process per file
                 Transform (clean, standardise) ──► Validate (business rules)
                      │                                   │
                  good records                       bad records
                      ▼                                   ▼
              fact_orders (idempotent upsert)        quarantine table
                      │
                      ▼
              gold_daily_sales (aggregated)

Metadata tables: processed_files (incremental loads), pipeline_runs (run audit)
```

## Scalability features

| Feature | Where |
|---|---|
| Chunked file streaming (bounded memory) | `extract.py` |
| Parallel processing across files | `runner.py` (`ProcessPoolExecutor`) |
| Batch inserts | `load.py` |
| Idempotent upserts (safe re-runs) | `fact_orders` `ON CONFLICT` |
| Incremental loads (skip unchanged files) | `processed_files` |
| Retry with exponential backoff | `utils.py` |
| Bad-record quarantine (pipeline never stops on dirty data) | `quarantine` table |
| Run audit and logging | `pipeline_runs`, `logs/pipeline.log` |
| Config-driven | `config/pipeline.json` |

## Quick start

```bash
python scripts/generate_sample_data.py --files 4 --rows 2000   # create sample data
python main.py                                                 # run the pipeline
python main.py                                                 # 2nd run: files skipped
python main.py --force --workers 8                             # reprocess, 8 workers
python -m unittest discover -s tests -v                        # run tests
```

Inspect results:

```bash
sqlite3 data/output/warehouse.db "SELECT * FROM gold_daily_sales LIMIT 10;"
sqlite3 data/output/warehouse.db "SELECT reason, COUNT(*) FROM quarantine GROUP BY reason;"
sqlite3 data/output/warehouse.db "SELECT * FROM pipeline_runs;"
```

## Project structure

```
config/pipeline.json        settings
src/pipeline/               extract, transform, validate, load, runner, utils
scripts/                    sample data generator
tests/                      unit and end-to-end tests
main.py                     CLI entry point
```

## Taking it to production

- Swap SQLite for PostgreSQL / Snowflake / a lakehouse (Delta, Iceberg); keep the same upsert logic.
- Replace file discovery with S3/ADLS/Kafka sources; write workers' output to Parquet staging.
- Orchestrate with Airflow, Dagster or Prefect; add metrics (Prometheus) and alerting.
