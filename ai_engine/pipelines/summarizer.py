"""
Enterprise Meeting Summarizer & Actionable Minutes Extractor
Hỗ trợ đa ngành nghề doanh nghiệp — tự động thích nghi theo Hồ sơ Tổ chức (org_name & industry).
"""
from __future__ import annotations

import logging
from typing import Any, Dict, List

from ai_engine.pipelines.llm_router import MultiProviderAIRouter, extract_json_any

logger = logging.getLogger("meetops.ai.summarizer")


def _build_system_prompt(org_name: str, industry: str) -> str:
    return f"""Bạn là Thư ký AI chuyên nghiệp cho doanh nghiệp ({org_name} - Lĩnh vực: {industry}).
Nhiệm vụ của bạn là phân tích kịch bản hội thoại cuộc họp và trích xuất thành Biên bản cuộc họp chuẩn thể thức văn bản hành chính Việt Nam.
Yêu cầu bắt buộc:
- Giữ nguyên chính xác mọi thuật ngữ chuyên môn, mã dự án, tên phòng ban và số liệu trong hội thoại.
- Không bịa đặt thông tin không có trong cuộc họp.
- Trả về DUY NHẤT một đối tượng JSON hợp lệ theo cấu trúc:
{{
  "executive_summary": "Đoạn tóm tắt tổng quan ngắn gọn (3-5 câu)",
  "topics": [
    {{"title": "Chuyên đề 1", "summary": "Nội dung thảo luận chính"}}
  ],
  "conclusions": [
    "Kết luận / quyết định 1 của chủ tọa"
  ],
  "action_items": [
    {{"assignee": "Cá nhân / Phòng ban phụ trách", "task": "Nội dung đầu việc cụ thể", "deadline": "Thời hạn hoàn thành", "priority": "Cao | Trung bình | Thấp"}}
  ]
}}"""


def _heuristic_offline_summary(title: str, segments: List[Dict[str, Any]]) -> Dict[str, Any]:
    speakers = sorted({s.get("speaker", "Người phát biểu") for s in segments})
    full_lines = [f"{s.get('speaker', 'Speaker')}: {s.get('text', '')}" for s in segments]

    conclusions = []
    action_items = []
    for seg in segments:
        txt = seg.get("text", "")
        low = txt.lower()
        if any(k in low for k in ["kết luận", "thống nhất", "chốt", "yêu cầu", "đề nghị"]):
            conclusions.append(txt)
        if any(k in low for k in ["trước ngày", "hạn", "deadline", "giao ", "phụ trách", "báo cáo", "hoàn thành"]):
            action_items.append(
                {
                    "assignee": seg.get("speaker", "Bộ phận chuyên môn"),
                    "task": txt,
                    "deadline": "Theo tiến độ cuộc họp",
                    "priority": "Cao",
                }
            )

    if not conclusions and segments:
        conclusions.append(segments[-1].get("text", "Thống nhất triển khai theo nội dung cuộc họp."))
    if not action_items:
        action_items.append(
            {
                "assignee": speakers[0] if speakers else "Thư ký cuộc họp",
                "task": f"Tổng hợp và ban hành biên bản cho cuộc họp '{title}'.",
                "deadline": "Trong ngày",
                "priority": "Trung bình",
            }
        )

    return {
        "executive_summary": (
            f"Cuộc họp '{title}' ghi nhận {len(segments)} lượt phát biểu từ {len(speakers)} thành phần tham dự "
            f"({', '.join(speakers[:5])})."
        ),
        "topics": [
            {
                "title": "Diễn biến chính cuộc họp",
                "summary": " ".join(full_lines[:3])[:450] + ("..." if len(full_lines) > 3 else ""),
            }
        ],
        "conclusions": conclusions[:5],
        "action_items": action_items[:8],
    }


def summarize_meeting(
    title: str,
    segments: List[Dict[str, Any]],
    router: MultiProviderAIRouter,
    org_name: str = "Doanh nghiệp",
    industry: str = "Đa ngành",
) -> Dict[str, Any]:
    transcript_text = "\n".join(
        f"[{s.get('start', 0):.1f}s - {s.get('end', 0):.1f}s] {s.get('speaker', 'Speaker')}: {s.get('text', '')}"
        for s in segments
    )
    user_prompt = (
        f"Tiêu đề cuộc họp: {title}\n\n"
        f"Kịch bản hội thoại (Transcript):\n{transcript_text}\n\n"
        "Hãy phân tích và trả về JSON biên bản cuộc họp chuẩn hành chính."
    )

    try:
        resp = router.generate_text(
            user_prompt,
            system_prompt=_build_system_prompt(org_name, industry),
            json_mode=True,
        )
        data = extract_json_any(resp.text)
        if not isinstance(data, dict):
            raise ValueError("LLM không trả về JSON object.")
        return {
            "executive_summary": data.get("executive_summary", ""),
            "topics": data.get("topics", []),
            "conclusions": data.get("conclusions", []),
            "action_items": data.get("action_items", []),
            "provider_used": resp.provider_used,
            "model_used": resp.model_used,
            "failover_chain": resp.failover_chain,
        }
    except Exception as exc:
        logger.warning("LLM Router không khả dụng (%s) -> dùng bộ bóc tách ngoại tuyến.", exc)
        fallback = _heuristic_offline_summary(title, segments)
        fallback["provider_used"] = "offline_heuristic_fallback"
        fallback["model_used"] = "rule-based-vn-v1"
        fallback["failover_chain"] = [{"provider": "all_llm_providers", "success": False, "error": str(exc)[:220]}]
        return fallback
