from __future__ import annotations

import csv
import logging
import shutil
import tempfile
from collections import defaultdict
from pathlib import Path
from time import perf_counter

from assignment1.csv_utils import bucket_for, create_temp_root, join_row, output_columns, read_header

logger = logging.getLogger(__name__)


def partition_csv(input_csv: Path, temp_dir: Path, prefix: str, join_key: str, partitions: int) -> None:
    header = read_header(input_csv)
    handles = []
    writers = []
    try:
        for i in range(partitions):
            file = (temp_dir / f"{prefix}_{i}.csv").open("w", newline="", encoding="utf-8")
            handles.append(file)
            writer = csv.DictWriter(file, fieldnames=header)
            writer.writeheader()
            writers.append(writer)

        with input_csv.open("r", newline="", encoding="utf-8") as file:
            reader = csv.DictReader(file)
            for row in reader:
                key = row.get(join_key)
                if not key:
                    continue
                writers[bucket_for(key, partitions)].writerow(row)
    finally:
        for file in handles:
            file.close()


# Approach 1:
# Partitioned hash join keeps memory bounded by splitting both large CSVs into buckets first.
def partitioned_hash_join(
    users_csv: Path,
    transactions_csv: Path,
    output_csv: Path,
    join_key: str = "user_id",
    partitions: int = 64,
) -> dict[str, float | int | str]:
    start = perf_counter()
    output_csv.parent.mkdir(parents=True, exist_ok=True)
    temp_dir = Path(tempfile.mkdtemp(prefix="hash_join_", dir=create_temp_root(output_csv)))

    logger.info("Assignment 1 hash join started")
    try:
        users_header = read_header(users_csv)
        tx_header = read_header(transactions_csv)
        result_header = output_columns(users_header, tx_header, join_key)

        partition_csv(users_csv, temp_dir, "users", join_key, partitions)
        partition_csv(transactions_csv, temp_dir, "transactions", join_key, partitions)

        rows_written = 0
        with output_csv.open("w", newline="", encoding="utf-8") as output_file:
            writer = csv.DictWriter(output_file, fieldnames=result_header)
            writer.writeheader()

            for i in range(partitions):
                users_by_id: dict[str, list[dict[str, str]]] = defaultdict(list)
                with (temp_dir / f"users_{i}.csv").open("r", newline="", encoding="utf-8") as file:
                    for user in csv.DictReader(file):
                        users_by_id[user[join_key]].append(user)

                with (temp_dir / f"transactions_{i}.csv").open(
                    "r", newline="", encoding="utf-8"
                ) as file:
                    for tx in csv.DictReader(file):
                        for user in users_by_id.get(tx[join_key], []):
                            writer.writerow(join_row(user, tx, users_header, tx_header, join_key))
                            rows_written += 1

        logger.info("Assignment 1 hash join finished: %s", output_csv)
        return {
            "algorithm": "hash",
            "rows_written": rows_written,
            "duration_seconds": round(perf_counter() - start, 3),
            "output_csv": str(output_csv),
        }
    finally:
        shutil.rmtree(temp_dir, ignore_errors=True)
