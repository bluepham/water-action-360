# KẾ HOẠCH TRIỂN KHAI HỆ THỐNG WATER ACTION 360

**Dự án:** WATER ACTION 360 – Nền tảng số kết nối học sinh và cộng đồng cùng bảo vệ nguồn nước qua những hành động STEM thực tế  
**Slogan:** *Hành động thật – Kết nối thật – Thay đổi thật.*

---

## 1. Kết quả khảo sát môi trường thực tế (Giai đoạn 1)

| Hạng mục | Cấu hình phát hiện | Chiến lược tương thích |
|---|---|---|
| **Hệ điều hành** | Microsoft Windows 11 Pro (x64) | Script khởi động `.bat` / `.ps1` cho Windows + `docker-compose.yml` chuẩn Linux/Docker |
| **CPU & RAM** | Intel Core i7-11850H (8 nhân / 16 luồng), 32 GB RAM | Đáp ứng tốt xử lý ảnh OpenCV, dựng GLB 3D và dịch vụ giọng nói cục bộ |
| **GPU** | NVIDIA RTX A2000 Laptop GPU (4 GB VRAM) + Intel UHD | WebGL2 / Three.js PBR + ONNX/GPU inference |
| **Node.js & npm** | Node.js `v24.22.1`, npm `11.19.1` | React 18 + TypeScript + Vite + Tailwind CSS + R3F + Leaflet + ECharts |
| **Python & uv** | `uv 0.13.12`, CPython `3.12.16` | FastAPI + SQLAlchemy 2 + Alembic + Argon2id/bcrypt + OpenCV + ReportLab + OpenPyXL |
| **Blender 3D** | Blender `5.2` (`C:\Program Files\Blender Foundation\Blender 5.2\blender.exe`) | Dựng trực tiếp 15 mô hình STEM 3D PBR có UV mapping, lưu `.blend` nguồn và xuất `.glb` thật |
| **VieNeu-TTS** | `pnnbao97/VieNeu-TTS` (`v3turbo`) đang hoạt động tại `127.0.0.1:8018` + `espeak-ng` | Tích hợp trực tiếp 25 giọng thật Bắc – Trung – Nam (`Minh Đức`, `Mai Anh`, `Ngọc Linh`, `Quang Sơn`, `Ngọc Trân`, `Thái Sơn`, `Mỹ Duyên`...) kèm bộ đệm âm thanh và `edge-tts` cho tiếng Anh |
| **Faster-Whisper** | `Systran/faster-whisper-small` đã lưu cache HuggingFace cục bộ | Tích hợp dịch vụ nhận diện giọng nói (STT) khi người dùng bấm nút Micro |
| **Cơ sở dữ liệu** | Máy trạm chưa cài Docker/PostgreSQL cục bộ | SQLAlchemy 2 + Alembic hỗ trợ song song **PostgreSQL + PostGIS** (`DATABASE_URL=postgresql+psycopg://...` trong `docker-compose.yml`) và **SQLite đa người dùng bền vững trên ổ cứng** (`backend/data/water_action_360.db`) để chạy ngay tại phòng máy trường học |

---

## 2. Kiến trúc phân hệ

1. **Authentication & User Management:** Học sinh tự đăng ký không cần email, mật khẩu băm `Argon2id`, giới hạn đăng nhập chống brute-force, đồng bộ tức thì vào danh sách quản lý của giáo viên. Tài khoản giáo viên demo (`admin` / `123456`) chỉ kích hoạt khi `DEMO_MODE=true`.
2. **Bản đồ xanh 360 (GIS & GPS):** OpenStreetMap + Leaflet + Marker Clustering + Heatmap mật độ + Lớp sông/hồ Overpass/GeoJSON + GPS trình duyệt có làm tròn tọa độ công khai bảo vệ quyền riêng tư học sinh + Xuất GeoJSON/CSV.
3. **Hành động xanh & Ngân hàng giọt nước:** 10 nhóm hành động thực tế, xóa EXIF GPS ảnh công khai, quy trình duyệt minh chứng chặt chẽ, khóa chống cộng trùng điểm/lít nước (`idempotency`), tách biệt tuyệt đối 4 nhóm thể tích nước (đo thực tế, ước tính, nước mưa thu gom, tái sử dụng) với điểm thưởng xanh.
4. **WATER AI SCAN (Phòng thí nghiệm AI nhận diện chỉ thị màu):**
   - Kiểm định chất lượng ảnh (độ nét Laplacian, thiếu sáng, lóa phản quang) và từ chối kết luận nếu ảnh không đạt.
   - Cân bằng trắng theo ô tham chiếu trắng/xám, tách nền que thử khỏi vùng giấy phản ứng màu, lấy trung vị không gian màu.
   - Chuyển đổi tuyến tính sRGB → XYZ (D65) → CIE LAB và tính khoảng cách màu chuẩn **CIEDE2000 ($\Delta E_{00}$)**.
   - Bảng chuẩn riêng cho 6 nhóm chỉ thị (pH vạn năng 0–14, NORMAX 1–14, Giấy quỳ tím, Bắp cải tím, Hoa đậu biếc, Que đa chỉ tiêu, và Giấy tự chế nền vàng do giáo viên hiệu chuẩn thực nghiệm).
   - Xuất phiếu PDF kèm mã QR xác thực.
5. **Phòng sáng tạo STEM 3D:** 15 mô hình `.glb` thật dựng từ Blender 5.2 kết hợp mô phỏng dòng chảy, hạt nước, mặt cắt lớp (`clipping plane`), tháo rời bộ phận (`exploded view`), nhãn song ngữ VI/EN, thuyết minh giọng đọc và lưu kết quả thực hành/câu hỏi đánh giá.
6. **Cộng đồng xanh, Thử thách 21 ngày & Hộ chiếu xanh:** 6 cấp độ, 20+ huy hiệu 3D, 21 ngày nhiệm vụ chuẩn hóa, giấy chứng nhận điện tử có mã QR xác minh không chứa thông tin nhạy cảm, kiểm duyệt nội dung cộng đồng.
7. **Trợ lý AI Water Assistant & Song ngữ VI–EN:** RAG trên kho học liệu khoa học được giáo viên kiểm duyệt, kết nối tùy chọn Ollama / Gemini API (ẩn toàn bộ dữ liệu cá nhân), đồng bộ toàn diện giao diện `react-i18next`.
