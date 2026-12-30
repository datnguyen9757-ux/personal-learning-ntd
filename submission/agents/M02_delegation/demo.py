import json, sys
from pathlib import Path
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent)); sys.path.insert(0, str(HERE.parent / "A07_subagents"))
from core.delegation import Delegation, validate_result
from core.trace import Trace
import subagent as S
from verify import verify_evidence

d1, d2 = S.standard_delegations()
(HERE / "delegations" / "D-001-log-analyst.md").write_text(d1.to_md(), encoding="utf-8")
(HERE / "delegations" / "D-002-issue-correlator.md").write_text(d2.to_md(), encoding="utf-8")
print("Da ghi delegations/D-001-log-analyst.md, D-002-issue-correlator.md")
loaded = Delegation.from_md((HERE / "delegations" / "D-001-log-analyst.md").read_text(encoding="utf-8"))
print("Doc lai tu file, thieu sot:", loaded.problems() or "khong")
tr = Trace("m02-delegator", HERE.parent / "runs" / "M02-delegation.jsonl", role="orchestrator"); tr.phase("delegate")
r = S.run_subagent(loaded, tr)
ok, errs = verify_evidence(r["result"])
r["evidence_verified"] = {"ok": ok, "errors": errs}
tr.decision("chap nhan ket qua D-001", ["chap nhan", "tu choi"], "chap nhan" if ok and r["status"] == "ok" else "tu choi", f"status={r['status']}, evidence_verified={ok}")
tr.emit("stop", reason="end_turn")
(HERE / "evidence" / "D-001-result.json").write_text(json.dumps(r, ensure_ascii=False, indent=1), encoding="utf-8")
print(json.dumps({k: r[k] for k in ("delegation", "subagent", "status", "stop", "tokens", "trace_id", "evidence_verified")}, ensure_ascii=False, indent=1))
print("cause:", r["result"]["cause"])
