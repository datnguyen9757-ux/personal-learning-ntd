"""Sinh log/issue TONG HOP co kiem soat (khong dung log that: tranh lo IP/user). Su co cai san:
14:02:05 backup bat dau -> 14:02:08 'database is locked' -> /api/stats/by-country tra 500 tu 14:02:10 den 14:08:00."""
import json, random
from pathlib import Path
F = Path(__file__).resolve().parent / "fixtures"
r = random.Random(7)
paths = ["/api/flights", "/api/stats/summary", "/api/stats/by-airline", "/api/stats/by-country", "/api/filters/options"]
rows, n = [], 0
for sec in range(0, 600, 3):
    ts = f"2026-12-30T14:{sec // 60:02d}:{sec % 60:02d}"
    path = r.choice(paths)
    bad = path == "/api/stats/by-country" and "14:02:10" <= ts[-8:] <= "14:08:00"
    n += 1
    rows.append({"id": n, "ts": ts, "method": "GET", "path": path, "status": 500 if bad else 200, "duration_ms": 3000 if bad else r.randint(8, 60)})
(F / "access.jsonl").write_text("\n".join(json.dumps(x) for x in rows) + "\n", encoding="utf-8")
srv = [{"id": 1, "ts": "2026-12-30T14:00:00", "level": "INFO", "msg": "server started"},
       {"id": 2, "ts": "2026-12-30T14:02:05", "level": "INFO", "msg": "backup job started"},
       {"id": 3, "ts": "2026-12-30T14:02:08", "level": "ERROR", "msg": "sqlite OperationalError: database is locked"},
       {"id": 4, "ts": "2026-12-30T14:08:01", "level": "INFO", "msg": "backup job finished"}]
(F / "server.jsonl").write_text("\n".join(json.dumps(x) for x in srv) + "\n", encoding="utf-8")
iss = [("I-101", "14:05", "Bieu do theo quoc gia bi loi 500"), ("I-102", "14:06", "Trang by-country khong tai duoc"),
       ("I-103", "13:10", "Dang nhap cham"), ("I-104", "12:00", "Xuat PDF thieu cot"),
       ("I-105", "14:07", "Bieu do quoc gia hien trong"), ("I-106", "09:00", "Muon doi mau giao dien")]
(F / "issues.json").write_text(json.dumps([{"id": i, "ts": "2026-12-30T" + t, "text": x} for i, t, x in iss], ensure_ascii=False, indent=1), encoding="utf-8")
