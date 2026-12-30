# REPORT U02 - Dashboard thống kê agent (token, quyết định, input/output)

- Sinh tự động: 2026-12-30T10:39:33 bởi `run_task.py` (không sửa tay)
- Kết quả test: **OK** (14 test, 0.291s)  |  Vấn đề: không

## 1. Đầu ra chính (output)

- [`dashboard.js`](dashboard.js) - 11645 byte
- [`build.py`](build.py) - 7253 byte
- [`dashboard.html`](dashboard.html) - 1201253 byte
- [`data.json`](data.json) - 207507 byte
- [`events.json`](events.json) - 981631 byte
- [`evidence/dashboard-screenshot.png`](evidence/dashboard-screenshot.png) - 205721 byte
- Mã nguồn: [`build.py`](build.py)

## 2. Đối chiếu tiêu chí với bằng chứng

| Tiêu chí | Nội dung | Test chứng minh | Kết quả |
|---|---|---|---|
| U02_C1 | Log đầy đủ hành động, quyết định, token theo giai đoạn, input/output (đã che bí mật) | test_U02_C1_decision_token_windows_never_exceed_run_tokens<br>test_U02_C1_delegation_and_retry_events_present<br>test_U02_C1_events_carry_agent_phase_and_ids<br>test_U02_C1_every_log_line_is_valid_json_no_bad_lines<br>test_U02_C1_llm_turns_log_tokens_context_input_and_output<br>test_U02_C1_secrets_never_written_to_logs_or_dashboard<br>test_U02_C1_tokens_by_phase_add_up_to_totals<br>test_U02_C1_tool_calls_log_input_output_and_decisions_log_options_choice_reason | PASS |
| U02_C2 | Dashboard hiện thống kê từ log thật và xem chi tiết từng run/quyết định | test_U02_C2_all_statuses_represented_from_real_runs<br>test_U02_C2_every_run_has_events_for_drilldown_including_children<br>test_U02_C2_js_syntax_valid_and_standalone_html_self_contained<br>test_U02_C2_renders_with_fake_dom_and_drilldown_shows_io<br>test_U02_C2_screenshot_evidence_exists<br>test_U02_C2_summary_matches_independent_recount_of_raw_logs | PASS |

## 3. Bằng chứng (log)

| Loại | File |
|---|---|
| Log hoàn thành | [evidence/completion.log](evidence/completion.log) |
| Log chạy thử | [evidence/trial-run.log](evidence/trial-run.log) |
| Log test | [evidence/test.log](evidence/test.log) |
| Báo cáo tiêu chí | [evidence/criteria-report.md](evidence/criteria-report.md) |
| Sản phẩm/bằng chứng riêng | [evidence/dashboard-screenshot.png](evidence/dashboard-screenshot.png) |

### Trích log chạy thử (đầu file)

```
# trial run U02
# cmd: python demo.py
# time: 2026-12-30T10:39:33
# exit: 0  (1.1s)
# LUU Y: model trong demo la ScriptedLLM (xac dinh) tru khi ghi khac.

runs: 382 | su kien: 2647 | token moi: 77663 | chi phi uoc tinh: 188172 | quyet dinh: 111 | bi chan: 24 | retry: 6
trang thai: {'ok': 305, 'partial': 42, 'blocked': 24, 'failed': 11}
ly do dung: {'end_turn': 311, 'blocked': 24, 'max_turns': 12, 'max_tokens': 12, 'unknown_stop': 11, 'tool_error_limit': 11, 'timeout': 1}
dong log hong: [] | file bo qua: []
nguon: A01-loop, A03-eval, A07-delegation, A08-traces, M01-multiplex, M02-delegation, M03-reconcile, O01-orchestration, O02-resilient, O03-aggregate, O04-comparison
top giai doan theo chi phi: [('delegated', 127367), ('eval-trial', 31080), ('single', 24121), ('main', 2809), ('run', 1581)]
screenshot: dashboard-screenshot.png 205721 0
```

## 4. Giới hạn đã biết

- Model trong demo/test là ScriptedLLM (xác định): chứng minh cơ chế, KHÔNG chứng minh chất lượng model thật.
