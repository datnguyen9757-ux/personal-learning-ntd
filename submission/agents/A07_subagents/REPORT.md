# REPORT A07 - Subagents (Log-analyst, Issue-correlator)

- Sinh tự động: 2026-12-30T10:06:43 bởi `run_task.py` (không sửa tay)
- Kết quả test: **OK** (9 test, 0.770s)  |  Vấn đề: không

## 1. Đầu ra chính (output)

- [`subagents/log-analyst.md`](subagents/log-analyst.md) - 508 byte
- [`subagents/issue-correlator.md`](subagents/issue-correlator.md) - 357 byte
- [`evidence/delegation.log`](evidence/delegation.log) - 2125 byte
- Mã nguồn: [`make_fixtures.py`](make_fixtures.py), [`subagent.py`](subagent.py)

## 2. Đối chiếu tiêu chí với bằng chứng

| Tiêu chí | Nội dung | Test chứng minh | Kết quả |
|---|---|---|---|
| A07_C1 | Mỗi subagent có mô tả hẹp, ít tool, output rõ | test_A07_C1_correlator_groups_related_issues<br>test_A07_C1_log_analyst_finds_planted_incident_from_data<br>test_A07_C1_output_without_evidence_is_rejected<br>test_A07_C1_specs_are_narrow_few_tools_with_output<br>test_A07_C1_specs_have_disjoint_tools_and_no_write_tool<br>test_A07_C1_subagent_has_own_context_and_child_trace<br>test_A07_C1_tool_outside_spec_rejected | PASS |
| A07_C2 | Chỉ chạy song song các việc độc lập | test_A07_C2_dependent_task_waits_not_parallel<br>test_A07_C2_independent_tasks_run_in_parallel | PASS |

## 3. Bằng chứng (log)

| Loại | File |
|---|---|
| Log hoàn thành | [evidence/completion.log](evidence/completion.log) |
| Log chạy thử | [evidence/trial-run.log](evidence/trial-run.log) |
| Log test | [evidence/test.log](evidence/test.log) |
| Báo cáo tiêu chí | [evidence/criteria-report.md](evidence/criteria-report.md) |
| Sản phẩm/bằng chứng riêng | [evidence/delegation.log](evidence/delegation.log) |

### Trích log chạy thử (đầu file)

```
# trial run A07
# cmd: python demo.py
# time: 2026-12-30T10:06:43
# exit: 0  (0.5s)
# LUU Y: model trong demo la ScriptedLLM (xac dinh) tru khi ghi khac.

== Hop dong giao viec D-001 (rut gon)
# Giao viec D-001

## Muc tieu
Tim nguyen nhan cac loi 5xx trong log hom nay

## Pham vi
- Duoc: fixtures/access.jsonl, fixtures/server.jsonl
- Cam: ghi file, doc issue

```

## 4. Giới hạn đã biết

- Model trong demo/test là ScriptedLLM (xác định): chứng minh cơ chế, KHÔNG chứng minh chất lượng model thật.
