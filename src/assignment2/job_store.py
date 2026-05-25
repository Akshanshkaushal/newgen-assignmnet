from __future__ import annotations

import json
from pathlib import Path

from assignment2.config import JOBS_DIR


def job_path(job_id: str) -> Path:
    return JOBS_DIR / f"{job_id}.json"


def write_job(job_id: str, data: dict[str, object]) -> None:
    job_path(job_id).write_text(json.dumps(data, indent=2), encoding="utf-8")


def read_job(job_id: str) -> dict[str, object] | None:
    path = job_path(job_id)
    if not path.exists():
        return None
    return json.loads(path.read_text(encoding="utf-8"))


def update_job(job_id: str, **updates: object) -> None:
    current = read_job(job_id) or {}
    current.update(updates)
    write_job(job_id, current)
