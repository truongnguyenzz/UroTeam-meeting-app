"""Pydantic Schemas (API Contract giữa Frontend & Backend)."""
from __future__ import annotations

from datetime import datetime
from typing import Any, Dict, List, Optional
from pydantic import BaseModel, Field


class TranscriptSegment(BaseModel):
    index: int = 0
    start: float
    end: float
    speaker: str
    text: str
    confidence: float = 0.95


class ActionItem(BaseModel):
    assignee: str
    task: str
    deadline: str
    priority: str = "Trung bình"


class TopicSummary(BaseModel):
    title: str
    summary: str


class MeetingSummary(BaseModel):
    executive_summary: str = ""
    topics: List[TopicSummary] = Field(default_factory=list)
    conclusions: List[str] = Field(default_factory=list)
    action_items: List[ActionItem] = Field(default_factory=list)


class MeetingOut(BaseModel):
    id: int
    title: str
    meeting_code: str
    location: str
    chairperson: str
    secretary: str
    participants: str
    status: str
    progress: int
    error_message: str
    audio_filename: str
    audio_url: str
    duration_seconds: float
    processing_time_ms: int = 0
    dictionary_id: Optional[int]
    stt_engine_used: str
    diarizer_engine_used: str
    llm_provider_used: str
    llm_model_used: str
    transcript: List[TranscriptSegment]
    summary: MeetingSummary
    failover_log: List[Dict[str, Any]]
    created_at: datetime
    updated_at: datetime


class MeetingUpdateRequest(BaseModel):
    title: Optional[str] = None
    meeting_code: Optional[str] = None
    location: Optional[str] = None
    chairperson: Optional[str] = None
    secretary: Optional[str] = None
    participants: Optional[str] = None
    transcript: Optional[List[TranscriptSegment]] = None
    summary: Optional[MeetingSummary] = None


class SpeakerRenameRequest(BaseModel):
    old_name: str
    new_name: str


class HotwordDictionaryCreate(BaseModel):
    name: str
    category: str = "Đa ngành"
    description: str = ""
    terms: List[str] = Field(default_factory=list)


class HotwordDictionaryOut(BaseModel):
    id: int
    name: str
    category: str
    description: str
    terms: List[str]
    term_count: int
    created_at: datetime


class VoiceprintOut(BaseModel):
    id: int
    full_name: str
    role: str
    department: str
    has_sample: bool
    created_at: datetime


class AISettingsUpdate(BaseModel):
    execution_mode: Optional[str] = None  # strict_offline | hybrid_local_first | gemini_first
    ollama_base_url: Optional[str] = None
    ollama_model: Optional[str] = None
    gemini_shared_model: Optional[str] = None
    gemini_api_key_1: Optional[str] = None
    gemini_api_key_2: Optional[str] = None
    org_name: Optional[str] = None
    parent_org: Optional[str] = None
    industry: Optional[str] = None
    default_location: Optional[str] = None
    doc_prefix: Optional[str] = None
    city_name: Optional[str] = None
