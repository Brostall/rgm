---
name: writing-plans
description: Write a bite-sized implementation plan before multi-file coding. Use when a spec exists and code has not started.
---

# Writing plans

Adapted from [obra/superpowers](https://github.com/obra/superpowers) (MIT). Dropped mandatory TDD commits and git worktrees — this repo commits only on request.

Announce: using writing-plans. Save to `docs/plans/YYYY-MM-DD-<slug>.md`.

Header:

```markdown
# <Name> Implementation Plan

**Goal:** one sentence
**Architecture:** 2–3 sentences
**Stack:** from AGENTS.md
```

Each task:

- Exact files to create/modify
- What it produces for the next task
- How to verify (curl, pytest, or a UI action)

Keep tasks independently checkable. Do not paste full function bodies if a signature + test idea is enough.

After the plan: link the file, wait for user OK, then implement in this session or hand off to `.cursor/agents/` (`backend-api`, `collector`, `frontend-ui`).
