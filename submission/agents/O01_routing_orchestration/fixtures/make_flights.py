"""Du lieu chuyen bay TONG HOP cho worker data-quality: 60 dong, 9 dong thieu quoc gia, 4 dong trung flight_id+ngay."""
import json, random
from pathlib import Path
r = random.Random(11); rows = []
C = ["VN", "RU", "CN", "KR", "JP"]
for i in range(1, 57):
    rows.append({"id": i, "flight_id": f"FL{i:03d}", "date": "2026-12-29", "country": None if i % 6 == 0 else r.choice(C)})
for dup in (3, 10, 20, 31):            # 4 dong trung
    base = rows[dup - 1]; rows.append({"id": len(rows) + 1, "flight_id": base["flight_id"], "date": base["date"], "country": base["country"] or "VN"})
Path(__file__).with_name("flights.json").write_text(json.dumps(rows, indent=0), encoding="utf-8")
print(len(rows), "dong;", sum(x["country"] is None for x in rows), "thieu quoc gia")
