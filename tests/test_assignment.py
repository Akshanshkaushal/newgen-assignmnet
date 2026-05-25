from __future__ import annotations

import csv
from pathlib import Path

from assignment1 import external_sort_merge_join, partitioned_hash_join


def write_inputs(tmp_path: Path) -> tuple[Path, Path]:
    users = tmp_path / "users.csv"
    transactions = tmp_path / "transactions.csv"
    users.write_text("user_id,name\n1,Ada\n2,Grace\n3,Linus\n", encoding="utf-8")
    transactions.write_text("transaction_id,user_id,amount\nt1,1,10\nt2,1,20\nt3,3,30\n", encoding="utf-8")
    return users, transactions


def read_rows(path: Path) -> list[dict[str, str]]:
    with path.open("r", newline="", encoding="utf-8") as file:
        return list(csv.DictReader(file))


def test_hash_join(tmp_path: Path) -> None:
    users, transactions = write_inputs(tmp_path)
    output = tmp_path / "output" / "result.csv"
    result = partitioned_hash_join(users, transactions, output, partitions=4)

    assert result["rows_written"] == 3
    assert len(read_rows(output)) == 3


def test_sort_merge_join(tmp_path: Path) -> None:
    users, transactions = write_inputs(tmp_path)
    output = tmp_path / "output" / "result.csv"
    result = external_sort_merge_join(users, transactions, output, chunk_size=2)

    assert result["rows_written"] == 3
    assert len(read_rows(output)) == 3
