"""
Enterprise Meeting AI Processing Orchestrator (High-Speed 1-Pass & Parallel Multi-Key Chunking).
"""
from __future__ import annotations

import json
import logging
import time
from typing import Dict, List

from sqlalchemy import text
from sqlalchemy.orm import Session

from ai_engine.pipelines.audio_preprocess import preprocess_audio
from ai_engine.pipelines.diarizer import diarize_and_align
from ai_engine.pipelines.llm_router import AIRouterConfig, MultiProviderAIRouter
from ai_engine.pipelines.summarizer import summarize_meeting
from ai_engine.pipelines.transcriber import transcribe_audio
from backend.app.core.database import SessionLocal, engine
from backend.app.models.entities import AISetting, HotwordDictionary, Meeting, Voiceprint

logger = logging.getLogger("meetops.service.processor")


def run_safe_migrations() -> None:
    """Tự động bổ sung các cột mới vào SQLite mà không làm mất dữ liệu / API Key đã lưu."""
    migrations = [
        ("meetings", "processing_time_ms", "INTEGER DEFAULT 0"),
        ("ai_settings", "org_name", "VARCHAR(255) DEFAULT 'DOANH NGHIỆP / TỔ CHỨC CỦA BẠN'"),
        ("ai_settings", "parent_org", "VARCHAR(255) DEFAULT ''"),
        ("ai_settings", "industry", "VARCHAR(150) DEFAULT 'Đa ngành / Quản trị Doanh nghiệp'"),
        ("ai_settings", "default_location", "VARCHAR(255) DEFAULT 'Phòng họp Trung tâm'"),
        ("ai_settings", "doc_prefix", "VARCHAR(50) DEFAULT 'BB-HỌP'"),
        ("ai_settings", "city_name", "VARCHAR(100) DEFAULT 'Việt Nam'"),
    ]
    with engine.begin() as conn:
        for table, col, ddl in migrations:
            try:
                cols = [row[1] for row in conn.execute(text(f"PRAGMA table_info({table})")).fetchall()]
                if cols and col not in cols:
                    conn.execute(text(f"ALTER TABLE {table} ADD COLUMN {col} {ddl}"))
            except Exception as exc:
                logger.debug("Bỏ qua migration %s.%s: %s", table, col, exc)


def get_org_profile(db: Session) -> Dict[str, str]:
    setting = db.query(AISetting).filter(AISetting.id == 1).first()
    if not setting:
        get_active_router(db)
        setting = db.query(AISetting).filter(AISetting.id == 1).first()
    return {
        "org_name": (setting.org_name or "DOANH NGHIỆP / TỔ CHỨC CỦA BẠN").strip(),
        "parent_org": (setting.parent_org or "").strip(),
        "industry": (setting.industry or "Đa ngành / Quản trị Doanh nghiệp").strip(),
        "default_location": (setting.default_location or "Phòng họp Trung tâm").strip(),
        "doc_prefix": (setting.doc_prefix or "BB-HỌP").strip(),
        "city_name": (setting.city_name or "Việt Nam").strip(),
    }


def get_active_router(db: Session) -> MultiProviderAIRouter:
    env_cfg = AIRouterConfig.from_env()
    setting = db.query(AISetting).filter(AISetting.id == 1).first()
    if not setting:
        setting = AISetting(
            id=1,
            execution_mode=env_cfg.execution_mode,
            ollama_base_url=env_cfg.ollama_base_url,
            ollama_model=env_cfg.ollama_model,
            gemini_shared_model=env_cfg.gemini_shared_model,
            gemini_api_key_1=env_cfg.gemini_api_key_1,
            gemini_api_key_2=env_cfg.gemini_api_key_2,
        )
        db.add(setting)
        db.commit()
        db.refresh(setting)

    cfg = AIRouterConfig(
        execution_mode=setting.execution_mode or env_cfg.execution_mode,
        ollama_base_url=(setting.ollama_base_url or env_cfg.ollama_base_url).rstrip("/"),
        ollama_model=setting.ollama_model or env_cfg.ollama_model,
        gemini_shared_model=setting.gemini_shared_model or "gemini-3.5-flash-lite",
        gemini_api_key_1=(setting.gemini_api_key_1 or env_cfg.gemini_api_key_1).strip(),
        gemini_api_key_2=(setting.gemini_api_key_2 or env_cfg.gemini_api_key_2).strip(),
        gemini_timeout=env_cfg.gemini_timeout,
    )
    return MultiProviderAIRouter(cfg)


def process_meeting_pipeline(meeting_id: int) -> None:
    """Chạy toàn bộ AI Pipeline tốc độ cao (nén MP3 24kbps -> 1-Pass hoặc Parallel Multi-Key Chunking)."""
    t_start = time.perf_counter()
    db = SessionLocal()
    try:
        meeting = db.query(Meeting).filter(Meeting.id == meeting_id).first()
        if not meeting:
            return

        meeting.status = "processing"
        meeting.progress = 15
        meeting.error_message = ""
        db.commit()

        # 1. Nén siêu tốc 16kHz Mono MP3 24kbps (~10x nhẹ hơn WAV)
        prep = preprocess_audio(meeting.audio_path)
        meeting.processed_audio_path = prep["processed_path"]
        meeting.duration_seconds = prep["duration_seconds"]
        meeting.progress = 30
        db.commit()

        # 2. Lấy Hồ sơ Doanh nghiệp & Bộ từ điển nóng chuyên ngành
        org = get_org_profile(db)
        hotwords: List[str] = []
        if meeting.dictionary_id:
            dict_obj = db.query(HotwordDictionary).filter(HotwordDictionary.id == meeting.dictionary_id).first()
            if dict_obj:
                hotwords = json.loads(dict_obj.terms_json or "[]")

        router = get_active_router(db)

        def _update_chunk_progress(done: int, total: int) -> None:
            pct = 30 + int((done / max(total, 1)) * 45)
            meeting.progress = min(pct, 75)
            db.commit()

        # 3. STT (1-Pass Combined nếu <= 3 phút; Parallel Multi-Key Chunking nếu họp dài > 3 phút)
        stt_res = transcribe_audio(
            audio_path=prep["ai_audio_path"],
            title=meeting.title,
            org_name=org["org_name"],
            industry=org["industry"],
            hotwords=hotwords,
            router=router,
            duration_seconds=meeting.duration_seconds,
            on_chunk_done=_update_chunk_progress,
        )
        meeting.stt_engine_used = stt_res["engine"]
        segments = stt_res["segments"]
        meeting.progress = 78
        db.commit()

        # 4. Speaker Diarization & Voiceprint Registry matching
        vps = db.query(Voiceprint).all()
        vp_list = [
            {
                "id": v.id,
                "full_name": v.full_name,
                "role": v.role,
                "embedding": json.loads(v.embedding_json or "[]"),
            }
            for v in vps
        ]
        diar_res = diarize_and_align(meeting.processed_audio_path, segments, voiceprints=vp_list)
        meeting.diarizer_engine_used = diar_res["engine"]
        meeting.transcript_json = json.dumps(diar_res["segments"], ensure_ascii=False)
        meeting.progress = 88
        db.commit()

        # 5. Nếu 1-Pass đã trích xuất sẵn Biên bản -> bỏ qua lần gọi LLM thứ 2 (giảm 50% thời gian!)
        inline_summary = stt_res.get("inline_summary")
        if isinstance(inline_summary, dict) and inline_summary.get("executive_summary"):
            meeting.llm_provider_used = stt_res.get("llm_provider_used", "gemini_1pass")
            meeting.llm_model_used = stt_res.get("llm_model_used", router.config.gemini_shared_model)
            meeting.summary_json = json.dumps(inline_summary, ensure_ascii=False)
            meeting.failover_log_json = json.dumps(stt_res.get("failover_chain", []), ensure_ascii=False)
        else:
            sum_res = summarize_meeting(
                meeting.title,
                diar_res["segments"],
                router=router,
                org_name=org["org_name"],
                industry=org["industry"],
            )
            meeting.llm_provider_used = sum_res.pop("provider_used", "")
            meeting.llm_model_used = sum_res.pop("model_used", "")
            failover_chain = sum_res.pop("failover_chain", [])
            meeting.summary_json = json.dumps(sum_res, ensure_ascii=False)
            meeting.failover_log_json = json.dumps(failover_chain, ensure_ascii=False)

        meeting.processing_time_ms = int((time.perf_counter() - t_start) * 1000)
        meeting.status = "completed"
        meeting.progress = 100
        db.commit()
        logger.info("Hoàn tất xử lý cuộc họp #%d trong %dms", meeting_id, meeting.processing_time_ms)
    except Exception as exc:
        logger.exception("Lỗi xử lý cuộc họp #%d: %s", meeting_id, exc)
        meeting = db.query(Meeting).filter(Meeting.id == meeting_id).first()
        if meeting:
            meeting.status = "failed"
            meeting.error_message = str(exc)[:500]
            db.commit()
    finally:
        db.close()


def seed_demo_data() -> None:
    """Chạy migration an toàn và khởi tạo bộ từ điển đa ngành mặc định nếu chưa có."""
    run_safe_migrations()
    db = SessionLocal()
    try:
        get_active_router(db)

        if db.query(HotwordDictionary).count() == 0:
            d1 = HotwordDictionary(
                name="Quản trị Doanh nghiệp, Tài chính & Vận hành",
                category="Quản trị - Tài chính",
                description="Thuật ngữ phổ biến cho họp giao ban, kế hoạch kinh doanh, KPI/OKR và điều hành dự án.",
                terms_json=json.dumps(
                    [
                        "KPI", "OKR", "ROI", "EBITDA", "P&L", "SLA", "SOP", "ERP", "CRM", "E-Office",
                        "ngân sách Q4", "phê duyệt chủ trương", "đấu thầu rộng rãi", "biên bản nghiệm thu",
                        "kế hoạch triển khai", "đánh giá rủi ro", "chuyển đổi số", "quản trị nội bộ",
                    ],
                    ensure_ascii=False,
                ),
            )
            d2 = HotwordDictionary(
                name="Công nghệ Thông tin, Kỹ thuật & Sản xuất",
                category="Công nghệ - Kỹ thuật",
                description="Từ vựng kỹ thuật, phần mềm, tự động hóa và vận hành nhà máy/hệ thống.",
                terms_json=json.dumps(
                    [
                        "On-Premise", "API Gateway", "Microservices", "CI/CD", "Kubernetes", "Docker",
                        "SCADA", "PLC", "IoT", "ISO 9001", "ISO 27001", "HSE", "downtime", "uptime",
                        "bảo trì định kỳ", "kiểm thử tải", "an toàn thông tin", "hạ tầng nội bộ",
                    ],
                    ensure_ascii=False,
                ),
            )
            db.add_all([d1, d2])
            db.commit()
    finally:
        db.close()
