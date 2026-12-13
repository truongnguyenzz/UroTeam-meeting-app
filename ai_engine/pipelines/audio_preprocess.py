"""
High-Speed Audio Preprocessing & Chunking Pipeline
- Chuẩn hóa nhanh âm thanh sang MP3 16kHz Mono 24kbps (~10x nhỏ hơn WAV, tăng tốc upload/AI).
- Tự động tách đoạn (zero-copy segmenting) cho cuộc họp dài > 3 phút để xử lý song song đa luồng.
"""
from __future__ import annotations

import logging
import shutil
import subprocess
import wave
from pathlib import Path
from typing import Any, Dict, List

logger = logging.getLogger("meetops.ai.audio_preprocess")


def get_audio_duration(audio_path: Path) -> float:
    """Lấy thời lượng chính xác bằng ffprobe (hỗ trợ mọi định dạng: webm, mp3, m4a, wav)."""
    ffprobe = shutil.which("ffprobe")
    if ffprobe:
        try:
            res = subprocess.run(
                [
                    ffprobe, "-v", "error",
                    "-show_entries", "format=duration",
                    "-of", "default=noprint_wrappers=1:nokey=1",
                    str(audio_path),
                ],
                capture_output=True,
                text=True,
                timeout=15,
            )
            val = res.stdout.strip()
            if val and val != "N/A":
                return round(float(val), 2)
        except Exception:
            pass

    if audio_path.suffix.lower() == ".wav":
        try:
            with wave.open(str(audio_path), "rb") as wf:
                rate = wf.getframerate()
                return round(wf.getnframes() / float(rate), 2) if rate > 0 else 0.0
        except Exception:
            pass
    return 0.0


def preprocess_audio(
    input_path: str | Path,
    output_dir: str | Path | None = None,
    sample_rate: int = 16000,
    channels: int = 1,
) -> Dict[str, Any]:
    """
    Chuyển đổi siêu tốc sang MP3 16kHz Mono 24kbps (giảm ~90% dung lượng, vẫn giữ rõ giọng nói).
    Áp dụng bộ lọc dải tần giọng nói tốc độ cao (highpass 100Hz + lowpass 7500Hz).
    """
    src = Path(input_path)
    if not src.exists():
        raise FileNotFoundError(f"Không tìm thấy file âm thanh: {src}")

    out_base = Path(output_dir) if output_dir else src.parent
    out_base.mkdir(parents=True, exist_ok=True)
    ai_mp3 = out_base / f"{src.stem}_16k_fast.mp3"

    ffmpeg_bin = shutil.which("ffmpeg")
    if not ffmpeg_bin:
        return {
            "processed_path": str(src),
            "ai_audio_path": str(src),
            "duration_seconds": get_audio_duration(src),
            "sample_rate": sample_rate,
            "compressed_kb": round(src.stat().st_size / 1024, 1),
        }

    # Chuyển thẳng sang MP3 16kHz Mono 24kbps — tốc độ ~100x realtime, giảm ~10x kích thước payload!
    cmd = [
        ffmpeg_bin, "-y",
        "-i", str(src),
        "-vn",
        "-ac", str(channels),
        "-ar", str(sample_rate),
        "-af", "highpass=f=100,lowpass=f=7500",
        "-c:a", "libmp3lame",
        "-b:a", "24k",
        str(ai_mp3),
    ]
    try:
        subprocess.run(cmd, check=True, stdout=subprocess.PIPE, stderr=subprocess.PIPE, timeout=120)
        duration = get_audio_duration(ai_mp3) or get_audio_duration(src)
        return {
            "processed_path": str(ai_mp3),
            "ai_audio_path": str(ai_mp3),
            "duration_seconds": duration,
            "sample_rate": sample_rate,
            "compressed_kb": round(ai_mp3.stat().st_size / 1024, 1),
        }
    except Exception as exc:
        logger.warning("FFmpeg fast-mp3 lỗi (%s), dùng file gốc.", exc)
        return {
            "processed_path": str(src),
            "ai_audio_path": str(src),
            "duration_seconds": get_audio_duration(src),
            "sample_rate": sample_rate,
            "compressed_kb": round(src.stat().st_size / 1024, 1),
        }


def split_audio_chunks(
    audio_path: str | Path,
    chunk_seconds: int = 180,
) -> List[Dict[str, Any]]:
    """
    Tách file âm thanh dài thành các đoạn (mặc định 3 phút/đoạn) bằng FFmpeg stream-copy
    không cần giải mã lại (< 0.5s cho file 2 tiếng) để đẩy song song qua 2 API Gemini.
    """
    src = Path(audio_path)
    duration = get_audio_duration(src)
    if duration <= chunk_seconds + 15 or duration <= 0:
        return [{"index": 0, "path": str(src), "offset": 0.0, "duration": duration}]

    ffmpeg_bin = shutil.which("ffmpeg")
    if not ffmpeg_bin:
        return [{"index": 0, "path": str(src), "offset": 0.0, "duration": duration}]

    chunk_dir = src.parent / f"{src.stem}_chunks"
    chunk_dir.mkdir(parents=True, exist_ok=True)
    ext = src.suffix.lower() or ".mp3"
    pattern = str(chunk_dir / f"chunk_%03d{ext}")

    cmd = [
        ffmpeg_bin, "-y",
        "-i", str(src),
        "-f", "segment",
        "-segment_time", str(chunk_seconds),
        "-c", "copy",
        pattern,
    ]
    try:
        subprocess.run(cmd, check=True, stdout=subprocess.PIPE, stderr=subprocess.PIPE, timeout=60)
        chunk_files = sorted(chunk_dir.glob(f"chunk_*{ext}"))
        chunks = []
        offset = 0.0
        for idx, cf in enumerate(chunk_files):
            cdur = get_audio_duration(cf) or float(chunk_seconds)
            chunks.append({"index": idx, "path": str(cf), "offset": round(offset, 2), "duration": cdur})
            offset += cdur
        return chunks if chunks else [{"index": 0, "path": str(src), "offset": 0.0, "duration": duration}]
    except Exception as exc:
        logger.warning("Không thể tách chunk (%s), xử lý nguyên file.", exc)
        return [{"index": 0, "path": str(src), "offset": 0.0, "duration": duration}]
