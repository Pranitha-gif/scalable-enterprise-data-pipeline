"""Generate sample CSV files (with a few deliberately bad rows) for testing."""
import argparse
import csv
import os
import random
from datetime import date, timedelta

PRODUCTS = ["laptop", "monitor", "keyboard", "mouse", "dock", "headset"]
COUNTRIES = ["US", "IN", "GB", "DE", "SG"]


def make_row(i, rng):
    d = date(2026, 1, 1) + timedelta(days=rng.randint(0, 300))
    return {
        "order_id": f"ORD{i:08d}",
        "customer_id": f"c{rng.randint(1, 5000):05d}",
        "email": f"user{rng.randint(1, 5000)}@example.com",
        "country": rng.choice(COUNTRIES),
        "product": rng.choice(PRODUCTS),
        "quantity": rng.randint(1, 10),
        "unit_price": round(rng.uniform(10, 1500), 2),
        "order_date": d.isoformat(),
    }


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--files", type=int, default=4)
    p.add_argument("--rows", type=int, default=2000)
    p.add_argument("--out", default="data/raw")
    a = p.parse_args()
    os.makedirs(a.out, exist_ok=True)
    rng = random.Random(42)
    n = 0
    for f in range(a.files):
        path = os.path.join(a.out, f"orders_part_{f + 1:02d}.csv")
        with open(path, "w", newline="", encoding="utf-8") as fh:
            w = csv.DictWriter(fh, fieldnames=list(make_row(0, rng).keys()))
            w.writeheader()
            for _ in range(a.rows):
                n += 1
                row = make_row(n, rng)
                if n % 250 == 0:
                    row["quantity"] = "abc"          # bad: not a number
                elif n % 333 == 0:
                    row["email"] = "not-an-email"    # bad: invalid email
                elif n % 400 == 0:
                    row["quantity"] = -2             # bad: negative quantity
                w.writerow(row)
        print("wrote", path)


if __name__ == "__main__":
    main()
