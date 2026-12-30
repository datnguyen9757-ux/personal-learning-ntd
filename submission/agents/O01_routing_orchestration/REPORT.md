# REPORT O01 - Routing & worker orchestration

- Sinh tự động: 2026-12-30T10:07:19 bởi `run_task.py` (không sửa tay)
- Kết quả test: **OK** (8 test, 0.276s)  |  Vấn đề: không

## 1. Đầu ra chính (output)

- [`evidence/fanout.log`](evidence/fanout.log) - 655 byte
- [`evidence/routing-vs-orchestrator.md`](evidence/routing-vs-orchestrator.md) - 1385 byte
- Mã nguồn: [`dq_worker.py`](dq_worker.py), [`orchestrator.py`](orchestrator.py)

## 2. Đối chiếu tiêu chí với bằng chứng

| Tiêu chí | Nội dung | Test chứng minh | Kết quả |
|---|---|---|---|
| O01_C1 | Đã thử routing đơn giản trước khi dùng orchestrator | test_O01_C1_comparison_evidence_written_with_both_modes<br>test_O01_C1_router_cheaper_than_orchestrator_on_tokens<br>test_O01_C1_router_handles_single_facet_incidents_fully<br>test_O01_C1_router_misses_multi_facet_so_orchestrator_is_justified | PASS |
| O01_C2 | Số worker có giới hạn cứng | test_O01_C2_cap_enforced_even_if_caller_asks_for_more<br>test_O01_C2_fanout_log_exists_and_shows_decision<br>test_O01_C2_hard_cap_constant_is_three<br>test_O01_C2_workers_run_in_parallel_and_each_has_child_trace | PASS |

## 3. Bằng chứng (log)

| Loại | File |
|---|---|
| Log hoàn thành | [evidence/completion.log](evidence/completion.log) |
| Log chạy thử | [evidence/trial-run.log](evidence/trial-run.log) |
| Log test | [evidence/test.log](evidence/test.log) |
| Báo cáo tiêu chí | [evidence/criteria-report.md](evidence/criteria-report.md) |
| Sản phẩm/bằng chứng riêng | [evidence/fanout.log](evidence/fanout.log) |
| Sản phẩm/bằng chứng riêng | [evidence/routing-vs-orchestrator.md](evidence/routing-vs-orchestrator.md) |

### Trích log chạy thử (đầu file)

```
# trial run O01
# cmd: python demo.py
# time: 2026-12-30T10:07:19
# exit: 0  (3.0s)
# LUU Y: model trong demo la ScriptedLLM (xac dinh) tru khi ghi khac.

== Chia viec cho nhieu worker: INC-5 'By-country loi 500, nguoi dung phan nan, va quoc gia chua xac dinh cao'
  {"type": "decision", "what": "chia viec", "chosen": ["log", "issue", "data"], "reason": "3 facet khop, tran 3 worker; hoan lai: []"}
  {"type": "delegate", "to": "data-quality", "delegation": "D-003", "child_trace": "4c783ef6b772"}
  {"type": "delegate", "to": "issue-correlator", "delegation": "D-002", "child_trace": "3e5a70814396"}
  {"type": "delegate", "to": "log-analyst", "delegation": "D-001", "child_trace": "5ae6142cf0d2"}
  workers=['data', 'issue', 'log'] coverage=1.00 found=['data', 'issue', 'log'] tokens=1694 wall=0.215s
# Router don gian vs Orchestrator (O01)

8 su co co dap an. Model/worker mo phong; do tre moi tool = 0.1s. Router = 1 tu khoa -> 1 worker.

```

## 4. Giới hạn đã biết

- Model trong demo/test là ScriptedLLM (xác định): chứng minh cơ chế, KHÔNG chứng minh chất lượng model thật.
