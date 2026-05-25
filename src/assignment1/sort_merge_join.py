from __future__ import annotations

import csv
import heapq
import logging
import shutil
import tempfile
from pathlib import Path
from time import perf_counter

from assignment1.csv_utils import create_temp_root, join_row, output_columns, read_header

logger = logging.getLogger(__name__)


def write_sorted_runs(
    input_csv: Path,
    temp_dir: Path,
    prefix: str,
    join_key: str,
    chunk_size: int,
) -> list[Path]:
    header = read_header(input_csv)
    runs: list[Path] = []
    chunk: list[dict[str, str]] = []

    def flush() -> None:
        if not chunk:
            return
        chunk.sort(key=lambda row: row[join_key])
        run_path = temp_dir / f"{prefix}_run_{len(runs)}.csv"
        with run_path.open("w", newline="", encoding="utf-8") as file:
            writer = csv.DictWriter(file, fieldnames=header)
            writer.writeheader()
            writer.writerows(chunk)
        runs.append(run_path)
        chunk.clear()

    with input_csv.open("r", newline="", encoding="utf-8") as file:
        for row in csv.DictReader(file):
            if row.get(join_key):
                chunk.append(row)
            if len(chunk) >= chunk_size:
                flush()
    flush()
    return runs


def merge_runs(runs: list[Path], output_csv: Path, join_key: str) -> None:
    header = read_header(runs[0])
    files = [run.open("r", newline="", encoding="utf-8") for run in runs]
    try:
        readers = [csv.DictReader(file) for file in files]
        heap: list[tuple[str, int, dict[str, str]]] = []
        for i, reader in enumerate(readers):
            row = next(reader, None)
            if row:
                heapq.heappush(heap, (row[join_key], i, row))

        with output_csv.open("w", newline="", encoding="utf-8") as output:
            writer = csv.DictWriter(output, fieldnames=header)
            writer.writeheader()
            while heap:
                _, i, row = heapq.heappop(heap)
                writer.writerow(row)
                next_row = next(readers[i], None)
                if next_row:
                    heapq.heappush(heap, (next_row[join_key], i, next_row))
    finally:
        for file in files:
            file.close()


# Approach 2:
# External sort-merge join sorts chunks on disk and then joins the sorted streams.
def external_sort_merge_join(
    users_csv: Path,
    transactions_csv: Path,
    output_csv: Path,
    join_key: str = "user_id",
    chunk_size: int = 50_000,
) -> dict[str, float | int | str]:
    start = perf_counter()
    output_csv.parent.mkdir(parents=True, exist_ok=True)
    temp_dir = Path(tempfile.mkdtemp(prefix="sort_join_", dir=create_temp_root(output_csv)))

    logger.info("Assignment 1 sort-merge join started")
    try:
        users_header = read_header(users_csv)
        tx_header = read_header(transactions_csv)
        result_header = output_columns(users_header, tx_header, join_key)

        sorted_users = temp_dir / "users_sorted.csv"
        sorted_tx = temp_dir / "transactions_sorted.csv"
        merge_runs(write_sorted_runs(users_csv, temp_dir, "users", join_key, chunk_size), sorted_users, join_key)
        merge_runs(
            write_sorted_runs(transactions_csv, temp_dir, "transactions", join_key, chunk_size),
            sorted_tx,
            join_key,
        )

        rows_written = 0
        with (
            sorted_users.open("r", newline="", encoding="utf-8") as users_file,
            sorted_tx.open("r", newline="", encoding="utf-8") as tx_file,
            output_csv.open("w", newline="", encoding="utf-8") as output_file,
        ):
            users = csv.DictReader(users_file)
            txs = csv.DictReader(tx_file)
            writer = csv.DictWriter(output_file, fieldnames=result_header)
            writer.writeheader()

            user = next(users, None)
            tx = next(txs, None)
            while user and tx:
                if user[join_key] < tx[join_key]:
                    user = next(users, None)
                elif user[join_key] > tx[join_key]:
                    tx = next(txs, None)
                else:
                    key = user[join_key]
                    user_group = []
                    tx_group = []
                    while user and user[join_key] == key:
                        user_group.append(user)
                        user = next(users, None)
                    while tx and tx[join_key] == key:
                        tx_group.append(tx)
                        tx = next(txs, None)
                    for user_row in user_group:
                        for tx_row in tx_group:
                            writer.writerow(join_row(user_row, tx_row, users_header, tx_header, join_key))
                            rows_written += 1

        logger.info("Assignment 1 sort-merge join finished: %s", output_csv)
        return {
            "algorithm": "sort_merge",
            "rows_written": rows_written,
            "duration_seconds": round(perf_counter() - start, 3),
            "output_csv": str(output_csv),
        }
    finally:
        shutil.rmtree(temp_dir, ignore_errors=True)
