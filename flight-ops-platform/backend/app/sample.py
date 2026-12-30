"""Deterministic SAMPLE data (source='sample'). NOT real flights."""
import random
from datetime import date, datetime, timedelta
from sqlalchemy.orm import Session
from . import models as m
from .normalize import reference
from .service import upsert_record, Result

AIRLINES = ["Vietnam Airlines", "VietJet Air", "Bamboo Airways", "Jeju Air", "Korean Air", "China Southern",
            "Aeroflot", "Azur Air", "AirAsia", "Thai Lion Air"]
PFX = ["VN", "VJ", "QH", "7C", "KE", "CZ", "SU", "ZF", "AK", "SL"]


def seed_sample(db: Session, start: date, end: date, seed=42, per_day=36) -> Result:
    rnd = random.Random(seed)
    ref = list(reference().items())
    dom = [r for r in ref if r[1][2] == "Việt Nam"]
    intl = [r for r in ref if r[1][2] != "Việt Nam"]
    res = Result()
    d = start
    while d <= end:
        for _ in range(per_day):
            i = rnd.randrange(len(AIRLINES))
            iata, _info = rnd.choice(dom if rnd.random() < .55 else intl)
            sched = datetime(d.year, d.month, d.day, rnd.randrange(0, 24), rnd.choice([0, 15, 30, 45]))
            delay = rnd.choice([0, 0, 0, 10, 25, 50])
            upsert_record(db, dict(flight_number=f"{PFX[i]}{rnd.randrange(100, 999)}", airline=AIRLINES[i],
                                   route=f"{iata}-CXR", city=_info[1], scheduled=sched.isoformat(),
                                   estimated=(sched + timedelta(minutes=delay)).isoformat(),
                                   status=rnd.choice(["Landed", "Landed", "Scheduled", "Delayed", "Cancelled"])),
                          "sample", res)
        d += timedelta(days=1)
    db.commit()
    return res
