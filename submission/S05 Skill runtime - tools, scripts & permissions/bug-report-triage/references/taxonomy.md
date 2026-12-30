# Taxonomy phân loại bug

## Severity: theo tác động, không theo giọng điệu

Xét từ trên xuống, gặp mức đầu tiên đúng thì dừng.

| Mức | Khi nào | Ví dụ |
|---|---|---|
| **S1 Critical** | Mất hoặc hỏng dữ liệu, lỗ hổng bảo mật, lộ dữ liệu người dùng, thanh toán bị trừ sai, hoặc chức năng cốt lõi chết với mọi người dùng và không có cách vòng | Trừ tiền 2 lần; đăng nhập được vào tài khoản người khác; app crash ngay khi mở |
| **S2 Major** | Chức năng chính hỏng với một nhóm người dùng hoặc một nền tảng, cách vòng khó hoặc không có | Không thanh toán được trên Android 14; tìm kiếm trả rỗng với từ có dấu |
| **S3 Minor** | Chức năng phụ hỏng, hoặc chức năng chính hỏng nhưng có cách vòng dễ | Bộ lọc giá không lưu khi quay lại trang; phải bấm 2 lần mới mở được menu |
| **S4 Trivial** | Chỉ ảnh hưởng hiển thị hoặc nội dung, không chặn thao tác nào | Lệch 2px, sai chính tả, sai màu nút |

- Report viết "KHẨN CẤP!!!" mà chỉ lệch chữ thì vẫn là **S4**.
- Report viết bình thản mà có lộ dữ liệu thì vẫn là **S1**.
- Một lần crash ngẫu nhiên, không tái hiện được: chấm theo tác động nếu nó xảy ra, đặt `reproducibility = once`.

## Type

| Type | Dấu hiệu |
|---|---|
| `crash` | App thoát, trang trắng, exception không bắt, HTTP 500 |
| `functional` | Chạy nhưng sai kết quả hoặc sai luồng |
| `ui` | Hiển thị sai, bố cục vỡ, sai chữ |
| `performance` | Chậm, timeout, tốn pin hoặc bộ nhớ |
| `security` | Vượt quyền, lộ dữ liệu, injection, token trong log |
| `data` | Dữ liệu sai, mất, trùng hoặc không đồng bộ |
| `other` | Không khớp nhóm nào |

Nếu một bug khớp nhiều type, ưu tiên theo thứ tự `security > data > crash > functional > performance > ui`.

## Component

Chọn theo **nơi lỗi xảy ra**, không theo nơi người dùng nhìn thấy. Ví dụ app hiện "Lỗi" và log có `HTTP 502 from /api/orders` thì chọn `backend-api`, không chọn `mobile-app`. Không đủ thông tin thì chọn `unknown` và ghi vào `missing_info`.

## Source

- `tester`: có các bước, có expected và actual, hoặc tự xưng là QA hay tester.
- `monitoring`: alert tự động (Sentry, Grafana, Datadog...), không có lời kể của người.
- `user`: còn lại.
