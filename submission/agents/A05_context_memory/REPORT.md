# REPORT A05 - Context engineering & memory

- Sinh tự động: 2026-12-30T10:06:42 bởi `run_task.py` (không sửa tay)
- Kết quả test: **OK** (6 test, 0.111s)  |  Vấn đề: không

## 1. Đầu ra chính (output)

- [`evidence/token-before-after.md`](evidence/token-before-after.md) - 1015 byte
- [`evidence/decisions.md`](evidence/decisions.md) - 82 byte
- Mã nguồn: [`context_mgr.py`](context_mgr.py)

## 2. Đối chiếu tiêu chí với bằng chứng

| Tiêu chí | Nội dung | Test chứng minh | Kết quả |
|---|---|---|---|
| A05_C1 | Chỉ nạp nội dung khi cần, bỏ kết quả tool cũ | test_A05_C1_context_tokens_reduced_at_least_half<br>test_A05_C1_load_on_demand_beats_reading_everything<br>test_A05_C1_same_answer_with_and_without_management<br>test_A05_C1_stale_tool_results_are_dropped_recent_kept | PASS |
| A05_C2 | Quyết định quan trọng nằm trong file | test_A05_C2_decision_written_to_file_and_survives_context_reset<br>test_A05_C2_decisions_not_lost_when_old_messages_dropped | PASS |

## 3. Bằng chứng (log)

| Loại | File |
|---|---|
| Log hoàn thành | [evidence/completion.log](evidence/completion.log) |
| Log chạy thử | [evidence/trial-run.log](evidence/trial-run.log) |
| Log test | [evidence/test.log](evidence/test.log) |
| Báo cáo tiêu chí | [evidence/criteria-report.md](evidence/criteria-report.md) |
| Sản phẩm/bằng chứng riêng | [evidence/token-before-after.md](evidence/token-before-after.md) |
| Sản phẩm/bằng chứng riêng | [evidence/decisions.md](evidence/decisions.md) |

### Trích log chạy thử (đầu file)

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

## 4. Giới hạn đã biết

- Model trong demo/test là ScriptedLLM (xác định): chứng minh cơ chế, KHÔNG chứng minh chất lượng model thật.
