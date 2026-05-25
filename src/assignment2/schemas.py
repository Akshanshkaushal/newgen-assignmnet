from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, Field


class TriggerJoinRequest(BaseModel):
    users_csv: str = Field(default="input/users.csv")
    transactions_csv: str = Field(default="input/transactions.csv")
    output_csv: str = Field(default="output/result.csv")
    join_key: str = Field(default="user_id")
    algorithm: Literal["hash", "sort_merge"] = "hash"
    backend: Literal["background", "celery"] = "background"
