import json, sys
from pathlib import Path
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
from core.trace import Trace
import reconcile as R

tr = Trace("integrator", HERE.parent / "runs" / "M03-reconcile.jsonl", role="orchestrator"); tr.phase("reconcile")
for k, p in R.PROPOSALS.items():
    (HERE / f"proposal-{k}.md").write_text(
        f"# Proposal {k} - {p['title']}\n\n- Tac gia: {p['author']} (phien song song tu M01)\n- Dang tra ve: `{p['shape']}`\n\n## Mau\n```json\n{json.dumps(p['sample'], ensure_ascii=False, indent=1)}\n```\n\n## Ly do\n{p['rationale']}\n", encoding="utf-8")
ok, line = R.run_real_backend_test()
integ = R.Integrator("integrator-agent", "chu du an")
d = integ.decide(R.PROPOSALS, tr); tr.emit("stop", reason="end_turn")
md = ["# Reconciliation - A vs B cho GET /api/stats/by-country", "",
      f"- **Nguoi tich hop (chiu trach nhiem):** `{d['integrator']}`; nguoi duyet cuoi: {d['accountable_human']}",
      "- Hai ket qua mau thuan: [proposal-A.md](proposal-A.md) (boc `{items,total}`) vs [proposal-B.md](proposal-B.md) (giu mang)", "",
      f"## Quyet dinh: **{d['chosen']}**", "", d["reason"], "", "## Bang chung (chay duoc, khong phai y kien)", "",
      f"1. Hop dong thuc te: test that cua backend `pytest -k country` -> `{line}` ({'PASS' if ok else 'FAIL'}) - baseline truoc khi doi.",
      "2. Chay cung mot doan code tieu thu (`{x['name']: x['flights'] for x in payload}`, giong test backend va `get<Named[]>` o frontend) tren 2 mau:", "",
      "| De xuat | Code tieu thu con chay? | Chi tiet |", "|---|---|---|"]
for k, v in d["checks"].items(): md.append(f"| {k} | {'co' if v['consumers_survive'] else '**KHONG**'} | {v['evidence']} |")
md += ["", f"3. Cac cho dang coi ket qua la mang ({len(d['call_sites'])}):", ""] + [f"   - `{x}`" for x in d["call_sites"]]
md += ["", f"4. Loi ich cua A (co tong): {d['total_check'][1]} -> `{d['total_check'][0]}`", "",
       "## Ly do ghi lai", "- Chon bang test/bang chung, khong theo y kien tac gia.",
       "- A van dung cho client moi: de nghi xem xet lai khi co API v2 (khong lam trong dot nay).",
       "- Neu khong quyet dinh duoc bang test (khong de xuat nao qua) -> `escalate` len nguoi duyet."]
(HERE / "reconciliation.md").write_text("\n".join(md) + "\n", encoding="utf-8")
print("\n".join(md))
