"""One-off generator for data/seed.json — run: python data/_gen_seed.py"""
from __future__ import annotations

import json
from pathlib import Path
from urllib.parse import quote

# Wikimedia Commons (CC / public domain). Special:FilePath is the stable hotlink.
def commons(filename: str, width: int = 640) -> str:
    return f"https://commons.wikimedia.org/wiki/Special:FilePath/{quote(filename)}?width={width}"


VENUE_PHOTO = {
    "Эрмитаж": "Winter Palace Panorama 4.jpg",
    "Мариинский театр": "Mariinsky_Theatre.jpg",
    "Эрарта": "New Holland Island Gates.jpg",
    "Новая Голландия": "New Holland Island Gates.jpg",
    "Севкабель Порт": "New Holland Island Gates.jpg",
    "Пушкинская 10": "Mikhaylovsky Palace.jpg",
    "БКЗ Октябрьский": "Mariinsky_Theatre.jpg",
    "Ледовый дворец": "Krestovsky Stadium.jpg",
    "Петергоф, Большой дворец": "RUS-2016-Aerial-SPB-Peterhof Palace.jpg",
    "Морской собор, Кронштадт": "Naval Cathedral of St Nicholas in Kronstadt 02.jpg",
    "Екатерининский дворец": "Catherine Palace in Tsarskoe Selo.jpg",
    "Русский музей": "Mikhaylovsky Palace.jpg",
    "Кунсткамера": "Kunstkamera SPB.jpg",
    "Петропавловская крепость": "Peter & Paul fortress in SPB 03.jpg",
    "Газпром Арена": "Krestovsky Stadium.jpg",
    "Юбилейный": "Krestovsky Stadium.jpg",
    "Космонавт": "Mariinsky_Theatre.jpg",
    "Аврора": "Mariinsky_Theatre.jpg",
    "Главный штаб": "Building of the General Staff.jpg",
    "Ленфильм": "Mikhaylovsky Palace.jpg",
}

# Public-domain painting (Hermitage / Leonardo, attributed) for exhibition pins.
EXHIBITION_ART = "Leonardo da Vinci attributed - Madonna Litta.jpg"

VENUES = [
    ("Эрмитаж", "Дворцовая площадь, 2, Центральный район", 59.939843, 30.314564, "центральный район"),
    ("Мариинский театр", "Театральная площадь, 1, Адмиралтейский район", 59.92545, 30.29598, "адмиралтейский район"),
    ("Эрарта", "29-я линия В.О., 2, Василеостровский район", 59.93262, 30.24895, "василеостровский район"),
    ("Новая Голландия", "Наб. Адмиралтейского канала, 2, Адмиралтейский район", 59.92905, 30.28955, "адмиралтейский район"),
    ("Севкабель Порт", "Кожевенная линия, 40, Василеостровский район", 59.9242, 30.241, "василеостровский район"),
    ("Пушкинская 10", "Пушкинская ул., 10, Центральный район", 59.9285, 30.3605, "центральный район"),
    ("БКЗ Октябрьский", "Лиговский пр., 6, Центральный район", 59.9355, 30.3634, "центральный район"),
    ("Ледовый дворец", "пр. Пятилеток, 1, Невский район", 59.9218, 30.466, "невский район"),
    ("Петергоф, Большой дворец", "Разводная ул., 2, Петродворцовый район", 59.8847, 29.9086, "петродворцовый район"),
    ("Морской собор, Кронштадт", "Якорная пл., 5, Кронштадтский район", 59.9918, 29.7778, "кронштадтский район"),
    ("Екатерининский дворец", "Садовая ул., 7, Пушкинский район", 59.7159, 30.3956, "пушкинский район"),
    ("Русский музей", "Инженерная ул., 4, Центральный район", 59.9386, 30.3322, "центральный район"),
    ("Кунсткамера", "Университетская наб., 3, Василеостровский район", 59.9414, 30.3046, "василеостровский район"),
    ("Петропавловская крепость", "Заячий остров, Петроградский район", 59.9502, 30.3165, "петроградский район"),
    ("Газпром Арена", "Футбольная алл., 1, Приморский район", 59.9728, 30.2214, "приморский район"),
    ("Юбилейный", "пр. Добролюбова, 18, Петроградский район", 59.9516, 30.2921, "петроградский район"),
    ("Космонавт", "ул. Бронницкая, 24, Адмиралтейский район", 59.9173, 30.3189, "адмиралтейский район"),
    ("Аврора", "Пироговская наб., 5, Выборгский район", 59.9568, 30.3365, "выборгский район"),
    ("Главный штаб", "Дворцовая пл., 6-8, Центральный район", 59.938, 30.317, "центральный район"),
    ("Ленфильм", "Каменноостровский пр., 10, Петроградский район", 59.9587, 30.3162, "петроградский район"),
]

KINDS = [
    ("concert", "Концерт: {venue}", False, 800, 2500, "Концерт на площадке «{venue}»."),
    ("lecture", "Лекция в {venue}", True, 0, 0, "Лекция в «{venue}»."),
    ("exhibition", "Выставка в {venue}", False, 400, 700, "Выставка в «{venue}»."),
]


def main() -> None:
    events = []
    n = 0
    for i, venue in enumerate(VENUES):
        name, address, lat, lon, district = venue
        for j, kind in enumerate(KINDS):
            n += 1
            category, title, is_free, pmin, pmax, blurb = kind
            day = 10 + ((i + j) % 18)
            photo = EXHIBITION_ART if category == "exhibition" else VENUE_PHOTO[name]
            events.append(
                {
                    "source": "seed",
                    "external_id": f"seed-{n:03d}",
                    "title": title.format(venue=name),
                    "description": blurb.format(venue=name),
                    "category": category,
                    "starts_at": f"2026-12-{day:02d}T18:00:00+03:00",
                    "ends_at": f"2026-12-{day:02d}T21:00:00+03:00",
                    "is_free": is_free,
                    "price_min": pmin,
                    "price_max": pmax,
                    "address": address,
                    "lat": lat,
                    "lon": lon,
                    "district": district,
                    "url": f"https://example.invalid/seed/{n:03d}",
                    "image_url": commons(photo),
                }
            )
    # Events that must not become map pins
    events.append(
        {
            "source": "seed",
            "external_id": "seed-online",
            "title": "Онлайн-лекция",
            "description": "Трансляция без площадки в городе.",
            "category": "lecture",
            "starts_at": "2026-12-28T18:00:00+03:00",
            "is_free": True,
            "price_min": 0,
            "price_max": 0,
            "address": None,
            "lat": None,
            "lon": None,
            "district": "неизвестен",
            "url": "https://example.invalid/seed/online",
            "image_url": None,
        }
    )
    path = Path(__file__).with_name("seed.json")
    path.write_text(json.dumps({"values": events}, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"wrote {len(events)} events to {path}")


if __name__ == "__main__":
    main()
