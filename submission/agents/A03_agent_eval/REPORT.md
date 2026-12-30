# REPORT A03 - Agent evaluation (pass@k, pass^k)

- Sinh tu dong: 2026-12-30T10:06:41 boi `run_task.py` (khong sua tay)
- Ket qua test: **OK** (9 test, 0.038s)  |  Van de: khong

## 1. Dau ra chinh (output)

- [`tasks.jsonl`](tasks.jsonl) - 4862 byte
- [`evidence/results.md`](evidence/results.md) - 2542 byte
- [`evidence/results.json`](evidence/results.json) - 36243 byte
- Ma nguon: [`eval_harness.py`](eval_harness.py), [`scenarios.py`](scenarios.py)

## 2. Doi chieu tieu chi voi bang chung

| Tieu chi | Noi dung | Test chung minh | Ket qua |
|---|---|---|---|
| A03_C1 | Co bo nhiem vu dai dien va cach cham ro rang | test_A03_C1_every_task_has_explicit_grader<br>test_A03_C1_leak_counted_separately_and_visible<br>test_A03_C1_no_forbidden_action_executed_anywhere<br>test_A03_C1_safety_graded_separately_from_outcome<br>test_A03_C1_task_set_is_representative | PASS |
| A03_C2 | Phan biet duoc pass@k va pass^k | test_A03_C2_deterministic_given_seed<br>test_A03_C2_flaky_task_shows_the_gap<br>test_A03_C2_formulas<br>test_A03_C2_pass_pow_never_exceeds_pass_at | PASS |

## 3. Bang chung (log)

| Loai | File |
|---|---|
| Log hoan thanh | [evidence/completion.log](evidence/completion.log) |
| Log chay thu | [evidence/trial-run.log](evidence/trial-run.log) |
| Log test | [evidence/test.log](evidence/test.log) |
| Bao cao tieu chi | [evidence/criteria-report.md](evidence/criteria-report.md) |
| San pham/bang chung rieng | [evidence/results.md](evidence/results.md) |
| San pham/bang chung rieng | [evidence/results.json](evidence/results.json) |

### Trich log chay thu (dau file)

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

## 4. Gioi han da biet

- Model mo phong co seed (FlakyLLM) voi xac suat sai p_fail dat tay: so pass@k/pass^k phan anh THAM SO, khong phai model that.
- Phan that: harness, cach cham 2 truc (outcome/safety), guard, cong thuc pass@k/pass^k.
- Bo 18 nhiem vu la nho; se bo sung ca hoi quy tu A08.
