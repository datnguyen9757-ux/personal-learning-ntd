import json, subprocess, sys
from pathlib import Path
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import build
data, ev = build.write_all()
s = data["summary"]
print("runs:", s["runs"], "| su kien:", s["events"], "| token moi:", s["tokens"], "| chi phi uoc tinh:", s["billed"], "| quyet dinh:", s["decisions"], "| bi chan:", s["blocked"], "| retry:", s["retries"])
print("trang thai:", s["status"]); print("ly do dung:", s["stops"]); print("dong log hong:", data["bad_lines"], "| file bo qua:", data["skipped_files"])
print("nguon:", ", ".join(data["sources"]))
print("top giai doan theo chi phi:", [(p["phase"], p["billed"]) for p in data["by_phase"][:5]])
edge = Path(r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe")
shot = HERE / "evidence" / "dashboard-screenshot.png"
if edge.exists():
    r = subprocess.run([str(edge), "--headless", "--disable-gpu", f"--screenshot={shot}", "--window-size=1400,2600", "--hide-scrollbars", (HERE / "dashboard.html").as_uri()], capture_output=True, text=True, timeout=90)
    print("screenshot:", shot.name, shot.stat().st_size if shot.exists() else "KHONG TAO DUOC", r.returncode)
else:
    print("Khong co Edge -> khong chup duoc anh")
