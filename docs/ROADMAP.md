# Lộ trình Phát triển & Danh mục Công việc Nhóm (Roadmap & Backlog)

Tài liệu này theo dõi tiến độ dự án **UroTeam Meeting App** và phân loại các hạng mục mở để thành viên nhóm có thể nhận việc (tạo Issue & Pull Request).

---

## Đã hoàn thành (v1.0 — MVP & Vercel Deployment)
- [x] Kiến trúc 4 tầng tách rời (`frontend/`, `backend/`, `ai_engine/`, `storage/`).
- [x] Trình ghi âm trực tiếp trên trình duyệt (`LiveRecord`) & Tải file ghi âm (`.wav`, `.mp3`, `.m4a`, `.webm`).
- [x] Trình biên tập kịch bản đồng bộ sóng âm `WaveSurfer.js` (Click-to-Seek, sửa chữ trực tiếp, đổi tên người nói hàng loạt).
- [x] Bộ từ điển nóng chuyên ngành động (nhập tay + tải file `.txt`/`.csv`).
- [x] Kho mẫu giọng nói (Voiceprint Registry) & phân tách người nói.
- [x] AI Router đa nhà cung cấp: Local Ollama + 2 API Gemini (`gemini-3.5-flash-lite`) hỗ trợ **1-Pass** (họp ngắn) và **xử lý song song đa luồng** (họp dài).
- [x] Hồ sơ Doanh nghiệp đa ngành nghề (Organization Profile) & Xuất Biên bản `.docx` chuẩn Nghị định 30/2020/NĐ-CP.
- [x] Cấu hình deploy Full-Stack lên **Vercel Services** (`vercel.json` + `api/index.py`).

---

## Hạng mục Tiếp theo (Backlog cho Nhóm)

### Frontend (UI/UX)
- [ ] Cho phép chỉnh sửa trực tiếp các mục trong Biên bản (Tóm tắt, Kết luận, Bảng Action Items) ngay trên Web trước khi xuất `.docx`.
- [ ] Tìm kiếm & lọc cuộc họp theo từ khóa, ngày họp, chủ tọa và bộ phận.
- [ ] Hỗ trợ gộp / tách đoạn hội thoại (merge/split segments) trong `TranscriptEditor`.
- [ ] Chế độ Dark Mode & giao diện tối ưu cho thiết bị di động (Mobile Responsive).

### Backend & Dữ liệu
- [ ] Tích hợp xác thực người dùng & phân quyền (JWT Auth: Admin / Thư ký / Thành viên).
- [ ] Kết nối PostgreSQL Cloud (Neon / Supabase) + Object Storage (Vercel Blob / S3 / MinIO) để lưu trữ vĩnh viễn audio & biên bản trên bản Web Online.
- [ ] Hỗ trợ xuất thêm định dạng `.pdf` và gửi email biên bản tự động cho danh sách tham dự.

### AI / ML
- [ ] Xây dựng tính năng **Hỏi - Đáp kho dữ liệu cuộc họp (RAG)** để tra cứu tiến độ dự án qua nhiều cuộc họp.
- [ ] Bổ sung Real-time Streaming STT (hiển thị chữ chạy trực tiếp trong lúc đang họp).
- [ ] Tinh chỉnh thuật toán Voiceprint bằng embedding chuyên sâu (`pyannote/embedding` hoặc `speechbrain`) cho môi trường On-Premise có GPU.

### DevOps & QA
- [ ] Kích hoạt GitHub Actions CI từ mẫu `docs/github-actions-ci.yml` sang `.github/workflows/ci.yml`.
- [ ] Viết bộ kiểm thử tự động (`pytest` cho Backend API và Playwright/Vitest cho Frontend).
