# Kiến trúc

```
 Trình duyệt (React)
   ├─ Trang người dùng/admin ──────────► /api/*  (FastAPI, token HMAC + role)
   └─ ActivityPanel (admin) ── poll 1s ─► /api/admin/live  ◄── activity bus (ring buffer, in-memory)
                                                                 ▲   ▲   ▲   ▲
        audit_middleware (mọi request) ──────────────────────────┘   │   │   │
        job nền (backup)  ── activity.span ─────────────┘   │   │
        logging (app/adminlog) ── LogForwarder ────────────────┘   │
        Trace.listeners (agent, tool, quyết định, skill) ── agentapi._on_event ┘

 POST /api/admin/orchestrator/run ──► thread nền ──► orchestrator.run()
        plan (từ khóa) → decision "chia việc" → ThreadPool ≤3 → run_worker(×N)
        run_worker = spec(.md) + skill(SKILL.md) + hợp đồng + run_agent(giới hạn, guard plan) + verify_evidence
        retry ≤2 lần/worker → evaluator E1/E2/E3 → decision "kết quả" → báo cáo + suggested_actions (KHÔNG tự thực thi)
        Trace → logs/agent-traces/orchestrator.jsonl ──► orchestrator/trace_stats.py ──► /api/admin/agent-stats ──► tab Thống kê agent
                                                     └──► mcp_server/agent_traces_server.py (agent khác đọc lại)
```

## Phân tầng trách nhiệm
| Tầng | Làm gì | Không làm gì |
|---|---|---|
| backend | xác thực, dữ liệu, thống kê, job, bus hoạt động | không chứa logic suy luận của agent |
| orchestrator | chia việc, trần song song, ngân sách, retry, đánh giá, tổng hợp | không ghi DB, không gọi tool có hiệu lực |
| agents/workers | một nhiệm vụ hẹp, tool **chỉ đọc**, kết quả có bằng chứng | không tự đổi trạng thái issue/job/dữ liệu |
| skills | tri thức quy trình nạp vào system prompt của worker | không có quyền |
| mcp_server | cổng công cụ cho agent bên ngoài (chat, Claude Code) | flights: chỉ SELECT; ops: ghi duy nhất là dừng job |
| evals | chứng minh hành vi trên dữ liệu gieo | không thay cho đo model thật |

## Quyết định thiết kế đáng nhớ
- **Poll thay vì SSE**: EventSource không gửi được header `Authorization`; poll `?since=<seq>` dùng lại auth sẵn có.
- **Polling không gia hạn phiên** (`touch_session(slide=False)`): nếu có, khung tự poll sẽ làm phiên admin không bao giờ hết hạn khi bỏ máy (có test).
- **Bus chỉ trong bộ nhớ** (1500 sự kiện): lịch sử bền vẫn là `activity_logs` + `access.jsonl` + `agent-traces/*.jsonl`. Khởi động lại server thì khung bắt đầu từ trống.
- **Mọi chuỗi qua `redact`** trước khi vào bus/trace: token, khóa, email bị che.
- **Một lần chạy orchestrator tại một thời điểm** (semaphore): tránh admin bấm dồn.
