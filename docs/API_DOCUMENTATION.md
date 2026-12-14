# TÀI LIỆU ĐẶC TẢ API – WATER ACTION 360

Tài liệu OpenAPI tương tác tự động sinh tại: `http://localhost:8036/docs`

## 1. Xác thực & Hồ sơ Hộ chiếu xanh (`auth_users.py`)
- `POST /api/auth/register` — Đăng ký học sinh không cần email (tự động đồng bộ trường/lớp và quản trị GV).
- `POST /api/auth/login` — Đăng nhập có giới hạn tốc độ chống dò mật khẩu, trả về Bearer JWT.
- `GET /api/auth/me` — Lấy thông tin Hộ chiếu xanh, 6 cấp độ, tiến độ, huy hiệu 3D và chứng nhận.
- `PATCH /api/auth/preferences` — Lưu ngôn ngữ (`vi` / `en`) và giọng đọc vùng miền ưa thích.
- `POST /api/uploads/media` — Tải ảnh/video minh chứng (tự động kiểm tra định dạng, dung lượng và xóa sạch EXIF GPS).

## 2. Trang chủ, Hành động xanh & Bản đồ xanh 360 (`activities_map.py`)
- `GET /api/dashboard/overview` — Số liệu cộng đồng đã xác minh và chuỗi thời gian tăng trưởng.
- `GET /api/activities` & `POST /api/activities` — Danh sách và nộp minh chứng 10 nhóm hành động xanh.
- `POST /api/activities/{id}/review` — Giáo viên phê duyệt/từ chối/điều chỉnh có lý do (khóa `idempotency` chống cộng trùng).
- `GET /api/map/markers` & `POST /api/map/markers` — Điểm khảo sát GIS 7 phân loại màu (tọa độ làm tròn bảo mật).
- `GET /api/map/export/geojson` & `GET /api/map/export/csv` — Xuất dữ liệu không gian phục vụ nghiên cứu.
- `GET /api/map/geocode` & `GET /api/map/weather` — Tích hợp Nominatim & Open-Meteo có bộ đệm TTL.

## 3. WATER AI SCAN – Phòng phân tích mẫu nước (`water_ai_lab.py`)
- `GET /api/water-ai/indicators` — Danh sách 7 nhóm chất chỉ thị và bảng chuẩn CIE $L^*a^*b^*$ riêng biệt.
- `POST /api/water-ai/analyze` — Phân tích ảnh giấy thử bằng OpenCV + Von Kries WB + CIEDE2000 ($\Delta E_{00}$), tự động từ chối ảnh nhòe/tối/lóa.
- `POST /api/water-ai/calibration` — Giáo viên tạo bảng chuẩn hiệu chỉnh thực nghiệm mới.
- `POST /api/water-ai/results/{id}/verify` — Giáo viên nhập giá trị máy đo pH đối chứng để tính sai số MAE thực nghiệm.
- `GET /api/water-ai/results/{id}/pdf` & `GET /api/water-ai/verify/{qr_token}` — Xuất phiếu PDF kèm mã QR xác thực.

## 4. Cộng đồng, Thử thách 21 ngày, Ngân hàng nước & STEM 3D (`community_challenges_bank.py`)
- `GET /api/community/posts`, `POST /api/community/posts`, `/react`, `/comments`, `/report`, `/moderate`.
- `GET /api/challenges/21-days`, `POST /api/challenges/days/{day}/submit`, `GET /api/certificates/verify/{code}`.
- `GET /api/water-bank/summary`, `POST /api/water-bank/calculate`.
- `GET /api/stem/models`, `POST /api/stem/experiments`, `POST /api/stem/results`.

## 5. Giọng đọc 3 miền VieNeu-TTS, STT & Trợ lý AI (`ai_voice_assistant.py`)
- `GET /health`, `GET /v1/models`, `GET /v1/voices`, `POST /v1/audio/speech` — Chuẩn OpenAI Speech kết nối `VieNeu-TTS v3 Turbo` và `edge-tts` / `espeak-ng`.
- `POST /api/stt/transcribe` — Nhận diện giọng nói cục bộ khi học sinh nhấn Micro.
- `POST /api/assistant/chat` & `GET /api/assistant/resources` — Trợ lý RAG học liệu kiểm duyệt.

## 6. Quản trị Giáo viên & Báo cáo KHKT (`admin_reports.py`)
- `GET /api/admin/students`, `POST /api/admin/students/{id}/reset-password`, `POST /api/admin/students/{id}/toggle-active`.
- `GET /api/admin/reports/summary`, `GET /api/admin/export/students.xlsx`, `GET /api/admin/export/report.pdf`, `GET /api/admin/export/report.csv`, `POST /api/admin/database/backup`.
