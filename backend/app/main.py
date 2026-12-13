"""MeetOps AI - Enterprise Meeting Intelligence FastAPI Entrypoint."""
from __future__ import annotations

from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from backend.app.api.v1.endpoints import ai_settings, dictionary, export, meetings, voiceprints
from backend.app.core.config import CORS_ORIGINS
from backend.app.core.database import Base, engine
from backend.app.services.meeting_processor import seed_demo_data


@asynccontextmanager
async def lifespan(_app: FastAPI):
    Base.metadata.create_all(bind=engine)
    seed_demo_data()
    yield


app = FastAPI(
    title="MeetOps AI — Enterprise Meeting Intelligence API",
    description="Nền tảng Trợ lý AI ghi chép, phân tách người nói và tự động hóa Biên bản cuộc họp đa ngành nghề (On-Premise + 2x Gemini Parallel Failover).",
    version="2.0.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=CORS_ORIGINS + ["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

API_PREFIX = "/api/v1"
app.include_router(meetings.router, prefix=API_PREFIX)
app.include_router(dictionary.router, prefix=API_PREFIX)
app.include_router(voiceprints.router, prefix=API_PREFIX)
app.include_router(export.router, prefix=API_PREFIX)
app.include_router(ai_settings.router, prefix=API_PREFIX)


@app.get("/api/health")
def health_check():
    return {"status": "ok", "service": "MeetOps AI Enterprise", "mode": "multi-industry-on-premise"}
