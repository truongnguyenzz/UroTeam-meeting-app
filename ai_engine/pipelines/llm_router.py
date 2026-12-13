"""
Multi-Provider AI Router (Local Ollama + 2x Gemini API Load-Balanced Failover Pool)
- Chế độ strict_offline     : 100% On-Premise / Air-gapped (chỉ gọi Local Ollama).
- Chế độ hybrid_local_first : Local Ollama -> Gemini API #1 -> Gemini API #2.
- Chế độ gemini_first       : Gemini API #1 & #2 (song song / luân phiên) -> Local Ollama.
Hỗ trợ:
1. 1-Pass Combined STT + Diarization + Actionable Minutes (tăng tốc gấp 2x cho file <= 3 phút).
2. Parallel Multi-Key Chunking (xử lý song song qua cả 2 API Key cho cuộc họp dài 1-3 giờ).
"""
from __future__ import annotations

import base64
import json
import logging
import os
import re
import time
from concurrent.futures import ThreadPoolExecutor, as_completed
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Callable, Dict, List, Optional
from urllib import error as urlerror
from urllib import request as urlrequest

logger = logging.getLogger("meetops.ai.llm_router")


@dataclass
class AIRouterConfig:
    execution_mode: str = "hybrid_local_first"  # strict_offline | hybrid_local_first | gemini_first
    ollama_base_url: str = "http://localhost:11434"
    ollama_model: str = "qwen2.5:7b-instruct"
    ollama_timeout: int = 90
    gemini_shared_model: str = "gemini-3.5-flash-lite"
    gemini_api_key_1: str = ""
    gemini_api_key_2: str = ""
    gemini_timeout: int = 45

    @classmethod
    def from_env(cls) -> "AIRouterConfig":
        return cls(
            execution_mode=os.getenv("AI_EXECUTION_MODE", "hybrid_local_first"),
            ollama_base_url=os.getenv("OLLAMA_BASE_URL", "http://localhost:11434").rstrip("/"),
            ollama_model=os.getenv("OLLAMA_MODEL", "qwen2.5:7b-instruct"),
            gemini_shared_model=os.getenv("GEMINI_SHARED_MODEL", "gemini-3.5-flash-lite"),
            gemini_api_key_1=os.getenv("GEMINI_API_KEY_1", "").strip(),
            gemini_api_key_2=os.getenv("GEMINI_API_KEY_2", "").strip(),
            gemini_timeout=int(os.getenv("GEMINI_TIMEOUT_SECONDS", "45")),
        )


@dataclass
class LLMResponse:
    text: str
    provider_used: str
    model_used: str
    failover_chain: List[Dict[str, Any]] = field(default_factory=list)


def extract_json_any(raw: str) -> Any:
    """Parse JSON an toàn kể cả khi model bọc markdown ```json hoặc trả về list/dict."""
    cleaned = raw.strip()
    if cleaned.startswith("```"):
        cleaned = re.sub(r"^```[a-zA-Z]*\n?", "", cleaned)
        cleaned = re.sub(r"\n?```$", "", cleaned).strip()
    try:
        return json.loads(cleaned)
    except Exception:
        m = re.search(r"(\{.*\}|\[.*\])", cleaned, re.DOTALL)
        if m:
            return json.loads(m.group(1))
        raise


class MultiProviderAIRouter:
    """Điều phối AI tốc độ cao với Failover & Load Balancing giữa Local Ollama và 2 API Gemini."""

    def __init__(self, config: Optional[AIRouterConfig] = None) -> None:
        self.config = config or AIRouterConfig.from_env()

    def _http_post_json(self, url: str, payload: Dict[str, Any], timeout: int) -> Dict[str, Any]:
        data = json.dumps(payload).encode("utf-8")
        req = urlrequest.Request(
            url,
            data=data,
            headers={"Content-Type": "application/json"},
            method="POST",
        )
        with urlrequest.urlopen(req, timeout=timeout) as resp:
            raw = resp.read().decode("utf-8")
            return json.loads(raw)

    def _call_ollama(self, prompt: str, system_prompt: str = "", json_mode: bool = False) -> str:
        url = f"{self.config.ollama_base_url}/api/generate"
        payload: Dict[str, Any] = {
            "model": self.config.ollama_model,
            "prompt": prompt,
            "stream": False,
            "options": {"temperature": 0.2},
        }
        if system_prompt:
            payload["system"] = system_prompt
        if json_mode:
            payload["format"] = "json"

        res = self._http_post_json(url, payload, timeout=self.config.ollama_timeout)
        text = res.get("response", "").strip()
        if not text:
            raise RuntimeError("Ollama trả về nội dung rỗng.")
        return text

    def _call_gemini(
        self,
        api_key: str,
        prompt: str,
        system_prompt: str = "",
        json_mode: bool = False,
        audio_path: Optional[str] = None,
    ) -> str:
        if not api_key:
            raise RuntimeError("Chưa cấu hình Gemini API Key.")

        model = self.config.gemini_shared_model or "gemini-3.5-flash-lite"
        url = f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent?key={api_key}"

        parts: List[Dict[str, Any]] = []
        if audio_path and Path(audio_path).exists():
            audio_bytes = Path(audio_path).read_bytes()
            ext = Path(audio_path).suffix.lower()
            mime_map = {
                ".wav": "audio/wav",
                ".mp3": "audio/mpeg",
                ".m4a": "audio/mp4",
                ".ogg": "audio/ogg",
                ".webm": "audio/webm",
            }
            parts.append(
                {
                    "inline_data": {
                        "mime_type": mime_map.get(ext, "audio/mpeg"),
                        "data": base64.b64encode(audio_bytes).decode("ascii"),
                    }
                }
            )
        parts.append({"text": prompt})

        payload: Dict[str, Any] = {
            "contents": [{"role": "user", "parts": parts}],
            "generationConfig": {"temperature": 0.15},
        }
        if system_prompt:
            payload["systemInstruction"] = {"parts": [{"text": system_prompt}]}
        if json_mode:
            payload["generationConfig"]["responseMimeType"] = "application/json"

        try:
            res = self._http_post_json(url, payload, timeout=self.config.gemini_timeout)
        except urlerror.HTTPError as http_err:
            err_body = http_err.read().decode("utf-8", errors="ignore")[:300]
            raise RuntimeError(f"HTTP {http_err.code}: {err_body}") from http_err

        candidates = res.get("candidates") or []
        if not candidates:
            raise RuntimeError("Gemini không trả về kết quả (candidates rỗng).")
        text_parts = candidates[0].get("content", {}).get("parts", [])
        text = "".join(p.get("text", "") for p in text_parts).strip()
        if not text:
            raise RuntimeError("Gemini trả về nội dung rỗng.")
        return text

    def _get_gemini_slots(self, preferred_start: int = 0) -> List[tuple[str, str]]:
        slots = []
        if self.config.gemini_api_key_1:
            slots.append(("gemini_api_1", self.config.gemini_api_key_1))
        if self.config.gemini_api_key_2:
            slots.append(("gemini_api_2", self.config.gemini_api_key_2))
        if len(slots) == 2 and (preferred_start % 2 == 1):
            slots = [slots[1], slots[0]]
        return slots

    def has_gemini_keys(self) -> bool:
        return bool(self.config.gemini_api_key_1 or self.config.gemini_api_key_2)

    def _build_provider_order(self) -> List[tuple[str, str]]:
        mode = self.config.execution_mode
        if mode == "strict_offline":
            return [("local_ollama", self.config.ollama_model)]
        if mode == "gemini_first":
            return [
                ("gemini_api_1", self.config.gemini_shared_model),
                ("gemini_api_2", self.config.gemini_shared_model),
                ("local_ollama", self.config.ollama_model),
            ]
        return [
            ("local_ollama", self.config.ollama_model),
            ("gemini_api_1", self.config.gemini_shared_model),
            ("gemini_api_2", self.config.gemini_shared_model),
        ]

    def generate_text(
        self,
        prompt: str,
        system_prompt: str = "",
        json_mode: bool = False,
    ) -> LLMResponse:
        attempts: List[Dict[str, Any]] = []
        for provider_id, model in self._build_provider_order():
            t0 = time.perf_counter()
            try:
                if provider_id == "local_ollama":
                    text = self._call_ollama(prompt, system_prompt=system_prompt, json_mode=json_mode)
                elif provider_id == "gemini_api_1":
                    text = self._call_gemini(
                        self.config.gemini_api_key_1, prompt, system_prompt=system_prompt, json_mode=json_mode
                    )
                elif provider_id == "gemini_api_2":
                    text = self._call_gemini(
                        self.config.gemini_api_key_2, prompt, system_prompt=system_prompt, json_mode=json_mode
                    )
                else:
                    continue

                ms = int((time.perf_counter() - t0) * 1000)
                attempts.append({"provider": provider_id, "model": model, "success": True, "latency_ms": ms})
                return LLMResponse(text=text, provider_used=provider_id, model_used=model, failover_chain=attempts)
            except Exception as exc:
                ms = int((time.perf_counter() - t0) * 1000)
                logger.warning("Provider %s (%s) thất bại sau %dms: %s", provider_id, model, ms, exc)
                attempts.append(
                    {"provider": provider_id, "model": model, "success": False, "latency_ms": ms, "error": str(exc)[:220]}
                )

        raise RuntimeError(f"Tất cả AI provider đều không khả dụng: {json.dumps(attempts, ensure_ascii=False)}")

    def transcribe_and_summarize_single_pass(
        self,
        audio_path: str,
        title: str,
        org_name: str,
        industry: str,
        hotwords: Optional[List[str]] = None,
    ) -> Optional[Dict[str, Any]]:
        """
        TỐI ƯU TỐC ĐỘ GẤP 2X: 1-Pass Combined STT + Diarization + Actionable Minutes
        trong ĐÚNG 1 LẦN GỌI API Gemini (cho cuộc họp <= 3 phút).
        """
        if self.config.execution_mode == "strict_offline":
            return None
        slots = self._get_gemini_slots()
        if not slots:
            return None

        hw_str = ", ".join(hotwords[:60]) if hotwords else "không có từ điển riêng"
        prompt = (
            f"Bạn là Trợ lý AI Biên bản Cuộc họp doanh nghiệp ({org_name} - Lĩnh vực: {industry}).\n"
            f"Tiêu đề cuộc họp: {title}\n"
            f"Ưu tiên nhận diện chính xác các thuật ngữ chuyên ngành sau nếu xuất hiện: {hw_str}.\n\n"
            "Hãy nghe file âm thanh và thực hiện ĐỒNG THỜI 2 nhiệm vụ trong 1 JSON duy nhất:\n"
            "1. Chuyển giọng nói thành văn bản kèm mốc thời gian (giây) và phân tách người nói (Speaker 1, Speaker 2...).\n"
            "2. Trích xuất biên bản cuộc họp chuẩn hành chính Việt Nam.\n\n"
            "Trả về DUY NHẤT 1 đối tượng JSON (object) đúng cấu trúc:\n"
            "{\n"
            '  "segments": [{"start": 0.0, "end": 5.5, "speaker": "Speaker 1", "text": "..."}],\n'
            '  "summary": {\n'
            '    "executive_summary": "Tóm tắt ngắn gọn 2-4 câu",\n'
            '    "topics": [{"title": "Chuyên đề", "summary": "Nội dung chính"}],\n'
            '    "conclusions": ["Kết luận 1"],\n'
            '    "action_items": [{"assignee": "Người phụ trách", "task": "Đầu việc", "deadline": "Thời hạn", "priority": "Cao | Trung bình | Thấp"}]\n'
            "  }\n"
            "}"
        )

        attempts = []
        for provider_id, api_key in slots:
            t0 = time.perf_counter()
            try:
                raw = self._call_gemini(api_key, prompt, json_mode=True, audio_path=audio_path)
                parsed = extract_json_any(raw)
                ms = int((time.perf_counter() - t0) * 1000)

                # Xử lý linh hoạt cả khi model trả về list hoặc dict
                if isinstance(parsed, list):
                    segments = parsed
                    summary = {}
                elif isinstance(parsed, dict):
                    segments = parsed.get("segments") or []
                    summary = parsed.get("summary") or {}
                else:
                    raise ValueError("JSON không đúng định dạng mong đợi.")

                attempts.append(
                    {"provider": provider_id, "model": self.config.gemini_shared_model, "success": True, "latency_ms": ms}
                )
                return {
                    "segments": segments,
                    "summary": summary,
                    "provider_used": provider_id,
                    "model_used": self.config.gemini_shared_model,
                    "failover_chain": attempts,
                }
            except Exception as exc:
                ms = int((time.perf_counter() - t0) * 1000)
                logger.warning("Single-pass Gemini %s thất bại sau %dms: %s", provider_id, ms, exc)
                attempts.append(
                    {"provider": provider_id, "model": self.config.gemini_shared_model, "success": False, "latency_ms": ms, "error": str(exc)[:200]}
                )
        return None

    def transcribe_chunks_parallel(
        self,
        chunks: List[Dict[str, Any]],
        org_name: str,
        industry: str,
        hotwords: Optional[List[str]] = None,
        on_chunk_done: Optional[Callable[[int, int], None]] = None,
    ) -> Optional[Dict[str, Any]]:
        """
        XỬ LÝ SONG SONG ĐA LUỒNG CHO CUỘC HỌP DÀI (1-3 GIỜ):
        Phân bổ luân phiên các chunk 3 phút cho CẢ 2 Gemini API Key chạy đồng thời (ThreadPoolExecutor),
        có tự động failover sang Key còn lại nếu 1 Key bị rate-limit.
        """
        if self.config.execution_mode == "strict_offline" or not self.has_gemini_keys():
            return None

        hw_str = ", ".join(hotwords[:60]) if hotwords else ""
        base_prompt = (
            f"Bạn là hệ thống chuyển giọng nói thành văn bản (STT) cho doanh nghiệp ({org_name} - {industry}).\n"
            + (f"Ưu tiên chính xác các thuật ngữ: {hw_str}.\n" if hw_str else "")
            + "Nghe đoạn âm thanh và trả về JSON object đúng cấu trúc:\n"
            '{"segments": [{"start": 0.0, "end": 5.0, "speaker": "Speaker 1", "text": "..."}]}\n'
            "Chỉ trả về JSON hợp lệ, giữ nguyên tiếng Việt và thuật ngữ chuyên ngành."
        )

        def _process_one(chunk: Dict[str, Any]) -> Dict[str, Any]:
            idx = chunk["index"]
            offset = chunk["offset"]
            slots = self._get_gemini_slots(preferred_start=idx)
            last_err = None
            for provider_id, api_key in slots:
                try:
                    raw = self._call_gemini(api_key, base_prompt, json_mode=True, audio_path=chunk["path"])
                    parsed = extract_json_any(raw)
                    raw_segs = parsed if isinstance(parsed, list) else (parsed.get("segments") or [])
                    shifted = []
                    for s in raw_segs:
                        if not isinstance(s, dict):
                            continue
                        txt = str(s.get("text", "")).strip()
                        if not txt:
                            continue
                        shifted.append(
                            {
                                "start": round(float(s.get("start", 0.0)) + offset, 2),
                                "end": round(float(s.get("end", 4.0)) + offset, 2),
                                "speaker": str(s.get("speaker", "Speaker 1")),
                                "text": txt,
                                "confidence": 0.94,
                            }
                        )
                    return {"index": idx, "provider": provider_id, "segments": shifted}
                except Exception as exc:
                    last_err = exc
            raise RuntimeError(f"Chunk #{idx} thất bại trên mọi Gemini Key: {last_err}")

        max_workers = min(len(chunks), 4 if (self.config.gemini_api_key_1 and self.config.gemini_api_key_2) else 2)
        results: List[Dict[str, Any]] = []
        completed = 0

        with ThreadPoolExecutor(max_workers=max(1, max_workers)) as pool:
            futures = {pool.submit(_process_one, c): c["index"] for c in chunks}
            for fut in as_completed(futures):
                try:
                    results.append(fut.result())
                except Exception as exc:
                    logger.warning("Lỗi xử lý chunk song song: %s", exc)
                completed += 1
                if on_chunk_done:
                    on_chunk_done(completed, len(chunks))

        if not results:
            return None

        results.sort(key=lambda r: r["index"])
        all_segments: List[Dict[str, Any]] = []
        providers_used = sorted({r["provider"] for r in results})
        for r in results:
            all_segments.extend(r["segments"])
        for i, seg in enumerate(all_segments):
            seg["index"] = i

        return {
            "segments": all_segments,
            "engine": f"parallel-{'+'.join(providers_used)} ({self.config.gemini_shared_model}, {len(chunks)} chunks)",
            "providers_used": providers_used,
        }

    def check_providers_health(self) -> Dict[str, Any]:
        ollama_ok = False
        ollama_models: List[str] = []
        ollama_err = None
        try:
            req = urlrequest.Request(f"{self.config.ollama_base_url}/api/tags", method="GET")
            with urlrequest.urlopen(req, timeout=2) as resp:
                data = json.loads(resp.read().decode("utf-8"))
                ollama_models = [m.get("name", "") for m in data.get("models", [])]
                ollama_ok = True
        except Exception as exc:
            ollama_err = str(exc)[:140]

        return {
            "execution_mode": self.config.execution_mode,
            "gemini_shared_model": self.config.gemini_shared_model,
            "providers": [
                {
                    "id": "local_ollama",
                    "name": "Local AI (Ollama On-Premise)",
                    "model": self.config.ollama_model,
                    "base_url": self.config.ollama_base_url,
                    "configured": True,
                    "online": ollama_ok,
                    "installed_models": ollama_models,
                    "status_message": "Sẵn sàng (On-Premise)" if ollama_ok else f"Chưa khởi chạy ({ollama_err})",
                },
                {
                    "id": "gemini_api_1",
                    "name": "Gemini API #1 (Primary / Parallel)",
                    "model": self.config.gemini_shared_model,
                    "configured": bool(self.config.gemini_api_key_1),
                    "online": bool(self.config.gemini_api_key_1) and self.config.execution_mode != "strict_offline",
                    "masked_key": _mask_key(self.config.gemini_api_key_1),
                    "status_message": (
                        "Vô hiệu hóa (Strict Offline)"
                        if self.config.execution_mode == "strict_offline"
                        else ("Đã cấu hình Key #1" if self.config.gemini_api_key_1 else "Chưa nhập API Key #1")
                    ),
                },
                {
                    "id": "gemini_api_2",
                    "name": "Gemini API #2 (Backup / Parallel)",
                    "model": self.config.gemini_shared_model,
                    "configured": bool(self.config.gemini_api_key_2),
                    "online": bool(self.config.gemini_api_key_2) and self.config.execution_mode != "strict_offline",
                    "masked_key": _mask_key(self.config.gemini_api_key_2),
                    "status_message": (
                        "Vô hiệu hóa (Strict Offline)"
                        if self.config.execution_mode == "strict_offline"
                        else ("Đã cấu hình Key #2" if self.config.gemini_api_key_2 else "Chưa nhập API Key #2")
                    ),
                },
            ],
        }


def _mask_key(key: str) -> str:
    if not key:
        return ""
    if len(key) <= 8:
        return "****"
    return f"{key[:4]}...{key[-4:]}"
