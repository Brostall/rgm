from __future__ import annotations

import json
from pathlib import Path
from typing import Any

SEED_PATH = Path(__file__).resolve().parents[2] / "data" / "seed.json"


def load_events() -> list[dict[str, Any]]:
    if not SEED_PATH.exists():
        return []
    payload = json.loads(SEED_PATH.read_text(encoding="utf-8"))
    if isinstance(payload, dict):
        return list(payload.get("values") or payload.get("events") or [])
    if isinstance(payload, list):
        return payload
    return []
