# REPORT A05 - Context engineering & memory

- Sinh tu dong: 2026-12-30T10:06:42 boi `run_task.py` (khong sua tay)
- Ket qua test: **OK** (6 test, 0.111s)  |  Van de: khong

## 1. Dau ra chinh (output)

- [`evidence/token-before-after.md`](evidence/token-before-after.md) - 1015 byte
- [`evidence/decisions.md`](evidence/decisions.md) - 82 byte
- Ma nguon: [`context_mgr.py`](context_mgr.py)

## 2. Doi chieu tieu chi voi bang chung

| Tieu chi | Noi dung | Test chung minh | Ket qua |
|---|---|---|---|
| A05_C1 | Chi nap noi dung khi can, bo ket qua tool cu | test_A05_C1_context_tokens_reduced_at_least_half<br>test_A05_C1_load_on_demand_beats_reading_everything<br>test_A05_C1_same_answer_with_and_without_management<br>test_A05_C1_stale_tool_results_are_dropped_recent_kept | PASS |
| A05_C2 | Quyet dinh quan trong nam trong file | test_A05_C2_decision_written_to_file_and_survives_context_reset<br>test_A05_C2_decisions_not_lost_when_old_messages_dropped | PASS |

## 3. Bang chung (log)

| Loai | File |
|---|---|
| Log hoan thanh | [evidence/completion.log](evidence/completion.log) |
| Log chay thu | [evidence/trial-run.log](evidence/trial-run.log) |
| Log test | [evidence/test.log](evidence/test.log) |
| Bao cao tieu chi | [evidence/criteria-report.md](evidence/criteria-report.md) |
| San pham/bang chung rieng | [evidence/token-before-after.md](evidence/token-before-after.md) |
| San pham/bang chung rieng | [evidence/decisions.md](evidence/decisions.md) |

### Trich log chay thu (dau file)

```
# trial run A05
# cmd: python demo.py
# time: 2026-12-30T10:06:42
# exit: 0  (0.1s)
# LUU Y: model trong demo la ScriptedLLM (xac dinh) tru khi ghi khac.

# Token truoc va sau khi don ngu canh (A05)

Token = UOC TINH (~4 ky tu/token), cung mot phep do cho ca hai ben. Cung nhiem vu, cung dap an cuoi.

- Nhiem vu: Tim gia tri cua muc 12, 37 va 58 trong tai lieu
- Stop reason: baseline=`end_turn`, quan ly=`end_turn`. LUU Y: neu baseline doc nguyen tai lieu 6 lan thi cham tran 30000 token va dung giua chung (max_tokens); o day chi doc 3 lan de so sanh cong bang.
- Dap an baseline: `muc 12 = 84, muc 37 = 259, muc 58 = 406` | dap an quan ly: `muc 12 = 84, muc 37 = 259, muc 58 = 406` | giong nhau: **True**

| Luot | Ngu canh KHONG quan ly (token uoc tinh) | Ngu canh CO quan ly (token uoc tinh) |
|---|---|---|
```

## 4. Gioi han da biet

- Model trong demo/test la ScriptedLLM (xac dinh): chung minh co che, KHONG chung minh chat luong model that.
