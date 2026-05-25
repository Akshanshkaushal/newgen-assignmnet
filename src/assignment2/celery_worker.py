from __future__ import annotations

from celery import Celery

from assignment2.config import REDIS_URL
from assignment2.runner import run_join
from assignment2.schemas import TriggerJoinRequest

celery_app = Celery("assignment_worker", broker=REDIS_URL, backend=REDIS_URL)


@celery_app.task(name="run_join_task")
def run_join_task(job_id: str, request_data: dict[str, object]) -> None:
    # Assignment 2, Approach 2: Celery runs the join in a separate worker process.
    run_join(job_id, TriggerJoinRequest(**request_data))
