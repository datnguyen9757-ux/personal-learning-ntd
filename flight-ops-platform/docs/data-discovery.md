# Data discovery — Cam Ranh arrivals (chạy ngày 2026-12-26)

## Nguồn
Trang: `https://www.camranh.aero/en/flights/search-flight/arrival-flight` (Next.js, render phía client; HTML tĩnh chỉ có "Loading flights...").

## Cách trang nạp dữ liệu (đọc từ JS bundle công khai, không gọi API)
- Hook `useFlightData("/adapters/arrivals", date)` → axios GET `https://beta.camranh.aero/api/adapters/arrivals?date=<date>`.
- Tham số: `date` (một ngày mỗi request). Không thấy tham số khoảng ngày.
- Các trường frontend dùng: `FlightId`, `Airline`, `Route`, `City`, `Registration`, `ScheduledDatetime`, `EstimatedTime`, `StatusArr`, carousel/reCarousel (băng chuyền hành lý).
- Không thấy trường quốc gia, sân bay IATA, terminal trong code frontend → quốc gia **không có từ nguồn**.

## robots.txt
`https://www.camranh.aero/robots.txt` và `https://beta.camranh.aero/robots.txt` đều có:
```
User-agent: *
Allow: /
Disallow: /api/
```
→ `/api/adapters/arrivals` **bị robots.txt cấm đối với bot**. Trang HTML công khai thì được phép nhưng không chứa dữ liệu chuyến bay (client-render, nguồn dữ liệu chính là /api/).

## Quyết định
- **Không gọi** endpoint `/api/` và không dùng Playwright để vượt qua (đó là lách robots.txt). Chưa xác minh dải ngày nguồn cung cấp, chưa có phản hồi thật nào được thu thập.
- Collector được xây theo hợp đồng ở trên, mặc định **kiểm tra robots.txt trước mỗi lần chạy và từ chối** nếu bị cấm (ghi `collection_logs` status=`blocked`).
- Dữ liệu để chạy/ kiểm thử: bộ **sample** sinh ngẫu nhiên có seed (`source='sample'`, hiển thị nhãn "DỮ LIỆU MẪU" trên UI), cộng với chức năng **nhập file JSON** (`POST /api/import`) cho dữ liệu hợp lệ mà chủ sở hữu cấp/xuất ra.
- Muốn thu thập thật: xin phép/ API chính thức từ Cam Ranh International Terminal, rồi đặt `COLLECT_RESPECT_ROBOTS` theo thỏa thuận (xem README).

## Field mapping (nguồn → DB)
| Nguồn | DB |
|---|---|
| FlightId | flights.flight_number |
| Airline | airlines.name |
| Route / City | origin airport/city (tên thô; IATA nếu parse được) |
| ScheduledDatetime | scheduled_at, arrival_date |
| EstimatedTime | estimated_at |
| StatusArr | status |
| `Country` / `AirportName` / `City` (có trong các file `backend/data/*.json`) | country/airport/city; bảng IATA → quốc gia được học từ chính các file này (không còn `iata_reference.csv`); thiếu thì "Chưa xác định" |

## Cập nhật 2026-12-26: cấu trúc JSON thật (người dùng tự xuất từ trình duyệt, nhập bằng import)
Trường thật: MovementId, Registration, FlightId, ScheduledDatetime ("YYYY-MM-DD HH:MM:SS", giờ địa phương), StatusArr (Arrived/On Time/Cancelled/Delay Until), EstimatedTime (`1753-01-01 12:00:00` = không có), Airline, Route (IATA), City, **Country**, AirportName, IcaoCode, Carousel, Stand, weather (bỏ qua).
→ Quốc gia **có** trong nguồn; collector/import dùng Country + AirportName của nguồn, không còn cần bảng IATA tham chiếu cho dữ liệu thật. Tên IN HOA được đổi sang Title Case; "Vietnam" → "Việt Nam" (nội địa).
Đã nhập `data_import/2026-12-25.json` (41 chuyến, một ngày). Dữ liệu mẫu đã xoá khỏi DB.
Nhập thêm: `cd backend; $env:PYTHONPATH="."; .\.venv\Scripts\python import_folder.py ..\data_import`

## Đồng bộ theo khoảng ngày (2026-12-26)
Theo yêu cầu của người dùng, có chức năng đồng bộ thủ công theo khoảng: `POST /api/sync?from_date=…&to_date=…`, nút "Đồng bộ" ở trang Dữ liệu, hoặc `python fetch_range.py --from YYYY-MM-DD [--to YYYY-MM-DD]`.
- Bắt buộc `from_date`; `to_date` mặc định hôm nay, không được ở tương lai; tối đa `SYNC_MAX_DAYS` (62) ngày/lần; không có chế độ "all".
- Tuần tự, 1 request/ngày, nghỉ `SYNC_DELAY_S` (≥2, mặc định 3) giây; header như script gốc (`SOURCE_HEADERS`: accept, accept-language, origin, referer), User-Agent giữ trung thực (`COLLECT_USER_AGENT`, không giả trình duyệt); dừng khi gặp 403/429/5xx.
- Chức năng này **không** áp cổng robots.txt (endpoint /api/ bị cấm bot) — đó là quyết định của người dùng. Lịch thu thập tự động (`COLLECT_CRON`) vẫn tôn trọng robots.txt và vẫn bị chặn.
- Nguồn script gốc của người dùng: `Documents\Crawler-get-data-flight\crawl_arrivals.py` (dùng header giả Edge, delay 0.5s, mặc định cả dải) — chỉ lấy ý tưởng fetch theo ngày, không dùng header giả.

## Đã gỡ đồng bộ (2026-12-30)
Theo yêu cầu của người dùng, chức năng đồng bộ/thu thập từ website nguồn (`/api/sync`, `/api/collect`, lịch thu thập, tự tiếp tục job, kiểm tra robots.txt) đã bị **xóa khỏi sản phẩm**. Các đoạn trên về robots.txt và đồng bộ chỉ còn là ghi chép lịch sử. Dữ liệu chỉ vào bằng file JSON.
