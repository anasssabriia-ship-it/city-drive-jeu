# Empire Hotel — Retexturage PBR optimisé (< 1 Mo) (2026-11-28)

## Résumé
- **Modèle d'origine** : `agentic_0003_pack_glb_model (4).glb` (`796,4 Ko`, `14 902` triangles, 11 matériaux plats, 0 texture).
- **Modèle texturé final** : `empire_hotel_textured.glb` (**`940,6 Ko` = `0,92 Mo`**, `11 482` triangles, 1 maillage propre / 4 matériaux PBR glTF 2.0 standard sans Draco, mêmes dimensions `54,87 × 37,05 × 14,60 m`).
- **Optimisation poids (`10,47 Mo → 0,92 Mo`)** :
  - Recalcul des normales sortantes (`recalc_face_normals`) + suppression des `2 841` faces strictement cachées (sous-face dalle toit, fondation enterrée, faces intérieures de murs et faces arrière des lames de volets d'étage) + fusion en un seul maillage (4 draw calls) + simplification légère des micro-cylindres (colliers, tuyau) tout en conservant 100 % des façades, barreaux, portes rouges, stores, volets et lettres 3D ;
  - Compression optimisée des 9 textures PBR embarquées (`Walls_BaseColor` 134 Ko, `Joinery_BaseColor` 34 Ko, `Roof_BaseColor` 9 Ko + Normal & ORM, vitrage PBR natif 0 Ko).

## Fichiers livrés
- `empire_hotel_textured.glb` — modèle 3D final texturé PBR (**`940,6 Ko`**)
- `planche_turnaround.jpg` — planche 5 vues du modèle final `< 1 Mo`
- `comparaison_avant_apres_ref.jpg` — comparaison Avant / Référence / Après (`< 1 Mo`)
- `vue_principale.png` — rendu HD de la vue principale
- `build_empire_hotel_lite.py` & `pack_empire_under_1mb.py` — scripts reproductibles Blender 5.0 + packing JPEG
