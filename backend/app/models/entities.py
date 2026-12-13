"""SQLAlchemy ORM Models for MeetOps AI (Enterprise Meeting Intelligence)."""
from __future__ import annotations

from datetime import datetime
from sqlalchemy import Column, DateTime, Float, ForeignKey, Integer, String, Text
from backend.app.core.database import Base


class HotwordDictionary(Base):
    __tablename__ = "hotword_dictionaries"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(200), nullable=False)
    category = Column(String(120), default="Đa ngành")
    description = Column(Text, default="")
    terms_json = Column(Text, default="[]")
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)


class Voiceprint(Base):
    __tablename__ = "voiceprints"

    id = Column(Integer, primary_key=True, index=True)
    full_name = Column(String(200), nullable=False)
    role = Column(String(200), default="")
    department = Column(String(200), default="")
    sample_audio_path = Column(String(500), default="")
    embedding_json = Column(Text, default="[]")
    created_at = Column(DateTime, default=datetime.utcnow)


class Meeting(Base):
    __tablename__ = "meetings"

    id = Column(Integer, primary_key=True, index=True)
    title = Column(String(300), nullable=False)
    meeting_code = Column(String(80), default="")
    location = Column(String(250), default="Phòng họp Trung tâm")
    chairperson = Column(String(200), default="Chủ tọa cuộc họp")
    secretary = Column(String(200), default="Thư ký cuộc họp")
    participants = Column(Text, default="")
    status = Column(String(40), default="pending")  # pending | processing | completed | failed
    progress = Column(Integer, default=0)
    error_message = Column(Text, default="")

    audio_filename = Column(String(300), default="")
    audio_path = Column(String(500), default="")
    processed_audio_path = Column(String(500), default="")
    duration_seconds = Column(Float, default=0.0)
    processing_time_ms = Column(Integer, default=0)

    dictionary_id = Column(Integer, ForeignKey("hotword_dictionaries.id"), nullable=True)
    stt_engine_used = Column(String(160), default="")
    diarizer_engine_used = Column(String(160), default="")
    llm_provider_used = Column(String(160), default="")
    llm_model_used = Column(String(160), default="")

    transcript_json = Column(Text, default="[]")
    summary_json = Column(Text, default="{}")
    failover_log_json = Column(Text, default="[]")

    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)


class AISetting(Base):
    __tablename__ = "ai_settings"

    id = Column(Integer, primary_key=True, default=1)
    execution_mode = Column(String(50), default="hybrid_local_first")
    ollama_base_url = Column(String(255), default="http://localhost:11434")
    ollama_model = Column(String(120), default="qwen2.5:7b-instruct")
    gemini_shared_model = Column(String(120), default="gemini-3.5-flash-lite")
    gemini_api_key_1 = Column(String(255), default="")
    gemini_api_key_2 = Column(String(255), default="")

    # Hồ sơ Doanh nghiệp (tùy biến cho mọi loại hình & ngành nghề)
    org_name = Column(String(255), default="DOANH NGHIỆP / TỔ CHỨC CỦA BẠN")
    parent_org = Column(String(255), default="")
    industry = Column(String(150), default="Đa ngành / Quản trị Doanh nghiệp")
    default_location = Column(String(255), default="Phòng họp Trung tâm")
    doc_prefix = Column(String(50), default="BB-HỌP")
    city_name = Column(String(100), default="Việt Nam")

    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
