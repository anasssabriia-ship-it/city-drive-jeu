---
name: images-in-game-repo
description: "Always save comparison/control images in a folder inside ~/Documents/videtics/gitlab/game, never only in /tmp or the scratchpad"
metadata:
  node_type: memory
  type: feedback
  originSessionId: ce653a94-5ef2-4738-9c06-bb4ad78483c7
  modified: 2026-10-29T21:27:46.362Z
---

Always put the images I make for the user (comparisons, control renders, before/after) in a folder inside the game repo: `~/Documents/videtics/gitlab/game/comparaisons/<sujet>_<AAAAMMJJ>/` (or next to the model's outputs, e.g. assets/models_touche_claude/<key>/). Scratchpad/tmp only for intermediates. Tell subagents the same in their brief.

**Why:** 2026-10-29 the user asked "toujours mets les images dans un dossier sur gitlab/game" after the corniche paillotes control images were left in the scratchpad.

**How to apply:** every task that produces images to show → final copies in the repo folder, and give that path in the reply. Related: [[touche-claude-buildings]].
