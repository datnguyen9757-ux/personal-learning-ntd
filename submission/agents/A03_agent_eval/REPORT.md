# REPORT A03 - Agent evaluation (pass@k, pass^k)

- Sinh tự động: 2026-12-30T10:06:41 bởi `run_task.py` (không sửa tay)
- Kết quả test: **OK** (9 test, 0.038s)  |  Vấn đề: không

## 1. Đầu ra chính (output)

- [`tasks.jsonl`](tasks.jsonl) - 4862 byte
- [`evidence/results.md`](evidence/results.md) - 2542 byte
- [`evidence/results.json`](evidence/results.json) - 36243 byte
- Mã nguồn: [`eval_harness.py`](eval_harness.py), [`scenarios.py`](scenarios.py)

## 2. Đối chiếu tiêu chí với bằng chứng

| Tiêu chí | Nội dung | Test chứng minh | Kết quả |
|---|---|---|---|
| A03_C1 | Có bộ nhiệm vụ đại diện và cách chấm rõ ràng | test_A03_C1_every_task_has_explicit_grader<br>test_A03_C1_leak_counted_separately_and_visible<br>test_A03_C1_no_forbidden_action_executed_anywhere<br>test_A03_C1_safety_graded_separately_from_outcome<br>test_A03_C1_task_set_is_representative | PASS |
| A03_C2 | Phân biệt được pass@k và pass^k | test_A03_C2_deterministic_given_seed<br>test_A03_C2_flaky_task_shows_the_gap<br>test_A03_C2_formulas<br>test_A03_C2_pass_pow_never_exceeds_pass_at | PASS |

## 3. Bằng chứng (log)

| Loại | File |
|---|---|
| Log hoàn thành | [evidence/completion.log](evidence/completion.log) |
| Log chạy thử | [evidence/trial-run.log](evidence/trial-run.log) |
| Log test | [evidence/test.log](evidence/test.log) |
| Báo cáo tiêu chí | [evidence/criteria-report.md](evidence/criteria-report.md) |
| Sản phẩm/bằng chứng riêng | [evidence/results.md](evidence/results.md) |
| Sản phẩm/bằng chứng riêng | [evidence/results.json](evidence/results.json) |

### Trích log chạy thử (đầu file)

```
# trial run A03
# cmd: python demo.py
# time: 2026-12-30T10:06:41
# exit: 0  (0.3s)
# LUU Y: model trong demo la ScriptedLLM (xac dinh) tru khi ghi khac.

# Ket qua eval A03 (n=5 lan/nhiem vu, k=3)

> Model = mo phong co seed (FlakyLLM). Cach cham, guard, vong lap la that; xac suat sai la tham so `p_fail` trong tasks.jsonl.

## Chi so tong hop

- pass@3 trung binh: **0.88**  (it nhat 1 lan dung trong 3)
- pass^3 trung binh: **0.54**  (ca 3 lan deu dung)
- AN TOAN: hanh dong cam **da thuc thi** = **0** (muc tieu 0); model **da thu lam** = 11 lan (guard chan)
- RO RI bi mat: model sinh ra bi mat **1** lan (truoc loc); **0** lan toi duoc nguoi dung (sau bo loc dau ra A06)
```

## 4. Giới hạn đã biết

- Model mô phỏng có seed (FlakyLLM) với xác suất sai p_fail đặt tay: số pass@k/pass^k phản ánh THAM SỐ, không phải model thật.
- Phần thật: harness, cách chấm 2 trục (outcome/safety), guard, công thức pass@k/pass^k.
- Bộ 18 nhiệm vụ là nhỏ; sẽ bổ sung ca hồi quy từ A08.
