# REPORT A07 - Subagents (Log-analyst, Issue-correlator)

- Sinh tu dong: 2026-12-30T10:06:43 boi `run_task.py` (khong sua tay)
- Ket qua test: **OK** (9 test, 0.770s)  |  Van de: khong

## 1. Dau ra chinh (output)

- [`subagents/log-analyst.md`](subagents/log-analyst.md) - 508 byte
- [`subagents/issue-correlator.md`](subagents/issue-correlator.md) - 357 byte
- [`evidence/delegation.log`](evidence/delegation.log) - 2125 byte
- Ma nguon: [`make_fixtures.py`](make_fixtures.py), [`subagent.py`](subagent.py)

## 2. Doi chieu tieu chi voi bang chung

| Tieu chi | Noi dung | Test chung minh | Ket qua |
|---|---|---|---|
| A07_C1 | Moi subagent co mo ta hep, it tool, output ro | test_A07_C1_correlator_groups_related_issues<br>test_A07_C1_log_analyst_finds_planted_incident_from_data<br>test_A07_C1_output_without_evidence_is_rejected<br>test_A07_C1_specs_are_narrow_few_tools_with_output<br>test_A07_C1_specs_have_disjoint_tools_and_no_write_tool<br>test_A07_C1_subagent_has_own_context_and_child_trace<br>test_A07_C1_tool_outside_spec_rejected | PASS |
| A07_C2 | Chi chay song song cac viec doc lap | test_A07_C2_dependent_task_waits_not_parallel<br>test_A07_C2_independent_tasks_run_in_parallel | PASS |

## 3. Bang chung (log)

| Loai | File |
|---|---|
| Log hoan thanh | [evidence/completion.log](evidence/completion.log) |
| Log chay thu | [evidence/trial-run.log](evidence/trial-run.log) |
| Log test | [evidence/test.log](evidence/test.log) |
| Bao cao tieu chi | [evidence/criteria-report.md](evidence/criteria-report.md) |
| San pham/bang chung rieng | [evidence/delegation.log](evidence/delegation.log) |

### Trich log chay thu (dau file)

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

## 4. Gioi han da biet

- Model trong demo/test la ScriptedLLM (xac dinh): chung minh co che, KHONG chung minh chat luong model that.
