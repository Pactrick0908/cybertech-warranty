# Tài liệu Đặc tả Chi tiết Module `cybertech_warranty` (Odoo 19 Community)

> **Mục đích tài liệu**: Tài liệu này mô tả đầy đủ, chi tiết 100% kiến trúc kỹ thuật, mô hình dữ liệu, luồng nghiệp vụ, giao diện, Web Portal, Email tự động, Cron Job và phân quyền của module **`cybertech_warranty`** để bất kỳ thành viên hoặc trợ lý AI nào đọc vào đều có thể hiểu trọn vẹn hệ thống mà không cần mở từng file mã nguồn.

---

## 1. Thông tin tổng quan & Hạ tầng

- **Tên hiển thị**: Quản lý Bảo hành & Sửa chữa PC theo Serial
- **Tên kỹ thuật (Module name)**: `cybertech_warranty`
- **Phiên bản**: `19.0.1.1.0`
- **Tác giả / Giấy phép**: CYBERTECH / `LGPL-3`
- **Nền tảng**: Odoo 19.0 Community Edition (chạy Docker `odoo:19.0` + `postgres:15`, port `8069`)
- **Phân hệ phụ thuộc (`depends`)**: `mail`, `product`, `stock`, `sale`, `sale_stock`, `account`
- **Ứng dụng (`application`)**: `True` (hiển thị thành App riêng tên **Bảo hành PC**)

---

## 2. Cấu trúc thư mục module

```text
addons/cybertech_warranty/
├── __init__.py                             # Import controllers và models
├── __manifest__.py                         # Khai báo metadata, depends, danh sách data/views
├── controllers/
│   ├── __init__.py                         # Import main.py
│   └── main.py                             # Web Portal công khai (/warranty/check, /warranty/extend/...)
├── data/
│   ├── sequence.xml                        # Sequence sinh mã phiếu bảo hành: BH%(year)s/0001
│   ├── fault_data.xml                      # 05 loại lỗi phần cứng mặc định (PSU, MB, LCD, VGA, RAM)
│   ├── warranty_extension_products.xml     # 02 sản phẩm dịch vụ gia hạn (+1 năm, +2 năm)
│   ├── mail_template_data.xml              # 03 mẫu Email (Nhắc hết hạn, Tiến độ phiếu, Bill gia hạn)
│   ├── cron.xml                            # Cron job chạy 1 ngày/lần nhắc sắp hết hạn
│   ├── demo_data.xml                       # Dữ liệu mẫu khách hàng, sản phẩm, serial, phiếu bảo hành
│   └── coverage_demo.xml                   # Dữ liệu mẫu hồ sơ bảo hành theo Serial
├── models/
│   ├── __init__.py
│   ├── warranty.py                         # Model chính: Phiếu bảo hành PC (cybertech.warranty)
│   ├── warranty_coverage.py                # Model: Hồ sơ bảo hành theo Serial (cybertech.warranty.coverage)
│   ├── warranty_extension.py               # Model: Lịch sử gia hạn đã thanh toán (cybertech.warranty.extension)
│   ├── warranty_fault.py                   # Model: Danh mục loại lỗi phần cứng (cybertech.warranty.fault)
│   ├── warranty_line.py                    # Model: Linh kiện thay thế trên phiếu (cybertech.warranty.line)
│   ├── product_template.py                 # Kế thừa product.template (số tháng BH, cấu hình gia hạn)
│   ├── product_product.py                  # Kế thừa product.product (related sang product.template)
│   ├── stock_lot.py                        # Kế thừa stock.lot (xem hồ sơ & lịch sử BH từ Serial)
│   ├── stock_picking.py                    # Kế thừa stock.picking (tự tạo hồ sơ BH khi xuất kho)
│   ├── sale_order.py                       # Kế thừa sale.order & sale.order.line (gắn Serial gia hạn)
│   ├── account_move.py                     # Kế thừa account.move (tự cộng hạn & gửi Bill khi Paid)
│   └── res_partner.py                      # Kế thừa res.partner (xem lịch sử BH từ Khách hàng)
├── security/
│   ├── security.xml                        # 02 nhóm quyền: Nhân viên bán hàng & Kỹ thuật viên
│   └── ir.model.access.csv                 # Phân quyền CRUD trên 05 model mới
└── views/
    ├── warranty_views.xml                  # List, Form, Kanban, Search, Graph, Pivot phiếu bảo hành
    ├── coverage_views.xml                  # List, Form, Search hồ sơ bảo hành theo Serial
    ├── fault_views.xml                     # List chỉnh sửa inline danh mục loại lỗi
    ├── product_views.xml                   # Bổ sung thông tin bảo hành trên Form Sản phẩm
    ├── partner_views.xml                   # Smart Button "Bảo hành" trên Form Khách hàng
    ├── lot_views.xml                       # Smart Button "Hạn BH" & "Bảo hành" trên Form Serial
    ├── sale_order_views.xml                # Chọn Serial máy gia hạn trên dòng Đơn bán hàng
    └── menus.xml                           # Cây menu ứng dụng Bảo hành PC
```

---

## 3. Các luồng nghiệp vụ End-to-End

### Luồng 1: Tự động kích hoạt Hồ sơ bảo hành khi bán & xuất kho
1. Nhân viên bán hàng xác nhận Đơn bán hàng (`sale.order`) và xuất kho giao máy (`stock.picking` loại `outgoing`) có gắn số Serial (`stock.lot`).
2. Khi phiếu xuất kho hoàn tất (`_action_done()` trong `stock_picking.py`), hệ thống tự động gọi `cybertech.warranty.coverage.ensure_from_sale_order(lot, sale_order)`.
3. Hệ thống tạo mới (hoặc cập nhật nếu chưa gắn SO) **01 Hồ sơ bảo hành** cho cặp `(lot_id, company_id)` với:
   - `warranty_start_date` = ngày đặt hàng (`date_order`) của `sale.order`.
   - `base_warranty_months` = `product.warranty_months` (mặc định 12 tháng).
   - Tự tính `warranty_end`, `days_remaining`, `warranty_alert`.

### Luồng 2: Tiếp nhận & Xử lý Phiếu bảo hành (`cybertech.warranty`)
1. **Tiếp nhận (`new`)**:
   - Tạo phiếu bảo hành, mã phiếu tự sinh theo sequence `cybertech.warranty` (VD: `BH2026/0001`).
   - Khi chọn `lot_id` (`_onchange_lot_id()`), hệ thống tự tìm `stock.move.line` xuất kho (`outgoing`, `done`) gần nhất của Serial đó để điền sẵn `product_id`, `partner_id`, `sale_order_id`, `sale_date` và liên kết `coverage_id`.
   - Ngay khi tạo phiếu (`create()`), nếu khách hàng có email, hệ thống tự tạo email thông báo tiến độ.
2. **Kiểm tra & Sửa chữa (`checking` → `done` / `rejected`)**:
   - Kỹ thuật viên bấm **Bắt đầu kiểm tra** (`action_checking`), chọn loại lỗi (`fault_id`), nhập mô tả (`fault_note`) và linh kiện thay thế (`line_ids`).
   - Có thể bấm **Xuất kho linh kiện** (`action_create_part_picking`) để tạo phiếu xuất kho `stock.picking` trừ tồn kho thật cho các linh kiện đã thay (kèm Serial linh kiện).
   - Nếu máy hết hạn hoặc ngoài phạm vi bảo hành, có thể bấm **Tạo báo giá sửa chữa** (`action_create_repair_quotation`) để đẩy linh kiện sang `sale.order` thu phí.
   - Khi bấm **Hoàn thành** (`action_done`) hoặc **Từ chối** (`action_reject`), hệ thống chốt `done_date`, tính `processing_days` và tự gửi email cập nhật trạng thái kèm kết quả xử lý (`result_note`) và link tra cứu online.
3. **Cảnh báo quản trị thông minh**:
   - **Cảnh báo lỗi lặp lại**: Nếu `lot_id` đã có $\ge 2$ phiếu bảo hành trong cùng công ty (`is_repeat_fault = True`), Form hiển thị banner đỏ cảnh báo.
   - **Cảnh báo SLA quá hạn**: Nếu phiếu đang ở `new` hoặc `checking` quá **3 ngày** kể từ `reception_date` (`is_sla_overdue = True`), Form hiển thị banner vàng cảnh báo.

### Luồng 3: Nhắc sắp hết hạn tự động theo 3 mốc (30 – 15 – 7 ngày)
1. Cron job (`ir_cron_warranty_expiry_notice`, chạy 1 ngày/lần) gọi `_cron_warranty_expiry_notice()`.
2. Quét tất cả Hồ sơ bảo hành có `warranty_end` nằm trong khoảng `[today, today + 30 ngày]`, tính chính xác `days = (warranty_end - today).days`.
3. Xử lý đúng **1 lần cho mỗi mốc** theo thứ tự ưu tiên:
   - `days <= 7` và chưa `notice_7d_sent`: gửi mốc **7 ngày** (đồng thời đánh dấu đã qua mốc 15, 30 ngày).
   - `days <= 15` và chưa `notice_15d_sent`: gửi mốc **15 ngày** (đồng thời đánh dấu đã qua mốc 30 ngày).
   - `days <= 30` và chưa `notice_30d_sent`: gửi mốc **30 ngày**.
4. Với mỗi hồ sơ tới mốc:
   - Gửi email qua template `email_template_warranty_expiry` (trong email có nút **"Xem bảng giá & Gia hạn bảo hành ngay"**).
   - Ghi log vào Chatter và tạo Activity nhắc nhân viên bán hàng ở đợt đầu tiên (`expiry_notice_sent`).

### Luồng 4: Gia hạn bảo hành trực tuyến (Email → Bảng giá → Thanh toán → Gửi Bill)
1. Khách hàng bấm nút trong Email nhắc hạn (hoặc bấm **"Gia hạn bảo hành ngay"** trên trang tra cứu `/warranty/check`) để mở `/warranty/extend/<coverage_id>?token=<hmac_token>`.
2. Hệ thống xác thực chữ ký `HMAC-SHA256`, hiển thị **Bảng giá các gói gia hạn** lấy động từ `product.product` có `is_warranty_extension = True` (mặc định: *+1 năm — 450.000 VNĐ*, *+2 năm — 800.000 VNĐ*) và hạn bảo hành mới dự kiến.
3. Khách chọn gói → sang trang Checkout (`/warranty/extend/<id>/checkout`) → bấm **Xác nhận Thanh toán ngay** (`POST /warranty/extend/<id>/pay`):
   - Tự tạo & xác nhận `sale.order` gắn `warranty_coverage_id` và `warranty_lot_id`.
   - Tự tạo & vào sổ hóa đơn `account.move`, sau đó thanh toán qua `account.payment.register`.
4. Khi `account.move` chuyển `payment_state` sang `'paid'` hoặc `'in_payment'` (hook trong `_compute_payment_state()` của `account_move.py`), hệ thống tự động:
   - Tạo bản ghi `cybertech.warranty.extension` (`state = 'done'`).
   - Cộng dồn tháng gia hạn vào `coverage.warranty_end` và `days_remaining`.
   - Reset lại toàn bộ cờ nhắc hết hạn (`expiry_notice_sent`, `notice_30d_sent`, `notice_15d_sent`, `notice_7d_sent`) nếu hạn mới vượt quá 30 ngày.
   - Gửi ngay (`force_send=True`) email **Hóa đơn (Bill)** (`email_template_warranty_extension_bill`) kèm ngày hết hạn mới và số ngày bảo hành còn lại.

### Luồng 5: Cổng tra cứu không cần giấy (`/warranty/check`)
- Khách hàng truy cập `http://<host>:8069/warranty/check` (không cần đăng nhập, không cần cài module `website`).
- Nhập **Số Serial, Mã phiếu, Số điện thoại hoặc Email** để xem ngay:
  - Hồ sơ thời hạn bảo hành (Ngày vào BH, Hạn BH, Số ngày còn lại, Badge tình trạng, Nút gia hạn).
  - Tiến độ tất cả phiếu bảo hành / sửa chữa liên quan và kết quả xử lý kỹ thuật.

---

## 4. Chi tiết Mô hình dữ liệu (Models)

### 4.1. `cybertech.warranty` — Phiếu bảo hành PC (`models/warranty.py`)
- Kế thừa: `mail.thread`, `mail.activity.mixin` | `_order = 'id desc'`
- Hằng số: `SLA_MAX_DAYS = 3`, `REPEAT_FAULT_THRESHOLD = 2`

| Field | Kiểu | Mô tả & Logic |
|---|---|---|
| `name` | `Char` | Mã phiếu, mặc định `'Mới'`, tự sinh `cybertech.warranty` trong `create()` |
| `partner_id` | `Many2one('res.partner')` | Khách hàng (bắt buộc, `tracking=True`) |
| `product_id` | `Many2one('product.product')` | Sản phẩm PC/linh kiện (bắt buộc, `tracking=True`) |
| `lot_id` | `Many2one('stock.lot')` | Số Serial, lọc `domain="[('product_id', '=', product_id)]"` |
| `coverage_id` | `Many2one('cybertech.warranty.coverage')` | Tự liên kết theo `(lot_id, company_id)` (`compute`, `store=True`, `readonly=False`) |
| `sale_order_id` | `Many2one('sale.order')` | Đơn bán hàng gốc |
| `sale_date` | `Date` | Ngày mua hàng trên SO gốc |
| `warranty_months` | `Integer` | `related='product_id.warranty_months'` |
| `warranty_end` | `Date` | Computed từ `coverage_id.warranty_end` (hoặc `sale_date + warranty_months`), `store=True` |
| `days_remaining` | `Integer` | Số ngày bảo hành còn lại (`store=True`) |
| `warranty_state` | `Selection` | `unknown`, `valid`, `expiring_soon` ($\le 30$ ngày), `expired` (`store=True`) |
| `fault_id` | `Many2one('cybertech.warranty.fault')` | Loại lỗi phần cứng |
| `fault_note` | `Text` | Mô tả lỗi |
| `user_id` | `Many2one('res.users')` | Kỹ thuật viên phụ trách |
| `reception_date` | `Date` | Ngày tiếp nhận (bắt buộc, mặc định hôm nay) |
| `done_date` | `Date` | Ngày hoàn thành/từ chối (`readonly=True`) |
| `processing_days` | `Integer` | Số ngày xử lý từ `reception_date` đến `done_date` hoặc hôm nay (`store=True`) |
| `is_sla_overdue` | `Boolean` | `True` nếu `state in ('new', 'checking')` và `processing_days > 3` (`store=True`) |
| `serial_repair_count` | `Integer` | Tổng số phiếu bảo hành của cùng `lot_id` (computed, non-stored) |
| `is_repeat_fault` | `Boolean` | `True` nếu `serial_repair_count >= 2` (computed, non-stored) |
| `state` | `Selection` | `new`, `checking`, `done`, `rejected` (`group_expand='_expand_states'`) |
| `result_note` | `Text` | Kết quả xử lý kỹ thuật |
| `line_ids` | `One2many('cybertech.warranty.line')` | Danh sách linh kiện thay thế |
| `picking_id` | `Many2one('stock.picking')` | Phiếu xuất kho linh kiện thay thế đã tạo |
| `repair_sale_order_id` | `Many2one('sale.order')` | Báo giá sửa chữa ngoài hạn đã tạo |
| `company_id` | `Many2one('res.company')` | Công ty (bắt buộc) |

### 4.2. `cybertech.warranty.coverage` — Hồ sơ bảo hành theo Serial (`models/warranty_coverage.py`)
- Kế thừa: `mail.thread`, `mail.activity.mixin` | `_rec_name = 'lot_id'` | `_order = 'warranty_end asc, id desc'`
- Ràng buộc SQL: `unique(lot_id, company_id)`

| Field | Kiểu | Mô tả & Logic |
|---|---|---|
| `lot_id` | `Many2one('stock.lot')` | Số Serial (bắt buộc, `ondelete='restrict'`, `index=True`) |
| `partner_id` | `Many2one('res.partner')` | Khách hàng sở hữu |
| `product_id` | `Many2one('product.product')` | Sản phẩm (bắt buộc) |
| `sale_order_id` | `Many2one('sale.order')` | Đơn bán hàng gốc |
| `warranty_start_date` | `Date` | Ngày vào bảo hành (bắt buộc) |
| `base_warranty_months` | `Integer` | Số tháng bảo hành chuẩn (mặc định `12`) |
| `extension_months_total` | `Integer` | Tổng `extension_months` của các dòng `extension_ids` có `state == 'done'` (`store=True`) |
| `warranty_end` | `Date` | `warranty_start_date + relativedelta(months=base + extension)` (`store=True`) |
| `days_remaining` | `Integer` | Số ngày còn lại (`store=True`) |
| `warranty_alert` | `Selection` | `unknown`, `valid`, `expiring_soon` ($\le 30$ ngày), `expired` (`store=True`) |
| `expiry_notice_sent` | `Boolean` | Đã tạo Activity nhắc gia hạn |
| `notice_30d_sent` | `Boolean` | Đã gửi email nhắc mốc $\le 30$ ngày |
| `notice_15d_sent` | `Boolean` | Đã gửi email nhắc mốc $\le 15$ ngày |
| `notice_7d_sent` | `Boolean` | Đã gửi email nhắc mốc $\le 7$ ngày |
| `extension_ids` | `One2many('cybertech.warranty.extension')` | Lịch sử các lần gia hạn |
| `warranty_ids` | `One2many('cybertech.warranty')` | Danh sách phiếu bảo hành của Serial |
| `company_id` | `Many2one('res.company')` | Công ty |

- **Các method chính**: `ensure_from_sale_order(lot, sale_order)`, `action_create_extension_quotation()`, `_cron_warranty_expiry_notice()`, `_reset_expiry_notice_if_needed()`, `_get_portal_token()`, `get_extend_portal_url()`.

### 4.3. Các Model phụ trợ
- **`cybertech.warranty.line`** (`models/warranty_line.py`): `warranty_id` (`cascade`), `product_id`, `quantity` (default `1.0`), `lot_id` (Serial linh kiện), `note`.
- **`cybertech.warranty.fault`** (`models/warranty_fault.py`): `name`, `code`, `active` (default `True`).
- **`cybertech.warranty.extension`** (`models/warranty_extension.py`): `coverage_id` (`cascade`), `lot_id` (related, `store=True`), `sale_order_id`, `sale_line_id`, `invoice_id`, `product_id`, `extension_months`, `payment_date`, `state` (`done`, `cancelled`), `note`.

### 4.4. Các Model gốc được kế thừa (`_inherit`)
| Model gốc | File | Mở rộng |
|---|---|---|
| `product.template` | `product_template.py` | Thêm `warranty_months` (default `12`), `is_warranty_extension`, `warranty_extension_months` |
| `product.product` | `product_product.py` | Related 3 trường trên từ `product_tmpl_id` |
| `stock.lot` | `stock_lot.py` | Thêm `warranty_ids`, `warranty_count`, `coverage_id`, `coverage_count`, `action_view_warranties()`, `action_view_coverage()` |
| `res.partner` | `res_partner.py` | Thêm `warranty_ids`, `warranty_count`, `action_view_warranties()` |
| `stock.picking` | `stock_picking.py` | Override `_action_done()` để tự gọi `Coverage.ensure_from_sale_order()` cho phiếu `outgoing` có `sale_id` |
| `sale.order` / `sale.order.line` | `sale_order.py` | Thêm `warranty_coverage_id`, `warranty_lot_id`, `is_warranty_extension_line`, `_cybertech_get_warranty_lot()` |
| `account.move` | `account_move.py` | Override `_compute_payment_state()` → gọi `_cybertech_apply_warranty_on_paid()` khi `move_type == 'out_invoice'` và `payment_state in ('paid', 'in_payment')` |

---

## 5. Web Portal công khai (`controllers/main.py`)

Tất cả route đều `type='http'`, `auth='public'`, `website=False`, `csrf=False`, sử dụng `markupsafe.escape` chống XSS:

| Route | Method | Chức năng |
|---|---|---|
| `/warranty/check` | `GET` | Tra cứu theo `query` hoặc `serial` (tìm `lot_id.name`, `partner_id.phone`, `partner_id.email`, `warranty.name`). Hiển thị hạn BH + nút gia hạn + tiến độ các phiếu. |
| `/warranty/extend/<int:coverage_id>` | `GET` | Xác thực `token` HMAC-SHA256 (`_get_portal_token()`). Hiển thị bảng giá động các gói `is_warranty_extension = True`. |
| `/warranty/extend/<int:coverage_id>/checkout` | `GET` | Hiển thị tóm tắt đơn hàng, tổng tiền và hạn mới dự kiến cho gói `product_id` đã chọn. |
| `/warranty/extend/<int:coverage_id>/pay` | `POST` | Tự động tạo & confirm `sale.order` → tạo & post `account.move` → thanh toán qua `account.payment.register` → cộng tháng BH & gửi email Bill → hiển thị trang Thành công. |

---

## 6. Giao diện (Views) & Menu

- **Menu gốc `Bảo hành PC`** (`sequence=46`, nhóm `group_warranty_user`):
  1. `Phiếu bảo hành` (`sequence=10`): `view_mode = kanban,list,form,graph,pivot`, mặc định gom nhóm `state`.
  2. `Hồ sơ bảo hành (Serial)` (`sequence=15`): `view_mode = list,form`.
  3. `Loại lỗi` (`sequence=20`, nhóm `group_warranty_technician`): `view_mode = list,form` (editable bottom).
- **Tính năng UI nổi bật**:
  - `warranty_views.xml`: Header có 6 nút hành động (*Bắt đầu kiểm tra*, *Hoàn thành*, *Từ chối*, *Đưa về tiếp nhận*, *Xuất kho linh kiện*, *Tạo báo giá sửa chữa*); Smart Button xem Phiếu xuất linh kiện & Báo giá sửa; Banner cảnh báo **Lỗi lặp lại** & **Quá hạn SLA**; Ribbon trạng thái hạn bảo hành; `<graph>` (Bar chart theo `fault_id` & `state`) và `<pivot>` (thời gian xử lý theo `fault_id` & `state`).
  - `partner_views.xml` & `lot_views.xml`: Gắn Smart Button xem nhanh **Bảo hành** & **Hạn BH**.

---

## 7. Phân quyền (`security/`)

### Nhóm quyền (`security.xml`)
- **`group_warranty_user` (Nhân viên bán hàng)**: Kế thừa `base.group_user`. Tạo/sửa/xem phiếu bảo hành, linh kiện thay thế, hồ sơ bảo hành; chỉ đọc loại lỗi & lịch sử gia hạn; bấm được nút tạo báo giá.
- **`group_warranty_technician` (Kỹ thuật viên)**: Kế thừa `group_warranty_user`. Toàn quyền CRUD trên tất cả 5 model; chuyển trạng thái phiếu, xuất kho linh kiện, cấu hình loại lỗi.

### Ma trận quyền CRUD (`ir.model.access.csv`)

| Model | Nhân viên bán hàng | Kỹ thuật viên |
|---|---|---|
| `cybertech.warranty` | Read, Write, Create | Full (CRUD) |
| `cybertech.warranty.line` | Read, Write, Create | Full (CRUD) |
| `cybertech.warranty.coverage` | Read, Write, Create | Full (CRUD) |
| `cybertech.warranty.fault` | Read only | Full (CRUD) |
| `cybertech.warranty.extension` | Read only | Full (CRUD) |

---

## 8. Dữ liệu mặc định & Demo (`data/`)

- **Sequence**: `cybertech.warranty` → `BH%(year)s/` + 4 chữ số (`BH2026/0001`).
- **5 Loại lỗi mặc định** (`fault_data.xml`): `PSU` (Lỗi nguồn), `MB` (Lỗi mainboard), `LCD` (Lỗi màn hình), `VGA` (Lỗi VGA), `RAM` (Lỗi RAM/SSD).
- **2 Gói dịch vụ gia hạn** (`warranty_extension_products.xml`):
  - `Gia hạn bảo hành PC +1 năm` (`list_price = 450,000`, `warranty_extension_months = 12`).
  - `Gia hạn bảo hành PC +2 năm` (`list_price = 800,000`, `warranty_extension_months = 24`).
- **3 Email Templates** (`mail_template_data.xml`):
  1. `email_template_warranty_expiry`: Nhắc hết hạn kèm nút **"Xem bảng giá & Gia hạn bảo hành ngay"**.
  2. `email_template_warranty_status`: Cập nhật trạng thái phiếu bảo hành kèm link `/warranty/check`.
  3. `email_template_warranty_extension_bill`: Hóa đơn (Bill) xác nhận gia hạn thành công kèm ngày hết hạn mới & số ngày còn lại.
- **Dữ liệu mẫu** (`demo_data.xml`, `coverage_demo.xml`): Các khách hàng (`Công ty TNHH ABC`, `Nguyễn Văn An`), sản phẩm PC/linh kiện có tracking `serial`, và 3 hồ sơ/phiếu mẫu (`BH2026/0018`, `BH2026/0003`, `BH2026/0042`).
