# REPORT U01 - UI/UX: tab Thống kê agent trong issue-tracker-agent (trace_id, partial, xem trace)

- Sinh tự động: 2026-12-30T10:39:14 bởi `run_task.py` (không sửa tay)
- Kết quả test: **OK** (10 test, 0.064s)  |  Vấn đề: không

## 1. Đầu ra chính (output)

- [`original/index.html`](original/index.html) - 31191 byte
- [`original/service.py`](original/service.py) - 22330 byte
- [`evidence/ui-before-after.md`](evidence/ui-before-after.md) - 2602 byte
- [`evidence/issue-tracker-tests-before.log`](evidence/issue-tracker-tests-before.log) - 214 byte
- [`evidence/issue-tracker-tests-after.log`](evidence/issue-tracker-tests-after.log) - 207 byte
- [`evidence/live-check.log`](evidence/live-check.log) - 1379 byte
- Mã nguồn: -

## 2. Đối chiếu tiêu chí với bằng chứng

| Tiêu chí | Nội dung | Test chứng minh | Kết quả |
|---|---|---|---|
| U01_C1 | UI hiện trace_id, stop_reason và trạng thái partial | test_U01_C1_dashboard_js_renders_trace_id_stop_reason_and_partial<br>test_U01_C1_live_api_returns_partial_runs_with_stop_reason<br>test_U01_C1_served_js_is_identical_to_u02_dashboard<br>test_U01_C1_ui_has_tab_and_loads_shared_dashboard | PASS |
| U01_C2 | Xem được trace (input/output từng bước) của một lần chạy | test_U01_C2_auth_enforced_and_no_path_traversal<br>test_U01_C2_endpoint_tests_exist_in_issue_tracker_suite<br>test_U01_C2_trace_events_endpoint_returns_events_with_input_output | PASS |
| U01_C3 | Thay đổi cộng thêm, không làm hỏng test sẵn có của issue-tracker-agent | test_U01_C3_change_is_purely_additive_no_removed_lines<br>test_U01_C3_existing_tests_still_pass_and_new_ones_added<br>test_U01_C3_ui_before_after_doc_written | PASS |

## 3. Bằng chứng (log)

| Loại | File |
|---|---|
| Log hoàn thành | [evidence/completion.log](evidence/completion.log) |
| Log chạy thử | [evidence/trial-run.log](evidence/trial-run.log) |
| Log test | [evidence/test.log](evidence/test.log) |
| Báo cáo tiêu chí | [evidence/criteria-report.md](evidence/criteria-report.md) |
| Sản phẩm/bằng chứng riêng | [evidence/ui-before-after.md](evidence/ui-before-after.md) |
| Sản phẩm/bằng chứng riêng | [evidence/issue-tracker-tests-before.log](evidence/issue-tracker-tests-before.log) |
| Sản phẩm/bằng chứng riêng | [evidence/issue-tracker-tests-after.log](evidence/issue-tracker-tests-after.log) |
| Sản phẩm/bằng chứng riêng | [evidence/live-check.log](evidence/live-check.log) |

### Trích log chạy thử (đầu file)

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

## 4. Giới hạn đã biết

- Tab chỉ đọc dữ liệu từ data.json/events.json do U02/build.py sinh (không tự làm mới): cần chạy lại build.py để cập nhật.
- Kiểm thử HTTP chạy trên BẢN SAO tạm của issue-tracker-agent với --lifespan off (không chạy worker/poller), không dùng .env và DB thật.
- Service đang chạy (nếu có) cần khởi động lại để có endpoint mới; tôi không khởi động lại thay bạn.
