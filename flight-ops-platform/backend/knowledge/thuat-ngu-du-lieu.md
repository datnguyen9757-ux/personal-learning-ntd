# Thuật ngữ và quy ước dữ liệu

## Trạng thái chuyến bay (StatusArr)
Trường `StatusArr` của nguồn mô tả trạng thái đến của chuyến bay (ví dụ đã hạ cánh, dự kiến, hoãn, huỷ). Giá trị chính xác xem qua `describe_schema` và `list_filter_options`.

## Giờ dự kiến và giờ ước tính
`ScheduledDatetime` là giờ theo lịch; `EstimatedTime` là giờ ước tính thực tế. Chênh lệch giữa hai trường dùng để suy ra độ trễ.

## Quốc gia
Dữ liệu nguồn (các file `backend/data/<ngày>.json`) có trường quốc gia, sân bay, thành phố; tên quốc gia giữ như nguồn (tiếng Anh, vd "South Korea"; riêng Vietnam hiển thị "Việt Nam"). Thiếu thì để trống và hiển thị "Chưa xác định".

## Dữ liệu mẫu
Bản ghi có `source='sample'` là dữ liệu sinh ngẫu nhiên có seed để demo. Mọi kết luận từ chúng chỉ mang tính minh hoạ.

## Mã sân bay
Cam Ranh: IATA CXR, ICAO VVCR. Dự án chỉ phân tích chuyến bay đến.
