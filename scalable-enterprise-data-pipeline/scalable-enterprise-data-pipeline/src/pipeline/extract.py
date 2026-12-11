import csv
import glob
import os


def discover_files(input_dir, pattern="*.csv"):
    """Return all input files, sorted for deterministic runs."""
    return sorted(glob.glob(os.path.join(input_dir, pattern)))


def read_chunks(path, chunk_size=5000):
    """Stream a CSV in fixed-size chunks so memory stays bounded."""
    with open(path, "r", newline="", encoding="utf-8") as fh:
        reader = csv.DictReader(fh)
        chunk = []
        for row in reader:
            chunk.append(row)
            if len(chunk) >= chunk_size:
                yield chunk
                chunk = []
        if chunk:
            yield chunk
