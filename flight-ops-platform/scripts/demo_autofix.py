"""Demo: user báo lỗi -> orchestrator tự nhận ticket -> agent phân tích, tìm nguyên nhân gốc, sửa ở nhánh agent/* -> báo cáo -> CHỜ admin duyệt.
Script này chỉ đóng vai USER (tạo ticket) và THEO DÕI; nó KHÔNG phê duyệt: admin duyệt trong UI (Quản trị -> Ticket tự động) hoặc bằng lệnh in ở cuối.
Điều kiện: backend chạy với TICKET_AUTOPILOT=true. Chạy: python scripts/demo_autofix.py [--api http://127.0.0.1:8010]"""
import argparse, json, sys, time, urllib.request

TITLE = "Báo cáo theo quốc gia hiện Russia và Russian Federation thành 2 dòng riêng"
DESC = "Trang Báo cáo > theo quốc gia: nước Nga bị tách làm hai dòng (Russia và Russian Federation) nên thị phần và tổng bị sai."


def call(api, method, path, body=None):
    req = urllib.request.Request(api + path, method=method, data=json.dumps(body).encode() if body is not None else None, headers={"Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=30) as r: return json.loads(r.read())


ap = argparse.ArgumentParser(); ap.add_argument("--api", default="http://127.0.0.1:8010"); ap.add_argument("--timeout", type=int, default=900); a = ap.parse_args()
cfg = call(a.api, "GET", "/api/admin/fixes/config"); print("Repo/nhánh chính:", cfg)
if not cfg.get("autopilot"): sys.exit("Autopilot đang tắt: khởi động backend với TICKET_AUTOPILOT=true (xem docs/DEMO-AUTOFIX.md).")
iid = call(a.api, "POST", "/api/issues", {"title": TITLE, "description": DESC, "kind": "issue", "page": "reports"})["id"]
print(f"[user] đã báo lỗi -> issue #{iid}"); fid, seen = f"fix-{iid}", 0; t0 = time.time()
while time.time() - t0 < a.timeout:
    try: st = call(a.api, "GET", f"/api/admin/fixes/{fid}")
    except Exception: time.sleep(1); continue
    for s in st["steps"][seen:]: print(f"[{s['at'][11:]}] {s['stage']:<18} {s['status']:<6} {s['text'][:200]}")
    seen = len(st["steps"])
    if st["status"] != "running": break
    time.sleep(2)
print("\nTrạng thái:", st["status"], "| nhánh:", st["branch"], "| token ≈", st["tokens"])
if st["status"] == "awaiting_approval":
    print(f"\nNhánh chính {st['base']} CHƯA bị đổi. Admin xem báo cáo + diff và duyệt trong UI, hoặc:\n"
          f"  duyệt : curl -X POST {a.api}/api/admin/fixes/{fid}/approve -H 'Content-Type: application/json' -d '{{\"confirm\": true}}'\n"
          f"  từ chối: curl -X POST {a.api}/api/admin/fixes/{fid}/reject -H 'Content-Type: application/json' -d '{{\"reason\": \"...\"}}'")
