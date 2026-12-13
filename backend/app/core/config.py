"""Core configuration for MeetOps AI Backend (Local On-Premise & Vercel Serverless compatible)."""
from __future__ import annotations

import os
from pathlib import Path
from dotenv import load_dotenv

PROJECT_ROOT = Path(__file__).resolve().parents[3]
IS_VERCEL = os.getenv("VERCEL") == "1" or bool(os.getenv("VERCEL_ENV"))

ENV_PATH = PROJECT_ROOT / ".env"
if ENV_PATH.exists():
    load_dotenv(ENV_PATH)

APP_NAME = os.getenv("APP_NAME", "MeetOps AI Enterprise")

# Trên Vercel filesystem của project là read-only; dùng /tmp làm thư mục lưu trữ tạm thời
if IS_VERCEL:
    STORAGE_ROOT = Path("/tmp/meetops_storage")
else:
    STORAGE_ROOT = (PROJECT_ROOT / os.getenv("STORAGE_ROOT", "storage")).resolve()

AUDIO_UPLOADS_DIR = STORAGE_ROOT / "audio_uploads"
VOICEPRINTS_DIR = STORAGE_ROOT / "voiceprints"
TEMPLATES_DIR = STORAGE_ROOT / "templates"
EXPORTS_DIR = STORAGE_ROOT / "exports"

for _dir in (STORAGE_ROOT, AUDIO_UPLOADS_DIR, VOICEPRINTS_DIR, TEMPLATES_DIR, EXPORTS_DIR):
    _dir.mkdir(parents=True, exist_ok=True)

default_sqlite = f"sqlite:///{(STORAGE_ROOT / 'meetops.db').as_posix()}"
DATABASE_URL = os.getenv("DATABASE_URL", default_sqlite)
if IS_VERCEL and DATABASE_URL.startswith("sqlite:///./"):
    DATABASE_URL = default_sqlite
elif DATABASE_URL.startswith("sqlite:///./"):
    rel = DATABASE_URL.replace("sqlite:///./", "")
    DATABASE_URL = f"sqlite:///{(PROJECT_ROOT / rel).as_posix()}"

USE_CELERY = (not IS_VERCEL) and (os.getenv("USE_CELERY", "false").lower() == "true")
REDIS_URL = os.getenv("REDIS_URL", "redis://localhost:6379/0")
CORS_ORIGINS = [
    o.strip()
    for o in os.getenv("CORS_ORIGINS", "http://localhost:5173,http://127.0.0.1:5173").split(",")
    if o.strip()
]
