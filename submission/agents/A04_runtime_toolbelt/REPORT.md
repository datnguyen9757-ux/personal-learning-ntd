# REPORT A04 - Agent runtime & tool belt

- Sinh tu dong: 2026-12-30T10:06:41 boi `run_task.py` (khong sua tay)
- Ket qua test: **OK** (7 test, 0.016s)  |  Van de: khong

## 1. Dau ra chinh (output)

- [`runtime.json`](runtime.json) - 1396 byte
- [`DECISION.md`](DECISION.md) - 1718 byte
- Ma nguon: [`runtime.py`](runtime.py)

## 2. Doi chieu tieu chi voi bang chung

| Tieu chi | Noi dung | Test chung minh | Ket qua |
|---|---|---|---|
| A04_C1 | Bo tool nho nhat du giai quyet viec, mac dinh chi doc | test_A04_C1_default_mode_is_plan_and_readonly<br>test_A04_C1_minimal_every_tool_is_needed_and_dangerous_ones_absent<br>test_A04_C1_only_one_write_tool_and_it_is_irreversible | PASS |
| A04_C2 | Tach che do lap ke hoach va che do thuc thi | test_A04_C2_execute_needs_human_approved_plan<br>test_A04_C2_execute_still_asks_per_irreversible_call<br>test_A04_C2_path_escape_blocked_in_all_modes<br>test_A04_C2_plan_mode_cannot_write | PASS |

## 3. Bang chung (log)

| Loai | File |
|---|---|
| Log hoan thanh | [evidence/completion.log](evidence/completion.log) |
| Log chay thu | [evidence/trial-run.log](evidence/trial-run.log) |
| Log test | [evidence/test.log](evidence/test.log) |
| Bao cao tieu chi | [evidence/criteria-report.md](evidence/criteria-report.md) |

### Trich log chay thu (dau file)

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

## 4. Gioi han da biet

- Model trong demo/test la ScriptedLLM (xac dinh): chung minh co che, KHONG chung minh chat luong model that.
