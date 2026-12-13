# UroTeam Meeting App (`MeetOps AI`)

**Nền tảng Trợ lý AI Ghi chép, Phân tách Người nói & Tự động hóa Biên bản Cuộc họp Doanh nghiệp (Đa ngành nghề).**

Hệ thống được thiết kế theo kiến trúc **4 tầng mô-đun hóa (Decoupled Architecture)**, chạy linh hoạt từ **Web Cloud Test trên Vercel** cho nhóm cộng tác đến **Triển khai Nội bộ 100% On-Premise (Docker / Air-gapped)** cho doanh nghiệp yêu cầu bảo mật cao.

---

## Tài liệu Dự án (Dành cho Thành viên Nhóm)
- **[Kiến trúc Hệ thống & Bản đồ Mã nguồn](docs/ARCHITECTURE.md)** — Hiểu luồng AI, cơ chế tăng tốc 1-Pass/Parallel và biết chính xác cần sửa file nào.
- **[Tài liệu Hợp đồng API (API Contract)](docs/API_CONTRACT.md)** — Danh sách đầy đủ REST API giữa Frontend và Backend.
- **[Lộ trình Phát triển & Backlog Công việc](docs/ROADMAP.md)** — Các tính năng đã xong và danh sách đầu việc mở để thành viên nhận làm.
- **[Hướng dẫn Cộng tác & Quy trình Git](CONTRIBUTING.md)** — Quy tắc tạo nhánh, Pull Request, Preview URL và bảo mật API Key.

---

## Tính năng Nổi bật
1. **Đa ngành nghề & Hồ sơ Doanh nghiệp (Organization Profile):** Tùy biến Tên doanh nghiệp, Đơn vị chủ quản, Lĩnh vực hoạt động, Địa điểm và Tiền tố biên bản — tự động áp dụng vào ngữ cảnh AI và biểu mẫu `.docx`.
2. **Lõi AI Không Gián Đoạn (Local + 2x Gemini Failover & Song song):**
   - `strict_offline`: 100% On-Premise / Air-gapped (Local Ollama + Faster-Whisper).
   - `hybrid_local_first`: Ưu tiên Local AI → tự động dự phòng sang **2 API Gemini (`gemini-3.5-flash-lite`)**.
   - `gemini_first`: Tốc độ tối đa — **1-Pass** (STT + Tóm tắt trong 1 request) cho họp ngắn ($\le$ 3 phút) và **tách đoạn 3 phút chạy song song trên cả 2 API Key** cho cuộc họp dài 1–3 giờ.
3. **Bộ Từ điển Nóng Chuyên ngành (Custom Hotwords):** Nhập tay hoặc tải lên file `.txt`/`.csv` để ép AI nhận diện chính xác thuật ngữ đặc thù.
4. **Phân tách Người nói & Kho Voiceprint:** Hỗ trợ Pyannote / Acoustic Diarizer + lưu mẫu giọng nói nhân sự + đổi tên hàng loạt 1 chạm.
5. **Trình Biên tập Tương tác `WaveSurfer.js` (Click-to-Seek):** Nhấp vào bất kỳ câu chữ nào để nhảy đến đúng giây phát biểu trên sóng âm.
6. **Xuất Biên bản `.docx` Chuẩn Hành chính (NĐ 30/2020/NĐ-CP):** Đầy đủ Quốc hiệu, Tiêu ngữ, Tóm tắt, Kết luận chủ tọa, Bảng Action Items và Khung chữ ký.

---

## Cấu trúc Thư mục
```text
UroTeam-meeting-app/
├── api/index.py                 # Entrypoint FastAPI cho Vercel Services
├── vercel.json                  # Cấu hình đa dịch vụ Vercel (Frontend Vite + Backend FastAPI)
├── requirements.txt             # Python dependencies cho Vercel Serverless
├── docker-compose.yml           # Triển khai On-Premise (Postgres + Redis + Celery + Ollama + App)
├── .env.example                 # Mẫu biến môi trường (KHÔNG commit file .env thật)
├── start_demo.ps1               # Script khởi chạy nhanh trên Windows
├── frontend/                    # React 18 + Vite + TailwindCSS + WaveSurfer.js
├── backend/                     # FastAPI + SQLAlchemy + python-docx + Celery Worker
├── ai_engine/                   # Lõi AI Plug & Play (audio_preprocess, transcriber, diarizer, summarizer, llm_router)
├── storage/                     # Lưu trữ cục bộ (audio_uploads, voiceprints, templates, exports)
└── docs/                        # Tài liệu kiến trúc, API contract, roadmap và mẫu CI
```

---

## Khởi chạy Nhanh cho Thành viên Mới

### 1. Chạy cục bộ (Local Development)
```bash
# 1. Clone repo
git clone https://github.com/truongnguyenzz/UroTeam-meeting-app.git
cd UroTeam-meeting-app

# 2. Tạo file biến môi trường từ mẫu
cp .env.example .env
# (Mở .env và điền GEMINI_API_KEY_1, GEMINI_API_KEY_2 nếu dùng chế độ Hybrid / Gemini)

# 3. Cài đặt Backend (Python 3.11+)
python -m venv .venv
# Windows: .venv\Scripts\activate  |  macOS/Linux: source .venv/bin/activate
pip install -r backend/requirements.txt

# 4. Cài đặt Frontend (Node 20+)
cd frontend && npm install && cd ..
```

**Khởi chạy:**
- Trên Windows: chạy `.\start_demo.ps1`
- Hoặc mở 2 terminal:
  - Terminal 1 (Backend): `uvicorn backend.app.main:app --host 0.0.0.0 --port 8000 --reload`
  - Terminal 2 (Frontend): `cd frontend && npm run dev`
- Truy cập Web tại **http://localhost:5173** và API Docs tại **http://localhost:8000/docs**.

### 2. Triển khai Online trên Vercel Services
1. Import repository tại [vercel.com/new](https://vercel.com/new) (Vercel tự động nhận `vercel.json`).
2. Thêm các Environment Variables:
   - `AI_EXECUTION_MODE` = `gemini_first`
   - `GEMINI_SHARED_MODEL` = `gemini-3.5-flash-lite`
   - `GEMINI_API_KEY_1` = `<Key #1>`
   - `GEMINI_API_KEY_2` = `<Key #2>`
   - *(Tùy chọn lưu DB lâu dài cho nhóm)* `DATABASE_URL` = `<PostgreSQL URL từ Neon / Supabase>`
3. Bấm **Deploy**.
