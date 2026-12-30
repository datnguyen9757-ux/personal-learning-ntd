# Bao cao tieu chi U01 - UI/UX: tab Thong ke agent trong issue-tracker-agent (trace_id, partial, xem trace)

Sinh tu dong tu test.log (2026-12-30T10:39:14).

| Tieu chi | Mo ta | Test chung minh | Ket qua |
|---|---|---|---|
| U01_C1 | UI hien trace_id, stop_reason va trang thai partial | test_U01_C1_dashboard_js_renders_trace_id_stop_reason_and_partial, test_U01_C1_live_api_returns_partial_runs_with_stop_reason, test_U01_C1_served_js_is_identical_to_u02_dashboard, test_U01_C1_ui_has_tab_and_loads_shared_dashboard | PASS |
| U01_C2 | Xem duoc trace (input/output tung buoc) cua mot lan chay | test_U01_C2_auth_enforced_and_no_path_traversal, test_U01_C2_endpoint_tests_exist_in_issue_tracker_suite, test_U01_C2_trace_events_endpoint_returns_events_with_input_output | PASS |
| U01_C3 | Thay doi cong them, khong lam hong test san co cua issue-tracker-agent | test_U01_C3_change_is_purely_additive_no_removed_lines, test_U01_C3_existing_tests_still_pass_and_new_ones_added, test_U01_C3_ui_before_after_doc_written | PASS |
