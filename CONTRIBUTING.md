# Hướng dẫn Cộng tác Nhóm (Contributing Guide — UroTeam)

Chào mừng bạn tham gia phát triển **UroTeam Meeting App**! Tài liệu này quy định quy trình làm việc chung để cả nhóm phối hợp nhịp nhàng, hạn chế xung đột code và giữ hệ thống luôn chạy ổn định trên Vercel.

---

## 1. Chuẩn bị Môi trường (Onboarding)
- **Yêu cầu:** Python `>= 3.11`, Node.js `>= 20`, `Git`, và `FFmpeg` (khuyến nghị cài FFmpeg để bật nén MP3 tốc độ cao và chia chunk khi chạy local).
- **Bước 1:** Clone repo và tạo file `.env` từ `.env.example`.
- **Bước 2:** Đọc nhanh [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md) và [docs/ROADMAP.md](docs/ROADMAP.md) để nắm rõ vị trí các module và chọn đầu việc.

---

## 2. Quy trình Làm việc theo Nhánh (Git Workflow)
Tuyệt đối **không code trực tiếp lên nhánh `main`** khi làm tính năng lớn.

1. Cập nhật nhánh `main` mới nhất:
   ```bash
   git checkout main
   git pull origin main
   ```
2. Tạo nhánh mới theo quy ước:
   - Tính năng mới: `feat/<ten-ngan>` (VD: `feat/edit-summary-inline`)
   - Sửa lỗi: `fix/<ten-ngan>` (VD: `fix/waveform-mobile`)
   - Tài liệu / cấu hình: `docs/<ten-ngan>` hoặc `chore/<ten-ngan>`
3. Viết code và commit rõ ràng theo chuẩn Conventional Commits:
   - `feat: cho phép sửa trực tiếp bảng Action Items trên giao diện`
   - `fix: xử lý lỗi không phát được file m4a trên Safari`
   - `docs: cập nhật API contract cho endpoint tìm kiếm`
4. Push nhánh lên GitHub và tạo **Pull Request (PR)** vào `main`:
   - Điền đầy đủ theo mẫu PR Template.
   - Chờ **Vercel Preview Deployment** build thành công → mở link Preview để kiểm thử thực tế trước khi nhờ thành viên khác review & merge.

---

## 3. Quy tắc Bảo mật Bắt buộc
- **KHÔNG BAO GIỜ** commit file `.env`, dán `GEMINI_API_KEY` trực tiếp vào code, hay đẩy file ghi âm cuộc họp thật lên GitHub.
- Nếu cần thêm biến môi trường mới:
  1. Khai báo tên biến (để trống giá trị) vào `.env.example`.
  2. Cập nhật trên **Vercel Project Settings → Environment Variables** và thông báo cho nhóm.

---

## 4. Kiểm tra Trước khi Tạo Pull Request
- **Frontend:** Chạy `cd frontend && npm run build` đảm bảo build thành công, không có lỗi cú pháp.
- **Backend:** Chạy `python -c "import api.index"` ở thư mục gốc đảm bảo entrypoint Vercel Services load sạch không lỗi import.
- **Database:** Nếu thêm cột mới vào `backend/app/models/entities.py`, nhớ bổ sung câu lệnh `ALTER TABLE` an toàn vào `run_safe_migrations()` trong `backend/app/services/meeting_processor.py`.
