---
name: systematic-debugging
description: Find root cause before fixing bugs, test failures, empty map, or API errors. Use when something fails or behaves unexpectedly.
---

# Systematic debugging

Adapted from [obra/superpowers](https://github.com/obra/superpowers) (MIT). Do not propose a fix before Phase 1.

```
NO FIXES WITHOUT ROOT CAUSE FIRST
```

## Phase 1 — evidence

1. Read the full error, stack, HTTP body, Docker/Vite log.
2. Reproduce with exact steps. If it is flaky, collect more data.
3. Check recent diffs.
4. For RMG, probe each boundary:
   - UI `fetch` / Vite proxy
   - FastAPI route
   - Postgres
   - TimePad adapter / seed file

## Phase 2 — pattern

Compare with working code in this repo. List differences. Do not assume a difference is harmless.

## Phase 3 — one hypothesis

State: "X is the cause because Y". Change one variable. If it fails, new hypothesis — do not stack fixes.

## Phase 4 — fix

Fix the source, not the symptom. Verify with the original failing command. After 3 failed fixes, stop and discuss architecture with the user.

RMG hints: empty map → `/api/events/geo` first; `ECONNREFUSED 8000` → API container; duplicates → upsert key `(source, external_id)`.
