---
name: data-quality-audit
description: Quy trình rà chất lượng dữ liệu chuyến bay trước khi dùng cho báo cáo.
---
# Kiểm tra chất lượng dữ liệu

- Đếm bản ghi: thiếu quốc gia của sân bay đi, thiếu hãng bay, thiếu giờ dự kiến, trùng (cùng số hiệu + ngày).
- Mỗi loại lỗi cần số lượng **và** ít nhất một id làm bằng chứng.
- Dữ liệu mẫu (source=sample) phải được gắn nhãn; không trộn vào kết luận về dữ liệu thật.
- Không sửa/xóa. Đề xuất: danh sách id cần rà soát và ảnh hưởng tới báo cáo (ví dụ top quốc gia bị lệch).
