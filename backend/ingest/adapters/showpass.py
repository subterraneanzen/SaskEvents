"""Showpass public discovery API (Black Cat Tavern, Capitol Music Club, Coors Event Centre and promoters' shows).

https://www.showpass.com/api/public/discovery/ is the public JSON that Showpass's own discovery pages and embed
widgets load. robots.txt on www.showpass.com explicitly allows /api/ for generic agents.

In Showpass, `venue` is the organiser that sells the tickets (a venue's own account or a promoter such as StepKid
Events); `location` is where the show happens. Black Cat Tavern's touring shows are mostly sold by promoters, so we
search by city (`q=saskatoon` matches the location) plus the organiser ids listed in the source options, and keep only
events whose location is in one of the configured cities. Venue matching then uses the location's name, street
address and coordinates.
"""
from __future__ import annotations

from datetime import date, datetime
from typing import Optional
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

from ..models import Performer, RawEvent
from ..normalize import detect_status, parse_age, parse_doors, unescape_all

DISCOVERY_URL = "https://www.showpass.com/api/public/discovery/"
_CATEGORY_HINT = {"music": "live_music", "comedy": "comedy", "arts_and_theatres": "arts_culture",
                  "sports": "sports", "family": "community", "festivals": "festival", "nightlife": None}


def _fmt(x: float) -> str:
    return f"${int(x)}" if x == int(x) else f"${x:.2f}"


def _prices(ev: dict) -> list[float]:
    out = []
    for s in ev.get("sub_items") or []:
        try:
            out.append(float(s.get("price")))
        except (TypeError, ValueError):
            continue
    return out


def _position(loc: dict) -> tuple[Optional[float], Optional[float]]:
    try:
        lat, lon = (float(x) for x in (loc.get("position") or "").split(","))
        return lat, lon
    except ValueError:
        return None, None


def _zone(name: Optional[str]) -> ZoneInfo:
    # Some organisers use legacy names (Canada/Central) that slim tz databases lack; Saskatoon never changes offset.
    try:
        return ZoneInfo(name or "America/Regina")
    except (ZoneInfoNotFoundError, ValueError):
        return ZoneInfo("America/Regina")


def parse_results(results: list[dict], source: dict, today: Optional[date] = None) -> list[RawEvent]:
    today = today or date.today()
    opts = source.get("options", {})
    cities = {c.lower() for c in opts.get("cities", ["Saskatoon"])}
    out: list[RawEvent] = []
    for ev in results:
        loc = ev.get("location") or {}
        if (loc.get("city") or "").strip().lower() not in cities:
            continue
        if ev.get("virtual_type") or ev.get("date_time_to_be_determined"):
            continue
        if ev.get("status") not in (None, "sp_event_active"):
            continue
        title = (unescape_all(ev.get("name")) or "").strip()
        start = ev.get("starts_on")
        if not title or not start:
            continue
        tz = _zone(ev.get("timezone"))
        try:
            s = datetime.fromisoformat(start.replace("Z", "+00:00")).astimezone(tz)
        except ValueError:
            continue
        if s.date() < today:
            continue
        end_date = end_time = None
        if ev.get("ends_on") and not ev.get("is_recurring"):
            try:
                e = datetime.fromisoformat(ev["ends_on"].replace("Z", "+00:00")).astimezone(tz)
                # Late shows end after midnight; only keep a real multi-day span.
                if (e.date() - s.date()).days >= 1 and e.hour >= 6:
                    end_date = e.date()
            except ValueError:
                pass
        desc = (ev.get("description_without_html") or "").strip() or None
        prices = _prices(ev)
        pt = None
        if prices:
            lo, hi = min(prices), max(prices)
            pt = _fmt(lo) + (f"–{_fmt(hi)}" if hi != lo else "") + " + fees"
        lat, lon = _position(loc)
        cats = ev.get("categories") or []
        hint = next((_CATEGORY_HINT[c] for c in cats if _CATEGORY_HINT.get(c)), None)
        tags = ["sold_out"] if (ev.get("sold_out") or ev.get("inventory_sold_out")) else []
        url = ev.get("frontend_details_url") or f"https://www.showpass.com/{ev.get('slug')}/"
        out.append(RawEvent(
            source_id=source["id"],
            source_key=str(ev.get("uuid") or ev.get("item_id") or ev.get("slug")),
            source_url=url,
            title=title,
            start_date=s.date(),
            start_time=s.time().replace(second=0, microsecond=0),
            end_date=end_date, end_time=end_time,
            description=desc,
            venue_name=loc.get("name"),
            venue_address=", ".join(x for x in [loc.get("street_name"), loc.get("city"), "SK", loc.get("postal_code")] if x) or None,
            venue_locality=loc.get("city"),
            venue_lat=lat, venue_lon=lon,
            image_url=ev.get("image") or ev.get("image_banner"),
            ticket_url=ev.get("external_link") or url,
            price_text=pt, price_min=min(prices) if prices else None, price_max=max(prices) if prices else None,
            is_free=(max(prices) == 0) if prices else None,
            age_text=parse_age(desc, title),
            doors_time=parse_doors(desc),
            performers=[Performer(name=a["name"]) for a in (ev.get("artists") or []) if a.get("name")],
            category_hint=hint,
            tags=tags,
            status=detect_status(title),
        ))
    return out


def fetch(source: dict, fetcher, today=None) -> list[RawEvent]:
    opts = source.get("options", {})
    queries = [{"q": q} for q in opts.get("queries", ["saskatoon"])] + [{"venue": v} for v in opts.get("organizerIds", [])]
    max_pages = int(opts.get("maxPages", 5))
    seen: set[str] = set()
    out: list[RawEvent] = []
    for q in queries:
        url, params, pages = DISCOVERY_URL, {**q, "page_size": 100}, 0
        while url and pages < max_pages:
            data = fetcher.get(url, params=params).json()
            for e in parse_results(data.get("results") or [], source, today=today):
                if e.source_key not in seen:
                    seen.add(e.source_key)
                    out.append(e)
            url, params, pages = data.get("next"), None, pages + 1
    return out
