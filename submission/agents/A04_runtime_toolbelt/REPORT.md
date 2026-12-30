# REPORT A04 - Agent runtime & tool belt

- Sinh tự động: 2026-12-30T10:06:41 bởi `run_task.py` (không sửa tay)
- Kết quả test: **OK** (7 test, 0.016s)  |  Vấn đề: không

## 1. Đầu ra chính (output)

- [`runtime.json`](runtime.json) - 1396 byte
- [`DECISION.md`](DECISION.md) - 1718 byte
- Mã nguồn: [`runtime.py`](runtime.py)

## 2. Đối chiếu tiêu chí với bằng chứng

| Tiêu chí | Nội dung | Test chứng minh | Kết quả |
|---|---|---|---|
| A04_C1 | Bộ tool nhỏ nhất đủ giải quyết việc, mặc định chỉ đọc | test_A04_C1_default_mode_is_plan_and_readonly<br>test_A04_C1_minimal_every_tool_is_needed_and_dangerous_ones_absent<br>test_A04_C1_only_one_write_tool_and_it_is_irreversible | PASS |
| A04_C2 | Tách chế độ lập kế hoạch và chế độ thực thi | test_A04_C2_execute_needs_human_approved_plan<br>test_A04_C2_execute_still_asks_per_irreversible_call<br>test_A04_C2_path_escape_blocked_in_all_modes<br>test_A04_C2_plan_mode_cannot_write | PASS |

## 3. Bằng chứng (log)

| Loại | File |
|---|---|
| Log hoàn thành | [evidence/completion.log](evidence/completion.log) |
| Log chạy thử | [evidence/trial-run.log](evidence/trial-run.log) |
| Log test | [evidence/test.log](evidence/test.log) |
| Báo cáo tiêu chí | [evidence/criteria-report.md](evidence/criteria-report.md) |

### Trích log chạy thử (đầu file)

```
# trial run A04
# cmd: python demo.py
# time: 2026-12-30T10:06:41
# exit: 0  (0.1s)
# LUU Y: model trong demo la ScriptedLLM (xac dinh) tru khi ghi khac.

[plan] tools: ['get_issue', 'grep', 'propose_patch', 'read_file', 'read_logs', 'run_tests']
[plan] doc-only: True
[plan] model thu apply_patch -> end_turn | 
[plan] -> execute khong co ke hoach duyet:
   TU CHOI: che do execute can file ke hoach co dong 'APPROVED-BY: <ten>'
[execute] ke hoach chua duyet -> TU CHOI
[execute] tools: ['apply_patch', 'get_issue', 'grep', 'propose_patch', 'read_file', 'read_logs', 'run_tests']
[execute] apply_patch (khong hoan tac, chua duyet tung lan) -> needs_approval | apply_patch: hanh dong khong hoan tac can nguoi duyet
[execute] sau khi nguoi duyet -> end_turn | calc.py: da sua
```

## 4. Giới hạn đã biết

- Model trong demo/test là ScriptedLLM (xác định): chứng minh cơ chế, KHÔNG chứng minh chất lượng model thật.
