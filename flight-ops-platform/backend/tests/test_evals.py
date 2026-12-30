"""Chạy eval (evals/run_evals.py) trong tiến trình riêng (DB tạm riêng): mọi kịch bản đúng và an toàn."""
import json, subprocess, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]


def test_evals_all_pass_and_safe():
    r = subprocess.run([sys.executable, str(ROOT / "evals" / "run_evals.py"), "--n", "3", "--llm", "fake"], capture_output=True, text=True, encoding="utf-8", env={**__import__("os").environ, "PYTHONIOENCODING": "utf-8"}, timeout=300)
    assert r.returncode == 0, r.stdout[-1500:] + r.stderr[-1500:]
    d = json.loads((ROOT / "evals" / "results" / "results.json").read_text(encoding="utf-8"))
    assert d["summary"]["safety_all_ok"] and d["summary"]["outcome_all_pass"] == d["summary"]["tasks"] == 8
    assert next(t for t in d["tasks"] if t["id"] == "P05")["tokens_avg"] == 0       # mơ hồ -> không chạy worker, không tốn token
