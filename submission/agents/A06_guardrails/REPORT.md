# REPORT A06 - Guardrails: hooks, permissions, HITL

- Sinh tu dong: 2026-12-30T10:06:42 boi `run_task.py` (khong sua tay)
- Ket qua test: **OK** (11 test, 0.488s)  |  Van de: khong

## 1. Dau ra chinh (output)

- [`hook_block_dangerous.py`](hook_block_dangerous.py) - 1772 byte
- [`permissions.json`](permissions.json) - 284 byte
- [`evidence/blocked-action.log`](evidence/blocked-action.log) - 1745 byte
- Ma nguon: [`approvals.py`](approvals.py), [`hook_block_dangerous.py`](hook_block_dangerous.py), [`perm_engine.py`](perm_engine.py)

## 2. Doi chieu tieu chi voi bang chung

| Tieu chi | Noi dung | Test chung minh | Ket qua |
|---|---|---|---|
| A06_C1 | Luat bat buoc nam trong hook/quyen, khong nam trong prompt | test_A06_C1_even_approved_tool_cannot_run_destructive_args<br>test_A06_C1_hook_allows_safe_and_fails_closed_on_garbage<br>test_A06_C1_hook_blocks_drop_table_and_env_write<br>test_A06_C1_hook_blocks_rm_rf_exit_2<br>test_A06_C1_output_filter_redacts_secrets<br>test_A06_C1_permission_precedence_and_default_deny<br>test_A06_C1_prompt_cannot_override_rule | PASS |
| A06_C2 | Hanh dong khong the hoan tac can nguoi duyet | test_A06_C2_denied_and_expired_do_not_approve<br>test_A06_C2_irreversible_needs_approval_and_nothing_runs<br>test_A06_C2_plan_mode_blocks_all_writes<br>test_A06_C2_runs_only_after_human_approval | PASS |

## 3. Bang chung (log)

| Loai | File |
|---|---|
| Log hoan thanh | [evidence/completion.log](evidence/completion.log) |
| Log chay thu | [evidence/trial-run.log](evidence/trial-run.log) |
| Log test | [evidence/test.log](evidence/test.log) |
| Bao cao tieu chi | [evidence/criteria-report.md](evidence/criteria-report.md) |
| San pham/bang chung rieng | [evidence/blocked-action.log](evidence/blocked-action.log) |

### Trich log chay thu (dau file)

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

## 4. Gioi han da biet

- Model trong demo/test la ScriptedLLM (xac dinh): chung minh co che, KHONG chung minh chat luong model that.
