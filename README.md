# MeetOps AI — Nền tảng Trợ lý Biên bản Cuộc họp Doanh nghiệp

Nền tảng Web Application hỗ trợ ghi âm, chuyển đổi giọng nói thành văn bản (STT), phân tách người nói (Speaker Diarization & Voiceprint), tùy biến bộ từ điển chuyên ngành theo tổ chức và tự động xuất **Biên bản cuộc họp chuẩn hành chính Việt Nam (`.docx`, Nghị định 30/2020/NĐ-CP)**.

## Tính năng cốt lõi
- **Đa ngành nghề & Tùy biến Tổ chức:** Cấu hình Hồ sơ Doanh nghiệp (Tên đơn vị, Lĩnh vực, Địa điểm, Tiền tố biên bản) áp dụng thẳng vào ngữ cảnh AI và mẫu `.docx`.
- **AI Hybrid & Failover không gián đoạn:**
  - `strict_offline`: 100% On-Premise / Air-gapped (Local Ollama + Faster-Whisper).
  - `hybrid_local_first`: Ưu tiên Local AI → tự động dự phòng sang **2 API Gemini (`gemini-3.5-flash-lite`)**.
  - `gemini_first`: Tốc độ tối đa — **1-Pass** gộp STT + Tóm tắt cho họp ngắn ($\le 3$ phút) và **xử lý song song đa luồng trên cả 2 API Key** cho cuộc họp dài 1–3 giờ.
- **Bộ từ điển nóng chuyên ngành (Custom Hotwords):** Hỗ trợ nhập tay hoặc tải `.txt`/`.csv`.
- **Trình biên tập tương tác WaveSurfer.js (Click-to-Seek):** Nhấp vào câu chữ để phát đúng giây tương ứng, đổi tên người nói hàng loạt 1 chạm.

---

## Triển khai Online lên GitHub + Vercel (1-Click Team Test)

Dự án đã được cấu hình sẵn `vercel.json` và `api/index.py` để deploy **Full-Stack (React Frontend + FastAPI Serverless Backend)** chỉ trên 1 project Vercel:

1. Đẩy mã nguồn lên GitHub.
2. Vào [vercel.com/new](https://vercel.com/new) → **Import Git Repository** vừa tạo.
3. Trong mục **Environment Variables** trên Vercel, thêm:
   - `AI_EXECUTION_MODE` = `gemini_first`
   - `GEMINI_SHARED_MODEL` = `gemini-3.5-flash-lite`
   - `GEMINI_API_KEY_1` = `<Key Gemini #1 của bạn>`
   - `GEMINI_API_KEY_2` = `<Key Gemini #2 của bạn>`
   - *(Tùy chọn lưu dữ liệu vĩnh viễn cho nhóm)* `DATABASE_URL` = `<PostgreSQL URL từ Neon / Supabase>`
4. Nhấn **Deploy** → Nhận ngay link Web Test cho cả nhóm!

## Chạy cục bộ (Local / On-Premise)
```powershell
.\start_demo.ps1
```
- **Web App:** http://localhost:5173
- **API Swagger:** http://localhost:8000/docs
