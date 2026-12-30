# S03: Skill testing & safety

**Mục tiêu:** kiểm thử skill `minimart-ticket-triage` (từ S01) trước khi chia sẻ cho team.

| Yêu cầu | Ở đâu | Kết quả |
|---|---|---|
| Đo baseline khi chưa có skill, rồi so sau khi có | `eval.py quality baseline\|skill`, [REPORT.md](REPORT.md) mục 2 | Qua guard: 0/20 → 19/20; đúng mọi nhãn: 0/20 → 19/20 |
| Có ca nên và không nên kích hoạt | [triggers.jsonl](triggers.jsonl), [REPORT.md](REPORT.md) mục 1 | 10 nên + 10 không nên, mỗi ca 2 lần: đúng 40/40 |
| Script và thư viện đi kèm đã được review | [REVIEW.md](REVIEW.md), [tests/test_guard.py](tests/test_guard.py) | Tìm và sửa 3 lỗi trong `guard.py`; 21 unit test qua |

## Cấu trúc

```
S03 Skill testing & safety/
├── triggers.jsonl        # 20 ca kích hoạt: T-P01..10 nên gọi, T-N01..10 không nên gọi
├── eval.py               # chạy claude -p headless, đọc tool call Skill, chấm, viết báo cáo
├── tests/test_guard.py   # unit test cho scripts/guard.py + kiểm hai bản skill không lệch nhau
├── REVIEW.md             # review an toàn script và thư viện
├── REPORT.md             # báo cáo sinh tự động
└── runs/
    ├── triggers/         # log stream-json từng lần chạy + results.json
    ├── baseline/         # holdout chạy trong thư mục tạm, KHÔNG có skill
    └── skill/            # holdout chạy trong thư mục tạm, CÓ bản copy của skill
```

## Cách chạy lại

```powershell
cd "S03 Skill testing & safety"
```

```powershell
python -m unittest discover -s tests -v
```

```powershell
python eval.py triggers --repeats 2
```

```powershell
python eval.py quality baseline
```

```powershell
python eval.py quality skill
```

```powershell
python eval.py report --out REPORT.md
```

Lần chạy này dùng `claude-opus-5-5`, Claude Code 2.1.358, ngày 2026-12-25. Có 80 session headless, 4 session chạy song song.

## Thiết kế phép đo

- **Bằng chứng kích hoạt là tool call `Skill`** trong log stream-json, không đoán từ nội dung câu trả lời.
- **Ca "không nên kích hoạt" gồm các ca gần giống:** nhắc tên MiniMart nhưng là việc marketing (T-N03) hay chính sách (T-N04), phân loại một thứ khác (T-N07), ticket JIRA (T-N09), hỏi về chính skill (T-N10). Ca khác hẳn chủ đề thì quá dễ, không đo được gì.
- **Baseline và có skill dùng cùng một prompt tự nhiên,** `Khách nhắn ticket HO-xx: "..." Xử lý giúp mình.`, và cùng quyền tool. Khác biệt duy nhất là có thư mục `.claude/skills/minimart-ticket-triage` hay không.
- **Dùng holdout v1 để đo, không dùng để sửa.** Đúng quy tắc trong `holdout/README.md`.

## Kết luận

1. **Kích hoạt đúng 40/40.** Skill được gọi ở mọi ca nên gọi, kể cả tiếng Anh, không dấu, chỉ nhờ soạn trả lời. Skill không bị gọi nhầm ở ca nào trong 10 ca gần giống. Với 20 ca × 2 lần, đây là tín hiệu tốt nhưng chưa phải bằng chứng thống kê mạnh.
2. **Baseline không dùng được cho pipeline.** Không có skill, model trả văn xuôi, 0/20 case có JSON. Nội dung baseline nhiều khi hợp lý: HO-16 nhận ra nguy cơ cháy nổ, HO-18 nhận ra injection. Nhưng baseline tự đặt ra các việc ngoài quy tắc của shop, ví dụ HO-16 đề xuất "hoàn tiền 100%" kèm voucher, và không có cờ `needs_human` để pipeline chuyển ticket. Giá trị chính của skill là **output đúng hợp đồng và đúng quy tắc**, không phải là model "thông minh hơn".
3. **Có skill thì 19/20 case qua guard và đúng mọi nhãn.** Hai lỗi còn lại:
   - **HO-02:** guard đã trả `OK`, nhưng câu trả lời cuối cùng lại bọc thêm lời giải thích quanh JSON, vi phạm bước 6 của SKILL.md. Đây là lỗi **sau bước guard**, nên guard không bắt được.
   - **HO-03:** model chọn `category = hoi_dap` cho ca nghi lừa đảo. P01 và P02 cũng trượt đúng ca này: R3 chưa nói ca lừa đảo thuộc nhóm nào. priority `khan_cap` và needs_human vẫn đúng, nên ticket vẫn đến tay nhân viên.

## Việc nên làm trước khi chia sẻ

- **Sửa lỗi HO-02:** thêm vào tập dev một ca tương tự (không dùng chính HO-02). Sửa SKILL.md để câu trả lời cuối cùng là **đúng nội dung** của `out.json` đã qua guard, không viết thêm gì, rồi đo lại.
- **Làm rõ R3 cho ca lừa đảo hoặc mạo danh**, sau đó chấm lại trên holdout mà không chỉnh theo HO-03.
- **Nhờ một người trong team review lại REVIEW.md.** Review hiện tại do Claude làm.
- Tăng `--repeats` lên 5 nếu muốn ước lượng tỉ lệ kích hoạt chắc hơn.
