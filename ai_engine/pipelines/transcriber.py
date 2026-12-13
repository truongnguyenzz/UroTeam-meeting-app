"""
Speech-to-Text Pipeline (Faster-Whisper On-Premise + Parallel Multi-Key Gemini Accelerator)
Tự động điều phối theo chế độ người dùng chọn:
- gemini_first       : Đi thẳng vào Gemini (1-Pass hoặc Parallel Multi-Key Chunking), không tốn thời gian thử Whisper.
- hybrid_local_first : Thử Faster-Whisper nội bộ -> Tự động Failover sang Gemini tốc độ cao.
- strict_offline     : 100% Faster-Whisper nội bộ (Air-gapped).
"""
from __future__ import annotations

import logging
import os
import re
from pathlib import Path
from typing import Any, Callable, Dict, List, Optional

from ai_engine.pipelines.audio_preprocess import split_audio_chunks
from ai_engine.pipelines.llm_router import MultiProviderAIRouter

logger = logging.getLogger("meetops.ai.transcriber")

_WHISPER_MODEL_CACHE: Dict[str, Any] = {}


def _load_faster_whisper(model_size: str, device: str, compute_type: str, model_dir: str):
    cache_key = f"{model_size}:{device}:{compute_type}"
    if cache_key in _WHISPER_MODEL_CACHE:
        return _WHISPER_MODEL_CACHE[cache_key]

    from faster_whisper import WhisperModel  # type: ignore

    Path(model_dir).mkdir(parents=True, exist_ok=True)
    model = WhisperModel(model_size, device=device, compute_type=compute_type, download_root=model_dir)
    _WHISPER_MODEL_CACHE[cache_key] = model
    return model


def apply_hotword_correction(text: str, hotwords: List[str]) -> str:
    result = text
    for term in hotwords:
        clean = term.strip()
        if len(clean) < 2:
            continue
        pattern = re.compile(re.escape(clean), re.IGNORECASE)
        result = pattern.sub(clean, result)
    return result


def _run_local_whisper(
    audio_path: str,
    hotwords: List[str],
    org_name: str,
    industry: str,
    language: str,
) -> Optional[Dict[str, Any]]:
    model_size = os.getenv("WHISPER_MODEL_SIZE", "small")
    device = os.getenv("WHISPER_DEVICE", "cpu")
    compute_type = os.getenv("WHISPER_COMPUTE_TYPE", "int8")
    model_dir = os.getenv("WHISPER_MODEL_DIR", "./ai_engine/models_weights/whisper")

    initial_prompt = f"Cuộc họp doanh nghiệp ({org_name} - {industry})."
    if hotwords:
        initial_prompt += " Thuật ngữ chuyên ngành: " + ", ".join(hotwords[:80]) + "."

    try:
        model = _load_faster_whisper(model_size, device, compute_type, model_dir)
        kwargs: Dict[str, Any] = {"language": language, "beam_size": 5, "vad_filter": True}
        if initial_prompt:
            kwargs["initial_prompt"] = initial_prompt
        if hotwords:
            kwargs["hotwords"] = " ".join(hotwords[:60])

        raw_segments, info = model.transcribe(audio_path, **kwargs)
        segments: List[Dict[str, Any]] = []
        for idx, seg in enumerate(raw_segments):
            cleaned = apply_hotword_correction(seg.text.strip(), hotwords)
            if cleaned:
                segments.append(
                    {
                        "index": idx,
                        "start": round(float(seg.start), 2),
                        "end": round(float(seg.end), 2),
                        "speaker": "Speaker 1",
                        "text": cleaned,
                        "confidence": round(min(max(float(getattr(seg, "avg_logprob", -0.2)) + 1.0, 0.5), 0.99), 2),
                    }
                )
        if segments:
            return {
                "engine": f"faster-whisper ({model_size}/{device})",
                "language": getattr(info, "language", language),
                "segments": segments,
            }
    except Exception as exc:
        logger.info("Faster-Whisper local bỏ qua (%s).", exc)
    return None


def _run_gemini_audio(
    audio_path: str,
    title: str,
    org_name: str,
    industry: str,
    hotwords: List[str],
    router: MultiProviderAIRouter,
    duration_seconds: float,
    on_chunk_done: Optional[Callable[[int, int], None]] = None,
) -> Optional[Dict[str, Any]]:
    # Cuộc họp ngắn/trung bình (<= 3 phút): 1-Pass gộp cả STT + Tóm tắt trong 1 request duy nhất!
    if duration_seconds <= 195:
        sp = router.transcribe_and_summarize_single_pass(
            audio_path=audio_path,
            title=title,
            org_name=org_name,
            industry=industry,
            hotwords=hotwords,
        )
        if sp and sp.get("segments"):
            segments = []
            for idx, s in enumerate(sp["segments"]):
                if not isinstance(s, dict):
                    continue
                txt = apply_hotword_correction(str(s.get("text", "")).strip(), hotwords)
                if not txt:
                    continue
                segments.append(
                    {
                        "index": idx,
                        "start": round(float(s.get("start", idx * 4.0)), 2),
                        "end": round(float(s.get("end", (idx + 1) * 4.0)), 2),
                        "speaker": str(s.get("speaker", "Speaker 1")),
                        "text": txt,
                        "confidence": 0.95,
                    }
                )
            if segments:
                return {
                    "engine": f"1-pass {sp['provider_used']} ({sp['model_used']})",
                    "language": "vi",
                    "segments": segments,
                    "inline_summary": sp.get("summary") or None,
                    "llm_provider_used": sp["provider_used"],
                    "llm_model_used": sp["model_used"],
                    "failover_chain": sp.get("failover_chain", []),
                }

    # Cuộc họp dài (> 3 phút đến nhiều giờ): Chia chunk 3 phút + Xử lý song song qua cả 2 API Key!
    chunks = split_audio_chunks(audio_path, chunk_seconds=180)
    par = router.transcribe_chunks_parallel(
        chunks=chunks,
        org_name=org_name,
        industry=industry,
        hotwords=hotwords,
        on_chunk_done=on_chunk_done,
    )
    if par and par.get("segments"):
        for seg in par["segments"]:
            seg["text"] = apply_hotword_correction(seg["text"], hotwords)
        return {
            "engine": par["engine"],
            "language": "vi",
            "segments": par["segments"],
        }
    return None


def transcribe_audio(
    audio_path: str,
    title: str = "Cuộc họp doanh nghiệp",
    org_name: str = "Doanh nghiệp",
    industry: str = "Đa ngành",
    hotwords: Optional[List[str]] = None,
    router: Optional[MultiProviderAIRouter] = None,
    language: str = "vi",
    duration_seconds: float = 0.0,
    on_chunk_done: Optional[Callable[[int, int], None]] = None,
) -> Dict[str, Any]:
    hotwords = hotwords or []
    mode = router.config.execution_mode if router else "hybrid_local_first"

    if mode == "gemini_first" and router is not None:
        gem = _run_gemini_audio(
            audio_path, title, org_name, industry, hotwords, router, duration_seconds, on_chunk_done
        )
        if gem:
            return gem
        loc = _run_local_whisper(audio_path, hotwords, org_name, industry, language)
        if loc:
            return loc
    else:
        loc = _run_local_whisper(audio_path, hotwords, org_name, industry, language)
        if loc:
            return loc
        if mode != "strict_offline" and router is not None:
            gem = _run_gemini_audio(
                audio_path, title, org_name, industry, hotwords, router, duration_seconds, on_chunk_done
            )
            if gem:
                return gem

    dur = max(duration_seconds, 10.0)
    return {
        "engine": "offline-demo-fallback",
        "language": language,
        "segments": [
            {
                "index": 0,
                "start": 0.0,
                "end": round(dur, 2),
                "speaker": "Speaker 1",
                "text": (
                    f"[Chế độ ngoại tuyến dự phòng] File âm thanh ({dur:.1f}s) đã được chuẩn hóa. "
                    "Vui lòng kiểm tra kết nối Local Whisper/Ollama hoặc nhập Gemini API Key hợp lệ trong mục Cấu hình AI."
                ),
                "confidence": 0.85,
            }
        ],
    }
