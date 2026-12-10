---
name: web-ui
description: Build and review RMG React/MapLibre UI for visual quality, accessibility, and working filters. Use when editing web/, map, HUD, or when asked to review UI.
---

# RMG web UI

Visual direction is in `AGENTS.md`. Checklist ideas overlap [vercel-labs/agent-skills](https://github.com/vercel-labs/agent-skills) web-design-guidelines (MIT) — keep them small for this course app.

## Must

- Own dark neon HUD, not a default Vite splash and not Cyberpunk 2077 assets
- MapLibre on St. Petersburg with `maxBounds` (city + inner suburbs, not Leningrad Oblast); markers from `/api/events/geo` only
- Filters change the API query (category, free, date, search)
- Empty, loading, and API-offline states
- Visible focus on chips/inputs; `prefers-reduced-motion` for pulse/glow
- Semantic structure (header, asides, buttons), Russian copy
- After UI changes: exercise the flow in the browser

## Avoid

- Next.js, CRA, paid map APIs
- Fake production events invented in the client
- Boolean-prop explosion; split panels/components instead

## Review output

`path:line` — problem — fix. Priority: broken function, a11y, visual polish.
