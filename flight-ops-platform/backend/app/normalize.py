import csv, re
from datetime import datetime, timezone, timedelta
from functools import lru_cache
from pathlib import Path

DATA_DIR = Path(__file__).resolve().parent.parent / "data"   # các file <ngày>.json: snapshot dữ liệu nguồn do người dùng cung cấp
VN_TZ = timezone(timedelta(hours=7))
UNKNOWN_AIRPORT = "Chưa xác định"

AIRLINE_ALIASES = {  # alias (lowercase) -> canonical
    "vietnam airline": "Vietnam Airlines", "vna": "Vietnam Airlines", "vietjet": "VietJet Air",
    "vietjet air": "VietJet Air", "bamboo": "Bamboo Airways", "vietravel": "Vietravel Airlines",
}


def clean(s):
    if s is None:
        return None
    s = re.sub(r"\s+", " ", str(s)).strip()
    return s or None


def norm_flight_number(s):
    s = clean(s)
    return re.sub(r"\s+", "", s).upper() if s else None


def norm_airline(s):
    s = clean(s)
    if not s:
        return None
    return AIRLINE_ALIASES.get(s.lower(), s if not s.isupper() or len(s) <= 3 else s.title())


@lru_cache
def reference():
    """IATA -> (airport, city, country), học từ chính các file data/*.json (trường Route/AirportName/City/Country của nguồn). Không còn bảng tham chiếu tĩnh."""
    import json
    out, votes = {}, {}
    for f in sorted(DATA_DIR.glob("*.json")):
        try:
            items = json.loads(f.read_text(encoding="utf8"))
        except (OSError, ValueError):
            continue
        for it in items if isinstance(items, list) else []:
            iata = clean(it.get("Route")); country = nice(it.get("Country")); city = nice(it.get("City")); airport = nice(it.get("AirportName"))
            if not (iata and re.fullmatch(r"[A-Za-z]{3}", iata) and country and city):
                continue
            country = COUNTRY_ALIASES.get(country.lower(), country)
            votes.setdefault(iata.upper(), {}).setdefault((airport or f"{city} ({iata.upper()})", city, country), 0)
            votes[iata.upper()][(airport or f"{city} ({iata.upper()})", city, country)] += 1
    for iata, c in votes.items():
        out[iata] = max(c, key=c.get)
    return out


@lru_cache
def city_index():
    idx = {}
    for iata, (_, city, country) in reference().items():
        idx.setdefault(city.lower(), (iata, country))
    return idx


def parse_dt(v):
    """Parse ISO-ish string -> naive local (UTC+7) datetime."""
    if not v:
        return None
    if isinstance(v, datetime):
        d = v
    else:
        s = str(v).strip().replace("Z", "+00:00")
        try:
            d = datetime.fromisoformat(s)
        except ValueError:
            return None
    if d.year < 1900:  # source sentinel (frontend checks isYear1753)
        return None
    if d.tzinfo:
        d = d.astimezone(VN_TZ).replace(tzinfo=None)
    return d


COUNTRY_ALIASES = {"vietnam": "Việt Nam", "viet nam": "Việt Nam", "russian federation": "Russian Federation"}


def nice(s):
    """Title-case names the source sends in ALL CAPS (keeps mixed-case as is)."""
    s = clean(s)
    if not s:
        return None
    s = s.strip(" -")
    if s.isupper():
        s = re.sub(r"'S\b", "'s", s.title())
    return s


def resolve_origin(route, city, country=None, airport=None):
    """Return dict(iata, airport, city, country). country comes from the source when given,
    else only from the static reference data, else None."""
    route, city = clean(route), nice(city)
    if country or airport:
        iata = route.upper() if route and re.fullmatch(r"[A-Za-z]{3}", route) else None
        a = nice(airport) or (f"{city} ({iata})" if city and iata else city or route or UNKNOWN_AIRPORT)
        return dict(iata=iata, airport=a, city=city, country=COUNTRY_ALIASES.get((nice(country) or "").lower(), nice(country)))
    iata = None
    if route:
        for tok in re.findall(r"\b[A-Za-z]{3}\b", route):
            if tok.upper() != "CXR":
                iata = tok.upper()
                break
    if not iata and city and city.lower() in city_index():
        iata = city_index()[city.lower()][0]
    ref = reference().get(iata) if iata else None
    if ref:
        return dict(iata=iata, airport=ref[0], city=ref[1], country=ref[2])
    return dict(iata=iata, airport=(f"{city} ({iata})" if city and iata else city or route or UNKNOWN_AIRPORT),
                city=city, country=None)
