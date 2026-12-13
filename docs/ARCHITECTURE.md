# Kiến trúc Hệ thống & Luồng Hoạt động (Architecture & Workflows)

Tài liệu này giúp các thành viên mới trong nhóm **UroTeam** nắm rõ toàn bộ kiến trúc, luồng dữ liệu, cơ chế tăng tốc AI và bản đồ mã nguồn để dễ dàng bảo trì, mở rộng.

---

## 1. Kiến trúc Tổng thể (4 Tầng Tách Rời - Decoupled Architecture)

```mermaid
flowchart TD
    User["Người dùng (Trình duyệt / Mobile)"] --> FE["Tầng Giao diện (Frontend)<br/>React 18 + Vite + Tailwind + WaveSurfer.js"]
    FE -->|REST API /api/v1/*| BE["Tầng Điều phối (Backend)<br/>FastAPI + SQLAlchemy + python-docx"]
    BE --> DB[("Cơ sở dữ liệu<br/>SQLite (Local/Demo)<br/>PostgreSQL (Production)")]
    BE --> ST[("Lưu trữ File<br/>Audio / Voiceprints / DOCX")]
    BE --> AI["Tầng Lõi AI (ai_engine/)"]

    subgraph AI_Pipeline ["Lõi AI Plug & Play"]
        P1["audio_preprocess.py<br/>Nén MP3 16kHz 24kbps + Cắt chunk 3 phút"]
        P2["transcriber.py<br/>Faster-Whisper / Gemini 1-Pass & Parallel"]
        P3["diarizer.py<br/>Pyannote / Acoustic + Voiceprint Matching"]
        P4["summarizer.py<br/>Trích xuất Biên bản chuẩn NĐ 30"]
        Router["llm_router.py<br/>Local Ollama <-> Gemini Key #1 <-> Gemini Key #2"]
        P1 --> P2 --> P3 --> P4
        P2 -.-> Router
        P4 -.-> Router
    end

    AI --> P1
```

---

## 2. Cơ chế Xử lý Âm thanh & Tăng tốc AI (Speed & Failover)

### 2.1. Tiền xử lý âm thanh (`ai_engine/pipelines/audio_preprocess.py`)
- **Nén tốc độ cao:** Dùng FFmpeg chuyển âm thanh sang **MP3 16kHz Mono 24kbps** kèm bộ lọc dải tần giọng nói (`highpass=100Hz, lowpass=7500Hz`), giúp dung lượng nhẹ hơn **~10 lần** so với WAV (30s chỉ ~90 KB; 60 phút ~10 MB).
- **Cắt đoạn không giải mã lại (Zero-copy Chunking):** Với cuộc họp dài (> 3 phút), FFmpeg dùng `-c copy -f segment` chia thành các đoạn 3 phút trong chưa đầy 0.5 giây.

### 2.2. Hai nhánh xử lý tối ưu theo độ dài cuộc họp
1. **Cuộc họp ngắn / trung bình ($\le$ 3 phút) — Chế độ `1-Pass`:**
   - Gộp **STT + Tách người nói + Tóm tắt Biên bản** trong **1 lần gọi API duy nhất**, giảm ~50% độ trễ.
2. **Cuộc họp dài (> 3 phút đến 2–3 giờ) — Chế độ `Parallel Multi-Key`:**
   - `ThreadPoolExecutor` đẩy song song tối đa 4 luồng, chia tải luân phiên qua **cả `GEMINI_API_KEY_1` và `GEMINI_API_KEY_2`** (dùng chung model `gemini-3.5-flash-lite`).
   - Nếu 1 Key gặp giới hạn (429/5xx), tự động failover sang Key còn lại, sau đó ghép mốc thời gian (timestamp) và tổng hợp biên bản.

### 2.3. Ba chế độ điều phối bảo mật (`AI_EXECUTION_MODE`)
| Chế độ | Thứ tự thực thi | Phù hợp khi |
| :--- | :--- | :--- |
| `strict_offline` | Local Whisper + Local Ollama (100% nội bộ) | Môi trường Air-gapped / dữ liệu tối mật |
| `hybrid_local_first` | Local AI → Gemini Key #1 → Gemini Key #2 | Doanh nghiệp có server nội bộ + cần dự phòng |
| `gemini_first` | Gemini Key #1 & #2 (song song) → Local AI | Web test trên Vercel / cần tốc độ cao nhất |

---

## 3. Khác biệt giữa Môi trường Local và Vercel Serverless

| Thành phần | Chạy Local / On-Premise Docker | Chạy trên Vercel Services (`vercel.json`) |
| :--- | :--- | :--- |
| **Database** | SQLite (`storage/bsr_meeting.db`) hoặc PostgreSQL | `/tmp/meetops_storage/meetops.db` (tạm) hoặc PostgreSQL qua `DATABASE_URL` |
| **Xử lý Upload** | Bất đồng bộ (`BackgroundTasks` hoặc `Celery + Redis`) | Đồng bộ trực tiếp (`IS_VERCEL=True`) để tránh container serverless đóng băng |
| **FFmpeg** | Có sẵn trên máy / Docker container | Bỏ qua tự động, đẩy thẳng `.webm/.mp3/.wav` cho Gemini |

---

## 4. Bản đồ Mã nguồn (Muốn sửa gì thì vào đâu?)

| Nhu cầu chỉnh sửa | File cần mở |
| :--- | :--- |
| Thay đổi giao diện / màu sắc / menu | `frontend/src/App.jsx`, `frontend/tailwind.config.js` |
| Sửa trình phát sóng âm WaveSurfer | `frontend/src/components/AudioPlayer.jsx` |
| Sửa khung biên tập kịch bản & đổi tên speaker | `frontend/src/components/TranscriptEditor.jsx` |
| Sửa màn hình chi tiết cuộc họp & xuất DOCX | `frontend/src/pages/MeetingDetail.jsx` |
| Sửa màn hình Hồ sơ Doanh nghiệp & Cấu hình AI | `frontend/src/pages/AISettings.jsx` |
| Thêm/sửa endpoint gọi từ Frontend | `frontend/src/services/api.js` |
| Thêm/sửa API Backend | `backend/app/api/v1/endpoints/*.py` |
| Sửa cấu trúc bảng Database | `backend/app/models/entities.py` + `run_safe_migrations()` trong `meeting_processor.py` |
| Chỉnh biểu mẫu Word `.docx` (Header/Footer/Bảng) | `backend/app/services/docx_exporter.py` |
| Tối ưu Prompt AI / thêm model AI mới | `ai_engine/pipelines/llm_router.py`, `summarizer.py`, `transcriber.py` |
| Cấu hình deploy Vercel Services | `vercel.json`, `api/index.py`, `requirements.txt` |
