# Engine recordings used by City Drive

The mono WAV loops in `assets/audio/engines` are edited excerpts: filtering,
normalization and a short crossfade at the loop boundary. Playback rate and
layer mix are controlled by the vehicle RPM/load. These are recordings of
real cars, not manufacturer-provided game sound banks. Source downloads and
SHA-256 hashes are recorded in `assets/audio/engines/recordings.json`.

* BMW M8 Competition — Elite_Pulse, **CC BY 3.0**.
  https://commons.wikimedia.org/wiki/File:BMW_M8_Competition_-_engine_and_exhaust_sound_(YouTube_QYNnRtTj-r4).opus
* Ferrari FF — Erwin Lindsen, **CC BY 3.0**.
  https://commons.wikimedia.org/wiki/File:Ferrari_FF_-_engine_and_exhaust_sound_(YouTube_PsNPUYhhWU0).opus
* Lamborghini Aventador — Super Cars for you, **CC BY 3.0**.
  https://commons.wikimedia.org/wiki/File:Lamborghini_Aventador_-_engine_and_exhaust_sound_(YouTube_oMKxhIcSmZs).opus
* Lamborghini Gallardo LP570-4 Superleggera — Edvvc (Ed Pond), **CC BY-SA 3.0**.
  https://commons.wikimedia.org/wiki/File:Lamborghini_Gallardo_LP570-4_Superleggera.ogg
* Dacia Logan MCV — Frank Schwichtenberg (Huhu Uet), **CC BY-SA 3.0**.
  https://commons.wikimedia.org/wiki/File:Autostarten_und_wegfahren_01.ogg

Licences: https://creativecommons.org/licenses/by/3.0/ and
https://creativecommons.org/licenses/by-sa/3.0/ . Adapted Gallardo and Logan
loops are distributed under CC BY-SA 3.0. No endorsement by the recordists.

The Lodgy mix reuses the Logan recording: it is not an authentic Lodgy
recording. The Mercedes S600, CLS 55 AMG and Tesla use procedural synthesis;
no authentic distributable recordings for these exact models were imported.

## User-supplied Vice City pedestrian textures

`assets/pedestrians/vice_city` contains textures decoded from the user's
local `game.tar.gz` at their explicit request. Original art belongs to
Rockstar Games / Take-Two. Reprojection/cropping is described in
`sources.json` and `tools/vehicle_refine/vice_textures.py`. These files are
not licensed by REDRIVER2's MIT licence or by reVC's source code licence.
