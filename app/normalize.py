from __future__ import annotations

import re
import unicodedata
from datetime import datetime
from typing import Any
from zoneinfo import ZoneInfo

from app.geo import in_spb_bbox, parse_timepad_coordinates

MOSCOW = ZoneInfo("Europe/Moscow")

CATEGORIES = frozenset({"concert", "lecture", "exhibition", "other"})

_CONCERT = ("концерт", "музык", "клуб", "DJ", "джаз", "рок", "фестиваль")
_LECTURE = ("лекци", "семинар", "мастер-класс", "обучен", "тренинг", "конференц", "meetup")
_EXHIBITION = ("выставк", "экспозиц", "музей", "галере", "вернисаж")

_DISTRICT_RE = re.compile(
    r"(адмиралтейский|василеостровский|выборгский|калининский|кировский|"
    r"колпинский|красногвардейский|красносельский|кронштадтский|курортный|"
    r"московский|невский|петроградский|петродворцовый|приморский|"
    r"пушкинский|фрунзенский|центральный)\s+район",
    re.IGNORECASE,
)


def normalize_timepad(raw: dict[str, Any]) -> dict[str, Any] | None:
    event_id = raw.get("id")
    title = (raw.get("name") or "").strip()
    if event_id is None or not title:
        return None

    location = raw.get("location") or {}
    lat, lon = None, None
    coords = parse_timepad_coordinates(location.get("coordinates"))
    if coords is not None:
        lat, lon = coords
        if not in_spb_bbox(lat, lon):
            lat, lon = None, None

    address = (location.get("address") or "").strip() or None
    categories = raw.get("categories") or []
    cat_blob = " ".join(
        str(item.get("name") or "") for item in categories if isinstance(item, dict)
    )
    category = map_category(f"{title} {cat_blob}")

    price_min, price_max, is_free = _prices(raw)
    starts_at = to_moscow(raw.get("starts_at"))
    ends_at = to_moscow(raw.get("ends_at"))
    poster = raw.get("poster_image") or {}
    image_url = poster.get("default_url") if isinstance(poster, dict) else None
    description = (raw.get("description_short") or "").strip() or None

    payload = {
        "source": "timepad",
        "external_id": str(event_id),
        "title": title[:512],
        "description": description,
        "category": category,
        "starts_at": starts_at,
        "ends_at": ends_at,
        "is_free": is_free,
        "price_min": price_min,
        "price_max": price_max,
        "address": address[:512] if address else None,
        "lat": lat,
        "lon": lon,
        "district": district_from_address(address),
        "url": raw.get("url"),
        "image_url": image_url,
        "fingerprint": "",
    }
    payload["fingerprint"] = fingerprint(payload["title"], starts_at, address)
    return payload


def normalize_seed(raw: dict[str, Any]) -> dict[str, Any] | None:
    title = (raw.get("title") or raw.get("name") or "").strip()
    external_id = raw.get("external_id") or raw.get("id")
    if not title or external_id is None:
        return None
    lat = _maybe_float(raw.get("lat"))
    lon = _maybe_float(raw.get("lon"))
    if lat is not None and lon is not None and not in_spb_bbox(lat, lon):
        lat, lon = None, None
    starts_at = to_moscow(raw.get("starts_at"))
    ends_at = to_moscow(raw.get("ends_at"))
    address = (raw.get("address") or "").strip() or None
    category = raw.get("category") if raw.get("category") in CATEGORIES else map_category(title)
    payload = {
        "source": str(raw.get("source") or "seed"),
        "external_id": str(external_id),
        "title": title[:512],
        "description": raw.get("description"),
        "category": category,
        "starts_at": starts_at,
        "ends_at": ends_at,
        "is_free": bool(raw.get("is_free", False)),
        "price_min": _maybe_float(raw.get("price_min")),
        "price_max": _maybe_float(raw.get("price_max")),
        "address": address[:512] if address else None,
        "lat": lat,
        "lon": lon,
        "district": raw.get("district") or district_from_address(address),
        "url": raw.get("url"),
        "image_url": raw.get("image_url"),
        "fingerprint": "",
    }
    payload["fingerprint"] = fingerprint(payload["title"], starts_at, address)
    return payload


def map_category(text: str) -> str:
    lowered = text.lower()
    if any(token.lower() in lowered for token in _CONCERT):
        return "concert"
    if any(token.lower() in lowered for token in _LECTURE):
        return "lecture"
    if any(token.lower() in lowered for token in _EXHIBITION):
        return "exhibition"
    return "other"


def district_from_address(address: str | None) -> str:
    if not address:
        return "неизвестен"
    match = _DISTRICT_RE.search(address)
    if not match:
        return "неизвестен"
    name = match.group(1).lower()
    return f"{name} район"


def fingerprint(title: str, starts_at: datetime | None, address: str | None) -> str:
    day = starts_at.date().isoformat() if starts_at else ""
    place = _fold(address or "")
    return f"{_fold(title)}|{day}|{place}"[:512]


def to_moscow(value: object) -> datetime | None:
    if value is None or value == "":
        return None
    if isinstance(value, datetime):
        dt = value
    else:
        text = str(value).replace("Z", "+00:00")
        # TimePad often uses +0300 without a colon
        if re.search(r"[+-]\d{4}$", text):
            text = text[:-2] + ":" + text[-2:]
        try:
            dt = datetime.fromisoformat(text)
        except ValueError:
            return None
    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=MOSCOW)
    return dt.astimezone(MOSCOW)


def _prices(raw: dict[str, Any]) -> tuple[float | None, float | None, bool]:
    registration = raw.get("registration_data") or {}
    price_min = _maybe_float(registration.get("price_min"))
    price_max = _maybe_float(registration.get("price_max"))
    tickets = raw.get("ticket_types") or []
    ticket_prices = [
        _maybe_float(item.get("price"))
        for item in tickets
        if isinstance(item, dict) and _maybe_float(item.get("price")) is not None
    ]
    if ticket_prices:
        price_min = min(ticket_prices) if price_min is None else min(price_min, min(ticket_prices))
        price_max = max(ticket_prices) if price_max is None else max(price_max, max(ticket_prices))
    is_free = price_min == 0 and (price_max is None or price_max == 0)
    return price_min, price_max, bool(is_free)


def _maybe_float(value: object) -> float | None:
    if value is None or value == "":
        return None
    try:
        return float(value)
    except (TypeError, ValueError):
        return None


def _fold(text: str) -> str:
    folded = unicodedata.normalize("NFKC", text).casefold()
    return re.sub(r"\s+", " ", folded).strip()
