"""Export API Endpoints (Xuất biên bản cuộc họp chuẩn hành chính .docx theo Hồ sơ Doanh nghiệp)."""
from __future__ import annotations

import json
from datetime import datetime

from fastapi import APIRouter, Depends, HTTPException, Query
from fastapi.responses import FileResponse
from sqlalchemy.orm import Session

from backend.app.core.database import get_db
from backend.app.models.entities import Meeting
from backend.app.services.docx_exporter import export_meeting_minutes_docx
from backend.app.services.meeting_processor import get_org_profile

router = APIRouter(prefix="/export", tags=["Export"])


@router.get("/{meeting_id}/docx")
def download_meeting_docx(
    meeting_id: int,
    include_transcript: bool = Query(True),
    db: Session = Depends(get_db),
):
    m = db.query(Meeting).filter(Meeting.id == meeting_id).first()
    if not m:
        raise HTTPException(status_code=404, detail="Không tìm thấy cuộc họp.")

    org = get_org_profile(db)
    summary = json.loads(m.summary_json or "{}")
    transcript = json.loads(m.transcript_json or "[]")
    out_path = export_meeting_minutes_docx(
        meeting_id=m.id,
        title=m.title,
        meeting_code=m.meeting_code or f"{org['doc_prefix']}-{m.id:03d}",
        location=m.location or org["default_location"],
        chairperson=m.chairperson or "Chủ tọa cuộc họp",
        secretary=m.secretary or "Thư ký cuộc họp",
        participants=m.participants or "",
        created_at=m.created_at or datetime.now(),
        summary=summary,
        transcript=transcript,
        org_name=org["org_name"],
        parent_org=org["parent_org"],
        city_name=org["city_name"],
        doc_prefix=org["doc_prefix"],
        include_transcript=include_transcript,
    )
    return FileResponse(
        path=str(out_path),
        filename=out_path.name,
        media_type="application/vnd.openxmlformats-officedocument.wordprocessingml.document",
    )
