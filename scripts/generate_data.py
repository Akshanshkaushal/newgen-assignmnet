from __future__ import annotations

import argparse
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]


def generate_data(users: int, transactions: int, output_dir: Path) -> None:
    output_dir.mkdir(parents=True, exist_ok=True)
    print("Generating synthetic datasets...")

    users_df = pd.DataFrame(
        {
            "user_id": np.arange(1, users + 1),
            "name": ["User_" + str(i) for i in range(users)],
            "signup_date": pd.date_range(start="2020-01-01", periods=users, freq="min"),
        }
    )
    users_df.to_csv(output_dir / "users.csv", index=False)
    print("users.csv created.")

    transactions_df = pd.DataFrame(
        {
            "transaction_id": np.arange(1, transactions + 1),
            "user_id": np.random.randint(1, users + 1, size=transactions),
            "amount": np.random.uniform(5.0, 500.0, size=transactions).round(2),
        }
    )
    transactions_df.to_csv(output_dir / "transactions.csv", index=False)
    print("transactions.csv created.")


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--users", type=int, default=5_000_000)
    parser.add_argument("--transactions", type=int, default=10_000_000)
    parser.add_argument("--output-dir", type=Path, default=ROOT / "data" / "input")
    args = parser.parse_args()
    generate_data(args.users, args.transactions, args.output_dir)


if __name__ == "__main__":
    main()
