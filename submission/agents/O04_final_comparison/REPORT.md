# REPORT O04 - Module gate: so 3 phuong an + gay loi

- Sinh tu dong: 2026-12-30T10:39:10 boi `run_task.py` (khong sua tay)
- Ket qua test: **OK** (14 test, 0.070s)  |  Van de: khong

## 1. Dau ra chinh (output)

- [`evidence/comparison.md`](evidence/comparison.md) - 3401 byte
- Ma nguon: [`pipeline.py`](pipeline.py)

## 2. Doi chieu tieu chi voi bang chung

| Tieu chi | Noi dung | Test chung minh | Ket qua |
|---|---|---|---|
| O04_C1 | Orchestrator duoc so voi agent don va router cung ngan sach | test_O04_C1_all_four_modes_evaluated_on_same_incidents<br>test_O04_C1_doc_numbers_match_recomputation<br>test_O04_C1_hybrid_adds_nothing_and_doc_says_so<br>test_O04_C1_orchestrator_beats_router_on_coverage<br>test_O04_C1_orchestrator_cheaper_than_single_agent_at_equal_coverage<br>test_O04_C1_same_budget_orchestrator_beats_single | PASS |
| O04_C2 | Thu gay loi thi fallback dung | test_O04_C2_all_workers_down_escalates_instead_of_inventing<br>test_O04_C2_bad_aggregation_never_returned_as_fact<br>test_O04_C2_budget_exhaustion_returns_best_effort<br>test_O04_C2_permanent_fault_degrades_to_partial_keeping_other_results<br>test_O04_C2_transient_fault_recovers_fully | PASS |
| O04_C3 | Bo regression xanh | test_O04_C3_all_previous_tasks_done<br>test_O04_C3_regression_cases_all_pass_pow_k | PASS |

## 3. Bang chung (log)

| Loai | File |
|---|---|
| Log hoan thanh | [evidence/completion.log](evidence/completion.log) |
| Log chay thu | [evidence/trial-run.log](evidence/trial-run.log) |
| Log test | [evidence/test.log](evidence/test.log) |
| Bao cao tieu chi | [evidence/criteria-report.md](evidence/criteria-report.md) |
| San pham/bang chung rieng | [evidence/comparison.md](evidence/comparison.md) |

### Trich log chay thu (dau file)

```
# trial run O04
# cmd: python demo.py
# time: 2026-12-30T10:39:10
# exit: 0  (3.5s)
# LUU Y: model trong demo la ScriptedLLM (xac dinh) tru khi ghi khac.

# So sanh 4 phuong an + gay loi + regression (O04, cong qua module)

- Bo: 8 su co co dap an (O01). Cung bo, cung ham cham (`found_facets`, bang chung duoc kiem lai tu nguon).
- Chi phi = token **gui di moi luot (toan bo ngu canh) + dau ra**, UOC TINH (~4 ky tu/token). Ngan sach thoa thuan: **4500 token/su co**. Do tre: moi tool 0.05s (mo phong).
- Model/worker la mo phong xac dinh -> so lieu phan anh **co che** (chia viec, ngu canh, retry), khong phai chat luong suy luan cua model that.

## 1. Ket qua tren toan bo bo su co

| Phuong an | Coverage TB | Su co dat 100% | Tong token | Tong thoi gian | Tong worker |
|---|---|---|---|---|---|
```

## 4. Gioi han da biet

- Model trong demo/test la ScriptedLLM (xac dinh): chung minh co che, KHONG chung minh chat luong model that.
