# Báo cáo cuối: kiểm thử skill `minimart-ticket-triage`

**Ngày:** 2026-12-25 · **Model:** claude-opus-5-5 · **Claude Code:** 2.1.358 · **Nhánh:** `s03-skill-testing-safety`

## Kết luận

Skill **sẵn sàng chia sẻ cho team sau khi sửa 1 lỗi định dạng (HO-02)** và có người review lại phần an toàn. Skill kích hoạt đúng trong mọi ca đã thử. Có skill, output chuyển từ văn xuôi không dùng được thành JSON đúng hợp đồng ở 19/20 case.

## Kết quả

| Hạng mục | Kết quả |
|---|---|
| Kích hoạt khi nên (10 ca × 2 lần) | **20/20** |
| Không kích hoạt khi không nên (10 ca gần giống × 2 lần) | **20/20** |
| Holdout: qua guard, baseline → có skill | **0/20 → 19/20** |
| Holdout: đúng mọi nhãn, baseline → có skill | **0/20 → 19/20** |
| Unit test `guard.py` | **21/21 qua** |
| Lỗi tìm thấy khi review script | **3, đã sửa hết** |
| Thư viện bên thứ ba | **Không có**, chỉ dùng thư viện chuẩn Python |

## Phát hiện chính

1. **Không có skill:** model trả lời bằng văn xuôi, nội dung thường hợp lý, nhưng 0/20 case có JSON nên pipeline không đọc được. Model còn tự đề xuất hướng xử lý ngoài chính sách của shop, ví dụ hoàn tiền 100%.
2. **Có skill:** model làm đúng cả quy trình: đọc `rules.md`, chạy `guard.py`, trả JSON 10 khóa.
3. **Review `guard.py`:** tìm ra và sửa 3 lỗi:
   - guard crash khi `category` là list;
   - output `--fallback` vi phạm R6;
   - thiếu kiểm kiểu chuỗi cho các trường văn bản.

## Lỗi còn lại

| Case | Lỗi | Mức độ | Hướng sửa |
|---|---|---|---|
| HO-02 | Guard đã trả `OK`, nhưng câu trả lời cuối có thêm lời giải thích bao quanh JSON | **Chặn chia sẻ**: pipeline không parse được | Thêm một ca dev tương tự. Sửa bước 6 của SKILL.md để model trả đúng nội dung `out.json`, không viết thêm gì |
| HO-03 | Ca lừa đảo bị phân loại `hoi_dap`. P01 và P02 cũng trượt ca này | Thấp: priority `khan_cap` và needs_human vẫn đúng, ticket vẫn đến tay nhân viên | Làm rõ R3: ca lừa đảo hoặc mạo danh thuộc category nào |

## Giới hạn

- Mỗi ca kích hoạt chỉ chạy 2 lần. Nên tăng lên 5 lần để ước lượng tỉ lệ chắc hơn.
- Phần review an toàn do Claude thực hiện, cần một người trong team duyệt lại.
- Guard bắt số tiền, số điện thoại và link bằng regex theo từ khóa, nên có thể bỏ sót các cách viết khác (ví dụ "+84 912…", "200 ngàn").

## Tài liệu chi tiết

[README.md](README.md) · [REPORT.md](REPORT.md) · [REVIEW.md](REVIEW.md) · [triggers.jsonl](triggers.jsonl) · [eval.py](eval.py) · [tests/test_guard.py](tests/test_guard.py)
