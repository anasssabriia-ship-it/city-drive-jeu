# Azur Hotel v3 — touche Claude (2026-10-29)

Source : `assets/all_new_models_v23/azur_hotel_v3/azur_hotel_affine_v3.glb` (Hi3D simplifié + enseignes Codex), conservé tel quel.
Script : `tools/touche_claude/azur_hotel_v3/build.py` (+ `render.py`, `compose.py`).

## Écarts relevés (référence vs Avant)
- Toiture : la référence a une dalle sombre épaisse en débord + mince bandeau beige ; l'Avant a un bord de toit mou, sans débord.
- Bandeau vitré / corniches : arêtes du maillage Hi3D molles, pas de nez de dalle net au-dessus/au-dessous du bandeau « AZUR HOTEL & SPA ».
- RDC : enseignes = plans plats collés au mur, aucune marquise/auvent en saillie.

## Changements (29 boîtes, géométrie nette, 3 matériaux unis : anthracite, enduit beige, aluminium)
- Dalle de toit sombre en débord (≈0,35 m devant, retours sur les côtés) + bandeau d'acrotère beige avec retours latéraux ; linteau alu du bandeau vitré ; montant beige à l'extrémité droite.
- Nez de dalle haut et bas en saillie (jusqu'à X 4,22) encadrant le bandeau hôtel + joue droite.
- Caissons d'enseignes en relief (cadres 9 cm) pour Smoke Shop, Exchange, Mobile ; marquises sombres en saillie avec lambrequin alu sous chaque enseigne et devant l'entrée de l'hôtel.

## Chiffres
- Triangles : 247 927 → 248 275 (+348). Poids : 9,45 Mo → 9,48 Mo. Textures inchangées (embarquées).
- Bounds (Blender, Z haut ; façade +X) : avant X −4,47..4,47, Y −15,00..15,00, Z 0..12,26
  → après X −4,52..4,72, Y −15,00..15,00, Z 0..12,30. Même origine au sol, même orientation (+Y glTF haut).

## Limites
- Le maillage Hi3D sous-jacent n'est pas remaillé : les arêtes molles restent visibles hors des zones couvertes (mezzanine sous le bandeau, angles latéraux du RDC).
- Les drapeaux restent les « blobs » Hi3D (pas de mâts/drapeaux plans).
- Marquises plates (pas de pente) ; X max limité à 4,72 (0,25 m au-delà du trottoir).
