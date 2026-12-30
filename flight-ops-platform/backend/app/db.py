from sqlalchemy import create_engine, event
from sqlalchemy.orm import sessionmaker, DeclarativeBase
from . import config


class Base(DeclarativeBase):
    pass


def make_engine(url: str | None = None):
    url = url or config.DATABASE_URL
    kw = {"connect_args": {"check_same_thread": False}} if url.startswith("sqlite") else {}
    eng = create_engine(url, **kw)
    if url.startswith("sqlite"):
        @event.listens_for(eng, "connect")
        def _pragma(conn, _):
            cur = conn.cursor()
            try:
                cur.execute("PRAGMA journal_mode=WAL")
            except Exception:
                pass
            cur.execute("PRAGMA foreign_keys=ON")
            cur.close()
    return eng


engine = make_engine()
SessionLocal = sessionmaker(bind=engine, expire_on_commit=False)


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


def _add_missing_columns(eng):
    """Không dùng Alembic: thêm cột mới vào bảng đã có (DB cũ) bằng ALTER TABLE ADD COLUMN."""
    from sqlalchemy import inspect, text
    insp = inspect(eng)
    for t in Base.metadata.sorted_tables:
        if not insp.has_table(t.name): continue
        have = {c["name"] for c in insp.get_columns(t.name)}
        for c in t.columns:
            if c.name in have: continue
            dflt = f" DEFAULT {c.server_default.arg}" if c.server_default is not None else ""
            with eng.begin() as cx: cx.execute(text(f'ALTER TABLE {t.name} ADD COLUMN {c.name} {c.type.compile(eng.dialect)}{dflt}'))


def init_db(eng=None):
    from . import models  # noqa
    eng = eng or engine
    Base.metadata.create_all(eng)
    _add_missing_columns(eng)
