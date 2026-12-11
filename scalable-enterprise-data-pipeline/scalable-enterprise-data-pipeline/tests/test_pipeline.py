import os
import sqlite3
import sys
import tempfile
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "src"))

from pipeline.runner import run_pipeline  # noqa: E402
from pipeline.transform import transform_row  # noqa: E402
from pipeline.validate import validate_record  # noqa: E402

HEADER = "order_id,customer_id,email,country,product,quantity,unit_price,order_date\n"


class TransformValidateTests(unittest.TestCase):
    def test_transform_cleans_values(self):
        rec = transform_row({"order_id": " A1 ", "customer_id": "c1", "email": "X@Y.COM",
                             "country": "in", "product": "laptop", "quantity": "2",
                             "unit_price": "10.5", "order_date": "05/03/2026"})
        self.assertEqual(rec["order_id"], "A1")
        self.assertEqual(rec["country"], "IN")
        self.assertEqual(rec["total_amount"], 21.0)
        self.assertEqual(rec["order_date"], "2026-03-05")

    def test_validation_flags_bad_email(self):
        rec = transform_row({"order_id": "A1", "customer_id": "c1", "email": "bad",
                             "country": "US", "product": "x", "quantity": "1",
                             "unit_price": "1", "order_date": "2026-01-01"})
        self.assertIn("invalid email", validate_record(rec))


class EndToEndTests(unittest.TestCase):
    def test_pipeline_is_idempotent_and_quarantines(self):
        with tempfile.TemporaryDirectory() as tmp:
            raw = os.path.join(tmp, "raw")
            os.makedirs(raw)
            with open(os.path.join(raw, "a.csv"), "w") as fh:
                fh.write(HEADER)
                fh.write("1,c1,a@b.com,US,laptop,2,100,2026-01-01\n")
                fh.write("2,c2,b@b.com,IN,mouse,1,20,2026-01-02\n")
                fh.write("3,c3,b@b.com,IN,mouse,xx,20,2026-01-02\n")  # bad
            cfg = {"input_dir": raw, "file_pattern": "*.csv",
                   "database_path": os.path.join(tmp, "w.db"), "chunk_size": 2,
                   "load_batch_size": 2, "max_workers": 2,
                   "retry": {"attempts": 2, "delay_seconds": 0.01, "backoff": 1},
                   "log_file": None, "log_level": "ERROR"}
            r1 = run_pipeline(cfg)
            self.assertEqual((r1["good"], r1["bad"]), (2, 1))
            r2 = run_pipeline(cfg)  # unchanged file -> skipped
            self.assertEqual(r2["files"], 0)
            r3 = run_pipeline(cfg, force=True)  # forced -> upsert, no duplicates
            self.assertEqual(r3["good"], 2)
            conn = sqlite3.connect(cfg["database_path"])
            self.assertEqual(conn.execute("SELECT COUNT(*) FROM fact_orders").fetchone()[0], 2)
            self.assertEqual(conn.execute("SELECT COUNT(*) FROM gold_daily_sales").fetchone()[0], 2)
            conn.close()


if __name__ == "__main__":
    unittest.main()
