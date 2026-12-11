import os
from concurrent.futures import ProcessPoolExecutor, as_completed

from .extract import discover_files, read_chunks
from .load import Warehouse, now
from .transform import transform_row
from .utils import get_logger, retry
from .validate import validate_record


def file_key(path):
    st = os.stat(path)
    return f"{os.path.basename(path)}:{st.st_size}:{int(st.st_mtime)}"


def process_file(path, chunk_size=5000, retry_cfg=None):
    """Worker: extract -> transform -> validate one file. Runs in a separate process."""
    retry_cfg = retry_cfg or {}

    @retry(
        attempts=retry_cfg.get("attempts", 3),
        delay=retry_cfg.get("delay_seconds", 0.5),
        backoff=retry_cfg.get("backoff", 2.0),
        exceptions=(OSError,),
    )
    def _run():
        good, bad = [], []
        for chunk in read_chunks(path, chunk_size):
            for raw in chunk:
                try:
                    rec = transform_row(raw)
                except (ValueError, TypeError) as exc:
                    bad.append((raw, f"transform error: {exc}"))
                    continue
                errors = validate_record(rec)
                if errors:
                    bad.append((raw, "; ".join(errors)))
                else:
                    good.append(rec)
        return good, bad

    good, bad = _run()
    return path, good, bad


def run_pipeline(cfg, force=False):
    logger = get_logger(log_file=cfg.get("log_file"), level=cfg.get("log_level", "INFO"))
    started = now()
    os.makedirs(os.path.dirname(cfg["database_path"]) or ".", exist_ok=True)
    wh = Warehouse(cfg["database_path"])

    files = discover_files(cfg["input_dir"], cfg["file_pattern"])
    todo = [f for f in files if force or not wh.is_processed(file_key(f))]
    logger.info("Found %d file(s); %d to process", len(files), len(todo))

    total_good = total_bad = 0
    status = "SUCCESS"
    if todo:
        with ProcessPoolExecutor(max_workers=cfg["max_workers"]) as pool:
            futures = {
                pool.submit(process_file, f, cfg["chunk_size"], cfg["retry"]): f for f in todo
            }
            for fut in as_completed(futures):
                path = futures[fut]
                name = os.path.basename(path)
                try:
                    _, good, bad = fut.result()
                except Exception as exc:  # one bad file must not kill the run
                    logger.error("Failed %s: %s", name, exc)
                    status = "PARTIAL"
                    continue
                wh.upsert_orders(good, name, cfg["load_batch_size"])
                if bad:
                    wh.quarantine(bad, name)
                wh.mark_processed(file_key(path), len(good), len(bad))
                total_good += len(good)
                total_bad += len(bad)
                logger.info("Loaded %s: %d good, %d quarantined", name, len(good), len(bad))
        wh.build_gold()

    wh.log_run(started, len(todo), total_good, total_bad, status)
    wh.close()
    logger.info("Run complete: status=%s good=%d bad=%d", status, total_good, total_bad)
    return {"files": len(todo), "good": total_good, "bad": total_bad, "status": status}
