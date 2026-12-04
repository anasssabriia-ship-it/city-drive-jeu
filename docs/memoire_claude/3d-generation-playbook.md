---
name: 3d-generation-playbook
description: "How to make 3D assets for the City Drive game — which method for which asset, AI image-to-3D models and their VRAM on the user's PC, and the cleanup pipeline that works here"
metadata:
  node_type: memory
  type: reference
  originSessionId: aed4a3a2-bc16-4d86-aea6-31466fe1dfe4
  modified: 2026-10-22T12:55:58.166Z
---

User asked (2026-10-22) that I "learn 3D generation well". Researched state of the art + what already works in this project.

**User's hardware:** RTX 3060 Laptop 6 GB VRAM, 14 GB RAM (game ~4 GB, Godot can be OOM-killed by earlyoom ~7 GB). Anything > ~6 GB VRAM must run online (HF Spaces, vendor sites: Hi3D, Meshy, Tripo) — not locally.

**AI image-to-3D (Oct 2026, from blog roundups — VRAM numbers conflict between sources, check model cards):**
- TRELLIS.2 (Microsoft, MIT): best open-source fidelity + PBR; 16–24 GB+ → online only (GGUF 6 GB claims unverified).
- Hunyuan3D-2.1 (Tencent, community license: excludes EU/UK/KR, MAU cap): shape ~10 GB, texture ~21 GB; **Hunyuan3D-2mini ~5 GB shape only → the only one that may run locally** (Hunyuan3D-2GP "GPU poor" fork, ComfyUI).
- TripoSR / SF3D: fast, ~6 GB, low quality.
- MIDI-3D (VAST, Apache): multi-object scene from 1 image + instance masks, trained on indoor 3D-Front, textured needs ~30 GB → only for small street-furniture groups via HF Space.
- Hi3D (what the user uses): good for whole buildings, outputs 1–3 M tris + 8192 textures → always lighten.
- Research for cities (not usable tools yet): ProxyBuild (procedural proxies), SAT-SKYLINES (satellite → buildings), Müller 2007 / Nishida 2018 image-based facade grammars.

**Which method for which asset (what works here):**
- Unique landmark seen up close, user has photos → scan (Hi3D) then [[godot-to-game-workflow]] lightening (gltfpack -si 0.25, or rebuild_from_scan.py voxel remesh + bake) OR build from picture: facade photo straightened by homography onto measured boxes ([[landmark-from-picture]]): sharper, lighter, user liked it.
- Many similar buildings (quarter) → few kit/scanned models × variants (colors, mirrors, LODs lod0..3), instanced (detailedBuildings.js) — [[villa-zone]].
- Ground/terrain areas → don't import scan meshes: bake a top view (tools/bake_top_view.py) into a seamless tile texture (patch blending), flat polygons on a plan.
- Rocks/props from a scan → one mesh copied many times (random yaw/scale), stood up for cliffs.
- Trees/plants → 3 LODs (lod0/lod1/lod2 roots, tools/add_plant_lod2.py), per-tree LOD in tiles.js — [[game-perf]].
- Simple geometric things (courts, workout bars, fences, semaphore) → procedural bmesh in Blender scripts, measured from photos.

**Cleanup rules for any AI/scan mesh:** weld UV-seam splits (remove_doubles) before decimating (else cracks); 50k–500k tris per prop is typical AI output, game needs 2k–15k per prop (more for hero buildings ~50–300k); retopo/decimate destroys UVs → bake color (EMISSION, not DIFFUSE) + normal from the original; textures ≤ 2048 (shrink_glb_textures.py), JPEG unless alpha; check bounds/orientation (Sketchfab: y-up, Ouistreham lighthouse 0.15 m tall → rescale to real height); glTF export drops color-multiply nodes → bake tints into the image; credit CC-BY authors in index.html #credits (read asset.extras in the glb).
**Placement rules:** never on roads/sidewalks (street_mask.py), check with top-view renders + in-game freeCamera shots before telling the user it's done.

**Installed locally 2026-10-22 (user asked):** Hunyuan3D-2mini shape model in ~/tools/Hunyuan3D-2 (official repo, conda env ~/tools/envs/hy3d, torch 2.5.1 cu124; pinned diffusers 0.32.2 / transformers 4.48.3 / huggingface_hub 0.27.1 — newer ones crash on torch.accelerator). Run: `~/tools/envs/hy3d/bin/python ~/tools/Hunyuan3D-2/gen_shape.py <photo> <out.glb> [--fast]` (rembg cut, writes <out>_cut.png) → `blender -b --python tools/texture_from_photo.py -- <shape.glb> <cut.png> <prop.glb> [faces] [height_m] [px]` (game repo: decimate, smart UV, front projection of the photo baked, real size, foot at 0). Turbo: ~5 s, 4.4 GB VRAM. I patched hy3dgen/shapegen/pipelines.py from_single_file (orig .orig): lazy safetensors per part, built in fp16 directly on the GPU, tensor-by-tensor copy — RAM peak 9.7 → 6.1 GB (earlyoom killed it before, Brave open + swap full). Texture model (Hunyuan paint) NOT installed: needs 12–21 GB VRAM. Limits seen: back/sides get the front photo stretched (dark at grazing angles); a crop with the object whole and centered works best.
