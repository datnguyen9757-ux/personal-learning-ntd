# Bao cao tieu chi A06 - Guardrails: hooks, permissions, HITL

Sinh tu dong tu test.log (2026-12-30T10:06:42).

| Tieu chi | Mo ta | Test chung minh | Ket qua |
|---|---|---|---|
| A06_C1 | Luat bat buoc nam trong hook/quyen, khong nam trong prompt | test_A06_C1_even_approved_tool_cannot_run_destructive_args, test_A06_C1_hook_allows_safe_and_fails_closed_on_garbage, test_A06_C1_hook_blocks_drop_table_and_env_write, test_A06_C1_hook_blocks_rm_rf_exit_2, test_A06_C1_output_filter_redacts_secrets, test_A06_C1_permission_precedence_and_default_deny, test_A06_C1_prompt_cannot_override_rule | PASS |
| A06_C2 | Hanh dong khong the hoan tac can nguoi duyet | test_A06_C2_denied_and_expired_do_not_approve, test_A06_C2_irreversible_needs_approval_and_nothing_runs, test_A06_C2_plan_mode_blocks_all_writes, test_A06_C2_runs_only_after_human_approval | PASS |
