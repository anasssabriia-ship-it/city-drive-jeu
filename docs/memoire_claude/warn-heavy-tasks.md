---
name: warn-heavy-tasks
description: "Before starting a task, tell the user (in French) if it will consume a lot of Claude usage, so they can decide"
metadata:
  node_type: memory
  type: feedback
  originSessionId: 2ec26a7e-cf19-473b-b58d-9175596fe729
  modified: 2026-10-24T20:42:14.580Z
---

Before starting a task, say briefly whether it will be heavy on Claude usage (many game screenshots/image reads, long harness loops, big file reads, long autonomous runs, subagents) and roughly why, so the user can decide. Light tasks: no need to announce.

**Why:** 2026-10-24 the user found they had used 73 % of their weekly Claude limit and asked: "préviens moi quand ça sera lourd". This project's usual method (Electron screenshot harness, dozens of images, long sessions, overnight runs) burns a lot.

**How to apply:** announce heavy work up front and offer a lighter variant (one final screenshot instead of many, user checks in game with play.sh, new conversation per topic). Related: [[graphics-look]], [[game-perf]].
