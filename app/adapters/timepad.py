from __future__ import annotations

import json
import logging
from pathlib import Path
from typing import Any

import httpx

from app.config import settings

log = logging.getLogger(__name__)

SAMPLE_PATH = Path(__file__).resolve().parents[2] / "data" / "timepad_sample.json"
PAGE_SIZE = 100
MAX_PAGES = 3


def fetch_events() -> tuple[list[dict[str, Any]], str]:
    """Return (raw events, origin). origin is 'api' or 'fixture'."""
    live = _fetch_live()
    if live is not None:
        values = live.get("values") or []
        _write_sample(live)
        return values, "api"
    fixture = load_sample()
    if fixture:
        return fixture, "fixture"
    return [], "empty"


def load_sample() -> list[dict[str, Any]]:
    if not SAMPLE_PATH.exists():
        return []
    try:
        payload = json.loads(SAMPLE_PATH.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        log.warning("Cannot read TimePad fixture: %s", exc)
        return []
    if isinstance(payload, dict):
        return list(payload.get("values") or [])
    if isinstance(payload, list):
        return payload
    return []


def _fetch_live() -> dict[str, Any] | None:
    headers = {"User-Agent": settings.timepad_user_agent, "Accept": "application/json"}
    if settings.timepad_token:
        headers["Authorization"] = f"Bearer {settings.timepad_token}"

    all_values: list[dict[str, Any]] = []
    total = 0
    try:
        with httpx.Client(timeout=8.0, headers=headers, follow_redirects=True) as client:
            for page in range(MAX_PAGES):
                params: list[tuple[str, str | int]] = [
                    ("cities", "Санкт-Петербург"),
                    ("fields", "location"),
                    ("fields", "organization"),
                    ("fields", "categories"),
                    ("fields", "poster_image"),
                    ("fields", "ticket_types"),
                    ("fields", "registration_data"),
                    ("fields", "description_short"),
                    ("limit", PAGE_SIZE),
                    ("skip", page * PAGE_SIZE),
                    ("sort", "+starts_at"),
                ]
                response = client.get(settings.timepad_base_url, params=params)
                if response.status_code >= 400:
                    log.warning("TimePad HTTP %s: %s", response.status_code, response.text[:200])
                    return None
                payload = response.json()
                if not isinstance(payload, dict):
                    return None
                total = int(payload.get("total") or 0)
                values = payload.get("values") or []
                all_values.extend(values)
                if len(values) < PAGE_SIZE or len(all_values) >= total:
                    break
    except httpx.HTTPError as exc:
        log.warning("TimePad request failed: %s", exc)
        return None

    if not all_values:
        return None
    return {"total": total or len(all_values), "values": all_values}


def _write_sample(payload: dict[str, Any]) -> None:
    SAMPLE_PATH.parent.mkdir(parents=True, exist_ok=True)
    # Keep the fixture small enough for git: first page only.
    slim = {
        "total": payload.get("total"),
        "values": (payload.get("values") or [])[:25],
    }
    SAMPLE_PATH.write_text(json.dumps(slim, ensure_ascii=False, indent=2), encoding="utf-8")
