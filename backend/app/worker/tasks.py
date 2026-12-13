"""Celery async tasks for processing long BSR meetings (1-3 hours)."""
from __future__ import annotations

from backend.app.worker.celery_app import celery_app
from backend.app.services.meeting_processor import process_meeting_pipeline


@celery_app.task(name="bsr.process_meeting")
def process_meeting_task(meeting_id: int) -> dict:
    process_meeting_pipeline(meeting_id)
    return {"meeting_id": meeting_id, "status": "dispatched"}
