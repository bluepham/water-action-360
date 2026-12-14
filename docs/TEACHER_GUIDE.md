# HƯỚNG DẪN SỬ DỤNG DÀNH CHO GIÁO VIÊN – WATER ACTION 360

## 1. Đăng nhập Quản trị
- Tại môi trường trình diễn (Demo), đăng nhập với tài khoản: **`admin`** / mật khẩu: **`123456`**.
- Sau khi đăng nhập, thanh điều hướng sẽ xuất hiện mục **Quản trị GV** (`/admin`) và Khu vực F trên Trang chủ chuyển thành bảng tác vụ kiểm duyệt nhanh.

## 2. Quản lý tài khoản Học sinh
- Học sinh tự tạo tài khoản không cần email sẽ **tự động xuất hiện ngay** trong tab **Học sinh**.
- Để bảo vệ quyền riêng tư, giáo viên không xem mật khẩu gốc của học sinh mà sử dụng nút **Đặt lại MK** khi học sinh quên mật khẩu, hoặc **Khóa/Mở** tài khoản khi cần.
- Bấm **Xuất Excel (.xlsx)** để tải bảng tổng hợp điểm xanh, lượng nước tiết kiệm xác minh và tiến độ 21 ngày của cả lớp.

## 3. Kiểm duyệt Minh chứng & Chống cộng trùng
- Mở tab **Kiểm duyệt** để xem ảnh Trước/Sau, phương pháp đo và lượng nước khai báo của học sinh.
- Nếu cần hiệu chỉnh lại số lít nước cho sát thực tế, nhập số lít điều chỉnh kèm **Lý do điều chỉnh** rồi bấm **Phê duyệt**.
- Hệ thống tự động khóa giao dịch (`idempotency`) nên không bao giờ xảy ra lỗi cộng trùng điểm hoặc thể tích nước.

## 4. Hiệu chuẩn Bảng màu Chỉ thị & Nhập số đo đối chứng KHKT
- Tại **Phòng thí nghiệm AI**, giáo viên có thể bấm **Hiệu chuẩn bảng màu mới** để tạo bộ mẫu màu thực nghiệm cho loại giấy thử thực tế tại phòng thí nghiệm trường (bao gồm cả giấy chỉ thị tự chế nền vàng).
- Tại tab **Phòng Lab AI** trong trang Quản trị, giáo viên nhập chỉ số từ **bút đo pH điện tử đối chứng** vào từng mẫu của học sinh để hệ thống tự động tính toán sai số tuyệt đối trung bình (**MAE**) phục vụ báo cáo dự thi KHKT.
