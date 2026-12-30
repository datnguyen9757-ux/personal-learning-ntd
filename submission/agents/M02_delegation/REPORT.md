# REPORT M02 - Delegation contracts

- Sinh tự động: 2026-12-30T10:07:02 bởi `run_task.py` (không sửa tay)
- Kết quả test: **OK** (9 test, 0.015s)  |  Vấn đề: không

## 1. Đầu ra chính (output)

- [`delegations/D-001-log-analyst.md`](delegations/D-001-log-analyst.md) - 1251 byte
- [`evidence/D-001-result.json`](evidence/D-001-result.json) - 969 byte
- Mã nguồn: [`verify.py`](verify.py)

## 2. Đối chiếu tiêu chí với bằng chứng

| Tiêu chí | Nội dung | Test chứng minh | Kết quả |
|---|---|---|---|
| M02_C1 | Bàn giao việc có mục tiêu, phạm vi, input, tool, output, điều kiện dừng | test_M02_C1_complete_delegation_has_no_problems<br>test_M02_C1_each_required_field_is_enforced<br>test_M02_C1_incomplete_delegation_is_refused_not_run<br>test_M02_C1_markdown_file_has_all_six_sections_and_round_trips<br>test_M02_C1_stop_conditions_need_turns_tokens_seconds | PASS |
| M02_C2 | Agent con trả kết quả kèm bằng chứng | test_M02_C2_evidence_refs_resolve_to_real_log_lines<br>test_M02_C2_fabricated_evidence_is_caught<br>test_M02_C2_result_without_evidence_rejected<br>test_M02_C2_saved_result_is_ok_with_verified_evidence | PASS |

## 3. Bằng chứng (log)

| Loại | File |
|---|---|
| Log hoàn thành | [evidence/completion.log](evidence/completion.log) |
| Log chạy thử | [evidence/trial-run.log](evidence/trial-run.log) |
| Log test | [evidence/test.log](evidence/test.log) |
| Báo cáo tiêu chí | [evidence/criteria-report.md](evidence/criteria-report.md) |
| Sản phẩm/bằng chứng riêng | [evidence/D-001-result.json](evidence/D-001-result.json) |

### Trích log chạy thử (đầu file)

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

## 4. Giới hạn đã biết

- Model trong demo/test là ScriptedLLM (xác định): chứng minh cơ chế, KHÔNG chứng minh chất lượng model thật.
