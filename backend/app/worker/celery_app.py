"""Celery App configuration for production async processing (Redis broker)."""
from __future__ import annotations

from celery import Celery
from backend.app.core.config import REDIS_URL

celery_app = Celery(
    "bsr_meeting_worker",
    broker=REDIS_URL,
    backend=REDIS_URL,
    include=["backend.app.worker.tasks"],
)
celery_app.conf.update(
    task_serializer="json",
    result_serializer="json",
    accept_content=["json"],
    timezone="Asia/Ho_Chi_Minh",
)
