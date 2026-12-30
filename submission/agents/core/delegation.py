"""Hop dong giao viec (M02): du de agent con tu lam. Kem validator ket qua (phai co bang chung)."""
import json, re
from dataclasses import dataclass, field, asdict

REQUIRED = ["id", "goal", "scope", "inputs", "tools", "output_schema", "stop_conditions"]
STOP_KEYS = ["max_turns", "max_tokens", "max_seconds"]


@dataclass
class Delegation:
    id: str
    goal: str
    scope: dict                    # {"allowed": [...], "forbidden": [...]}
    inputs: dict
    tools: list
    output_schema: dict            # {"required": [...], "types": {...}}
    stop_conditions: dict
    depends_on: list = field(default_factory=list)   # rong = doc lap -> chay song song duoc
    subagent: str = ""

    def problems(self):
        d, p = asdict(self), []
        for k in REQUIRED:
            if not d.get(k): p.append(f"thieu '{k}'")
        if isinstance(self.scope, dict) and not (self.scope.get("allowed") and self.scope.get("forbidden") is not None):
            p.append("scope can 'allowed' (khong rong) va 'forbidden'")
        for k in STOP_KEYS:
            if not (self.stop_conditions or {}).get(k): p.append(f"stop_conditions thieu '{k}'")
        if isinstance(self.output_schema, dict) and not self.output_schema.get("required"):
            p.append("output_schema thieu 'required'")
        return p

    def to_md(self):
        d = asdict(self)
        return (f"# Giao viec {self.id}\n\n## Muc tieu\n{self.goal}\n\n## Pham vi\n- Duoc: {', '.join(self.scope.get('allowed', []))}\n- Cam: {', '.join(self.scope.get('forbidden', [])) or '(khong)'}\n\n"
                f"## Input\n{json.dumps(self.inputs, ensure_ascii=False)}\n\n## Tool\n{', '.join(self.tools)}\n\n## Output bat buoc\nCac khoa: {', '.join(self.output_schema.get('required', []))}; `evidence` khong duoc rong.\n\n"
                f"## Dieu kien dung\n{json.dumps(self.stop_conditions)}\n\n## Dac ta may doc\n```json\n{json.dumps(d, ensure_ascii=False, indent=1)}\n```\n")

    @staticmethod
    def from_md(text):
        m = re.search(r"```json\n(.*?)\n```", text, re.S)
        return Delegation(**json.loads(m.group(1)))


def validate_result(res, schema):
    """Tra ve danh sach loi; rong = hop le. Ket qua khong co bang chung bi tu choi."""
    p = []
    if not isinstance(res, dict): return ["ket qua khong phai object"]
    for k in schema.get("required", []):
        if k not in res: p.append(f"thieu khoa '{k}'")
    for k, t in schema.get("types", {}).items():
        if k in res and not isinstance(res[k], {"str": str, "list": list, "int": int, "dict": dict}[t]): p.append(f"'{k}' sai kieu (can {t})")
    ev = res.get("evidence")
    if not ev: p.append("evidence rong: ket qua khong co bang chung")
    else:
        for i, e in enumerate(ev):
            if not (isinstance(e, dict) and e.get("source") and e.get("ref")): p.append(f"evidence[{i}] can 'source' va 'ref'")
    return p
