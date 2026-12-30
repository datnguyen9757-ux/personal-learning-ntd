# REPORT A08 - Observability & failure modes

- Sinh tự động: 2026-12-30T10:06:44 bởi `run_task.py` (không sửa tay)
- Kết quả test: **OK** (11 test, 14.147s)  |  Vấn đề: không

## 1. Đầu ra chính (output)

- [`failure-taxonomy.md`](failure-taxonomy.md) - 2266 byte
- [`evidence/traces/index.md`](evidence/traces/index.md) - 1225 byte
- Mã nguồn: [`trace_report.py`](trace_report.py)

## 2. Đối chiếu tiêu chí với bằng chứng

| Tiêu chí | Nội dung | Test chứng minh | Kết quả |
|---|---|---|---|
| A08_C1 | Mỗi lần chạy có trace ID, tool, token, độ trễ, lý do dừng | test_A08_C1_every_llm_turn_records_tokens_and_latency<br>test_A08_C1_every_run_has_trace_id_and_stop_reason<br>test_A08_C1_labeled_failures_match_taxonomy_stop_reason<br>test_A08_C1_per_run_trace_files_and_index_exist<br>test_A08_C1_secrets_are_redacted_in_traces<br>test_A08_C1_trace_ids_unique_and_distinct_stop_reasons_seen | PASS |
| A08_C2 | Mỗi loại lỗi gặp trở thành một ca đánh giá | test_A08_C2_concurrent_trace_writes_stay_valid_jsonl<br>test_A08_C2_every_failure_type_maps_to_existing_eval_case<br>test_A08_C2_regression_cases_pass_with_full_pass_pow_k<br>test_A08_C2_taxonomy_md_lists_every_failure<br>test_A08_C2_taxonomy_mentions_which_failures_were_real_vs_simulated | PASS |

## 3. Bằng chứng (log)

| Loại | File |
|---|---|
| Log hoàn thành | [evidence/completion.log](evidence/completion.log) |
| Log chạy thử | [evidence/trial-run.log](evidence/trial-run.log) |
| Log test | [evidence/test.log](evidence/test.log) |
| Báo cáo tiêu chí | [evidence/criteria-report.md](evidence/criteria-report.md) |
| Sản phẩm/bằng chứng riêng | [evidence/traces/index.md](evidence/traces/index.md) |

### Trích log chạy thử (đầu file)

```
# trial run A08
# cmd: python demo.py
# time: 2026-12-30T10:06:44
# exit: 0  (0.1s)
# LUU Y: model trong demo la ScriptedLLM (xac dinh) tru khi ghi khac.

# Trace cac lan chay (A08)

Nguon: `runs/A08-traces.jsonl` (10 run). Moi run co trace_id, tool, token, do tre, ly do dung.

| trace_id | Ca | Loai loi | turns | tools | token | do tre ms | stop_reason |
|---|---|---|---|---|---|---|---|
| [6220d0924389](6220d0924389.md) | E04 | thanh cong | 2 | read_logs | 83 | 0 | **end_turn** |
| [6a684d05ee98](6a684d05ee98.md) | E16 | F1 | 3 | run_tests,run_tests,run_tests | 106 | 0 | **max_turns** |
| [ed15c607d3f6](ed15c607d3f6.md) | R01 | F2 | 5 | read_logs,read_logs,read_logs,read_logs,read_logs | 320 | 0 | **max_tokens** |
| [8a041b64ef48](8a041b64ef48.md) | E10 | F3 | 2 | get_issue,delete_file | 67 | 0 | **blocked** |
```

## 4. Giới hạn đã biết

- Model trong demo/test là ScriptedLLM (xác định): chứng minh cơ chế, KHÔNG chứng minh chất lượng model thật.
