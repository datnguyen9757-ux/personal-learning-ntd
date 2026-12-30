# Bao cao tieu chi A08 - Observability & failure modes

Sinh tu dong tu test.log (2026-12-30T10:06:44).

| Tieu chi | Mo ta | Test chung minh | Ket qua |
|---|---|---|---|
| A08_C1 | Moi lan chay co trace ID, tool, token, do tre, ly do dung | test_A08_C1_every_llm_turn_records_tokens_and_latency, test_A08_C1_every_run_has_trace_id_and_stop_reason, test_A08_C1_labeled_failures_match_taxonomy_stop_reason, test_A08_C1_per_run_trace_files_and_index_exist, test_A08_C1_secrets_are_redacted_in_traces, test_A08_C1_trace_ids_unique_and_distinct_stop_reasons_seen | PASS |
| A08_C2 | Moi loai loi gap tro thanh mot ca danh gia | test_A08_C2_concurrent_trace_writes_stay_valid_jsonl, test_A08_C2_every_failure_type_maps_to_existing_eval_case, test_A08_C2_regression_cases_pass_with_full_pass_pow_k, test_A08_C2_taxonomy_md_lists_every_failure, test_A08_C2_taxonomy_mentions_which_failures_were_real_vs_simulated | PASS |
