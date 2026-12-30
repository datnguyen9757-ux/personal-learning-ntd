# REPORT O02 - Retries & budgets

- Sinh tu dong: 2026-12-30T10:07:22 boi `run_task.py` (khong sua tay)
- Ket qua test: **OK** (10 test, 0.025s)  |  Van de: khong

## 1. Dau ra chinh (output)

- [`evidence/tool-failure.log`](evidence/tool-failure.log) - 2366 byte
- Ma nguon: [`resilient.py`](resilient.py)

## 2. Doi chieu tieu chi voi bang chung

| Tieu chi | Noi dung | Test chung minh | Ket qua |
|---|---|---|---|
| O02_C1 | Phan biet loi tam thoi va loi vinh vien | test_O02_C1_orchestrator_permanent_fault_keeps_other_workers<br>test_O02_C1_permanent_is_not_retried<br>test_O02_C1_transient_is_retried_until_success | PASS |
| O02_C2 | Retry co gioi han, backoff, khong lap tac dung phu | test_O02_C2_backoff_is_exponential_with_jitter_bound<br>test_O02_C2_no_duplicate_side_effect_with_idempotency_key<br>test_O02_C2_retries_bounded<br>test_O02_C2_transient_worker_recovers_in_orchestrator | PASS |
| O02_C3 | Het ngan sach thi tra ket qua tot nhat kem trang thai | test_O02_C3_budget_exhausted_returns_best_effort_with_status<br>test_O02_C3_enough_budget_is_ok_and_zero_budget_is_empty_partial<br>test_O02_C3_exhausted_retries_reported_not_silent | PASS |

## 3. Bang chung (log)

| Loai | File |
|---|---|
| Log hoan thanh | [evidence/completion.log](evidence/completion.log) |
| Log chay thu | [evidence/trial-run.log](evidence/trial-run.log) |
| Log test | [evidence/test.log](evidence/test.log) |
| Bao cao tieu chi | [evidence/criteria-report.md](evidence/criteria-report.md) |
| San pham/bang chung rieng | [evidence/tool-failure.log](evidence/tool-failure.log) |

### Trich log chay thu (dau file)

```
# trial run O02
# cmd: python demo.py
# time: 2026-12-30T10:07:22
# exit: 0  (0.2s)
# LUU Y: model trong demo la ScriptedLLM (xac dinh) tru khi ghi khac.

== A. Loi TAM THOI: worker log tra 503 hai lan roi phuc hoi (retry + backoff)
  [decision] admit theo ngan sach: ['log', 'issue', 'data'] - ngan sach con vo han token; hoan lai []
  [retry] worker:log lan 1: transient (503 upstream) backoff=0.213s
  [retry] worker:log lan 2: transient (503 upstream) backoff=0.485s
  [retry] worker:data lan 1: ok
  [retry] worker:issue lan 1: ok
  [retry] worker:log lan 3: ok
  [decision] ket qua: ok - tat ca worker xong
  -> status=ok coverage=1.00 attempts={'log': 3, 'issue': 1, 'data': 1} backoff da ngu=[0.21, 0.48]

```

## 4. Gioi han da biet

- Model trong demo/test la ScriptedLLM (xac dinh): chung minh co che, KHONG chung minh chat luong model that.
