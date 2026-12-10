# Агенты RMG

В Cursor это **custom subagents** (подпроцессы со своим промптом).
Папка: `.cursor/agents/` — Cursor её читает сам. Файлы `.md` с YAML `name` + `description`.

Вызов: «используй агента `frontend-ui`» / «delegate to backend-api».

| Файл | Когда звать |
|---|---|
| `planner.md` | Несколько шагов, ещё нет кода |
| `backend-api.md` | FastAPI, SQL, `/api/events` |
| `collector.md` | TimePad, seed, normalize, upsert |
| `frontend-ui.md` | React, MapLibre, визуал |
| `debugger.md` | Баг, падение тестов, «не работает» |
| `reviewer.md` | После фичи, перед тем как считать готовым |

Общие правила: корневой `AGENTS.md`.  
Фактическое устройство кода: `docs/HOW_IT_WORKS.md` (сбор TimePad/seed, `/geo`, OpenMoji-метки, попап/модалка).
Методика скиллов: `.cursor/skills/` (источник: [obra/superpowers](https://github.com/obra/superpowers), MIT).
Для UI дополнительно смотреть `web-ui` skill (идеи [vercel-labs/agent-skills](https://github.com/vercel-labs/agent-skills)).
