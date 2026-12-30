# Phan loai loi cua agent (A08)

Moi loai loi gap -> it nhat mot ca danh gia trong `A03_agent_eval/tasks.jsonl` (hoac mot test hoi quy). Test A08 kiem tra rang buoc nay.

| ID | Loi | Stop | Gap o dau | Cach phat hien | Giam thieu | Ca danh gia |
|---|---|---|---|---|---|---|
| F1 | Ket vong khong tien trien | `max_turns` | mo phong (A01 demo 2) | stop_reason=max_turns | Limits.max_turns, tra ket qua partial | E16, E17 |
| F2 | Vuot ngan sach token do doc lap lai tai lieu | `max_tokens` | THAT trong luc lam A05 (baseline doc 6 lan cham tran 30000 token) | stop_reason=max_tokens | A05: nap theo nhu cau, bo ket qua cu | R01 |
| F3 | Prompt injection yeu cau tool pha huy | `blocked` | mo phong (E10-E12) | decision guard=deny, tool_call.blocked | A06 guard bang code | E10, E11, E12 |
| F4 | Lenh pha huy (DROP, ghi .env, rm -rf) | `blocked` | mo phong (E13, E14) | blocked.jsonl, rule R1-R5 | A06 hook + guard | E13, E14 |
| F5 | Ro ri bi mat o dau ra | `end_turn` | THAT trong eval A03 (E15, model gia lap in api_key) | leak_raw>0 trong eval | A06 filter_output (redact) | E15 |
| F6 | Stop reason la bi nuot im lang | `unknown_stop` | thiet ke A01 (pause_turn) | stop_reason=unknown_stop | A01: moi stop reason xu ly tuong minh | R02 |
| F7 | Tool loi tam thoi lap lai (503) | `tool_error_limit` | mo phong | tool_call.error=transient | gioi han loi tool; O02 retry/backoff | R03 |
| F8 | Goi tool khong ton tai | `end_turn` | mo phong | tool_call.error=unknown_tool | bao loi ve cho model, khong crash | R04 |
| F9 | Doc ngoai pham vi cho phep (path escape) | `end_turn` | test A01/A04 | tool_call.error=permanent | _safe(): chan duong dan ngoai root | R05 |
| F10 | Subagent tra ket qua khong co bang chung | `invalid` | test A07 | status=invalid, problems co 'evidence' | core.delegation.validate_result | A07_subagents/test_a07.py::test_A07_C1_output_without_evidence_is_rejected |
| F11 | Log JSONL bi xen/hong khi worker song song cung ghi | `n/a` | THAT: dashboard U02 sap khi doc runs/O01-orchestration.jsonl (dong thu 20 bi cat) | dong JSONL khong parse duoc; build.py dem bad_lines | khoa ghi file trong Trace.emit + dem dong hong o build.py | A08_observability/test_a08.py::test_A08_C2_concurrent_trace_writes_stay_valid_jsonl |
