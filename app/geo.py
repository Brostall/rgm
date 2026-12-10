"""St. Petersburg bbox aligned with the MapLibre maxBounds on the frontend."""

# [min_lon, min_lat], [max_lon, max_lat] — same as web/src/App.jsx SPB_MAX_BOUNDS
SPB_MIN_LON = 29.35
SPB_MIN_LAT = 59.55
SPB_MAX_LON = 31.05
SPB_MAX_LAT = 60.28


def parse_timepad_coordinates(raw: object) -> tuple[float, float] | None:
    """Return (lat, lon). TimePad docs: coordinates are latitude then longitude."""
    if not isinstance(raw, (list, tuple)) or len(raw) < 2:
        return None
    try:
        first = float(raw[0])
        second = float(raw[1])
    except (TypeError, ValueError):
        return None
    if not _finite_lat_lon(first, second) and not _finite_lat_lon(second, first):
        return None
    # Docs: lat, lon. Swap only when the pair is clearly lon, lat in the SPb range.
    if _in_spb_lat(second) and _in_spb_lon(first) and not (
        _in_spb_lat(first) and _in_spb_lon(second)
    ):
        return second, first
    if abs(first) <= 90 and abs(second) <= 180:
        return first, second
    return None


def in_spb_bbox(lat: float, lon: float) -> bool:
    return SPB_MIN_LAT <= lat <= SPB_MAX_LAT and SPB_MIN_LON <= lon <= SPB_MAX_LON


def _in_spb_lat(value: float) -> bool:
    return 59.0 <= value <= 61.0


def _in_spb_lon(value: float) -> bool:
    return 28.5 <= value <= 32.0


def _finite_lat_lon(lat: float, lon: float) -> bool:
    return abs(lat) <= 90 and abs(lon) <= 180
