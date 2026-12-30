"""Nhập chuyến bay vào DB từ JSON theo định dạng nguồn (ingest) và từ thư mục file <ngày>.json (import_dir).
KHÔNG còn đồng bộ/thu thập từ website nguồn."""
import json, logging
from sqlalchemy.orm import Session
from .service import upsert_record, Result

log = logging.getLogger("collector")


def map_item(it: dict) -> dict:
    """Map one source JSON object (field names read from the site's frontend code)."""
    return dict(flight_number=it.get("FlightId"), airline=it.get("Airline"), route=it.get("Route"),
                city=it.get("City"), scheduled=it.get("ScheduledDatetime"), estimated=it.get("EstimatedTime"),
                status=it.get("StatusArr"), country=it.get("Country"), airport_name=it.get("AirportName"), terminal=it.get("Terminal"))


def ingest(db: Session, items: list[dict], source: str, collected_at=None) -> Result:
    res = Result()
    for it in items:
        upsert_record(db, map_item(it), source, res, collected_at)
    db.commit()
    return res


def import_dir(db: Session, folder, source: str = "web") -> dict:
    """Nạp các file <YYYY-MM-DD>.json (cùng định dạng nguồn, như sync_range đã lưu) vào DB. Chạy lại an toàn: upsert theo khóa chuyến bay."""
    from pathlib import Path
    files = sorted(Path(folder).glob("*.json")); fetched = new = upd = bad = 0
    for f in files:
        try:
            items = json.loads(f.read_text(encoding="utf8"))
        except (OSError, ValueError):
            bad += 1; continue
        items = [x for x in items if isinstance(x, dict)] if isinstance(items, list) else []
        r = ingest(db, items, source); fetched += len(items); new += r.new; upd += r.updated
    return dict(files=len(files), unreadable=bad, records=fetched, new=new, updated=upd)
