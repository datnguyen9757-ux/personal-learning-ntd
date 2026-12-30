# Báo cáo tự sửa lỗi — ticket #14

**Ticket:** Báo cáo theo quốc gia hiện Russia và Russian Federation thành 2 dòng riêng  
Trang Báo cáo > theo quốc gia: nước Nga bị tách làm hai dòng (Russia và Russian Federation) nên thị phần và tổng bị sai.

## Đề nghị
Hợp nhất nhánh `agent/fix-14-bao-cao-theo-quoc-gia-hien-russi` (commit `8bfb73e71d`) vào `mock-project`. **Cần admin phê duyệt** — chưa có gì thay đổi ở `mock-project`.

## Phân tích (orchestrator điều phối)
[issue-correlator] Có 13 issue đang mở, thuộc 2 trang: reports (9) và dash (4). Trang reports có 3 chủ đề: lỗi 500 khi mở Báo cáo theo quốc gia (4 issue), số liệu quốc gia sai/tổng không khớp (3 issue), và nước Nga bị tách thành hai dòng Russia / Russian Federation (2 issue). Trang dash có 4 issue 'Xuất PDF chậm', trong đó nhiều issue không có mô tả. Nhiều issue trùng tiêu đề, có vẻ được tạo lặp; đây là nhận định từ tiêu đề và mô tả, chưa kiểm chứng. Ghi chú: mô tả không có đường dẫn API hay mã trạng thái HTTP, nên chưa xác định được nguyên nhân lỗi 500. Lỗi 500 là ưu tiên cao nhất theo quy tắc triage. Chỉ đọc dữ liệu; không thay đổi trạng thái hay độ ưu tiên issue nào. Đề xuất cho admin: xem xét gộp các issue trùng lặp và kiểm tra log máy chủ của trang Báo cáo theo quốc gia. | [data-quality] Đã quét 12.459 bản ghi chuyến bay. Có 1 bản ghi thiếu quốc gia của sân bay đi (id 2473). Không có bản ghi thiếu hãng bay, thiếu giờ dự kiến hoặc trùng. Không sửa hay xóa bản ghi nào. Nên rà soát id 2473 trước khi dùng báo cáo về quốc gia sân bay đi.

## Nguyên nhân gốc (root-cause, độ tin cậy: high)
Bảng COUNTRY_ALIASES chỉ ánh xạ 'vietnam', 'viet nam' và 'russian federation'. Không có ánh xạ 'russia' -> 'Russian Federation'. Hàm resolve_origin chuẩn hóa tên quốc gia bằng COUNTRY_ALIASES.get(tên.lower(), tên). Với nguồn gửi 'Russia', khóa 'russia' không có trong bảng nên hàm trả về 'Russia' nguyên văn. Với nguồn gửi 'Russian Federation', khóa 'russian federation' có trong bảng nên trả về 'Russian Federation'. Hai tên khác nhau này được nhóm thành hai dòng ở báo cáo theo quốc gia, làm thị phần và tổng bị sai. Cùng bảng này cũng được dùng ở đường đọc dữ liệu tham chiếu (dòng 49), nên sửa bảng là đủ cho cả hai đường.

Bằng chứng (đã kiểm chứng với mã nguồn thật):
- `flight-ops-platform/backend/app/normalize.py:84`: `COUNTRY_ALIASES = {"vietnam": "Việt Nam", "viet nam": "Việt Nam", "russian federation": "Russian Federation"}`
- `flight-ops-platform/backend/app/normalize.py:105`: `return dict(iata=iata, airport=a, city=city, country=COUNTRY_ALIASES.get((nice(country) or "").lower(), nice(country)))`

**Cần admin quyết định:** Chọn tên chuẩn hiển thị cho nước Nga: 'Russian Federation' (theo cách sửa tối thiểu ở trên, vì đây là tên đang được giữ trong bảng) hay 'Russia'. Nếu chọn 'Russia' thì phải đổi giá trị ở dòng 84 và các chỗ dùng tên này. Ngoài ra, các issue lỗi 500 ở trang Báo cáo theo quốc gia và bản ghi thiếu quốc gia id 2473 không thuộc nguyên nhân của ticket này. Chúng cần điều tra riêng; trong mã đã đọc, tôi chưa xác định được nguyên nhân lỗi 500.

## Cách sửa (fixer)
Thêm ánh xạ "russia" -> "Russian Federation" vào COUNTRY_ALIASES để hai tên nguồn gửi cho cùng nước Nga được chuẩn hóa về một tên, nên báo cáo theo quốc gia không còn tách thành hai dòng. Test hồi quy đã fail trước khi sửa (trả về 'Russia') và pass sau khi sửa. Toàn bộ bộ test backend: 130 passed. Chưa xử lý lỗi 500 ở trang Báo cáo theo quốc gia và bản ghi thiếu quốc gia id 2473 vì không thuộc phạm vi ticket này.

File thay đổi: `flight-ops-platform/backend/app/normalize.py`, `flight-ops-platform/backend/tests/test_country_alias_russia.py`

## Kiểm chứng độc lập (pipeline tự chạy, không tin lời agent)
- Test backend: **PASS**; test hồi quy mới: **có**
- Nhánh chính `mock-project` không bị đụng: **đúng** (HEAD 6b6f75b4 → 6b6f75b4)
- Model: claude-haiku-5-5 (claude); tổng token ≈ 8855

## Rủi ro / lưu ý
- Sửa chỉ áp dụng cho mã; dữ liệu đã nạp trước đó có thể cần nạp lại để hưởng bản sửa.
- Admin xem diff trước khi duyệt; từ chối thì nhánh vẫn giữ để tham khảo.


## Diff
```diff
diff --git a/flight-ops-platform/backend/app/normalize.py b/flight-ops-platform/backend/app/normalize.py
index 5c8b87a..28ee205 100644
--- a/flight-ops-platform/backend/app/normalize.py
+++ b/flight-ops-platform/backend/app/normalize.py
@@ -81,7 +81,7 @@ def parse_dt(v):
     return d
 
 
-COUNTRY_ALIASES = {"vietnam": "Việt Nam", "viet nam": "Việt Nam", "russian federation": "Russian Federation"}
+COUNTRY_ALIASES = {"vietnam": "Việt Nam", "viet nam": "Việt Nam", "russia": "Russian Federation", "russian federation": "Russian Federation"}
 
 
 def nice(s):
diff --git a/flight-ops-platform/backend/tests/test_country_alias_russia.py b/flight-ops-platform/backend/tests/test_country_alias_russia.py
new file mode 100644
index 0000000..245f778
--- /dev/null
+++ b/flight-ops-platform/backend/tests/test_country_alias_russia.py
@@ -0,0 +1,7 @@
+from app.normalize import resolve_origin
+
+
+def test_russia_and_russian_federation_resolve_to_same_country():
+    a = resolve_origin("SVO", "Moscow", country="Russia", airport="Sheremetyevo")["country"]
+    b = resolve_origin("LED", "St Petersburg", country="Russian Federation", airport="Pulkovo")["country"]
+    assert a == b == "Russian Federation"

```
