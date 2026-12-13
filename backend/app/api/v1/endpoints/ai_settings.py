"""AI Settings, Organization Profile & Failover Pool API."""
from __future__ import annotations

from datetime import datetime
from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from backend.app.core.database import get_db
from backend.app.models.entities import AISetting
from backend.app.schemas.dto import AISettingsUpdate
from backend.app.services.meeting_processor import get_active_router, get_org_profile

router = APIRouter(prefix="/ai-settings", tags=["AI Settings & Organization Profile"])


@router.get("")
def get_ai_settings(db: Session = Depends(get_db)):
    ai_router = get_active_router(db)
    health = ai_router.check_providers_health()
    health["organization"] = get_org_profile(db)
    return health


@router.put("")
def update_ai_settings(body: AISettingsUpdate, db: Session = Depends(get_db)):
    get_active_router(db)
    setting = db.query(AISetting).filter(AISetting.id == 1).first()

    if body.execution_mode in {"strict_offline", "hybrid_local_first", "gemini_first"}:
        setting.execution_mode = body.execution_mode
    if body.ollama_base_url is not None:
        setting.ollama_base_url = body.ollama_base_url.strip().rstrip("/")
    if body.ollama_model is not None:
        setting.ollama_model = body.ollama_model.strip()
    if body.gemini_shared_model is not None and body.gemini_shared_model.strip():
        setting.gemini_shared_model = body.gemini_shared_model.strip()
    if body.gemini_api_key_1 is not None:
        setting.gemini_api_key_1 = body.gemini_api_key_1.strip()
    if body.gemini_api_key_2 is not None:
        setting.gemini_api_key_2 = body.gemini_api_key_2.strip()

    for org_field in ("org_name", "parent_org", "industry", "default_location", "doc_prefix", "city_name"):
        val = getattr(body, org_field)
        if val is not None:
            setattr(setting, org_field, val.strip())

    setting.updated_at = datetime.utcnow()
    db.commit()

    health = get_active_router(db).check_providers_health()
    health["organization"] = get_org_profile(db)
    return health


@router.post("/test-failover")
def test_ai_failover(db: Session = Depends(get_db)):
    ai_router = get_active_router(db)
    try:
        resp = ai_router.generate_text(
            prompt="Trả lời đúng 1 câu tiếng Việt ngắn gọn xác nhận hệ thống MeetOps AI đang hoạt động ổn định.",
            system_prompt="Bạn là trợ lý kiểm thử hệ thống MeetOps AI Enterprise.",
        )
        return {
            "ok": True,
            "provider_used": resp.provider_used,
            "model_used": resp.model_used,
            "reply": resp.text,
            "failover_chain": resp.failover_chain,
        }
    except Exception as exc:
        return {
            "ok": False,
            "error": str(exc),
            "note": "Chưa có Local Ollama đang chạy hoặc chưa nhập Gemini API Key #1 / #2 hợp lệ.",
        }
