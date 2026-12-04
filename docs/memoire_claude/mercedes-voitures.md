---
name: mercedes-voitures
description: 2026-11-09 player car = Mercedes S600 (W140) from Codex's <3 MB GLBs; A45 in traffic; quantized-attribute loader fix
metadata:
  type: project
---
Player's default car is assets/cars/mercedes_s600.glb (length 5.11, BMW M8 kept as fallback in main.js). Both S600 and A45 are traffic families (weight 1). Chain: tools/mercedes_jeu/sans_logos.py (strips Badges/Nameplate/Logo primitives at JSON level from ~/Téléchargements/*_3mo.glb) then a45_jeu.py (A45 was 1/100 scale and flipped: rescale 4.445 m, WheelFL..RR/CaliperXX naming, delete relief logo islands in A45MI_Exhaust1).
Gotcha: Codex's reduced GLBs use KHR_mesh_quantization; src/carGltf.js dequantize() is required before applyMatrix4 (else 2x2 m cars).
A45 licence CC BY-NC-SA (non-commercial). Related: [[petit-taxi-logan]].
2026-11-09 also in traffic: tesla_model_s, ferrari_ff, lamborghini_gallardo (Asphalt 8 rips, user accepted after warning), honda_civic, ford_fusion (Sketchfab Standard) via tools/voitures_jeu/prepare.py (logo boxes front/rear/sides/hubs, texel repaint, plate swap, strip COLOR_0 which blackened cars; exclude *glow* planes when measuring car ends).
