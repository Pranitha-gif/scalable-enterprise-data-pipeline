import argparse
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "src"))

from pipeline.config import load_config  # noqa: E402
from pipeline.runner import run_pipeline  # noqa: E402


def main():
    parser = argparse.ArgumentParser(description="Scalable Enterprise Data Pipeline")
    parser.add_argument("--config", default="config/pipeline.json")
    parser.add_argument("--force", action="store_true", help="reprocess files already loaded")
    parser.add_argument("--workers", type=int, help="override max_workers")
    args = parser.parse_args()

    cfg = load_config(args.config)
    if args.workers:
        cfg["max_workers"] = args.workers
    result = run_pipeline(cfg, force=args.force)
    print(result)


if __name__ == "__main__":
    main()
