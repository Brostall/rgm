from __future__ import annotations

import logging
from typing import Any

from sqlalchemy import delete
from sqlalchemy.orm import Session

from app.adapters import seed as seed_adapter
from app.adapters import timepad as timepad_adapter
from app.db import SessionLocal, init_db
from app.models import Event
from app.normalize import normalize_seed, normalize_timepad
from app.repository import upsert_events

log = logging.getLogger(__name__)


def collect(source: str = "auto", db: Session | None = None) -> dict[str, Any]:
    """Pull TimePad (or seed fallback), normalize, upsert by (source, external_id)."""
    init_db()
    own_session = db is None
    session = db or SessionLocal()
    raw_timepad: list[dict[str, Any]] = []
    origin = "skipped"
    try:
        if source in ("auto", "timepad"):
            raw_timepad, origin = timepad_adapter.fetch_events()
            # Only persist TimePad when the live API answered. The on-disk fixture
            # matches the schema but uses invented ids/urls (they 404 on timepad.ru).
            if origin == "api":
                rows = [item for item in (normalize_timepad(raw) for raw in raw_timepad) if item]
                if rows:
                    upsert_events(session, rows)
                    geo = sum(1 for row in rows if row.get("lat") is not None and row.get("lon") is not None)
                    return {
                        "source": "timepad",
                        "origin": origin,
                        "raw": len(raw_timepad),
                        "upserted": len(rows),
                        "normalized": len(rows),
                        "geo_points": geo,
                    }
            if source == "timepad":
                return {
                    "source": "timepad",
                    "origin": origin,
                    "raw": len(raw_timepad),
                    "upserted": 0,
                    "normalized": 0,
                    "geo_points": 0,
                }

        if origin != "api":
            session.execute(delete(Event).where(Event.source == "timepad"))
            session.commit()
        raw_seed = seed_adapter.load_events()
        rows = [item for item in (normalize_seed(raw) for raw in raw_seed) if item]
        if rows:
            upsert_events(session, rows)
        geo = sum(1 for row in rows if row.get("lat") is not None and row.get("lon") is not None)
        return {
            "source": "seed",
            "origin": "seed.json",
            "raw": len(raw_seed),
            "upserted": len(rows),
            "normalized": len(rows),
            "geo_points": geo,
            "timepad_raw": len(raw_timepad),
            "timepad_origin": origin,
        }
    finally:
        if own_session:
            session.close()


def main() -> None:
    logging.basicConfig(level=logging.INFO, format="%(levelname)s %(message)s")
    import argparse

    parser = argparse.ArgumentParser(description="Collect St. Petersburg events")
    parser.add_argument("--source", choices=("auto", "timepad", "seed"), default="auto")
    args = parser.parse_args()
    result = collect(source=args.source)
    print(result)


if __name__ == "__main__":
    main()
