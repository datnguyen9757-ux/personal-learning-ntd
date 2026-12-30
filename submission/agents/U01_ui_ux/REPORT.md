# REPORT U01 - UI/UX: tab Thong ke agent trong issue-tracker-agent (trace_id, partial, xem trace)

- Sinh tu dong: 2026-12-30T10:39:14 boi `run_task.py` (khong sua tay)
- Ket qua test: **OK** (10 test, 0.064s)  |  Van de: khong

## 1. Dau ra chinh (output)

- [`original/index.html`](original/index.html) - 31191 byte
- [`original/service.py`](original/service.py) - 22330 byte
- [`evidence/ui-before-after.md`](evidence/ui-before-after.md) - 2602 byte
- [`evidence/issue-tracker-tests-before.log`](evidence/issue-tracker-tests-before.log) - 214 byte
- [`evidence/issue-tracker-tests-after.log`](evidence/issue-tracker-tests-after.log) - 207 byte
- [`evidence/live-check.log`](evidence/live-check.log) - 1379 byte
- Ma nguon: -

## 2. Doi chieu tieu chi voi bang chung

| Tieu chi | Noi dung | Test chung minh | Ket qua |
|---|---|---|---|
| U01_C1 | UI hien trace_id, stop_reason va trang thai partial | test_U01_C1_dashboard_js_renders_trace_id_stop_reason_and_partial<br>test_U01_C1_live_api_returns_partial_runs_with_stop_reason<br>test_U01_C1_served_js_is_identical_to_u02_dashboard<br>test_U01_C1_ui_has_tab_and_loads_shared_dashboard | PASS |
| U01_C2 | Xem duoc trace (input/output tung buoc) cua mot lan chay | test_U01_C2_auth_enforced_and_no_path_traversal<br>test_U01_C2_endpoint_tests_exist_in_issue_tracker_suite<br>test_U01_C2_trace_events_endpoint_returns_events_with_input_output | PASS |
| U01_C3 | Thay doi cong them, khong lam hong test san co cua issue-tracker-agent | test_U01_C3_change_is_purely_additive_no_removed_lines<br>test_U01_C3_existing_tests_still_pass_and_new_ones_added<br>test_U01_C3_ui_before_after_doc_written | PASS |

## 3. Bang chung (log)

| Loai | File |
|---|---|
| Log hoan thanh | [evidence/completion.log](evidence/completion.log) |
| Log chay thu | [evidence/trial-run.log](evidence/trial-run.log) |
| Log test | [evidence/test.log](evidence/test.log) |
| Bao cao tieu chi | [evidence/criteria-report.md](evidence/criteria-report.md) |
| San pham/bang chung rieng | [evidence/ui-before-after.md](evidence/ui-before-after.md) |
| San pham/bang chung rieng | [evidence/issue-tracker-tests-before.log](evidence/issue-tracker-tests-before.log) |
| San pham/bang chung rieng | [evidence/issue-tracker-tests-after.log](evidence/issue-tracker-tests-after.log) |
| San pham/bang chung rieng | [evidence/live-check.log](evidence/live-check.log) |

### Trich log chay thu (dau file)

```
# trial run U01
# cmd: python demo.py
# time: 2026-12-30T10:39:14
# exit: 0  (18.9s)
# LUU Y: model trong demo la ScriptedLLM (xac dinh) tru khi ghi khac.

pytest issue-tracker-agent: 32 passed in 16.89s

Service THAT (ban sao tam, cong 54321, --lifespan off: khong worker/poller, khong .env/DB that)
GET /                       -> 200, co tab 'Thong ke agent': True
GET /ui/dashboard.js        -> 200, 11645 byte, giong U02/dashboard.js: True
GET /api/traces (khong token) -> 401  (phai 401)
GET /api/traces (co token)  -> 200, runs=382, status={'ok': 305, 'partial': 42, 'blocked': 24, 'failed': 11}, stops={'end_turn': 311, 'blocked': 24, 'max_turns': 12, 'max_tokens': 12, 'unknown_stop': 11, 'tool_error_limit': 11, 'timeout': 1}
Mot run PARTIAL: trace_id=70fe32d305e3 agent=resilient nguon=O02-resilient stop_reason=end_turn token=0
GET /api/traces/O02-resilient:70fe32d305e3 -> 200, 10 su kien, 3 su kien co input/output
   {"ts": 0.0, "type": "run_start"}
```

## 4. Gioi han da biet

- Tab chi doc du lieu tu data.json/events.json do U02/build.py sinh (khong tu lam moi): can chay lai build.py de cap nhat.
- Kiem thu HTTP chay tren BAN SAO tam cua issue-tracker-agent voi --lifespan off (khong chay worker/poller), khong dung .env va DB that.
- Service dang chay (neu co) can khoi dong lai de co endpoint moi; toi khong khoi dong lai thay ban.
