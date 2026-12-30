import shutil, sqlite3, logging
from datetime import datetime
from . import config
log = logging.getLogger("backup")


def run_backup() -> str | None:
    if not config.DATABASE_URL.startswith("sqlite"):
        log.info("backup bỏ qua: không phải SQLite"); return None
    src = config.DATABASE_URL.split("sqlite:///", 1)[1]
    config.BACKUP_DIR.mkdir(parents=True, exist_ok=True)
    dst = config.BACKUP_DIR / f"flights-{datetime.now():%Y%m%d-%H%M%S}.db"
    s = sqlite3.connect(src); d = sqlite3.connect(dst)
    with d: s.backup(d)
    s.close(); d.close()
    files = sorted(config.BACKUP_DIR.glob("flights-*.db"))
    for old in files[:-config.BACKUP_KEEP]:
        old.unlink()
    log.info("backup -> %s", dst)
    return str(dst)
