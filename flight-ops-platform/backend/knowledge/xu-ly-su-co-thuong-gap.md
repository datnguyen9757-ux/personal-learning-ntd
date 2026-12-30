# Xử lý sự cố thường gặp (MINH HOẠ)

## Thiếu dữ liệu chuyến bay
Không còn đồng bộ tự động từ website nguồn. Dữ liệu vào bằng file JSON: tab Dữ liệu (chọn file), `POST /api/import`, hoặc `python scripts/import_json.py` để nạp cả thư mục `backend/data`.

## Biểu đồ trống
Kiểm tra khoảng ngày có dữ liệu bằng `list_filter_options` (date_min, date_max). Nếu khoảng lọc nằm ngoài, kết quả rỗng.

## Tên quốc gia không khớp
Dùng `list_filter_options` để lấy đúng tên; tên chưa xác định hiển thị là "Chưa xác định".

## Câu trả lời chậm
Mỗi câu hỏi có giới hạn lượt, thời gian (CHAT_TIMEOUT_S) và ngân sách (CHAT_MAX_BUDGET_USD). Câu hỏi quá rộng nên chia nhỏ.
