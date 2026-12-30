from datetime import datetime, date
from sqlalchemy import String, Integer, ForeignKey, UniqueConstraint, Index, DateTime, Date, Text, Boolean
from sqlalchemy.orm import Mapped, mapped_column, relationship
from .db import Base


def now():
    return datetime.now()


class Country(Base):
    __tablename__ = "countries"
    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(100), unique=True)
    iso2: Mapped[str | None] = mapped_column(String(2))


class City(Base):
    __tablename__ = "cities"
    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(120))
    country_id: Mapped[int | None] = mapped_column(ForeignKey("countries.id"))
    country: Mapped[Country | None] = relationship()
    __table_args__ = (UniqueConstraint("name", "country_id"),)


class Airport(Base):
    __tablename__ = "airports"
    id: Mapped[int] = mapped_column(primary_key=True)
    iata: Mapped[str | None] = mapped_column(String(3), index=True)
    name: Mapped[str] = mapped_column(String(160), unique=True)
    city_id: Mapped[int | None] = mapped_column(ForeignKey("cities.id"))
    city: Mapped[City | None] = relationship()


class Airline(Base):
    __tablename__ = "airlines"
    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(120), unique=True)
    code: Mapped[str | None] = mapped_column(String(3))


class Flight(Base):
    __tablename__ = "flights"
    id: Mapped[int] = mapped_column(primary_key=True)
    flight_number: Mapped[str] = mapped_column(String(12), index=True)
    arrival_date: Mapped[date] = mapped_column(Date, index=True)
    origin_airport_id: Mapped[int] = mapped_column(ForeignKey("airports.id"))
    airline_id: Mapped[int | None] = mapped_column(ForeignKey("airlines.id"))
    scheduled_at: Mapped[datetime | None] = mapped_column(DateTime)
    estimated_at: Mapped[datetime | None] = mapped_column(DateTime)
    status: Mapped[str | None] = mapped_column(String(60))
    terminal: Mapped[str | None] = mapped_column(String(20))
    source: Mapped[str] = mapped_column(String(20), default="web")  # web | import | sample
    collected_at: Mapped[datetime] = mapped_column(DateTime, default=now)
    updated_at: Mapped[datetime] = mapped_column(DateTime, default=now)
    origin: Mapped[Airport] = relationship()
    airline: Mapped[Airline | None] = relationship()
    __table_args__ = (UniqueConstraint("flight_number", "arrival_date", "origin_airport_id", name="uq_flight"),)


class FlightSnapshot(Base):
    __tablename__ = "flight_snapshots"
    id: Mapped[int] = mapped_column(primary_key=True)
    flight_id: Mapped[int] = mapped_column(ForeignKey("flights.id"), index=True)
    status: Mapped[str | None] = mapped_column(String(60))
    estimated_at: Mapped[datetime | None] = mapped_column(DateTime)
    collected_at: Mapped[datetime] = mapped_column(DateTime, default=now)


class CollectionLog(Base):
    __tablename__ = "collection_logs"
    id: Mapped[int] = mapped_column(primary_key=True)
    started_at: Mapped[datetime] = mapped_column(DateTime, default=now)
    finished_at: Mapped[datetime | None] = mapped_column(DateTime)
    trigger: Mapped[str] = mapped_column(String(20), default="manual")
    status: Mapped[str] = mapped_column(String(20), default="running")  # running|success|failed|blocked|stopped
    dates: Mapped[str | None] = mapped_column(String(200))
    records_fetched: Mapped[int] = mapped_column(Integer, default=0)
    records_new: Mapped[int] = mapped_column(Integer, default=0)
    records_updated: Mapped[int] = mapped_column(Integer, default=0)
    error: Mapped[str | None] = mapped_column(Text)
    resume_count: Mapped[int] = mapped_column(Integer, default=0, server_default="0")  # số lần server tự tiếp tục job này sau khi bị ngắt (tối đa SYNC_MAX_RESUME)
    done_through: Mapped[date | None] = mapped_column(Date)  # ngày cuối đã xử lý xong của lần đồng bộ khoảng ngày → tiếp tục từ ngày kế tiếp


class ActivityLog(Base):
    """One row per user action: every API request (kind='api') and UI events reported by the frontend (kind='ui')."""
    __tablename__ = "activity_logs"
    id: Mapped[int] = mapped_column(primary_key=True)
    ts: Mapped[datetime] = mapped_column(DateTime, default=now, index=True)
    kind: Mapped[str] = mapped_column(String(10), default="api", index=True)  # api | ui | auth
    user: Mapped[str | None] = mapped_column(String(60), index=True)
    sid: Mapped[str | None] = mapped_column(String(32))
    ip: Mapped[str | None] = mapped_column(String(64))
    method: Mapped[str | None] = mapped_column(String(8))
    path: Mapped[str | None] = mapped_column(String(300))
    query: Mapped[str | None] = mapped_column(String(1000))
    status: Mapped[int | None] = mapped_column(Integer, index=True)
    duration_ms: Mapped[int | None] = mapped_column(Integer)
    action: Mapped[str | None] = mapped_column(String(80), index=True)  # e.g. login, export.xlsx, view.dash
    detail: Mapped[str | None] = mapped_column(Text)


class Issue(Base):
    __tablename__ = "issues"
    id: Mapped[int] = mapped_column(primary_key=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=now, index=True)
    updated_at: Mapped[datetime] = mapped_column(DateTime, default=now)
    resolved_at: Mapped[datetime | None] = mapped_column(DateTime)
    reporter: Mapped[str | None] = mapped_column(String(60))
    kind: Mapped[str] = mapped_column(String(12), default="issue")  # issue | help
    title: Mapped[str] = mapped_column(String(200))
    description: Mapped[str | None] = mapped_column(Text)
    page: Mapped[str | None] = mapped_column(String(60))  # tab the user was on
    context: Mapped[str | None] = mapped_column(Text)  # JSON: filters, user agent, ...
    status: Mapped[str] = mapped_column(String(12), default="open", index=True)  # open | in_progress | resolved | closed
    priority: Mapped[str] = mapped_column(String(10), default="normal")  # low | normal | high | urgent
    notes: Mapped[list["IssueNote"]] = relationship(cascade="all, delete-orphan", order_by="IssueNote.id")


class IssueNote(Base):
    __tablename__ = "issue_notes"
    id: Mapped[int] = mapped_column(primary_key=True)
    issue_id: Mapped[int] = mapped_column(ForeignKey("issues.id", ondelete="CASCADE"), index=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=now)
    author: Mapped[str | None] = mapped_column(String(60))
    body: Mapped[str] = mapped_column(Text)
