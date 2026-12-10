from app.geo import in_spb_bbox, parse_timepad_coordinates
from app.normalize import normalize_timepad


def test_timepad_coordinates_are_lat_lon() -> None:
    lat, lon = parse_timepad_coordinates([59.939843, 30.314564])
    assert abs(lat - 59.939843) < 1e-6
    assert abs(lon - 30.314564) < 1e-6
    assert in_spb_bbox(lat, lon)


def test_swapped_lon_lat_in_spb_is_corrected() -> None:
    lat, lon = parse_timepad_coordinates([30.314564, 59.939843])
    assert abs(lat - 59.939843) < 1e-6
    assert abs(lon - 30.314564) < 1e-6


def test_moscow_point_is_dropped_from_map_fields() -> None:
    raw = {
        "id": 1,
        "name": "Концерт в Москве",
        "location": {"address": "Тверская, 1", "coordinates": [55.7558, 37.6173]},
    }
    row = normalize_timepad(raw)
    assert row is not None
    assert row["lat"] is None
    assert row["lon"] is None


def test_missing_coordinates_stay_off_the_map() -> None:
    raw = {"id": 2, "name": "Онлайн-лекция", "location": {"city": "Санкт-Петербург"}}
    row = normalize_timepad(raw)
    assert row is not None
    assert row["lat"] is None
    assert row["lon"] is None
    assert row["category"] == "lecture"
