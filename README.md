# RMG — Ритм моего города

Афиша Санкт-Петербурга: FastAPI + PostgreSQL + Vite/React + MapLibre.

Правила для агентов: [`AGENTS.md`](AGENTS.md).  
Как устроен текущий код (поток данных, файлы, метки, TimePad vs seed): [`docs/HOW_IT_WORKS.md`](docs/HOW_IT_WORKS.md).

## Запуск

```bash
docker compose up --build
cd web
npm install
npm run dev
```

- API: http://127.0.0.1:8000/health
- UI: http://localhost:5173 (`/api` проксируется на :8000)

Сбор: живой TimePad, иначе `data/seed.json` (не выдуманные URL timepad.ru):

```bash
docker compose --profile collect run --rm collector
```

или `docker compose exec api python -m app.collect --source auto`.

## Метки на карте

Не фото и не системные эмодзи. SVG с [OpenMoji](https://openmoji.org/) в `web/public/icons/`: гитара — концерт, палитра — выставка, книги — лекция, билет — другое.
