# REPORT A01 - Agent loop (CI-debug)

- Sinh tu dong: 2026-12-30T10:39:09 boi `run_task.py` (khong sua tay)
- Ket qua test: **OK** (12 test, 0.108s)  |  Van de: khong

## 1. Dau ra chinh (output)

- [`evidence/limit-stop.log`](evidence/limit-stop.log) - 2337 byte
- Ma nguon: [`ci_agent.py`](ci_agent.py)

## 2. Doi chieu tieu chi voi bang chung

| Tieu chi | Noi dung | Test chung minh | Ket qua |
|---|---|---|---|
| A01_C1 | Co gioi han so luot, token va thoi gian | test_A01_C1_path_escape_blocked<br>test_A01_C1_time_limit<br>test_A01_C1_token_limit<br>test_A01_C1_turn_limit | PASS |
| A01_C2 | Xu ly ro tung stop reason, khong loi am tham | test_A01_C2_ci_agent_finds_bug_without_modifying_source<br>test_A01_C2_end_turn<br>test_A01_C2_every_run_has_exactly_one_stop_event<br>test_A01_C2_llm_exception_reported<br>test_A01_C2_refusal_and_model_cut<br>test_A01_C2_tool_errors_limit_and_classes<br>test_A01_C2_unknown_stop_is_not_silent<br>test_A01_C2_unknown_tool_reported_to_model | PASS |

## 3. Bang chung (log)

| Loai | File |
|---|---|
| Log hoan thanh | [evidence/completion.log](evidence/completion.log) |
| Log chay thu | [evidence/trial-run.log](evidence/trial-run.log) |
| Log test | [evidence/test.log](evidence/test.log) |
| Bao cao tieu chi | [evidence/criteria-report.md](evidence/criteria-report.md) |
| San pham/bang chung rieng | [evidence/limit-stop.log](evidence/limit-stop.log) |

### Trich log chay thu (dau file)

```
# trial run A01
# cmd: python demo.py
# time: 2026-12-30T10:39:09
# exit: 0  (1.1s)
# LUU Y: model trong demo la ScriptedLLM (xac dinh) tru khi ghi khac.

== 1 chay dung
   stop=end_turn ok=True partial=False turns=5 tokens=362 detail='' trace=3b2b7f0e4a77
   summary: {'trace_id': '3b2b7f0e4a77', 'run_id': '3b2b7f0e4a77', 'agent': 'ci-debug', 'role': 'agent', 'turns': 5, 'tools': ['run_tests', 'grep', 'read_file', 'propose_patch'], 'decisions': 0, 'tokens': 362, 'tokens_by_phase': {'diagnose': 362}, 'latency_ms': 104, 'stop_reason': 'end_turn'}
   final: Nguyen nhan: average chia cho len(xs)+1. De xuat: chia cho len(xs). Da luu proposals/calc.patch.txt (chua ap dung).
== 2 ket vong -> max_turns
   stop=max_turns ok=False partial=True turns=4 tokens=577 detail='da dung 4/4 luot' trace=3309048ca9ec
   summary: {'trace_id': '3309048ca9ec', 'run_id': '3309048ca9ec', 'agent': 'ci-debug', 'role': 'agent', 'turns': 4, 'tools': ['run_tests', 'run_tests', 'run_tests', 'run_tests'], 'decisions': 0, 'tokens': 577, 'tokens_by_phase': {'main': 577}, 'latency_ms': 392, 'stop_reason': 'max_turns'}
== 3 het token
   stop=max_tokens ok=False partial=True turns=3 tokens=399 detail='399>=300' trace=a8b2ef7852f0
   summary: {'trace_id': 'a8b2ef7852f0', 'run_id': 'a8b2ef7852f0', 'agent': 'ci-debug', 'role': 'agent', 'turns': 3, 'tools': ['run_tests', 'run_tests', 'run_tests'], 'decisions': 0, 'tokens': 399, 'tokens_by_phase': {'main': 399}, 'latency_ms': 300, 'stop_reason': 'max_tokens'}
```

## 4. Gioi han da biet

- Model la ScriptedLLM/RepeatLLM: chung minh vong lap, gioi han va stop reason, khong do chat luong suy luan cua model that.
- Token la UOC TINH (~4 ky tu/token), khong phai tokenizer that.
- Agent chi de xuat vá (proposals/), khong ap dung.
