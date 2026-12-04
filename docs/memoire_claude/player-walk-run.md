---
name: player-walk-run
description: "2026-11-02 player (cyberpunk) walk/run = retargeted « Walk, Run and Idle » clips (src/retarget.js); user said \"c bon\" — faithful variant + cadence cap done"
metadata:
  node_type: memory
  type: project
  originSessionId: 258e9995-7e88-4875-9958-e71f7a8b967c
  modified: 2026-11-02T22:42:09.275Z
---

User asked to change the player's walk/run after assets/characters/walkrun_and_idle.glb (Sketchfab, C. Anastasiadis CC-BY, clips 'Armature|Walk' 1 s, 'Armature|Run' 0.67 s, 'Armature|Idle'); chose to KEEP the cyberpunk character (cyberpunk.glb and the original ~/Téléchargements/cyberpunk_character.glb only have an 'A-pose' clip — its old walk was procedural).

Done: src/retarget.js retargetClips (bone names compared letters-only: three's GLTFLoader turns spaces into _ and drops dots; limbs aimed at the source bone direction (swing only), hips/spine/neck/head/hands/toes by delta from rest, hips bob scaled by leg length) + skinnedCharacter.js option motions (walk/run blended by speed 3 / 7.5 m/s, shared phase, stride from the clip; standing = built pose via poseClip; rig.moves exposed for debug); main.js loadCharacterModel(..., motions: {...}). Credit in index.html. Bug met: reusing one Quaternion for several bones corrupted parents (clone it).

User said "pas correcte refais le", then "c bon" while I was about to switch to the more faithful method (align target rest to source rest by swing once, then apply full source world deltas per bone → keeps twist and elbow/knee bends). Offer it if they come back to it. Profile comparison harness: scratchpad sidebyside.mjs (source model in red next to player, same phase, game.freeCamera eye/center). Images: game/comparaisons/marche_course_20261102/.

2026-11-02 later (user: "mouvements des bras et jambes pas normaux", allowed to fix without their model): switched to the faithful method (target rest aimed into the source rest once, then full source world deltas per mapped bone); character frame = true vertical (hips->head axis leant the target 7° back); cadence capped at MAX_PACE 1.3x the clips' own pace (game speeds 3 / 7.5 m/s played the clips 2.3-2.7x too fast → flailing; feet may slide now). Bone angles checked vs source per phase (scratchpad compare.mjs). Option not done: lower game walk/run speeds to fit the clips (walk ~1.3 m/cycle, run trot ~2.7 m/s).
