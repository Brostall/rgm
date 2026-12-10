from datetime import date, datetime
from typing import Annotated
from zoneinfo import ZoneInfo

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import Select, func, or_, select
from sqlalchemy.orm import Session

from app.db import get_db
from app.geo import SPB_MAX_LAT, SPB_MAX_LON, SPB_MIN_LAT, SPB_MIN_LON
from app.models import Event

router = APIRouter()
MOSCOW = ZoneInfo("Europe/Moscow")


def _apply_filters(
    stmt: Select,
    *,
    category: str | None,
    district: str | None,
    is_free: bool | None,
    q: str | None,
    day: date | None,
) -> Select:
    if category and category != "all":
        stmt = stmt.where(Event.category == category)
    if district:
        stmt = stmt.where(Event.district == district)
    if is_free is not None:
        stmt = stmt.where(Event.is_free.is_(is_free))
    if q:
        pattern = f"%{q}%"
        stmt = stmt.where(
            or_(
                Event.title.ilike(pattern),
                Event.description.ilike(pattern),
                Event.address.ilike(pattern),
            )
        )
    if day is not None:
        start = datetime(day.year, day.month, day.day, tzinfo=MOSCOW)
        from datetime import timedelta

        end = start + timedelta(days=1)
        stmt = stmt.where(Event.starts_at >= start, Event.starts_at < end)
    return stmt


def _iso_moscow(value: datetime | None) -> str | None:
    if value is None:
        return None
    if value.tzinfo is None:
        value = value.replace(tzinfo=MOSCOW)
    return value.astimezone(MOSCOW).isoformat()


def _as_dict(event: Event) -> dict:
    return {
        "id": event.id,
        "source": event.source,
        "external_id": event.external_id,
        "title": event.title,
        "description": event.description,
        "category": event.category,
        "starts_at": _iso_moscow(event.starts_at),
        "ends_at": _iso_moscow(event.ends_at),
        "is_free": event.is_free,
        "price_min": event.price_min,
        "price_max": event.price_max,
        "address": event.address,
        "lat": event.lat,
        "lon": event.lon,
        "district": event.district,
        "url": event.url,
        "image_url": event.image_url,
    }


@router.get("/api/events")
def list_events(
    db: Annotated[Session, Depends(get_db)],
    category: str | None = None,
    district: str | None = None,
    is_free: bool | None = None,
    q: str | None = None,
    day: date | None = None,
    limit: Annotated[int, Query(ge=1, le=200)] = 50,
    offset: Annotated[int, Query(ge=0)] = 0,
) -> dict:
    filters = dict(category=category, district=district, is_free=is_free, q=q, day=day)
    total_stmt = _apply_filters(select(func.count()).select_from(Event), **filters)
    items_stmt = (
        _apply_filters(select(Event), **filters)
        .order_by(Event.starts_at.asc().nullslast(), Event.id.asc())
        .limit(limit)
        .offset(offset)
    )
    total = db.scalar(total_stmt) or 0
    values = [_as_dict(row) for row in db.scalars(items_stmt)]
    return {"total": total, "values": values}


@router.get("/api/events/geo")
def events_geo(
    db: Annotated[Session, Depends(get_db)],
    category: str | None = None,
    district: str | None = None,
    is_free: bool | None = None,
    q: str | None = None,
    day: date | None = None,
) -> dict:
    stmt = select(Event).where(
        Event.lat.is_not(None),
        Event.lon.is_not(None),
        Event.lat >= SPB_MIN_LAT,
        Event.lat <= SPB_MAX_LAT,
        Event.lon >= SPB_MIN_LON,
        Event.lon <= SPB_MAX_LON,
    )
    stmt = _apply_filters(
        stmt, category=category, district=district, is_free=is_free, q=q, day=day
    )
    features = []
    for event in db.scalars(stmt):
        features.append(
            {
                "type": "Feature",
                "id": event.id,
                "geometry": {
                    "type": "Point",
                    "coordinates": [event.lon, event.lat],
                },
                "properties": {
                    "id": event.id,
                    "title": event.title,
                    "category": event.category,
                    "address": event.address,
                    "starts_at": _iso_moscow(event.starts_at),
                    "is_free": event.is_free,
                    "url": event.url,
                    "image_url": event.image_url,
                    "lat": event.lat,
                    "lon": event.lon,
                },
            }
        )
    return {"type": "FeatureCollection", "features": features}


@router.get("/api/events/{event_id}")
def get_event(event_id: int, db: Annotated[Session, Depends(get_db)]) -> dict:
    event = db.get(Event, event_id)
    if event is None:
        raise HTTPException(status_code=404, detail="Event not found")
    return _as_dict(event)
