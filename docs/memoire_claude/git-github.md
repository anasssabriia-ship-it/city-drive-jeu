---
name: git-github
description: 2026-11-09 game + Godot under git (LFS), pushed to private GitHub anasssabriia-ship-it/city-drive and city-drive-godot via ssh alias github-perso
metadata:
  type: reference
---

Both projects are git repos since 2026-11-09:
- the game: ~/Documents/videtics/gitlab/game → remote git@github-perso:anasssabriia-ship-it/city-drive.git
- Godot: ~/mygame → city-drive-godot.git

Both GitHub repos are PRIVATE. The local author is Anass Sabri <anass.sabri.ia@gmail.com>. The SSH key is ~/.ssh/id_ed25519_github (Host github-perso in ~/.ssh/config).

**Why:** the user wanted everything versioned and backed up, NOT on the company GitLab, partly because Codex edits the same files.

**How to apply:**
- Commit and push after meaningful work only if the user wants it.
- Binaries go to LFS. Files >100 MB outside LFS are rejected by GitHub (*.scn was added for that).
- Long pushes need GIT_SSH_COMMAND="ssh -o ServerAliveInterval=30".
- *.k.glb files are gitignored: rerun tools/ktx2_build.py after a clone.
- Use `git diff` to see what Codex changed.

Related: [[historique-du-jeu]].
