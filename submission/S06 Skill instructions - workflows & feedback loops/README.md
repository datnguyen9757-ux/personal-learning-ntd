# S06: Skill instructions: workflows & feedback loops

**Mục tiêu:** viết phần thân skill `bug-report-triage` như một triage engineer giỏi: các bước theo thứ tự, điểm quyết định rõ, vòng kiểm tra rồi sửa có giới hạn, và một log chạy thật có vòng sửa.

| Yêu cầu | Ở đâu | Kết quả |
|---|---|---|
| Các bước theo thứ tự | [SKILL.md](bug-report-triage/SKILL.md) "Quy trình": Bước 1-9, mỗi bước có "vì sao" | 9 bước, SKILL.md 83 dòng (dưới 200); câu hỏi mẫu để ở [references/questions.md](bug-report-triage/references/questions.md) |
| Điểm ra quyết định | Dạng "Nếu ... thì ...; nếu không thì ..." ở Bước 1 (có phải bug report), 2 (có log), 3 (bảo mật/lộ dữ liệu), 5 (đủ thông tin chấm severity), 8 (có yêu cầu đưa vào tracker), 9 (kết quả file_bug, gồm trùng) | 6 điểm quyết định |
| Vòng kiểm tra rồi sửa có giới hạn | SKILL.md Bước 7: validate, tối đa **2 lần sửa**, rồi `--fallback`; Bước 9 tính chung giới hạn khi file_bug báo không hợp lệ | `--fallback` giữ trường hợp lệ, `needs_more_info=true`, lỗi vào `missing_info` với tiền tố `[FALLBACK]`; `file_bug.py` từ chối bản fallback |
| Validate đủ mạnh để vòng sửa có ý nghĩa | [validate_record.py](bug-report-triage/scripts/validate_record.py): title đúng dạng và khớp component; `--signals` đối chiếu evidence; steps không rỗng khi `needs_more_info=false`; S1 cần lý do | 33 unit test qua ([tests/test_scripts.py](tests/test_scripts.py)) |
| Log một lần chạy thật có vòng sửa | [RUN-LOG.md](RUN-LOG.md), [runs/](runs/) | L1: validate lần 1 lỗi (2 evidence không khớp log), sửa 1 lần, validate lần 2 `OK`. Không vượt giới hạn 2 lần sửa |

## So sánh v2 (S05) với v3 (S06)

| | v2 (S05) | v3 (S06) |
|---|---|---|
| Thân SKILL.md | Danh sách 7 bước phẳng | 9 bước, mỗi bước có "vì sao"; 6 điểm quyết định rõ |
| Vòng sửa | Có ý "tối đa 2 lần, rồi dừng" nhưng không có lối thoát bằng script | Có `--fallback` an toàn, tính cả lỗi từ `file_bug.py` |
| Chặn bịa evidence | Không | `--signals` đối chiếu từng mục evidence với output của `log_signals.py` |
| Chất lượng bản ghi | Enum, kiểu, secret | Thêm: title đúng dạng, steps không rỗng, S1 có lý do |
| Hỏi khi thiếu thông tin | Chỉ ghi `missing_info` | Có bảng câu hỏi mẫu, giới hạn 4 câu |
| Script | log_signals, validate_record, file_bug | Như v2, `validate_record.py` mạnh hơn và có `--fallback`; `file_bug.py` thêm: từ chối bản fallback |
| Frontmatter, description, allowed-tools | | Giữ nguyên |

## Cấu trúc

```
S06 Skill instructions - workflows & feedback loops/
├── bug-report-triage/           # skill v3
│   ├── SKILL.md
│   ├── references/{taxonomy,questions}.md
│   └── scripts/{log_signals,validate_record,file_bug}.py
├── .claude/settings.json        # copy từ S05 (deny ghi vào bug-tracker/**)
├── tests/test_scripts.py        # 33 test
├── run_with_log.py              # chạy claude -p headless, trích sự kiện tool
├── RUN-LOG.md
└── runs/                        # L1-L4 .jsonl (log nguyên vẹn) + .events.json; v3a-before-redirect-fix/
```

## Cách chạy lại

```powershell
cd "S06 Skill instructions - workflows & feedback loops"
```

```powershell
python -m unittest discover -s tests -v
```

```powershell
python run_with_log.py L1 L2 L3 L4
```

## Kết quả thực sự chạy được và hạn chế

- Unit test: **33/33 qua**.
- Chạy thật: L1-L4, mỗi kịch bản 1 lần. Chỉ L1 có vòng sửa (1 lần sửa). L2 ghi được `BUG-0001` vào tracker tạm sau dry-run và xác nhận. Chi tiết và trích log ở [RUN-LOG.md](RUN-LOG.md).
- **Chưa xác minh bằng chạy thật:** nhánh `--fallback` (chỉ có unit test), và việc agent tự dừng đúng ở lần sửa thứ 2.
- Agent vẫn bọc JSON cuối trong khối markdown kèm lời dẫn (L1, L3, L4), trái với SKILL.md; validator không kiểm được điều này.
- Ở L4 (bản nháp lỗi của "đồng nghiệp") agent viết lại từ đầu thay vì validate bản nháp, nên không có vòng sửa ở đó.
- Cũng như S05, "hỏi trước khi `--commit`" phụ thuộc chế độ quyền; run script ép `--permission-mode default`.
