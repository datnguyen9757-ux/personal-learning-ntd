from dataclasses import dataclass, replace
from datetime import date, timedelta
from collections import defaultdict
from sqlalchemy import select, func, and_, or_
from sqlalchemy.orm import Session
from . import models as m

UNKNOWN = "Chưa xác định"
HOME = "Việt Nam"
IRREGULAR = ("cancel", "delay")  # status keywords shown separately and never counted in totals


@dataclass
class Filters:
    date_from: date | None = None
    date_to: date | None = None
    country: str | None = None
    city: str | None = None
    airport: str | None = None
    airline: str | None = None
    flight_number: str | None = None
    granularity: str = "day"  # day|week|month|quarter|year
    exclude_irregular: bool = True  # reports ignore cancelled + delayed flights (status contains "cancel"/"delay"); the flight list opts out
    status: str | None = None  # exact Flight.status, or UNKNOWN for NULL

    def describe(self) -> list[tuple[str, str]]:
        out = [("Không tính chuyến hủy/hoãn", "có" if self.exclude_irregular and not self.status else "không"), ("Khoảng ngày", f"{self.date_from or '…'} → {self.date_to or '…'}"),
               ("Chi tiết thời gian (granularity)", self.granularity)]
        for k, lab in [("country", "Quốc gia"), ("city", "Thành phố"), ("airport", "Sân bay"),
                       ("airline", "Hãng bay"), ("flight_number", "Số hiệu"), ("status", "Trạng thái")]:
            if getattr(self, k):
                out.append((lab, getattr(self, k)))
        return out


def base(cols):
    return (select(*cols).select_from(m.Flight)
            .join(m.Airport, m.Airport.id == m.Flight.origin_airport_id)
            .outerjoin(m.City, m.City.id == m.Airport.city_id)
            .outerjoin(m.Country, m.Country.id == m.City.country_id)
            .outerjoin(m.Airline, m.Airline.id == m.Flight.airline_id))


def apply(stmt, f: Filters):
    c = []
    if f.date_from: c.append(m.Flight.arrival_date >= f.date_from)
    if f.date_to: c.append(m.Flight.arrival_date <= f.date_to)
    if f.country:
        c.append(m.Country.id.is_(None) if f.country == UNKNOWN else m.Country.name == f.country)
    if f.city: c.append(m.City.name == f.city)
    if f.airport: c.append(m.Airport.name == f.airport)
    if f.airline: c.append(m.Airline.name == f.airline)
    if f.exclude_irregular and not f.status:
        c.append(or_(m.Flight.status.is_(None), and_(*[~m.Flight.status.ilike(f"%{k}%") for k in IRREGULAR])))
    if f.status: c.append(m.Flight.status.is_(None) if f.status == UNKNOWN else m.Flight.status == f.status)
    if f.flight_number: c.append(m.Flight.flight_number.like(f"%{f.flight_number.upper().replace(' ', '')}%"))
    return stmt.where(and_(*c)) if c else stmt


def bucket(d: date, g: str) -> str:
    if g == "week":
        iso = d.isocalendar(); return f"{iso[0]}-W{iso[1]:02d}"
    if g == "month": return d.strftime("%Y-%m")
    if g == "quarter": return f"{d.year}-Q{(d.month - 1) // 3 + 1}"
    if g == "year": return str(d.year)
    return d.isoformat()


def summary(db: Session, f: Filters) -> dict:
    row = db.execute(apply(base([
        func.count(m.Flight.id), func.count(func.distinct(m.Country.id)), func.count(func.distinct(m.City.id)),
        func.count(func.distinct(m.Airline.id)), func.count(func.distinct(m.Flight.arrival_date)),
        func.min(m.Flight.arrival_date), func.max(m.Flight.arrival_date)]), f)).one()
    total, countries, cities, airlines, days_with, dmin, dmax = row
    intl = db.scalar(apply(base([func.count(m.Flight.id)]), f).where(m.Country.name.is_not(None), m.Country.name != HOME)) or 0
    unknown = db.scalar(apply(base([func.count(m.Flight.id)]), f).where(m.Country.id.is_(None))) or 0
    # cancelled flights: shown for information, never part of the totals (unless the status filter targets them)
    cnt = lambda k: 0 if f.status else (db.scalar(apply(base([func.count(m.Flight.id)]), replace(f, exclude_irregular=False)).where(m.Flight.status.ilike(f"%{k}%"))) or 0)
    cancelled, delayed = cnt("cancel"), cnt("delay")
    lo, hi = f.date_from or dmin, f.date_to or dmax
    span = ((hi - lo).days + 1) if lo and hi else 0
    return dict(total_flights=total, cancelled_flights=cancelled, delayed_flights=delayed, international_flights=intl, unknown_country_flights=unknown,
                countries=countries, cities=cities, airlines=airlines, days_with_data=days_with, span_days=span,
                avg_per_day=round(total / span, 2) if span else 0,
                first_date=dmin, last_date=dmax, has_sample=bool(db.scalar(select(func.count()).select_from(m.Flight).where(m.Flight.source == "sample"))))


def timeseries(db: Session, f: Filters, g: str | None = None) -> list[dict]:
    g = g or f.granularity
    rows = db.execute(apply(base([m.Flight.arrival_date, func.count(m.Flight.id)]), f).group_by(m.Flight.arrival_date)).all()
    acc: dict[str, int] = {}
    for d, n in rows:
        k = bucket(d, g); acc[k] = acc.get(k, 0) + n
    return [dict(period=k, flights=acc[k]) for k in sorted(acc)]


def _grouped(db, f, label, extra=()):
    lab = func.coalesce(label, UNKNOWN)
    stmt = apply(base([lab.label("name"), func.count(m.Flight.id).label("flights"), *extra]), f).group_by(lab).order_by(func.count(m.Flight.id).desc(), lab)
    return stmt


def by_country(db, f, limit=None):
    tot = summary(db, f)["total_flights"] or 1
    s = _grouped(db, f, m.Country.name, [func.count(func.distinct(m.City.id)).label("cities")])
    if limit: s = s.limit(limit)
    return [dict(name=n, flights=c, cities=ci, share=round(c / tot * 100, 2)) for n, c, ci in db.execute(s).all()]


def by_city(db, f, limit=None):
    s = _grouped(db, f, m.City.name, [func.coalesce(m.Country.name, UNKNOWN)]).group_by(func.coalesce(m.Country.name, UNKNOWN))
    if limit: s = s.limit(limit)
    return [dict(name=n, flights=c, country=co) for n, c, co in db.execute(s).all()]


def by_airline(db, f, limit=None):
    tot = summary(db, f)["total_flights"] or 1
    s = _grouped(db, f, m.Airline.name)
    if limit: s = s.limit(limit)
    return [dict(name=n, flights=c, share=round(c / tot * 100, 2)) for n, c in db.execute(s).all()]


def by_status(db, f):
    lab = func.coalesce(m.Flight.status, UNKNOWN)
    stmt = apply(base([lab.label("name"), func.count(m.Flight.id)]), replace(f, exclude_irregular=False)).group_by(lab).order_by(func.count(m.Flight.id).desc())
    return [dict(name=n, flights=c) for n, c in db.execute(stmt).all()]


def shift_year(d: date, y: int) -> date:
    try: return d.replace(year=d.year + y)
    except ValueError: return d.replace(year=d.year + y, day=28)


def _pct(a, b):
    return None if not b else round((a - b) / b * 100, 2)


def compare_periods(db, f: Filters, a_from, a_to, b_from=None, b_to=None) -> dict:
    """Period A vs B (default B = A shifted back one year = year-over-year)."""
    b_from = b_from or shift_year(a_from, -1); b_to = b_to or shift_year(a_to, -1)
    def sub(lo, hi):
        g = Filters(**{**f.__dict__, "date_from": lo, "date_to": hi})
        return summary(db, g), {r["name"]: r["flights"] for r in by_country(db, g)}
    sa, ca = sub(a_from, a_to); sb, cb = sub(b_from, b_to)
    names = sorted(set(ca) | set(cb), key=lambda n: -(ca.get(n, 0) + cb.get(n, 0)))
    return dict(a=dict(date_from=a_from, date_to=a_to, total=sa["total_flights"], international=sa["international_flights"]),
                b=dict(date_from=b_from, date_to=b_to, total=sb["total_flights"], international=sb["international_flights"]),
                growth_pct=_pct(sa["total_flights"], sb["total_flights"]),
                countries=[dict(name=n, a=ca.get(n, 0), b=cb.get(n, 0), growth_pct=_pct(ca.get(n, 0), cb.get(n, 0))) for n in names])


def growth(series: list[dict]) -> list[dict]:
    out, prev = [], None
    for r in series:
        out.append({**r, "growth_pct": _pct(r["flights"], prev) if prev is not None else None}); prev = r["flights"]
    return out


def options(db: Session) -> dict:
    q = lambda col, join=None: [r[0] for r in db.execute(select(col).distinct().where(col.is_not(None)).order_by(col)).all()]
    return dict(countries=q(m.Country.name) + [UNKNOWN], cities=q(m.City.name), airports=q(m.Airport.name),
                airlines=q(m.Airline.name), date_min=db.scalar(select(func.min(m.Flight.arrival_date))),
                date_max=db.scalar(select(func.max(m.Flight.arrival_date))),
                statuses=q(m.Flight.status) + ([UNKNOWN] if db.scalar(select(func.count()).select_from(m.Flight).where(m.Flight.status.is_(None))) else []))


def flights_query(f: Filters):
    return apply(base([m.Flight, m.Airport.name.label("airport"), m.City.name.label("city"),
                       m.Country.name.label("country"), m.Airline.name.label("airline")]), f)


# ───────────── Sales & marketing views (flight counts are a demand proxy, not guest numbers) ─────────────
GROW, DROP = 20.0, -20.0  # ±% thresholds for the "tăng nhanh" / "suy giảm" tiers


def _counts(db, f: Filters, by: str) -> dict:
    if by == "country": cols = [func.coalesce(m.Country.name, UNKNOWN)]
    elif by == "city": cols = [func.coalesce(m.City.name, UNKNOWN), func.coalesce(m.Country.name, UNKNOWN)]
    elif by == "airline": cols = [func.coalesce(m.Airline.name, UNKNOWN)]
    else: raise ValueError("by phải là country|city|airline")
    rows = db.execute(apply(base([*cols, func.count(m.Flight.id)]), f).group_by(*cols)).all()
    return {(r[0], r[1] if by == "city" else ""): r[-1] for r in rows}


def _tier(c, p, y):
    if c == 0: return "lost"
    if p == 0 and y == 0: return "new"
    g = _pct(c, y) if y else _pct(c, p)
    return "hot" if g is not None and g >= GROW else "down" if g is not None and g <= DROP else "stable"


def markets(db, f: Filters, by: str, lo: date, hi: date, prev: tuple[date, date] | None = None) -> dict:
    """Per country / city / airline: this period vs the previous period vs the same period last year.
    Previous period defaults to the equal-length range right before; `prev` lets the caller pick e.g. the previous calendar month/quarter."""
    n = (hi - lo).days + 1
    pl, ph = prev or (lo - timedelta(days=n), lo - timedelta(days=1))
    yl, yh = shift_year(lo, -1), shift_year(hi, -1)
    at = lambda a, b: _counts(db, replace(f, date_from=a, date_to=b), by)
    cur, prev, yoy = at(lo, hi), at(pl, ph), at(yl, yh)
    tc, tp, ty = sum(cur.values()), sum(prev.values()), sum(yoy.values())
    rows = []
    for k in set(cur) | set(prev) | set(yoy):
        c, p, y = cur.get(k, 0), prev.get(k, 0), yoy.get(k, 0)
        rows.append(dict(name=k[0], country=k[1] or None, flights=c, share=round(c / tc * 100, 2) if tc else 0, per_day=round(c / n, 2),
                         prev=p, prev_diff=c - p, prev_pct=_pct(c, p), yoy=y, yoy_diff=c - y, yoy_pct=_pct(c, y), status=_tier(c, p, y)))
    rows.sort(key=lambda r: (-r["flights"], -r["prev"], r["name"]))
    top = sorted(cur.values(), reverse=True)
    summ = dict(total=tc, prev=tp, prev_pct=_pct(tc, tp), yoy=ty, yoy_pct=_pct(tc, ty), yoy_available=ty > 0, n=len([1 for v in cur.values() if v]),
                n_new=sum(r["status"] == "new" for r in rows), n_lost=sum(r["status"] == "lost" for r in rows),
                top1_share=round(top[0] / tc * 100, 1) if tc else 0, top3_share=round(sum(top[:3]) / tc * 100, 1) if tc else 0,
                top1_name=next((r["name"] for r in rows if r["flights"] == (top[0] if top else -1)), None))
    if by == "country":
        intl = lambda d: sum(v for k, v in d.items() if k[0] not in (HOME, UNKNOWN))
        summ.update(intl=intl(cur), intl_prev=intl(prev), intl_yoy=intl(yoy), intl_share=round(intl(cur) / tc * 100, 1) if tc else 0)
    return dict(by=by, date_from=lo, date_to=hi, days=n, prev_from=pl, prev_to=ph, yoy_from=yl, yoy_to=yh, summary=summ, rows=rows)


def seasonality(db, f: Filters, min_days: int = 7) -> dict:
    """Month × year matrix of flights per active day, plus a seasonal index (100 = average month)."""
    per_day = db.execute(apply(base([m.Flight.arrival_date, func.count(m.Flight.id)]), f).group_by(m.Flight.arrival_date)).all()
    cell: dict = defaultdict(lambda: [0, 0])
    for d, c in per_day:
        x = cell[(d.year, d.month)]; x[0] += c; x[1] += 1
    cells = [dict(year=y, month=mo, flights=v[0], days=v[1], per_day=round(v[0] / v[1], 2), partial=v[1] < min_days) for (y, mo), v in sorted(cell.items())]
    by_m: dict = defaultdict(list)
    for c in cells:
        if not c["partial"]: by_m[c["month"]].append(c["per_day"])
    avg = {mo: sum(v) / len(v) for mo, v in by_m.items()}
    base_avg = sum(avg.values()) / len(avg) if avg else 0
    months = [dict(month=mo, avg_per_day=round(avg[mo], 2) if mo in avg else None, years=len(by_m.get(mo, [])),
                   index=round(avg[mo] / base_avg * 100) if mo in avg and base_avg else None) for mo in range(1, 13)]
    ranked = sorted((x for x in months if x["index"] is not None), key=lambda x: -x["index"])
    return dict(years=sorted({c["year"] for c in cells}), cells=cells, months=months, min_days=min_days,
                peak=[x["month"] for x in ranked[:3]], low=[x["month"] for x in ranked[::-1][:3]] if len(ranked) > 3 else [])


def weekday_hour(db, f: Filters) -> dict:
    """Average flights by weekday and scheduled hour (Mon=0). Averages divide by the number of such days present in the data."""
    rows = db.execute(apply(base([m.Flight.arrival_date, m.Flight.scheduled_at]), f)).all()
    days_w: dict = defaultdict(set); tot_w = [0] * 7; hr = [0] * 24; heat = [[0] * 24 for _ in range(7)]; dates = set()
    for d, t in rows:
        w = d.weekday(); days_w[w].add(d); dates.add(d); tot_w[w] += 1
        if t is not None: hr[t.hour] += 1; heat[w][t.hour] += 1
    nd = len(dates)
    weekday = [dict(weekday=w, flights=tot_w[w], days=len(days_w[w]), avg=round(tot_w[w] / len(days_w[w]), 2) if days_w[w] else None) for w in range(7)]
    hours = [dict(hour=h, flights=hr[h], avg=round(hr[h] / nd, 2) if nd else None) for h in range(24)]
    hm = [[round(heat[w][h] / len(days_w[w]), 2) if days_w[w] else 0 for h in range(24)] for w in range(7)]
    return dict(days=nd, weekday=weekday, hours=hours, heatmap=hm)
