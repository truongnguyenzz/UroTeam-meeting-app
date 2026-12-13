"""Voiceprint Registry API Endpoints (Kho mẫu giọng nói lãnh đạo/nhân sự BSR)."""
from __future__ import annotations

import json
import shutil
import uuid
from pathlib import Path
from typing import List, Optional

from fastapi import APIRouter, Depends, File, Form, HTTPException, UploadFile
from sqlalchemy.orm import Session

from ai_engine.pipelines.audio_preprocess import preprocess_audio
from ai_engine.pipelines.diarizer import extract_voiceprint_embedding
from backend.app.core.config import VOICEPRINTS_DIR
from backend.app.core.database import get_db
from backend.app.models.entities import Voiceprint
from backend.app.schemas.dto import VoiceprintOut

router = APIRouter(prefix="/voiceprints", tags=["Voiceprints"])


def _serialize_vp(v: Voiceprint) -> VoiceprintOut:
    return VoiceprintOut(
        id=v.id,
        full_name=v.full_name,
        role=v.role or "",
        department=v.department or "",
        has_sample=bool(v.sample_audio_path or (v.embedding_json and v.embedding_json != "[]")),
        created_at=v.created_at,
    )


@router.get("", response_model=List[VoiceprintOut])
def list_voiceprints(db: Session = Depends(get_db)):
    rows = db.query(Voiceprint).order_by(Voiceprint.id.asc()).all()
    return [_serialize_vp(v) for v in rows]


@router.post("", response_model=VoiceprintOut)
def register_voiceprint(
    full_name: str = Form(...),
    role: str = Form(""),
    department: str = Form(""),
    sample_audio: Optional[UploadFile] = File(None),
    db: Session = Depends(get_db),
):
    saved_path = ""
    embedding = [0.25] * 12

    if sample_audio is not None and sample_audio.filename:
        ext = Path(sample_audio.filename).suffix.lower() or ".wav"
        dest = VOICEPRINTS_DIR / f"vp_{uuid.uuid4().hex[:8]}{ext}"
        with dest.open("wb") as buf:
            shutil.copyfileobj(sample_audio.file, buf)
        prep = preprocess_audio(dest)
        saved_path = prep["processed_path"]
        embedding = extract_voiceprint_embedding(saved_path)

    vp = Voiceprint(
        full_name=full_name.strip(),
        role=role.strip(),
        department=department.strip(),
        sample_audio_path=saved_path,
        embedding_json=json.dumps(embedding),
    )
    db.add(vp)
    db.commit()
    db.refresh(vp)
    return _serialize_vp(vp)


@router.delete("/{vp_id}")
def delete_voiceprint(vp_id: int, db: Session = Depends(get_db)):
    vp = db.query(Voiceprint).filter(Voiceprint.id == vp_id).first()
    if not vp:
        raise HTTPException(status_code=404, detail="Không tìm thấy mẫu giọng nói.")
    db.delete(vp)
    db.commit()
    return {"deleted": True, "id": vp_id}
