import json
import os

DEFAULTS = {
    "input_dir": "data/raw",
    "file_pattern": "*.csv",
    "database_path": "data/output/warehouse.db",
    "chunk_size": 5000,
    "load_batch_size": 2000,
    "max_workers": 4,
    "retry": {"attempts": 3, "delay_seconds": 0.5, "backoff": 2.0},
    "log_file": "logs/pipeline.log",
    "log_level": "INFO",
}


def load_config(path="config/pipeline.json"):
    cfg = dict(DEFAULTS)
    if os.path.exists(path):
        with open(path, "r", encoding="utf-8") as fh:
            cfg.update(json.load(fh))
    return cfg
