# Hướng dẫn Cộng tác Nhóm (Team Workflow)

## 1. Quy trình nhánh (Git Flow gọn nhẹ)
- `main`: Nhánh ổn định, tự động deploy lên **Vercel Production**.
- `feature/<ten-tinh-nang>`: Nhánh phát triển tính năng mới (VD: `feature/rag-qa`, `feature/export-pdf`).
- `fix/<ten-loi>`: Nhánh sửa lỗi.

Mỗi khi tạo **Pull Request (PR)** vào `main`:
1. GitHub Actions (`MeetOps AI CI`) sẽ tự động kiểm tra Backend Python và Frontend Vite Build.
2. Vercel sẽ tự động tạo một **Preview URL** riêng cho PR đó để cả nhóm vào test trực tiếp trước khi merge.

## 2. Quy tắc bảo mật
- **KHÔNG BAO GIỜ** commit file `.env` hoặc dán API Key trực tiếp vào code.
- Cấu hình API Key trên máy cá nhân qua file `.env` (tham khảo `.env.example`), và cấu hình trên môi trường test online qua **Vercel Project Settings → Environment Variables**.

## 3. Chạy cục bộ (Local Development)
```powershell
# Tạo virtualenv & cài đặt backend
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r backend\requirements.txt

# Cài đặt frontend
cd frontend
npm install

# Khởi chạy nhanh cả 2 server
cd ..
.\start_demo.ps1
```
