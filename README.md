# CYBERTECH Warranty — Giải pháp Quản lý Bảo hành & Sửa chữa PC theo Số Serial

> **Chuyển đổi quy trình hậu mãi thủ công sang hệ thống số hóa khép kín trên Odoo 19 Community — Chống thất thoát linh kiện, minh bạch tiến độ sửa chữa và tự động hóa doanh thu gia hạn bảo hành.**

---

## 1. Vì sao Doanh nghiệp cần giải pháp này?

Tại các doanh nghiệp kinh doanh, lắp ráp PC theo cấu hình (**CYBERTECH**), khâu bán hàng và lắp ráp thường đã có phần mềm quản lý, nhưng **khâu bảo hành – hậu mãi** lại thường bị bỏ ngỏ trên sổ giấy hoặc Excel rời rạc, gây ra 5 thiệt hại trực tiếp:

| Vấn đề doanh nghiệp hay gặp | Giải pháp của `cybertech_warranty` |
|---|---|
| **1. Nhầm lẫn hạn bảo hành** — Nhân viên phải lục tìm hóa đơn cũ, dễ nhận nhầm máy hết hạn hoặc từ chối nhầm máy còn hạn. | **Tự động kích hoạt bảo hành** ngay khi xuất kho giao máy; gõ Số Serial là ra ngay ngày mua, ngày hết hạn và số ngày còn lại. |
| **2. Thất thoát linh kiện bảo hành** — Kỹ thuật viên lấy linh kiện thay cho khách nhưng không trừ kho, cuối kỳ lệch tồn kho. | Nút **"Xuất kho linh kiện"** ngay trên phiếu bảo hành tự động tạo phiếu xuất kho trừ tồn thật theo đúng Serial linh kiện mới. |
| **3. Bỏ sót doanh thu sửa chữa & gia hạn** — Máy hết hạn không chuyển sang thu phí; khách sắp hết hạn không được chăm sóc để bán gói gia hạn. | Tự động tạo **Báo giá sửa chữa** cho máy hết hạn; hệ thống tự gửi **Email nhắc gia hạn ở 3 mốc (30 – 15 – 7 ngày)** kèm link thanh toán trực tuyến. |
| **4. Không kiểm soát "máy bệnh" & tiến độ** — Máy sửa đi sửa lại nhiều lần không ai biết; khách gọi điện hỏi tiến độ liên tục. | Tự động bật **Cảnh báo lỗi lặp lại ($\ge 2$ lần)**, **Cảnh báo quá hạn SLA (>3 ngày)** và trang web công khai cho khách tự tra cứu bằng Serial/SĐT. |
| **5. Rủi ro phân quyền nội bộ** — Nhân viên nào cũng có thể sửa hạn bảo hành hoặc xóa phiếu. | Tách biệt rõ 2 vai trò: **Lễ tân / Bán hàng** (tiếp nhận, tra cứu, báo giá) và **Kỹ thuật viên** (kiểm tra, xuất kho, hoàn tất). |

---

## 2. Toàn cảnh Quy trình Vận hành Khép kín

```mermaid
flowchart LR
    A[Bán hàng & Xuất kho\ngắn Số Serial] -->|Tự động kích hoạt| B[Hồ sơ Bảo hành\nTheo dõi ngày còn lại]
    B -->|Khi máy gặp lỗi| C[Tiếp nhận Phiếu BH\nAuto-fill từ Serial]
    C --> D{Kiểm tra\n& Xử lý}
    D -->|Còn hạn| E[Thay linh kiện\nXuất kho trừ tồn thật]
    D -->|Hết hạn| F[Tạo Báo giá sửa chữa\nXuất hóa đơn thu tiền]
    B -->|Cron 30 - 15 - 7 ngày| G[Gửi Email nhắc gia hạn\n+ Link bảng giá online]
    G -->|Khách chọn gói & Thanh toán| H[Tự động cộng +12/+24 tháng\n& Gửi Email Bill mới]
```

---

## 3. Các tính năng nổi bật cho Quản lý & Khách hàng

### Dành cho Bộ phận Tiếp nhận & Bán hàng
- **Tiếp nhận siêu tốc 1 chạm**: Chỉ cần chọn **Số Serial**, hệ thống tự động điền Tên khách hàng, Tên sản phẩm, Đơn hàng gốc, Ngày mua và hiển thị nhãn màu (*Còn bảo hành* / *Sắp hết hạn* / *Hết bảo hành*).
- **Tra cứu lịch sử ngay tại hồ sơ Khách hàng & Serial**: Mở tên khách hàng hoặc mã Serial là thấy toàn bộ lịch sử mua hàng, các lần gia hạn và mọi phiếu sửa chữa từ trước đến nay.
- **Tạo báo giá gia hạn & sửa chữa**: Tạo trực tiếp đơn hàng thu phí từ Hồ sơ bảo hành hoặc Phiếu sửa chữa mà không cần nhập lại thông tin.

### Dành cho Xưởng Kỹ thuật & Quản lý
- **Bảng điều phối Kanban 4 bước**: Kéo – thả trực quan từ *Mới tiếp nhận → Đang kiểm tra → Hoàn thành / Từ chối*.
- **Cảnh báo thông minh ngay trên đầu phiếu**:
  - 🟡 **Quá hạn SLA (>3 ngày)**: Tự động báo động các máy bị tồn đọng quá 3 ngày chưa trả khách.
  - 🔴 **Lỗi lặp lại ($\ge 2$ lần)**: Cảnh báo ngay khi một chiếc máy quay lại bảo hành từ lần thứ 2 để kỹ thuật kiểm tra nguyên nhân gốc.
- **Kiểm soát tồn kho linh kiện chặt chẽ**: Ghi nhận linh kiện thay thế (kèm Serial linh kiện mới) và xuất kho trừ tồn thực tế.
- **Báo cáo thống kê (Biểu đồ Graph & Bảng Pivot)**: Thống kê tỷ lệ lỗi theo nhóm phần cứng (*Nguồn, Mainboard, Màn hình, VGA, RAM/SSD*) và thời gian xử lý trung bình.

### Dành cho Khách hàng (Trải nghiệm Không Giấy Tờ)
- **Cổng tra cứu trực tuyến (`/warranty/check`)**: Khách hàng chỉ cần nhập **Số Serial, Số điện thoại, Email hoặc Mã phiếu** trên điện thoại để xem ngay máy còn bảo hành bao nhiêu ngày và kỹ thuật đang sửa đến bước nào.
- **Email cập nhật tiến độ tự động**: Mỗi khi tiếp nhận máy hoặc sửa xong, khách tự động nhận email thông báo kèm kết quả kỹ thuật.
- **Gia hạn bảo hành trực tuyến 3 bước**:
  1. Nhận email nhắc khi bảo hành còn **30 ngày / 15 ngày / 7 ngày**.
  2. Bấm nút **"Xem bảng giá & Gia hạn bảo hành ngay"** trong email → chọn gói **+1 năm (450.000 VNĐ)** hoặc **+2 năm (800.000 VNĐ)**.
  3. Xác nhận thanh toán → hệ thống tự xuất hóa đơn, cộng thêm thời hạn bảo hành và gửi ngay **Email Bill xác nhận kèm số ngày bảo hành còn lại mới**.

---

## 4. Kiến trúc kỹ thuật (Tóm tắt cho đội IT)

- **Nền tảng**: Odoo 19.0 Community Edition + PostgreSQL 15 (Docker).
- **Mở rộng không sửa lõi**: Kế thừa các phân hệ chuẩn `mail`, `product`, `stock`, `sale`, `sale_stock`, `account`.
- **Các Model chính**:
  - `cybertech.warranty`: Phiếu bảo hành, tính SLA, đếm lặp lại, xuất kho & báo giá.
  - `cybertech.warranty.coverage`: Hồ sơ theo dõi thời hạn từng Serial (`unique(lot_id, company_id)`).
  - `cybertech.warranty.line`: Chi tiết linh kiện thay thế.
  - `cybertech.warranty.fault`: Danh mục lỗi phần cứng.
  - `cybertech.warranty.extension`: Lịch sử các gói gia hạn đã thanh toán.
- **Bảo mật Web Portal**: Các liên kết gia hạn từ email được ký xác thực bằng **HMAC-SHA256 Token** theo từng hồ sơ Serial; dữ liệu HTML đầu ra được escape chống XSS.

---

## 5. Video Demo Vận hành Hệ thống (03 Kịch bản)

- Xem toàn bộ video demo Kịch bản 1, Kịch bản 2 và Demo Module `cybertech_warranty` tại: [Thư mục Video Demo ERP — Nhóm 1](https://drive.google.com/drive/folders/11Rmq8JXnFv3tZ8XgFQANi2kJWbQQw4D6?usp=sharing)

---

## 6. Cài đặt & Trải nghiệm nhanh bằng Docker

1. Đưa thư mục `cybertech_warranty` vào đường dẫn `addons/` của Odoo 19.
2. Khởi chạy hệ thống bằng Docker Compose:
   ```bash
   docker compose up -d
   ```
3. Truy cập `http://localhost:8069` → bật Developer Mode → **Apps → Update Apps List** → tìm **"Quản lý Bảo hành & Sửa chữa PC theo Serial"** → bấm **Install**.
4. Vào menu **Bảo hành PC** để trải nghiệm dữ liệu mẫu có sẵn, hoặc mở `http://localhost:8069/warranty/check` để thử tra cứu với các mã Serial mẫu (`CT-PC-2026-0018`, `CT-PC-2026-0042`, `CT-DEMO-15D`).

---

## 7. Nhóm tác giả thực hiện

- **Đơn vị**: Trường Đại học Văn Lang — Khoa Công nghệ Thông tin
- **Học phần**: Hoạch định Nguồn lực Doanh nghiệp (`261_71ISDT40403_01`) — **GVHD**: ThS. Huỳnh Thanh Tuấn
- **Nhóm 1 — CYBERTECH**:
  - **Huỳnh Trúc Nghi** (`2474801040006`) — Nhóm trưởng
  - **Nguyễn Lê Hoàng** (`2474802010121`) — Thành viên
  - **Phạm Nguyễn Văn Nghĩa** (`2474801040007`) — Thành viên
