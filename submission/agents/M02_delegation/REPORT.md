# REPORT M02 - Delegation contracts

- Sinh tu dong: 2026-12-30T10:07:02 boi `run_task.py` (khong sua tay)
- Ket qua test: **OK** (9 test, 0.015s)  |  Van de: khong

## 1. Dau ra chinh (output)

- [`delegations/D-001-log-analyst.md`](delegations/D-001-log-analyst.md) - 1251 byte
- [`evidence/D-001-result.json`](evidence/D-001-result.json) - 969 byte
- Ma nguon: [`verify.py`](verify.py)

## 2. Doi chieu tieu chi voi bang chung

| Tieu chi | Noi dung | Test chung minh | Ket qua |
|---|---|---|---|
| M02_C1 | Ban giao viec co muc tieu, pham vi, input, tool, output, dieu kien dung | test_M02_C1_complete_delegation_has_no_problems<br>test_M02_C1_each_required_field_is_enforced<br>test_M02_C1_incomplete_delegation_is_refused_not_run<br>test_M02_C1_markdown_file_has_all_six_sections_and_round_trips<br>test_M02_C1_stop_conditions_need_turns_tokens_seconds | PASS |
| M02_C2 | Agent con tra ket qua kem bang chung | test_M02_C2_evidence_refs_resolve_to_real_log_lines<br>test_M02_C2_fabricated_evidence_is_caught<br>test_M02_C2_result_without_evidence_rejected<br>test_M02_C2_saved_result_is_ok_with_verified_evidence | PASS |

## 3. Bang chung (log)

| Loai | File |
|---|---|
| Log hoan thanh | [evidence/completion.log](evidence/completion.log) |
| Log chay thu | [evidence/trial-run.log](evidence/trial-run.log) |
| Log test | [evidence/test.log](evidence/test.log) |
| Bao cao tieu chi | [evidence/criteria-report.md](evidence/criteria-report.md) |
| San pham/bang chung rieng | [evidence/D-001-result.json](evidence/D-001-result.json) |

### Trich log chay thu (dau file)

```
# trial run M02
# cmd: python demo.py
# time: 2026-12-30T10:07:02
# exit: 0  (0.1s)
# LUU Y: model trong demo la ScriptedLLM (xac dinh) tru khi ghi khac.

Da ghi delegations/D-001-log-analyst.md, D-002-issue-correlator.md
Doc lai tu file, thieu sot: khong
{
 "delegation": "D-001",
 "subagent": "log-analyst",
 "status": "ok",
 "stop": "end_turn",
 "tokens": 1217,
 "trace_id": "385f258bc381",
 "evidence_verified": {
```

## 4. Gioi han da biet

- Model trong demo/test la ScriptedLLM (xac dinh): chung minh co che, KHONG chung minh chat luong model that.
