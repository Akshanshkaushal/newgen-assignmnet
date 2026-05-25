from __future__ import annotations

import logging
from uuid import uuid4

from fastapi import BackgroundTasks, FastAPI, HTTPException

from assignment2.job_store import read_job, update_job, write_job
from assignment2.runner import run_join, safe_path
from assignment2.schemas import TriggerJoinRequest

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")

app = FastAPI(title="Scalable Data Processing API")


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok"}


@app.post("/trigger-join", status_code=202)
def trigger_join(request: TriggerJoinRequest, background_tasks: BackgroundTasks) -> dict[str, str]:
    # Assignment 2: API returns immediately with a job_id.
    users_csv = safe_path(request.users_csv)
    transactions_csv = safe_path(request.transactions_csv)
    if not users_csv.exists():
        raise HTTPException(
            status_code=404,
            detail=(
                f"input CSV not found: {users_csv.name}. "
                "Run: python scripts/generate_data.py"
            ),
        )
    if not transactions_csv.exists():
        raise HTTPException(
            status_code=404,
            detail=(
                f"input CSV not found: {transactions_csv.name}. "
                "Run: python scripts/generate_data.py"
            ),
        )

    job_id = str(uuid4())
    write_job(job_id, {"status": "pending"})

    if request.backend == "celery":
        from assignment2.celery_worker import run_join_task

        run_join_task.delay(job_id, request.model_dump())
        update_job(job_id, status="queued")
    else:
        background_tasks.add_task(run_join, job_id, request)

    job = read_job(job_id) or {"status": "pending"}
    return {"job_id": job_id, "status": str(job["status"]), "status_url": f"/job/{job_id}"}


@app.get("/job/{job_id}")
def get_job(job_id: str) -> dict[str, object]:
    job = read_job(job_id)
    if job is None:
        raise HTTPException(status_code=404, detail="job not found")
    return {"job_id": job_id, **job}
