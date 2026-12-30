"""Log day du moi lan chay (A08 + dashboard U02). JSONL, mot dong mot su kien.
Loai su kien: run_start | llm_turn | tool_call | decision | phase | delegate | stop
Moi su kien co: trace_id, run_id (goc), parent (neu la subagent/worker), agent, phase, ts, tokens, input, output.
Input/output luon qua redact() va bi cat ngan."""
import json, threading, time, uuid
from pathlib import Path

from .redact import redact


_WRITE_LOCK = threading.Lock()      # worker/subagent chay song song cung ghi 1 file: khong khoa thi dong JSONL bi xen lan (loi F11)


class Trace:
    default_sink = None   # dat = duong dan JSONL chung de dashboard gom moi run
    listeners = []        # ham(ev) goi sau moi su kien (backend dung de day len khung hoat dong truc tiep); loi listener khong lam hong run

    def __init__(self, name, path=None, trace_id=None, parent=None, run_id=None, role="agent"):
        self.trace_id = trace_id or uuid.uuid4().hex[:12]
        self.run_id = run_id or (parent.run_id if parent else self.trace_id)
        self.parent_id = parent.trace_id if parent else None
        self.name, self.role = name, role
        self.path = Path(path) if path else None
        self.events = []
        self.t0 = time.time()
        self.phase_name = "main"
        self.root = parent.root if parent else self
        self.all_events = []                 # chi root dung: gom su kien cua moi worker/subagent con
        self.sink = parent.sink if parent else Trace.default_sink
        if self.path:
            self.path.parent.mkdir(parents=True, exist_ok=True)
            self.path.write_text("", encoding="utf-8")
        self.emit("run_start", role=role)

    def phase(self, name):
        self.phase_name = name
        self.emit("phase", name=name)

    def emit(self, type_, input=None, output=None, **kw):
        ev = {"trace_id": self.trace_id, "run_id": self.run_id, "parent_id": self.parent_id, "agent": self.name,
              "phase": self.phase_name, "ts": round(time.time() - self.t0, 4), "type": type_}
        if input is not None: ev["input"] = redact(input)
        if output is not None: ev["output"] = redact(output)
        ev.update(kw)
        self.events.append(ev)
        self.root.all_events.append(ev)
        line = json.dumps(ev, ensure_ascii=False) + "\n"
        with _WRITE_LOCK:
            for p in (self.path, self.sink):
                if p:
                    Path(p).parent.mkdir(parents=True, exist_ok=True)
                    with open(p, "a", encoding="utf-8") as f:
                        f.write(line)
        for fn in list(Trace.listeners):
            try: fn(ev)
            except Exception: pass
        return ev

    def decision(self, what, options, chosen, reason, tokens=0, evidence=None):
        """Ghi mot QUYET DINH: chon gi trong cac lua chon nao, vi sao, ton bao nhieu token."""
        return self.emit("decision", what=what, options=list(options), chosen=chosen, reason=reason, tokens=tokens, evidence=evidence)

    def billed_tokens(self):
        """Chi phi uoc tinh cua ca cay chay: moi luot = toan bo ngu canh gui di + dau ra."""
        return sum(e.get("ctx_tokens", 0) + max(0, e.get("tokens", 0) - 0) for e in self.root.all_events if e["type"] == "llm_turn")

    def child(self, name, role="subagent", path=None):
        c = Trace(name, path=path, parent=self, role=role)
        return c

    def summary(self):
        ev = self.events
        tools = [e["tool"] for e in ev if e["type"] == "tool_call"]
        stop = next((e for e in reversed(ev) if e["type"] == "stop"), {})
        per_phase = {}
        for e in ev:
            if e["type"] == "llm_turn":
                per_phase[e["phase"]] = per_phase.get(e["phase"], 0) + e.get("tokens", 0)
        return {
            "trace_id": self.trace_id, "run_id": self.run_id, "agent": self.name, "role": self.role,
            "turns": sum(1 for e in ev if e["type"] == "llm_turn"),
            "tools": tools, "decisions": sum(1 for e in ev if e["type"] == "decision"),
            "tokens": sum(e.get("tokens", 0) for e in ev if e["type"] in ("llm_turn",)),
            "tokens_by_phase": per_phase,
            "latency_ms": sum(e.get("latency_ms", 0) for e in ev if e["type"] in ("llm_turn", "tool_call")),
            "stop_reason": stop.get("reason"),
        }
