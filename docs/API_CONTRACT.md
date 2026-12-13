# Tài liệu Hợp đồng API (API Contract)

Toàn bộ API Backend sử dụng tiền tố `/api/v1`. Khi chạy cục bộ, bạn có thể test trực tiếp bằng giao diện tương tác Swagger UI tại `http://localhost:8000/docs`.

---

## 1. Hệ thống (Health)
- `GET /api/health` — Kiểm tra trạng thái sống của Backend.

## 2. Quản lý Cuộc họp (`/api/v1/meetings`)
| Method | Endpoint | Mô tả |
| :--- | :--- | :--- |
| `GET` | `/api/v1/meetings` | Lấy danh sách toàn bộ cuộc họp (mới nhất trước). |
| `GET` | `/api/v1/meetings/{id}` | Lấy chi tiết cuộc họp, transcript, biên bản tóm tắt và audit log. |
| `POST` | `/api/v1/meetings/upload` | Tải file âm thanh (`multipart/form-data`: `file`, `title`, `meeting_code`, `location`, `chairperson`, `secretary`, `participants`, `dictionary_id`) và kích hoạt AI Pipeline. |
| `PUT` | `/api/v1/meetings/{id}` | Cập nhật thông tin chung, nội dung transcript hoặc biên bản sau khi thư ký hiệu chỉnh. |
| `POST` | `/api/v1/meetings/{id}/rename-speaker` | Đổi tên hàng loạt người nói (`{"old_name": "Speaker 1", "new_name": "Nguyễn Văn A"}`). |
| `POST` | `/api/v1/meetings/{id}/resummarize` | Chạy lại AI Router để trích xuất lại biên bản từ transcript đã chỉnh sửa. |
| `GET` | `/api/v1/meetings/{id}/audio` | Stream file âm thanh cho trình phát `WaveSurfer.js`. |
| `DELETE` | `/api/v1/meetings/{id}` | Xóa cuộc họp. |

## 3. Bộ Từ điển Nóng (`/api/v1/dictionaries`)
| Method | Endpoint | Mô tả |
| :--- | :--- | :--- |
| `GET` | `/api/v1/dictionaries` | Lấy danh sách các bộ từ điển chuyên ngành. |
| `POST` | `/api/v1/dictionaries` | Tạo bộ từ điển mới bằng JSON (`name`, `category`, `description`, `terms[]`). |
| `POST` | `/api/v1/dictionaries/upload` | Tải file `.txt` hoặc `.csv` chứa danh sách thuật ngữ (`multipart/form-data`). |
| `PUT` | `/api/v1/dictionaries/{id}` | Cập nhật bộ từ điển. |
| `DELETE` | `/api/v1/dictionaries/{id}` | Xóa bộ từ điển. |

## 4. Kho Mẫu giọng nói (`/api/v1/voiceprints`)
| Method | Endpoint | Mô tả |
| :--- | :--- | :--- |
| `GET` | `/api/v1/voiceprints` | Danh sách nhân sự đã đăng ký Voiceprint. |
| `POST` | `/api/v1/voiceprints` | Đăng ký mẫu giọng nói mới (`full_name`, `role`, `department`, `sample_audio`). |
| `DELETE` | `/api/v1/voiceprints/{id}` | Xóa mẫu giọng nói. |

## 5. Xuất Biên bản Word (`/api/v1/export`)
| Method | Endpoint | Mô tả |
| :--- | :--- | :--- |
| `GET` | `/api/v1/export/{meeting_id}/docx?include_transcript=true` | Xuất và tải về file `.docx` chuẩn Nghị định 30/2020/NĐ-CP theo Hồ sơ Doanh nghiệp. |

## 6. Hồ sơ Doanh nghiệp & Cấu hình AI (`/api/v1/ai-settings`)
| Method | Endpoint | Mô tả |
| :--- | :--- | :--- |
| `GET` | `/api/v1/ai-settings` | Trả về trạng thái 3 provider (Local Ollama, Gemini #1, Gemini #2) và `organization`. |
| `PUT` | `/api/v1/ai-settings` | Cập nhật chế độ AI, API Keys và Hồ sơ Doanh nghiệp (`org_name`, `parent_org`, `industry`, `default_location`, `doc_prefix`, `city_name`). |
| `POST` | `/api/v1/ai-settings/test-failover` | Gửi câu lệnh kiểm thử thực tế chuỗi Failover AI. |
