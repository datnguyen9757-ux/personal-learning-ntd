# Cam Ranh Flight Ops Platform

Web app phân tích chuyến bay **đến** sân bay Cam Ranh (CXR) + trang quản trị, đã tích hợp lớp **agent**: khung *Hoạt động trực tiếp* bên phải màn hình admin,
orchestrator điều phối worker, skills, MCP server, eval và dashboard thống kê token/quyết định.

> Dữ liệu chuyến bay đi vào bằng **file JSON** (thư mục `backend/data/`, tab *Dữ liệu*, `scripts/import_json.py`). Không còn đồng bộ/thu thập tự động từ website nguồn.
> Worker chạy model thật: **Claude Agent SDK (Haiku)**, hoặc DeepSeek nếu có `DEEPSEEK_API_KEY`; dữ liệu worker đọc (đã che bí mật) được gửi tới nhà cung cấp. Không còn model mô phỏng trong luồng chạy; test/eval nhanh dùng test double `evals/fake_claude.py`. Chất lượng Haiku chưa được đo hệ thống — xem `evals/README.md`.

```
flight-ops-platform/
├── backend/          FastAPI + SQLAlchemy + SQLite  (app/, tests/, knowledge/)
│   └── app/activity.py        bus hoạt động trực tiếp  →  GET /api/admin/live
│   └── app/agentapi.py        API chạy orchestrator / báo cáo / thống kê agent
├── frontend/         React + TS + Tailwind  (khung ActivityPanel, tab Điều phối agent, Thống kê agent)
├── orchestrator/     chia việc → worker song song (trần 3) → retry/ngân sách → evaluator → báo cáo; trace_stats.py
├── agents/           core/ (vòng lặp, guard, trace, hợp đồng) · workers.py · product_tools.py (chỉ đọc) · specs/*.md
├── skills/           incident-triage · data-quality-audit · sales-report-brief  (SKILL.md)
├── mcp_server/       4 MCP server: flights · knowledge · ops · agent-traces   (+ ../.mcp.json)
├── evals/            tasks.jsonl + run_evals.py  (pass@k, pass^k, outcome ≠ safety)
├── docs/             ARCHITECTURE · ACTIVITY-PANEL · RUNBOOK · evidence/ (ảnh chụp UI)
└── scripts/          seed_demo.py
```

## Chạy
```powershell
.\start.ps1 -Sample            # backend :8000 + frontend :5173, nạp dữ liệu mẫu + vài issue/lỗi để thử
```
**Không có đăng nhập**: mở là dùng được mọi chức năng (kể cả tab **Quản trị** → *Điều phối agent*). Vì vậy server chỉ lắng nghe `127.0.0.1`; không mở cổng ra mạng ngoài.
Cổng khác: `.\start.ps1 -ApiPort 8010 -FrontPort 5180` (mở `http://localhost:5180`).

## Kiểm thử
```powershell
cd backend; .venv\Scripts\python.exe -m pytest tests -q      # backend + agents + orchestrator + evals
cd ..\frontend; npx tsc --noEmit                              # kiểm kiểu giao diện
.\backend\.venv\Scripts\python.exe evals\run_evals.py --n 5   # eval chi tiết -> evals/results/results.md
```
