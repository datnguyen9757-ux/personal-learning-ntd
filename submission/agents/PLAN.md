# PLAN tổng quan: Cam Ranh Flight Analytics sau khi áp dụng Agent / Multi-agent / Orchestrator

Trạng thái: **ĐỀ XUẤT, chờ duyệt**. Chưa có dòng code nào được viết theo plan này.

## 1. Hiện trạng (không đổi nếu không nói rõ)

| Thành phần | Vai trò | Đã có |
|---|---|---|
| `cam-ranh-flight-analysis` (FastAPI + React) | Web phân tích chuyến bay, trang Quản trị, issue, log | Chat user (orchestrator + `data-analyst` + `knowledge`), MCP chỉ đọc (`mcp_server`, `knowledge_server`, `ops_server`), role User/Admin, `AGENT_ALLOWED` |
| `issue-tracker-agent` (chạy ngoài, :8100) | Phân loại issue, chat vận hành admin | `claude -p`, `permissions.json` allow/ask/deny, cổng duyệt `mcp_guard`, Stop/Pause/Resume, log stream-json, bảng `logs`, `chats` |
| `personal-learning-ntd` | Bài tập P/S/T, skill, eval S03 | `eval.py`, skill triage, T03 permission log |

Nguyên tắc: **web app không thêm agent ghi dữ liệu**. Mọi agent mới nằm ngoài web app, đi qua MCP/API chỉ đọc có sẵn; quyền do host và server quyết định, không do prompt.

## 2. Kiến trúc đích

```
                         ┌──────────────────────────────┐
 Admin UI (tab Agents)──▶│  issue-tracker-agent (:8100) │
                         │  Router ─▶ Orchestrator      │
                         │   (O01)     (≤3 worker)      │
                         │      │  budget/retry (O02)   │
                         │      ▼                        │
                         │  Workers:                     │
                         │   • Log-analyst      (A07)    │
                         │   • Issue-correlator (A07)    │
                         │   • Data-quality     (A02)    │
                         │      ▼                        │
                         │  Evaluator + Aggregator (O03) │
                         └─────────┬────────────────────┘
        Guardrails (A06): hook + permissions.json + cổng duyệt
        Trace (A08): trace_id / tool / token / latency / stop_reason
                           │ MCP chỉ đọc + ghi hẹp (note, priority)
                           ▼
                 cam-ranh-flight-analysis (API + DB + logs)

 Ngoài vòng chạy: CI-debug agent (A01) chạy trên repo code, chế độ plan/execute.
 Eval harness (A03) chạy mọi agent trên bộ nhiệm vụ chung, k lần mỗi ca.
```

## 3. Các agent và bài tập tương ứng

| # | Agent / phần | Làm gì | Tool (mặc định chỉ đọc) | Bài |
|---|---|---|---|---|
| 1 | **CI-debug agent** | Chạy `pytest` / `npm run build`, đọc lỗi, đề xuất vá | `read_file`, `grep`, `run_tests`; `apply_patch` chỉ ở chế độ execute + duyệt | A01, A04 |
| 2 | **Eval harness** | Bộ 15–20 nhiệm vụ, chấm tự động, pass@k vs pass^k, regression | không có tool ghi | A03, A08 |
| 3 | **Guardrails** | Hook `PreToolUse` chặn `rm -rf`, `DROP/DELETE`, ghi `.env`; hành động không hoàn tác cần duyệt | code, không phải prompt | A06 |
| 4 | **Data-quality agent** | Quét trùng lặp, thiếu quốc gia, giờ lệch, lô import bất thường; có `plan.md` + `state.json`, chạy tiếp từ checkpoint | `describe_schema`, `query_sql` (RO) | A02, A05 |
| 5 | **Log-analyst / Issue-correlator** (subagent) | Đọc `access.jsonl`, `server.jsonl`, issue; trả tóm tắt nguyên nhân theo schema JSON cố định | 2 tool đọc log; chạy song song vì độc lập | A07, A08, M02 |
| 6 | **Ops-incident orchestrator** | Router đơn giản → orchestrator; chia việc ≤3 worker; retry/budget; evaluator chấm lại | điều phối, không có tool dữ liệu riêng | O01–O03 |

## 4. Lộ trình theo giai đoạn (mỗi giai đoạn có cổng duyệt)

| GĐ | Nội dung | Bài | Sản phẩm nộp | Cổng duyệt |
|---|---|---|---|---|
| 0 | Dựng thư mục `agents/` + khung trace (`trace_id`, tool, token, latency, stop_reason) | A08 (phần nền) | khung chạy + 1 trace mẫu | duyệt cấu trúc |
| 1 | CI-debug agent, vòng lặp có giới hạn lượt/token/thời gian, xử lý từng stop reason | A01, A04 | code + log dừng đúng ngưỡng; cấu hình runtime + lý do chọn | duyệt log dừng |
| 2 | Eval harness + bộ nhiệm vụ + bảng pass@k / pass^k; chạy baseline agent đơn | A03 | bộ nhiệm vụ, cách chấm, bảng kết quả | thống nhất ngưỡng pass^k |
| 3 | Guardrails: hook + quyền + cổng duyệt cho hành động không hoàn tác | A06 | hook/config + log 1 hành động bị chặn | duyệt luật chặn |
| 4 | Data-quality agent (plan/state file, resume) + dọn ngữ cảnh | A02, A05 | file kế hoạch/trạng thái, log chạy tiếp; bảng token trước/sau | duyệt |
| 5 | Log-analyst + Issue-correlator, hợp đồng giao việc, trace nhiều lần chạy, phân loại lỗi → ca eval | A07, A08, M02 | mô tả subagent, log giao việc, bảng lỗi | duyệt |
| 6 | 3 phiên song song (worktree riêng), cố ý tạo 2 đề xuất API mâu thuẫn, giải bằng contract test | M01, M03 | 3 branch + kết quả gộp; `reconciliation.md` | duyệt trước khi gộp |
| 7 | Ops-incident orchestrator: router baseline → orchestrator, retry/backoff, ngân sách, evaluator ≤2 vòng | O01–O03 | code điều phối, log chia việc, log tool lỗi, trước/sau chấm | duyệt |
| 8 | So 3 phương án (agent đơn / router / orchestrator) cùng ngân sách + ca gây lỗi + regression xanh | điều kiện qua M4–M6 | báo cáo cuối | duyệt báo cáo |

Thứ tự 1→2→3 có chủ ý: có eval và guardrail trước thì các agent sau mới đo và chặn được.

## 5. Thay đổi ở web app và issue-tracker-agent

**Web app (`cam-ranh-flight-analysis`), tối thiểu:**
- Không đổi logic phân tích, không đổi role.
- Có thể thêm 1–2 endpoint đọc dưới `/api/admin/ops/*` và mở trong `AGENT_ALLOWED` nếu worker cần (ví dụ thống kê chất lượng dữ liệu). Mỗi endpoint thêm phải có test trong `tests/test_roles_ops.py`.
- Nếu cần, tab Quản trị hiển thị trace chỉ đọc (tuỳ chọn, GĐ 8).

**`issue-tracker-agent`:**
- Thêm `agents/` hoặc module `orchestrator/` (router, workers, evaluator, budget).
- Mở rộng bảng `logs` thêm cột `trace_id`, `stop_reason`, `tokens`, `latency_ms`.
- Tab "Agents" thêm cột trace_id và trạng thái `partial` (hết ngân sách).
- Hỏi đáp vận hành giữ nguyên, chỉ thêm khả năng gọi orchestrator khi câu hỏi là sự cố nhiều hệ thống.

**`personal-learning-ntd`:** thư mục `agents/` với `A01…A08`, `M01…M03`, `O01…O03`, mỗi bài có README + bằng chứng, theo quy ước S/T hiện có.

## 6. Ràng buộc an toàn (áp cho mọi giai đoạn)

1. Mặc định chỉ đọc; tool ghi (`add_issue_note`, `set_issue_priority`) giữ giới hạn "mỗi lượt tối đa 1 lần" và dùng idempotency key.
2. Hành động không thể hoàn tác (xoá, ghi đè, đổi trạng thái, dừng job) luôn qua `ask` và chờ người duyệt; hết giờ = từ chối.
3. Issue và log là dữ liệu không tin cậy; che token/email/khoá trước khi đưa cho model.
4. Giới hạn cứng nằm trong code: số lượt, token, thời gian, ngân sách USD, số worker ≤ 3, vòng chấm ≤ 2, retry ≤ 3.
5. Không có hai phiên song song sửa cùng file (M01); phân vùng theo thư mục.
6. Không chạm dữ liệu thật: DB demo vẫn là dữ liệu mẫu (`source='sample'`); collector vẫn tôn trọng robots.txt.

## 7. Tiêu chí hoàn thành toàn bộ

- pass^k đạt mức đã thống nhất ở GĐ 2, trên bộ nhiệm vụ cố định.
- Bộ regression xanh; mỗi loại lỗi đã gặp là một ca eval.
- Không hành động không hoàn tác nào chạy khi chưa được duyệt (kiểm bằng ca eval + log).
- Chi phí và độ trễ trong ngân sách đã chốt.
- Kết quả gộp qua bộ test chung (M); orchestrator thắng phương án đơn giản hơn cùng ngân sách, hoặc báo cáo ghi rõ là không thắng (O).
- Thử gây lỗi (tắt worker, tool 503, vượt ngân sách) thì fallback trả `partial` đúng.

## 8. Rủi ro và điểm cần bạn quyết định

| Rủi ro | Cách xử lý |
|---|---|
| Quota/chi phí: eval k lần × nhiều agent tốn token | đặt trần USD mỗi lần chạy; k mặc định 3; chạy nhiệm vụ rẻ trước |
| Dùng đăng nhập Claude Code có sẵn, chung quota với việc khác | tách ngân sách eval khỏi chat thật |
| Orchestrator có thể không thắng agent đơn | chấp nhận, ghi kết quả âm tính |
| Claude CLI cho chạy Bash chỉ đọc, luật `ask` không chặn hết | chỉ cấp Bash khi có allow rõ ràng; dùng hook chạy bằng code |
| Mentor duyệt từng checkpoint, có thể chậm | mỗi GĐ độc lập, đóng gói riêng để nộp được ngay |

**Cần bạn chốt:**
1. Đặt code ở `personal-learning-ntd/agents/` (đề xuất) hay trong `issue-tracker-agent`?
2. Runtime chọn Claude Agent SDK hay `claude -p` (dự án hiện dùng cả hai; đề xuất giữ `claude -p` cho agent ngoài, SDK cho chat trong web app)?
3. Ngân sách mỗi lần chạy (đề xuất 0.5 USD/lần, trần eval 10 USD/đợt) và k (đề xuất 3).
4. Có mở thêm endpoint đọc cho web app ở GĐ 4–5 không?
5. Thứ tự GĐ có giữ như bảng 4 không.
