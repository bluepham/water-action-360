# WATER ACTION 360
### Nền tảng số kết nối học sinh và cộng đồng cùng bảo vệ nguồn nước qua những hành động STEM thực tế
**Slogan:** *Hành động thật – Kết nối thật – Thay đổi thật.*

---

## 1. Tổng quan hệ thống

**WATER ACTION 360** là hệ thống giáo dục STEM, trí tuệ nhân tạo thị giác máy tính (OpenCV + CIEDE2000), mô phỏng phòng thí nghiệm 3D (15 mô hình `.glb` dựng từ Blender 5.2), bản đồ số GIS (OpenStreetMap + Leaflet) và giọng đọc tiếng Việt 3 miền (`pnnbao97/VieNeu-TTS`), được thiết kế phục vụ triển khai thực tế tại trường học, gia đình và các dự án Nghiên cứu Khoa học Kỹ thuật (KHKT) của học sinh.

### Các đặc trưng kỹ thuật nổi bật
- **Học sinh tự đăng ký không cần Email:** Mật khẩu băm một chiều bằng `Argon2id`, chống dò mật khẩu (rate-limit), tự động tạo *Hộ chiếu hành động xanh* và đồng bộ tức thì vào danh sách quản lý của giáo viên.
- **WATER AI SCAN (Phòng thí nghiệm AI nhận diện chỉ thị màu):** Kiểm định chất lượng ảnh (nhòe, thiếu sáng, lóa phản quang), cân bằng trắng Von Kries, tách vùng đệm phản ứng khỏi nền que thử, chuyển đổi không gian màu CIE $L^*a^*b^*$ và đối chiếu khoảng cách màu chuẩn quốc tế **CIEDE2000 ($\Delta E_{00}$)** trên 7 bảng hiệu chuẩn riêng biệt (pH vạn năng 0–14, cuộn NORMAX 1–14, giấy quỳ tím, bắp cải tím, hoa đậu biếc, que 5 chỉ tiêu, giấy tự chế nền vàng do giáo viên hiệu chuẩn).
- **Phòng sáng tạo STEM 3D:** 15 mô hình `.glb` + `.blend` vật liệu PBR thật xuất từ Blender 5.2 với xoay 360°, cắt lớp mặt cắt (`Cross-Section`), tháo rời bộ phận (`Exploded View`), nhãn song ngữ Việt – Anh, giọng đọc thuyết minh và thanh trượt thông số vật lý thời gian thực.
- **Ngân hàng giọt nước & Quy trình duyệt chống trùng:** Điểm thưởng và số lít nước chỉ được cộng sau khi giáo viên phê duyệt minh chứng (`idempotency_key` ngăn cộng trùng), tách biệt tuyệt đối 4 nhóm thể tích nước (đo thực tế, ước tính, thu nước mưa, tái sử dụng) khỏi điểm thưởng.
- **Giọng đọc tiếng Việt 3 miền & Song ngữ VI – EN:** Kết nối trực tiếp `VieNeu-TTS v3 Turbo` (Bắc: *Mai Anh, Ngọc Linh, Minh Đức, Hải Đăng*; Trung: *Quang Sơn, Ngọc Trân*; Nam: *Thái Sơn, Mỹ Duyên, Thùy Dung*) và tiếng Anh Neural TTS kèm bộ đệm âm thanh trên ổ đĩa.

---

## 2. Hướng dẫn cài đặt và khởi chạy nhanh

### Cách 1: Chạy trực tiếp trên máy tính Windows tại trường học (Khuyên dùng thử nghiệm)
1. Đảm bảo máy đã cài **Python 3.12+** (hoặc `uv`) và **Node.js 20+**.
2. Nhấp đúp tệp **`CHAY_WATER_ACTION_360.bat`** tại thư mục gốc dự án.
3. Mở trình duyệt tại: **http://localhost:5186** (API Backend hoạt động tại `http://localhost:8036/docs`).
4. Tài khoản Giáo viên trình diễn mặc định (khi `DEMO_MODE=true`):
   - **Tên đăng nhập:** `admin`
   - **Mật khẩu:** `123456`
   - Tài khoản học sinh mẫu: `minhkhoi_8a1` / `stem2026` (hoặc tự bấm **Đăng ký Học sinh** để tạo mới ngay!).

### Cách 2: Triển khai bằng Docker Compose với PostgreSQL + PostGIS
```bash
cp .env.example .env
# Chỉnh sửa POSTGRES_PASSWORD và JWT_SECRET_KEY trong .env
docker compose up -d --build
```

---

## 3. Quy tắc bảo mật bắt buộc trước khi đưa lên Internet công khai
1. Đặt `APP_ENV=production` và `DEMO_MODE=false` trong `.env`.
2. Đổi ngay mật khẩu tài khoản `admin` và thay `JWT_SECRET_KEY` bằng chuỗi ngẫu nhiên tối thiểu 64 ký tự.
3. Cấu hình chứng chỉ HTTPS (Nginx / Cloudflare / Caddy TLS) để trình duyệt cấp quyền Camera và Geolocation GPS trên các thiết bị di động từ xa.
4. Không truyền dữ liệu học sinh lên Internet khi chưa có sự phê duyệt vận hành của nhà trường.

---

## 4. Tài liệu chi tiết trong thư mục `docs/`
- [Kế hoạch kiến trúc hệ thống](docs/IMPLEMENTATION_PLAN.md)
- [Tài liệu đặc tả API](docs/API_DOCUMENTATION.md)
- [Hướng dẫn dành cho Giáo viên](docs/TEACHER_GUIDE.md)
- [Hướng dẫn dành cho Học sinh](docs/STUDENT_GUIDE.md)
- [Báo cáo kiểm thử 25 tiêu chí nghiệm thu](docs/TEST_AND_ACCEPTANCE_REPORT.md)
- [Danh sách giấy phép & Nguồn tài nguyên mở](docs/LICENSES_AND_CREDITS.md)
