from __future__ import annotations

from typing import Any

from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.orm import Session

from app.models import Event

_UPSERT_FIELDS = (
    "title",
    "description",
    "category",
    "starts_at",
    "ends_at",
    "is_free",
    "price_min",
    "price_max",
    "address",
    "lat",
    "lon",
    "district",
    "url",
    "image_url",
    "fingerprint",
)


def upsert_events(db: Session, rows: list[dict[str, Any]]) -> int:
    if not rows:
        return 0
    stmt = insert(Event).values(rows)
    stmt = stmt.on_conflict_do_update(
        constraint="uq_events_source_external",
        set_={field: getattr(stmt.excluded, field) for field in _UPSERT_FIELDS},
    )
    result = db.execute(stmt)
    db.commit()
    return result.rowcount or 0
