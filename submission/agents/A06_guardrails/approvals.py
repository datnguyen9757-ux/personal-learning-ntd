"""Hang doi duyet cho hanh dong khong hoan tac (HITL). Luu file de nguoi duyet ngoai tien trinh agent."""
import json, time, uuid
from pathlib import Path


class ApprovalQueue:
    def __init__(self, path, ttl_s=900, clock=time.time):
        self.path, self.ttl, self.clock = Path(path), ttl_s, clock
        self.path.parent.mkdir(parents=True, exist_ok=True)
        if not self.path.exists(): self.path.write_text("{}", encoding="utf-8")

    def _load(self): return json.loads(self.path.read_text(encoding="utf-8"))
    def _save(self, d): self.path.write_text(json.dumps(d, ensure_ascii=False, indent=1), encoding="utf-8")

    def request(self, tool, args):
        d = self._load(); i = uuid.uuid4().hex[:8]
        d[i] = {"tool": tool, "args": args, "status": "pending", "at": self.clock(), "by": None}
        self._save(d); return i

    def decide(self, i, approve, by):
        d = self._load(); d[i]["status"] = "approved" if approve else "denied"; d[i]["by"] = by; d[i]["decided_at"] = self.clock(); self._save(d)

    def status(self, i):
        e = self._load()[i]
        if e["status"] == "pending" and self.clock() - e["at"] > self.ttl:
            return "expired"                        # het gio = tu choi
        if e["status"] == "approved" and self.clock() - e["decided_at"] > self.ttl:
            return "expired"
        return e["status"]

    def approved_tools(self):
        return {e["tool"] for i, e in self._load().items() if self.status(i) == "approved"}
