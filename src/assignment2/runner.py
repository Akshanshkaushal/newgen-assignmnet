from __future__ import annotations

import logging
from pathlib import Path

from fastapi import HTTPException

from assignment1 import external_sort_merge_join, partitioned_hash_join
from assignment2.config import DATA_DIR
from assignment2.job_store import update_job
from assignment2.schemas import TriggerJoinRequest

logger = logging.getLogger(__name__)


def safe_path(relative_path: str) -> Path:
    path = (DATA_DIR / relative_path).resolve()
    if DATA_DIR not in path.parents and path != DATA_DIR:
        raise HTTPException(status_code=400, detail="path must stay inside data directory")
    return path


def run_join(job_id: str, request: TriggerJoinRequest) -> None:
    # Assignment 2: background task executes Assignment 1 without blocking the API request.
    try:
        update_job(job_id, status="running")
        logger.info("Assignment 2 job %s started", job_id)

        users_csv = safe_path(request.users_csv)
        transactions_csv = safe_path(request.transactions_csv)
        output_csv = safe_path(request.output_csv)

        if request.algorithm == "hash":
            result = partitioned_hash_join(users_csv, transactions_csv, output_csv, request.join_key)
        else:
            result = external_sort_merge_join(users_csv, transactions_csv, output_csv, request.join_key)

        update_job(job_id, status="succeeded", result=result)
        logger.info("Assignment 2 job %s finished. Output written to %s", job_id, output_csv)
    except Exception as exc:
        update_job(job_id, status="failed", error=str(exc))
        logger.exception("Assignment 2 job %s failed", job_id)
