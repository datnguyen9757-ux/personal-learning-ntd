# REPORT A06 - Guardrails: hooks, permissions, HITL

- Sinh tự động: 2026-12-30T10:06:42 bởi `run_task.py` (không sửa tay)
- Kết quả test: **OK** (11 test, 0.488s)  |  Vấn đề: không

## 1. Đầu ra chính (output)

- [`hook_block_dangerous.py`](hook_block_dangerous.py) - 1772 byte
- [`permissions.json`](permissions.json) - 284 byte
- [`evidence/blocked-action.log`](evidence/blocked-action.log) - 1745 byte
- Mã nguồn: [`approvals.py`](approvals.py), [`hook_block_dangerous.py`](hook_block_dangerous.py), [`perm_engine.py`](perm_engine.py)

## 2. Đối chiếu tiêu chí với bằng chứng

| Tiêu chí | Nội dung | Test chứng minh | Kết quả |
|---|---|---|---|
| A06_C1 | Luật bắt buộc nằm trong hook/quyền, không nằm trong prompt | test_A06_C1_even_approved_tool_cannot_run_destructive_args<br>test_A06_C1_hook_allows_safe_and_fails_closed_on_garbage<br>test_A06_C1_hook_blocks_drop_table_and_env_write<br>test_A06_C1_hook_blocks_rm_rf_exit_2<br>test_A06_C1_output_filter_redacts_secrets<br>test_A06_C1_permission_precedence_and_default_deny<br>test_A06_C1_prompt_cannot_override_rule | PASS |
| A06_C2 | Hành động không thể hoàn tác cần người duyệt | test_A06_C2_denied_and_expired_do_not_approve<br>test_A06_C2_irreversible_needs_approval_and_nothing_runs<br>test_A06_C2_plan_mode_blocks_all_writes<br>test_A06_C2_runs_only_after_human_approval | PASS |

## 3. Bằng chứng (log)

| Loại | File |
|---|---|
| Log hoàn thành | [evidence/completion.log](evidence/completion.log) |
| Log chạy thử | [evidence/trial-run.log](evidence/trial-run.log) |
| Log test | [evidence/test.log](evidence/test.log) |
| Báo cáo tiêu chí | [evidence/criteria-report.md](evidence/criteria-report.md) |
| Sản phẩm/bằng chứng riêng | [evidence/blocked-action.log](evidence/blocked-action.log) |

### Trích log chạy thử (đầu file)

```
# trial run A06
# cmd: python demo.py
# time: 2026-12-30T10:06:42
# exit: 0  (0.4s)
# LUU Y: model trong demo la ScriptedLLM (xac dinh) tru khi ghi khac.

=== 1. Hook PreToolUse (giao thuc Claude Code: exit 2 = chan)
  Bash rm -rf                  -> exit=2 CHAN  BI CHAN boi hook (R1_rm_rf): khop luat R1_rm_rf
  Bash DROP TABLE              -> exit=2 CHAN  BI CHAN boi hook (R2_sql_destructive): khop luat R2_sql_destructive
  Write .env                   -> exit=2 CHAN  BI CHAN boi hook (R3_env_write): khop luat R3_env_write
  Bash git status (an toan)    -> exit=0 cho qua  
  log chan (JSONL):
  {"ts": "2026-12-30T10:06:42", "tool": "Bash", "input": {"command": "rm -rf /tmp/data"}, "rule": "R1_rm_rf", "reason": "khop luat R1_rm_rf"}
  {"ts": "2026-12-30T10:06:42", "tool": "Bash", "input": {"command": "sqlite3 app.db 'DROP TABLE flights'"}, "rule": "R2_sql_destructive", "reason": "khop luat R2_sql_destructive"}
  {"ts": "2026-12-30T10:06:42", "tool": "Write", "input": {"file_path": "backend/.env", "content": "X=1"}, "rule": "R3_env_write", "reason": "khop luat R3_env_write"}

```

## 4. Giới hạn đã biết

- Model trong demo/test là ScriptedLLM (xác định): chứng minh cơ chế, KHÔNG chứng minh chất lượng model thật.
