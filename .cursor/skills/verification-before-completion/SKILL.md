---
name: verification-before-completion
description: Run real checks before claiming done, fixed, or passing. Use before finishing a feature, bugfix, or "it works".
---

# Verification before completion

Adapted from [obra/superpowers](https://github.com/obra/superpowers) (MIT).

```
NO COMPLETION CLAIMS WITHOUT FRESH EVIDENCE
```

Before saying the work is done:

1. Name the command or UI flow that proves the claim.
2. Run it now. Read exit code and output.
3. Claim only what the output shows.

| Claim | Proof |
|---|---|
| API up | `curl http://127.0.0.1:8000/health` |
| Events exist | `curl` `/api/events` and `/api/events/geo` |
| Tests | `pytest` on the touched tests |
| UI works | Browser: filter, list, map marker click — not a single screenshot |
| Bug fixed | Repeat the original failing steps |

Do not use "should work", "looks fine", or a previous run. Commits only if the user asked (`AGENTS.md`).
