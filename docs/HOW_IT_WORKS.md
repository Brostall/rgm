# Как устроен RMG (для агентов)

Читать вместе с корневым `AGENTS.md`. Этот файл — **фактическое** состояние кода, не пожелания ТЗ.

Ответ пользователю — на русском. Код и комментарии — на английском. Коммиты только если пользователь попросил.

## Стек, как запущено

| Часть | Технология | Где |
|---|---|---|
| API | Python 3.12, FastAPI, Uvicorn, SQLAlchemy 2, psycopg3, httpx, Alembic | `app/`, контейнер `api` |
| БД | PostgreSQL 16, таблица `events`, поля `lat`/`lon` (не PostGIS) | сервис `db` в `docker-compose.yml` |
| Сбор | `python -m app.collect` | профиль Compose `collect` или `app/collect.py` |
| Фронт | Vite 6 + React 19 | `web/` |
| Карта | MapLibre GL, стиль `web/public/map-style.json` (OpenFreeMap / OSM) | `web/src/App.jsx` |
| Иконки меток | OpenMoji SVG, CC BY-SA, сайт [openmoji.org](https://openmoji.org/) | `web/public/icons/` |

Не использовать: Яндекс.Карты, Google Maps, Kassir/Яндекс.Афиша HTML-парсинг, системные эмодзи как метки, фейковые URL `timepad.ru/event/<выдуманный id>`.

Порты (хост):

- UI: `http://localhost:5173` (прокси `/api` и `/health` → `:8000`, см. `web/vite.config.js`)
- API: `http://127.0.0.1:8000`
- Postgres с хоста: смотри `docker-compose.yml` (`5433:5432` или `5432:5432`). Внутри Compose API ходит на `db:5432`.

## Поток данных

```
TimePad API (живой JSON)
    │  если HTTP OK и origin=api
    ▼
normalize_timepad() → upsert (source='timepad', external_id)
    │
    │  если API таймаут/403 — НЕ писать фикстуру как «живые» события
    ▼
data/seed.json → normalize_seed() → upsert (source='seed')
    │              при fallback удаляются строки source='timepad'
    ▼
PostgreSQL events
    │
    ├── GET /api/events        лента (все поля, в т.ч. без координат)
    ├── GET /api/events/{id}   карточка подробностей
    └── GET /api/events/geo    FeatureCollection, только валидные lat/lon в bbox СПб
         │
         ▼
web/src/App.jsx  MapLibre + HTML-метки OpenMoji + лента справа
```

Координаты **только из источника**. Карта не геокодирует. GeoJSON: `[lon, lat]`. TimePad raw: `location.coordinates` как **lat, lon** (см. `app/geo.py`).

Рамка города (`app/geo.py` = `SPB_MAX_BOUNDS` во фронте): lon 29.35–31.05, lat 59.55–60.28. Точка вне рамки или без координат: в ленте может быть, **метки нет**.

## Куда что класть

| Задача | Файлы |
|---|---|
| Новое поле события | `app/models.py`, миграция `alembic/versions/`, `app/normalize.py`, `app/api/events.py` (`_as_dict` и geo `properties`) |
| Сбор TimePad | `app/adapters/timepad.py`, живой ответ → `data/timepad_sample.json` **только если origin=api** |
| Запас без API | `data/seed.json`, генератор `data/_gen_seed.py`, `app/adapters/seed.py` |
| Правила lat/lon | `app/geo.py`, тесты `tests/test_normalize.py` |
| Upsert / дедуп внутри источника | `app/repository.py` по `(source, external_id)` |
| Оркестрация сбора | `app/collect.py` (`--source auto\|timepad\|seed`) |
| Старт API, CORS, автосбор если таблица пустая | `app/main.py` |
| Фильтры SQL | `app/api/events.py` |
| Карта, лента, попап, подробности | `web/src/App.jsx`, стили `web/src/styles.css` |
| Иконка категории на карте | `web/public/icons/*.svg` + словарь `CATEGORY_ICON` в `App.jsx` |
| Стиль тайлов | `web/public/map-style.json` |
| Compose | `docker-compose.yml`, образ `Dockerfile` |

## Источники: правда vs фикстура

1. **TimePad** — единственный основной канал. `GET https://api.timepad.ru/v1/events`, `cities=Санкт-Петербург`, `fields=location` (+ другие fields в адаптере). Дока: https://dev.timepad.ru/api/get-v1-events/  
   В БД попадают **только** ответы с `origin == "api"`. Иначе ссылки вроде `hermitage.timepad.ru/event/91001001/` дают 404.
2. **`data/timepad_sample.json`** — образец схемы (может быть учебным). Не выдавать пользователю как живую афишу.
3. **`data/seed.json`** — демо 61 событие (площадки СПб, категории concert/lecture/exhibition, одно без координат). `url` вида `example.invalid` **не показывать** как страницу события (`isPublicEventUrl` во фронте).
4. Kassir, Яндекс.Афиша, KudaGo как основной API — **не подключать**.

Сбор:

```bash
docker compose --profile collect run --rm collector
# или
docker compose exec api python -m app.collect --source auto
```

`auto`: живой TimePad → иначе seed. Токен опционально: `TIMEPAD_TOKEN` в `.env`.

## REST

Фильтры в SQL: `category`, `district`, `is_free`, `q`, `day`, `limit`, `offset`.

- `GET /health` → `{status, service}`
- `GET /api/events` → `{total, values[]}`
- `GET /api/events/geo` → GeoJSON FeatureCollection; в `properties` есть `id`, `title`, `category`, `address`, `image_url`, …
- `GET /api/events/{id}` — полный объект для модалки

## UI: как себя ведёт

Файл почти весь UI: `web/src/App.jsx` (один экран HUD).

1. Фильтры слева и поиск бьют в `/api/events` и `/api/events/geo` с теми же query.
2. Лента справа: клик по карточке → `flyTo`/`jumpTo` к `lat`/`lon` + попап. Нет координат → сразу модалка, метки нет.
3. Попап MapLibre класс `hud-popup` (тёмный: иначе белый попап + светлый текст страницы = «пустое окно»). Клик по телу попапа → `GET /api/events/{id}` и модалка: описание, время, цена, адрес, честный источник.
4. Метки — **не фото**. HTML `maplibregl.Marker` с SVG OpenMoji:
   - `guitar.svg` — concert
   - `palette.svg` — exhibition
   - `books.svg` — lecture
   - `ticket.svg` — other  
   Небольшой сдвиг `PIN_OFFSET`, чтобы три категории на одной площадке не слипались.
5. Системные эмодзи Unicode не использовать. Новые иконки — с OpenMoji (или другой открытый набор с лицензией), класть в `web/public/icons/`, прописать `CATEGORY_ICON`.

Запуск фронта: `cd web && npm run dev`.

## Тесты

`pytest tests/test_normalize.py` — порядок lat/lon TimePad, отсев Москвы, события без координат.

## Чего не ломать

- Не ставить заглушку всех точек в центр города.
- Не подменять Kassir/Афишу.
- Не коммитить `.env`.
- Не раздувать микросервисы / Redis, пока collector не вынесен насовсем.
- Визуал HUD трогать только через агента `frontend-ui`; collector не меняет стиль карты, только данные `/geo`.
