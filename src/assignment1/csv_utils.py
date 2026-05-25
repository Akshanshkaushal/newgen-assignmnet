from __future__ import annotations

import csv
import hashlib
from pathlib import Path


def bucket_for(value: str, partitions: int) -> int:
    digest = hashlib.md5(value.encode(), usedforsecurity=False).hexdigest()
    return int(digest, 16) % partitions


def read_header(path: Path) -> list[str]:
    with path.open("r", newline="", encoding="utf-8") as file:
        return next(csv.reader(file))


def output_columns(users_header: list[str], tx_header: list[str], join_key: str) -> list[str]:
    return (
        [join_key]
        + [f"user.{col}" for col in users_header if col != join_key]
        + [f"transaction.{col}" for col in tx_header if col != join_key]
    )


def join_row(
    user: dict[str, str],
    tx: dict[str, str],
    users_header: list[str],
    tx_header: list[str],
    join_key: str,
) -> dict[str, str]:
    row = {join_key: user[join_key]}
    row.update({f"user.{col}": user.get(col, "") for col in users_header if col != join_key})
    row.update({f"transaction.{col}": tx.get(col, "") for col in tx_header if col != join_key})
    return row


def create_temp_root(output_csv: Path) -> Path:
    temp_root = output_csv.parent.parent / "tmp"
    temp_root.mkdir(parents=True, exist_ok=True)
    return temp_root
