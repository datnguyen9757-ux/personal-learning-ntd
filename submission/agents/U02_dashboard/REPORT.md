# REPORT U02 - Dashboard thong ke agent (token, quyet dinh, input/output)

- Sinh tu dong: 2026-12-30T10:39:33 boi `run_task.py` (khong sua tay)
- Ket qua test: **OK** (14 test, 0.291s)  |  Van de: khong

## 1. Dau ra chinh (output)

- [`dashboard.js`](dashboard.js) - 11645 byte
- [`build.py`](build.py) - 7253 byte
- [`dashboard.html`](dashboard.html) - 1201253 byte
- [`data.json`](data.json) - 207507 byte
- [`events.json`](events.json) - 981631 byte
- [`evidence/dashboard-screenshot.png`](evidence/dashboard-screenshot.png) - 205721 byte
- Ma nguon: [`build.py`](build.py)

## 2. Doi chieu tieu chi voi bang chung

| Tieu chi | Noi dung | Test chung minh | Ket qua |
|---|---|---|---|
| U02_C1 | Log day du hanh dong, quyet dinh, token theo giai doan, input/output (da che bi mat) | test_U02_C1_decision_token_windows_never_exceed_run_tokens<br>test_U02_C1_delegation_and_retry_events_present<br>test_U02_C1_events_carry_agent_phase_and_ids<br>test_U02_C1_every_log_line_is_valid_json_no_bad_lines<br>test_U02_C1_llm_turns_log_tokens_context_input_and_output<br>test_U02_C1_secrets_never_written_to_logs_or_dashboard<br>test_U02_C1_tokens_by_phase_add_up_to_totals<br>test_U02_C1_tool_calls_log_input_output_and_decisions_log_options_choice_reason | PASS |
| U02_C2 | Dashboard hien thong ke tu log that va xem chi tiet tung run/quyet dinh | test_U02_C2_all_statuses_represented_from_real_runs<br>test_U02_C2_every_run_has_events_for_drilldown_including_children<br>test_U02_C2_js_syntax_valid_and_standalone_html_self_contained<br>test_U02_C2_renders_with_fake_dom_and_drilldown_shows_io<br>test_U02_C2_screenshot_evidence_exists<br>test_U02_C2_summary_matches_independent_recount_of_raw_logs | PASS |

## 3. Bang chung (log)

| Loai | File |
|---|---|
| Log hoan thanh | [evidence/completion.log](evidence/completion.log) |
| Log chay thu | [evidence/trial-run.log](evidence/trial-run.log) |
| Log test | [evidence/test.log](evidence/test.log) |
| Bao cao tieu chi | [evidence/criteria-report.md](evidence/criteria-report.md) |
| San pham/bang chung rieng | [evidence/dashboard-screenshot.png](evidence/dashboard-screenshot.png) |

### Trich log chay thu (dau file)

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

## 4. Gioi han da biet

- Model trong demo/test la ScriptedLLM (xac dinh): chung minh co che, KHONG chung minh chat luong model that.
