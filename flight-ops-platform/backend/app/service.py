"""Upsert logic shared by collector, import and sample seeding."""
from dataclasses import dataclass
from datetime import datetime
from sqlalchemy import select
from sqlalchemy.orm import Session
from . import models as m
from .normalize import (norm_flight_number, norm_airline, parse_dt, resolve_origin, clean)


def _get_country(db, name):
    if not name:
        return None
    c = db.scalar(select(m.Country).where(m.Country.name == name))
    if not c:
        c = m.Country(name=name); db.add(c); db.flush()
    return c


def _get_city(db, name, country):
    if not name:
        return None
    cid = country.id if country else None
    c = db.scalar(select(m.City).where(m.City.name == name, m.City.country_id == cid))
    if not c:
        c = m.City(name=name, country_id=cid); db.add(c); db.flush()
    return c


def _get_airport(db, o):
    a = db.scalar(select(m.Airport).where(m.Airport.name == o["airport"]))
    if not a:
        country = _get_country(db, o["country"])
        city = _get_city(db, o["city"], country)
        a = m.Airport(iata=o["iata"], name=o["airport"], city_id=city.id if city else None)
        db.add(a); db.flush()
    return a


def _get_airline(db, name):
    name = norm_airline(name)
    if not name:
        return None
    a = db.scalar(select(m.Airline).where(m.Airline.name == name))
    if not a:
        a = m.Airline(name=name); db.add(a); db.flush()
    return a


@dataclass
class Result:
    new: int = 0
    updated: int = 0
    unchanged: int = 0
    skipped: int = 0


def upsert_record(db: Session, rec: dict, source: str, res: Result, collected_at=None):
    """rec keys: flight_number, airline, route, city, scheduled, estimated, status, terminal."""
    collected_at = collected_at or datetime.now()
    fn = norm_flight_number(rec.get("flight_number"))
    sched = parse_dt(rec.get("scheduled"))
    if not fn or not sched:
        res.skipped += 1
        return None
    est = parse_dt(rec.get("estimated"))
    status = clean(rec.get("status"))
    airport = _get_airport(db, resolve_origin(rec.get("route"), rec.get("city"), rec.get("country"), rec.get("airport_name")))
    airline = _get_airline(db, rec.get("airline"))
    f = db.scalar(select(m.Flight).where(m.Flight.flight_number == fn, m.Flight.arrival_date == sched.date(),
                                         m.Flight.origin_airport_id == airport.id))
    if f is None:
        f = m.Flight(flight_number=fn, arrival_date=sched.date(), origin_airport_id=airport.id,
                     airline_id=airline.id if airline else None, scheduled_at=sched, estimated_at=est,
                     status=status, terminal=clean(rec.get("terminal")), source=source,
                     collected_at=collected_at, updated_at=collected_at)
        db.add(f); db.flush()
        db.add(m.FlightSnapshot(flight_id=f.id, status=status, estimated_at=est, collected_at=collected_at))
        res.new += 1
    else:
        changed = (f.status != status) or (f.estimated_at != est) or (f.scheduled_at != sched)
        if changed:
            f.status, f.estimated_at, f.scheduled_at = status, est, sched
            f.updated_at = collected_at
            db.add(m.FlightSnapshot(flight_id=f.id, status=status, estimated_at=est, collected_at=collected_at))
            res.updated += 1
        else:
            res.unchanged += 1
        if airline and f.airline_id is None:
            f.airline_id = airline.id
        f.collected_at = collected_at
    return f
