# Bao cao tieu chi O02 - Retries & budgets

Sinh tu dong tu test.log (2026-12-30T10:07:22).

| Tieu chi | Mo ta | Test chung minh | Ket qua |
|---|---|---|---|
| O02_C1 | Phan biet loi tam thoi va loi vinh vien | test_O02_C1_orchestrator_permanent_fault_keeps_other_workers, test_O02_C1_permanent_is_not_retried, test_O02_C1_transient_is_retried_until_success | PASS |
| O02_C2 | Retry co gioi han, backoff, khong lap tac dung phu | test_O02_C2_backoff_is_exponential_with_jitter_bound, test_O02_C2_no_duplicate_side_effect_with_idempotency_key, test_O02_C2_retries_bounded, test_O02_C2_transient_worker_recovers_in_orchestrator | PASS |
| O02_C3 | Het ngan sach thi tra ket qua tot nhat kem trang thai | test_O02_C3_budget_exhausted_returns_best_effort_with_status, test_O02_C3_enough_budget_is_ok_and_zero_budget_is_empty_partial, test_O02_C3_exhausted_retries_reported_not_silent | PASS |
