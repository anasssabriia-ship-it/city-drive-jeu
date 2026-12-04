---
name: sons-moteur
description: 2026-11-11 engine sounds rebuilt from LaSonotheque CC0 recordings (diesel/essence/sport banks); download via bigsoundbank MP3 URLs
metadata:
  type: project
---
The user found Codex's engine loops "éclatés" (0.4-0.8 s loops at 22 kHz cut from videos, pitched up to 3x). On 2026-11-11 I downloaded 36 CC0 sounds into assets/audio/sonotheque/ (CREDITS.txt) and built 3 banks with tools/sons_moteur/banques.py (steady segments, 0.9-6 s crossfaded loops, 44.1 kHz): diesel (taxis), essence (S600), sport (CLS, BMW, Aventador, Ferrari, Gallardo); Tesla stays synthesized. Old loops in render-backups/sons_codex_20261110/. Demos: tools/sons_moteur/demo.py.

**Why:** the user may ask for more audio (horns, tyres, doors, sirens are already downloaded but not wired).
**How to apply:** lasonotheque.org blocks scripted downloads (Cloudflare 403); use https://bigsoundbank.com/UPLOAD/mp3/<4-digit id>.mp3 (WAV is 403). Sport bank lacks a steady high-rpm recording (only a 0.9 s Aston Martin rise). Engine code is src/recordedEngine.js + src/engineProfiles.js (Codex's), tests in tests/engine-profiles.test.mjs.
