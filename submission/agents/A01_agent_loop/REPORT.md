# REPORT A01 - Agent loop (CI-debug)

- Sinh tự động: 2026-12-30T10:39:09 bởi `run_task.py` (không sửa tay)
- Kết quả test: **OK** (12 test, 0.108s)  |  Vấn đề: không

## 1. Đầu ra chính (output)

- [`evidence/limit-stop.log`](evidence/limit-stop.log) - 2337 byte
- Mã nguồn: [`ci_agent.py`](ci_agent.py)

## 2. Đối chiếu tiêu chí với bằng chứng

| Tiêu chí | Nội dung | Test chứng minh | Kết quả |
|---|---|---|---|
| A01_C1 | Có giới hạn số lượt, token và thời gian | test_A01_C1_path_escape_blocked<br>test_A01_C1_time_limit<br>test_A01_C1_token_limit<br>test_A01_C1_turn_limit | PASS |
| A01_C2 | Xử lý rõ từng stop reason, không lỗi âm thầm | test_A01_C2_ci_agent_finds_bug_without_modifying_source<br>test_A01_C2_end_turn<br>test_A01_C2_every_run_has_exactly_one_stop_event<br>test_A01_C2_llm_exception_reported<br>test_A01_C2_refusal_and_model_cut<br>test_A01_C2_tool_errors_limit_and_classes<br>test_A01_C2_unknown_stop_is_not_silent<br>test_A01_C2_unknown_tool_reported_to_model | PASS |

## 3. Bằng chứng (log)

| Loại | File |
|---|---|
| Log hoàn thành | [evidence/completion.log](evidence/completion.log) |
| Log chạy thử | [evidence/trial-run.log](evidence/trial-run.log) |
| Log test | [evidence/test.log](evidence/test.log) |
| Báo cáo tiêu chí | [evidence/criteria-report.md](evidence/criteria-report.md) |
| Sản phẩm/bằng chứng riêng | [evidence/limit-stop.log](evidence/limit-stop.log) |

### Trích log chạy thử (đầu file)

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

## 4. Giới hạn đã biết

- Model là ScriptedLLM/RepeatLLM: chứng minh vòng lặp, giới hạn và stop reason, không đo chất lượng suy luận của model thật.
- Token là ƯỚC TÍNH (~4 ký tự/token), không phải tokenizer thật.
- Agent chỉ đề xuất vá (proposals/), không áp dụng.
