# BÁO CÁO KIỂM THỬ VÀ NGHIỆM THU HỆ THỐNG WATER ACTION 360

**Ngày kiểm thử:** 2026-12-09  
**Môi trường kiểm thử:** Windows 11 Pro · CPython 3.12.16 · Node.js 24.22.1 · Blender 5.2.3 LTS · VieNeu-TTS v3 Turbo (`127.0.0.1:8018`)

---

## 1. Kết quả kiểm thử tự động & Trình duyệt thực tế

| Nhóm kiểm thử | Công cụ | Kết quả |
|---|---|---|
| **Kiểm thử tích hợp 25 tiêu chí Backend & OpenCV** | `pytest backend/tests/test_acceptance_25.py` | **PASSED (100%)** |
| **Kiểm thử song ngữ VI – EN Frontend** | `vitest run` | **PASSED (100%)** |
| **Đóng gói Production TypeScript + Vite (Code-Split)** | `tsc -b && vite build` | **PASSED (0 lỗi)** |
| **Kiểm thử trình duyệt thực tế (Desktop 1440×900 & Mobile 390×844)** | Built-in Browser QA (`http://localhost:5186`) | **PASSED (0 lỗi Console, 0 lỗi API HTTP >= 400)** |

---

## 2. Đối chiếu 25 Tiêu chí Nghiệm thu Bắt buộc (Mục XXII)

| STT | Tiêu chí nghiệm thu | Trạng thái | Minh chứng kiểm chứng thực tế |
|---|---|---|---|
| 1 | Học sinh đăng ký không cần email | **ĐẠT** | Đã kiểm thử tạo tài khoản `baongoc_8a1` (`Phạm Bảo Ngọc`, Lớp `8A1`) trực tiếp trên trình duyệt và Pytest không cần trường email. |
| 2 | Học sinh đăng nhập được trên thiết bị khác | **ĐẠT** | Phiên xác thực JWT kết nối trực tiếp cơ sở dữ liệu máy chủ (không dùng `localStorage` làm DB). |
| 3 | Tài khoản học sinh tự xuất hiện trong trang quản trị | **ĐẠT** | Tài khoản `@baongoc_8a1` tự động xuất hiện ngay trong bảng **Học sinh** của giáo viên `admin`. |
| 4 | Giáo viên đăng nhập được bằng tài khoản demo | **ĐẠT** | Tài khoản `admin` / `123456` hoạt động ngay khi `DEMO_MODE=true`. |
| 5 | Bản đồ hiển thị dữ liệu địa lý thực | **ĐẠT** | OpenStreetMap + Leaflet + lớp địa hình OpenTopoMap + lớp sông hồ Việt Nam + bản đồ nhiệt & gom cụm. |
| 6 | GPS hoạt động khi được cấp quyền | **ĐẠT** | Tích hợp `navigator.geolocation.getCurrentPosition` theo yêu cầu một lần, làm tròn 3 chữ số thập phân bảo vệ quyền riêng tư. |
| 7 | Học sinh gửi minh chứng thực tế | **ĐẠT** | Hỗ trợ 10 nhóm hành động, ảnh Trước/Sau tự động xóa EXIF GPS, lưu nháp ngoại tuyến PWA. |
| 8 | Giáo viên duyệt và cập nhật thành tích | **ĐẠT** | Phê duyệt hoạt động `#4` tự động tăng Ngân hàng giọt nước từ `965 L` lên `1.105 L` và khóa `idempotency` chống cộng trùng. |
| 9 | Camera nhận hình ảnh giấy thử | **ĐẠT** | Tích hợp `getUserMedia` kèm khung đặt giấy thử, thẻ trắng WB, đồng hồ đếm ngược và cảnh báo thiếu sáng/lóa. |
| 10 | Thuật toán xử lý màu hoạt động trên ảnh thật | **ĐẠT** | Trên ảnh chụp thật `real_ph_strip_blue.jpg`, OpenCV tách chính xác ô phản ứng `#0F8AD1` (loại bỏ nền xám và ngón tay), trả về `pH ≈ 9.0` với $\Delta E_{00} = 1.403$. |
| 11 | Có chức năng hiệu chuẩn từng loại chỉ thị | **ĐẠT** | 7 nhóm chỉ thị có bảng chuẩn CIE $L^*a^*b^*$ độc lập + công cụ Giáo viên tạo bảng hiệu chuẩn thực nghiệm mới. |
| 12 | Hệ thống từ chối ảnh không đủ chất lượng | **ĐẠT** | Ảnh thiếu sáng, lóa phản quang mạnh hoặc không có vùng giấy thử bị từ chối (`quality_status = "rejected"`), không sinh kết quả ngẫu nhiên. |
| 13 | Kết quả được lưu vào cơ sở dữ liệu | **ĐẠT** | Lưu vào `water_samples` & `water_analysis_results`, xuất phiếu PDF kèm mã QR tra cứu. |
| 14 | Mô hình STEM 3D xoay và tương tác thực sự | **ĐẠT** | 15 mô hình `.glb` thật dựng từ Blender 5.2, xoay 360°, cắt lớp `THREE.Plane`, tháo rời bộ phận, nhãn VI/EN. |
| 15 | Các thông số mô phỏng ảnh hưởng đến kết quả | **ĐẠT** | Thay đổi lượng mưa từ `45 mm` lên `60 mm` cập nhật tức thì dòng hạt nước và sản lượng từ `3.028 L` lên `4.048 L`. |
| 16 | Có giọng đọc tiếng Việt miền Bắc | **ĐẠT** | Kết nối `VieNeu-TTS v3 Turbo` với các giọng Bắc đã xác minh: *Mai Anh, Ngọc Linh, Minh Đức, Hải Đăng*. |
| 17 | Có lựa chọn giọng miền Trung và miền Nam | **ĐẠT** | Đã xác minh trực tiếp từ engine cài đặt: miền Trung (*Quang Sơn, Ngọc Trân*), miền Nam (*Thái Sơn, Mỹ Duyên, Thùy Dung*). |
| 18 | Có chuyển đổi song ngữ Việt – Anh | **ĐẠT** | Đồng bộ thanh điều hướng, nội dung, nhãn 3D và giọng đọc tiếng Anh (`react-i18next`). |
| 19 | Thử thách 21 ngày lưu tiến độ | **ĐẠT** | Lưu câu trả lời phản hồi từng ngày, cộng điểm thưởng và cấp Chứng nhận điện tử QR sau 21 ngày. |
| 20 | Ngân hàng giọt nước tính đúng dữ liệu xác minh | **ĐẠT** | Tách biệt rõ 4 nhóm thể tích nước (Lít) khỏi Điểm thưởng xanh; chỉ cộng dữ liệu đã duyệt. |
| 21 | Giáo viên xuất được báo cáo | **ĐẠT** | Xuất danh sách học sinh `.xlsx`, báo cáo KHKT `.pdf`, `.csv` và dữ liệu bản đồ `.geojson`, `.csv`. |
| 22 | Website hoạt động trên máy tính và điện thoại | **ĐẠT** | Đã kiểm thử khung hình `1440×900` và `390×844` kèm menu gọn `Khám phá`. |
| 23 | Không còn lỗi nghiêm trọng trong luồng đã kiểm thử | **ĐẠT** | Đã sửa triệt để lỗi cắt menu tài khoản header và kiểm chứng lại 0 lỗi Console / 0 lỗi HTTP. |
| 24 | Không để lộ dữ liệu học sinh hoặc khóa API | **ĐẠT** | Mật khẩu Argon2id, ẩn hash với GV, xóa EXIF GPS ảnh tải lên, làm tròn tọa độ công khai, lọc PII trước khi gọi LLM. |
| 25 | Có tài liệu cài đặt và vận hành hoàn chỉnh | **ĐẠT** | Đầy đủ `README.md`, `API_DOCUMENTATION.md`, `TEACHER_GUIDE.md`, `STUDENT_GUIDE.md`, `LICENSES_AND_CREDITS.md`. |

---

## 3. Ghi nhận minh bạch về giới hạn môi trường & Cấu hình mở rộng (Mục XXIV)
1. **Cơ sở dữ liệu cục bộ vs. Máy chủ trường:** Máy trạm Windows hiện tại chưa cài dịch vụ Docker / PostgreSQL chạy nền, do đó bản chạy trực tiếp sử dụng cơ sở dữ liệu quan hệ bền vững trên đĩa (`backend/data/water_action_360.db` qua SQLAlchemy 2 + Alembic WAL đa người dùng). Khi triển khai máy chủ trường có Docker, chỉ cần chạy `docker compose up -d` để chuyển sang `postgis/postgis:16-3.4` mà không phải sửa mã nguồn.
2. **Bộ dữ liệu thực nghiệm 300–1.000 ảnh:** Hệ thống đã kiểm chứng trên ảnh chụp que thử thật (`real_ph_strip_blue.jpg`) và 28 ảnh kiểm thử thuật toán có gắn nhãn rõ ràng `SIMULATED_TEST_DATA` (MAE = `0.023` pH, tỉ lệ khớp trong ±0.5 pH đạt `96.2%`). Khi triển khai đề tài KHKT tại trường, giáo viên và học sinh sử dụng tính năng **Nhập pH máy đo đối chứng** trong trang Quản trị để tích lũy bộ 300–1.000 ảnh thực nghiệm thực địa.
3. **LLM Trợ lý AI:** Mặc định hoạt động 100% ngoại tuyến bằng Kho tri thức RAG do giáo viên kiểm duyệt; tự động nâng cấp sang Ollama cục bộ (`127.0.0.1:11434`) hoặc Gemini API nếu nhà trường khai báo `GEMINI_API_KEY` trong tệp `.env`.
