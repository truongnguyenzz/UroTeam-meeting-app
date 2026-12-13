"""Meetings API Endpoints: upload, list, detail, edit transcript, rename speaker, re-summarize, stream audio."""
from __future__ import annotations

import json
import shutil
import uuid
from datetime import datetime
from pathlib import Path
from typing import List, Optional

from fastapi import APIRouter, BackgroundTasks, Depends, File, Form, HTTPException, UploadFile
from fastapi.responses import FileResponse
from sqlalchemy.orm import Session

from ai_engine.pipelines.summarizer import summarize_meeting
from backend.app.core.config import AUDIO_UPLOADS_DIR, IS_VERCEL, USE_CELERY
from backend.app.core.database import get_db
from backend.app.models.entities import Meeting
from backend.app.schemas.dto import (
    MeetingOut,
    MeetingSummary,
    MeetingUpdateRequest,
    SpeakerRenameRequest,
    TranscriptSegment,
)
from backend.app.services.meeting_processor import get_active_router, get_org_profile, process_meeting_pipeline

router = APIRouter(prefix="/meetings", tags=["Meetings"])


def _serialize_meeting(m: Meeting, doc_prefix: str = "BB-HỌP") -> MeetingOut:
    raw_transcript = json.loads(m.transcript_json or "[]")
    raw_summary = json.loads(m.summary_json or "{}")
    raw_failover = json.loads(m.failover_log_json or "[]")
    return MeetingOut(
        id=m.id,
        title=m.title,
        meeting_code=m.meeting_code or f"{doc_prefix}-{m.id:03d}",
        location=m.location or "",
        chairperson=m.chairperson or "",
        secretary=m.secretary or "",
        participants=m.participants or "",
        status=m.status or "pending",
        progress=m.progress or 0,
        error_message=m.error_message or "",
        audio_filename=m.audio_filename or "",
        audio_url=f"/api/v1/meetings/{m.id}/audio" if m.audio_path else "",
        duration_seconds=m.duration_seconds or 0.0,
        processing_time_ms=m.processing_time_ms or 0,
        dictionary_id=m.dictionary_id,
        stt_engine_used=m.stt_engine_used or "",
        diarizer_engine_used=m.diarizer_engine_used or "",
        llm_provider_used=m.llm_provider_used or "",
        llm_model_used=m.llm_model_used or "",
        transcript=[TranscriptSegment(**s) for s in raw_transcript],
        summary=MeetingSummary(**raw_summary) if raw_summary else MeetingSummary(),
        failover_log=raw_failover,
        created_at=m.created_at or datetime.utcnow(),
        updated_at=m.updated_at or datetime.utcnow(),
    )


@router.get("", response_model=List[MeetingOut])
def list_meetings(db: Session = Depends(get_db)):
    org = get_org_profile(db)
    rows = db.query(Meeting).order_by(Meeting.created_at.desc()).all()
    return [_serialize_meeting(m, org["doc_prefix"]) for m in rows]


@router.get("/{meeting_id}", response_model=MeetingOut)
def get_meeting(meeting_id: int, db: Session = Depends(get_db)):
    org = get_org_profile(db)
    m = db.query(Meeting).filter(Meeting.id == meeting_id).first()
    if not m:
        raise HTTPException(status_code=404, detail="Không tìm thấy cuộc họp.")
    return _serialize_meeting(m, org["doc_prefix"])


@router.post("/upload", response_model=MeetingOut)
def upload_meeting_audio(
    background_tasks: BackgroundTasks,
    file: UploadFile = File(...),
    title: str = Form(...),
    meeting_code: str = Form(""),
    location: str = Form(""),
    chairperson: str = Form("Chủ tọa cuộc họp"),
    secretary: str = Form("Thư ký cuộc họp"),
    participants: str = Form(""),
    dictionary_id: Optional[int] = Form(None),
    db: Session = Depends(get_db),
):
    org = get_org_profile(db)
    ext = Path(file.filename or "audio.wav").suffix.lower() or ".wav"
    if ext not in {".wav", ".mp3", ".m4a", ".ogg", ".webm", ".flac"}:
        raise HTTPException(status_code=400, detail=f"Định dạng âm thanh '{ext}' chưa được hỗ trợ.")

    saved_name = f"{datetime.now().strftime('%Y%m%d_%H%M%S')}_{uuid.uuid4().hex[:8]}{ext}"
    saved_path = AUDIO_UPLOADS_DIR / saved_name
    with saved_path.open("wb") as buffer:
        shutil.copyfileobj(file.file, buffer)

    meeting = Meeting(
        title=title.strip() or "Cuộc họp nội bộ",
        meeting_code=meeting_code.strip(),
        location=location.strip() or org["default_location"],
        chairperson=chairperson.strip() or "Chủ tọa cuộc họp",
        secretary=secretary.strip() or "Thư ký cuộc họp",
        participants=participants.strip(),
        status="pending",
        progress=5,
        audio_filename=file.filename or saved_name,
        audio_path=str(saved_path),
        dictionary_id=dictionary_id,
    )
    db.add(meeting)
    db.commit()
    db.refresh(meeting)

    if IS_VERCEL:
        # Trên Vercel Serverless, chạy trực tiếp 1-Pass đồng bộ để tránh container đóng băng sau response
        process_meeting_pipeline(meeting.id)
        db.refresh(meeting)
    elif USE_CELERY:
        from backend.app.worker.tasks import process_meeting_task
        process_meeting_task.delay(meeting.id)
    else:
        background_tasks.add_task(process_meeting_pipeline, meeting.id)

    return _serialize_meeting(meeting, org["doc_prefix"])


@router.put("/{meeting_id}", response_model=MeetingOut)
def update_meeting(meeting_id: int, body: MeetingUpdateRequest, db: Session = Depends(get_db)):
    org = get_org_profile(db)
    m = db.query(Meeting).filter(Meeting.id == meeting_id).first()
    if not m:
        raise HTTPException(status_code=404, detail="Không tìm thấy cuộc họp.")

    for field in ("title", "meeting_code", "location", "chairperson", "secretary", "participants"):
        val = getattr(body, field)
        if val is not None:
            setattr(m, field, val)

    if body.transcript is not None:
        m.transcript_json = json.dumps([s.model_dump() for s in body.transcript], ensure_ascii=False)
    if body.summary is not None:
        m.summary_json = json.dumps(body.summary.model_dump(), ensure_ascii=False)

    m.updated_at = datetime.utcnow()
    db.commit()
    db.refresh(m)
    return _serialize_meeting(m, org["doc_prefix"])


@router.post("/{meeting_id}/rename-speaker", response_model=MeetingOut)
def rename_speaker_bulk(meeting_id: int, body: SpeakerRenameRequest, db: Session = Depends(get_db)):
    org = get_org_profile(db)
    m = db.query(Meeting).filter(Meeting.id == meeting_id).first()
    if not m:
        raise HTTPException(status_code=404, detail="Không tìm thấy cuộc họp.")

    segments = json.loads(m.transcript_json or "[]")
    for seg in segments:
        if seg.get("speaker") == body.old_name:
            seg["speaker"] = body.new_name.strip() or body.old_name

    m.transcript_json = json.dumps(segments, ensure_ascii=False)
    m.updated_at = datetime.utcnow()
    db.commit()
    db.refresh(m)
    return _serialize_meeting(m, org["doc_prefix"])


@router.post("/{meeting_id}/resummarize", response_model=MeetingOut)
def resummarize_meeting(meeting_id: int, db: Session = Depends(get_db)):
    org = get_org_profile(db)
    m = db.query(Meeting).filter(Meeting.id == meeting_id).first()
    if not m:
        raise HTTPException(status_code=404, detail="Không tìm thấy cuộc họp.")

    segments = json.loads(m.transcript_json or "[]")
    router_ai = get_active_router(db)
    sum_res = summarize_meeting(
        m.title,
        segments,
        router=router_ai,
        org_name=org["org_name"],
        industry=org["industry"],
    )

    m.llm_provider_used = sum_res.pop("provider_used", "")
    m.llm_model_used = sum_res.pop("model_used", "")
    failover_chain = sum_res.pop("failover_chain", [])
    m.summary_json = json.dumps(sum_res, ensure_ascii=False)
    m.failover_log_json = json.dumps(failover_chain, ensure_ascii=False)
    m.updated_at = datetime.utcnow()
    db.commit()
    db.refresh(m)
    return _serialize_meeting(m, org["doc_prefix"])


@router.get("/{meeting_id}/audio")
def stream_meeting_audio(meeting_id: int, db: Session = Depends(get_db)):
    m = db.query(Meeting).filter(Meeting.id == meeting_id).first()
    if not m:
        raise HTTPException(status_code=404, detail="Không tìm thấy cuộc họp.")
    path = Path(m.processed_audio_path or m.audio_path)
    if not path.exists():
        path = Path(m.audio_path)
    if not path.exists():
        raise HTTPException(status_code=404, detail="Không tìm thấy file âm thanh.")
    return FileResponse(str(path), filename=path.name)


@router.delete("/{meeting_id}")
def delete_meeting(meeting_id: int, db: Session = Depends(get_db)):
    m = db.query(Meeting).filter(Meeting.id == meeting_id).first()
    if not m:
        raise HTTPException(status_code=404, detail="Không tìm thấy cuộc họp.")
    db.delete(m)
    db.commit()
    return {"deleted": True, "id": meeting_id}
