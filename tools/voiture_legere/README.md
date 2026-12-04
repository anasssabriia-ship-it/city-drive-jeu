# Voiture légère : reconstruire n'importe quelle voiture sous 1 Mo

Méthode mise au point le 2026-11-10 sur la Mercedes S600 (`tools/s600_lite`, versions v1 à v4), puis généralisée et vérifiée sur le petit taxi.

## Utilisation

```
python3 tools/voiture_legere/voiture_legere.py tools/voiture_legere/voitures/<voiture>.json [--vues]
```

- Le fichier de réglages minimal tient en 3 lignes :

  ```json
  { "src": "assets/traffic/petit_taxi.glb", "out": "assets/traffic/petit_taxi_lite.glb", "name": "petit_taxi" }
  ```

- `--vues` produit la planche avant/après, rendue dans Blender : `comparaisons/voiture_legere/<nom>/planche.jpg`.
- Pour voir le résultat dans le jeu comme voiture du joueur :

  ```
  CITY_DRIVE_QUERY=voiture=<glb> node --experimental-websocket tools/diagnostics/shot_car.mjs <dossier>
  ```

  Faire la même capture avec l'original, au même endroit, et comparer. Ne pas se fier aux seuls rendus Blender.
- Ensuite, remplacer le chemin dans `src/main.js` (liste du trafic, ou voiture du joueur).

## L'algorithme (`build.py`, dans Blender)

1. **Mise à plat.** Les transformations sont appliquées et chaque objet est découpé par matériau. Les pièces animées par squelette sont figées dans leur pose.

2. **Classement des matériaux.** Les propriétés sont lues dans le fichier glTF lui-même (couleur, alpha, métal, rugosité, extensions).
   - **Peinture** (dans cet ordre) : celle indiquée dans les réglages, sinon le matériau opaque à vernis (`KHR_materials_clearcoat`, cas des modèles Asphalt), sinon un nom du genre `paint|body|carpaint`, sinon le matériau opaque à la plus grande surface.
   - **Vitres** : transparentes, avec un nom du genre `glass|window|mask`, ou transparentes sans texture et sombres.
   - **Caches de feux** : transparents, avec un nom du genre `light|lamp|head|tail|brake…`.
   - **Décalcomanies** : transparentes ou découpées (MASK) avec une texture, par exemple les plaques ou une planche de logos. On ne garde que les faces dont la texture est opaque, et elles rejoignent les détails.
   - **Jetés** : les matériaux invisibles (alpha à 0), les coques « inner », les logos sans texture.
   - **Roues** : les objets nommés `Wheel[F|B|R][L|R]`. Sinon, le matériau pneu (`tire|tyre|pneu`) découpé en 4 coins ; tout ce qui est dans le cylindre de chaque pneu (jante, moyeu, disque) part avec la roue.
   - **Détails** : tout le reste.

3. **Repère de la voiture.** L'avant est donné par les roues nommées, sinon par le nom des feux (avant contre arrière), sinon par le réglage `front`. Le côté gauche se déduit de l'avant.

4. **Budget de triangles.** Il vaut 40 000 au départ. `voiture_legere.py` le cherche par dichotomie, au plus près de 1 Mo. S'il faudrait descendre sous 25 000 triangles, il réduit d'abord de moitié une texture de peinture gardée.
   - La roue prend 12 % du budget et la peinture 55 %, ou moins si elles sont plus petites.
   - Le reste va aux détails et aux pièces métalliques au prorata de leur taille, les pièces métalliques comptant 1,5 fois, parce que les baguettes fines souffrent le plus de la réduction.

5. **Réduction des triangles.**
   - On soude d'abord les sommets en double.
   - Pour les détails : une passe « surfaces planes » (1,5°), puis une réduction symétrique gauche-droite.
   - Pour la peinture : jamais de passe « surfaces planes », car ses triangles longs et fins font des traînées dans les reflets. Les normales de l'original sont recopiées sur le modèle réduit, pour des reflets lisses.
   - Pour la roue : réduction simple, sans passe « surfaces planes ».

6. **Caches de feux.**
   - Gardés entiers et non réduits ; ils sont froissés quand on les réduit.
   - On retire leur coque intérieure (faces tournées vers l'intérieur de la voiture), qui scintille une fois le cache opaque.
   - Sans texture, ils sont peints d'une couleur unie (le sRGB de leur couleur d'origine, ou le réglage `cover_colors`).
   - Avec texture, ils sont cuits puis assombris (×0,65), car ils sont transparents devant des réflecteurs sombres.

7. **Une seule texture (atlas 1024, JPEG)** pour les détails, les caches et la roue.
   - Les pièces cachées (intérieur, dessous) y prennent 0,35 fois moins de place, et les textes (enseignes, plaques) 3 fois plus.
   - La couleur est cuite depuis les pièces d'origine (Cycles, couleur seule, rayons de 4 cm). Avant la cuisson, le métal est mis à 0, sinon le chrome sort noir, et la couleur est assombrie de (1 − 0,65 × métal) pour imiter le métal vu en jeu.
   - Une peinture vraiment texturée (écart de la texture × couleur > 0,06, cas des modèles Asphalt) reçoit sa propre texture cuite.

8. **Matériaux à la manière de l'Aventador.**
   - `Window_Glass` : noir, alpha 0,5, rugosité 0,6.
   - `<nom>_details` : mat, métal 0, rugosité 0,82.
   - `body_paint` : les réglages de la peinture d'origine (couleur × moyenne de sa texture, métal, rugosité, vernis s'il y en a). Le nom `body` sert au trafic pour la recolorer.
   - Option `game_coat` (voiture du joueur seulement) : le vernis 0,65 / 0,14 que `src/vehicleFinish.js` ajoute à sa peinture.

9. **Roues.** Si les 4 roues ont le même nombre de triangles (à 3 % près), une seule roue est stockée. Les 4 nœuds `WheelFL/FR/RL/RR` la partagent, et celles de droite sont tournées d'un demi-tour.

10. **Export et compression (`quantize.py`).** On applique `KHR_mesh_quantization` :
    - positions en int16, l'échelle et le décalage vont sur le nœud ;
    - normales en int8, **multipliées par l'échelle du nœud puis renormalisées**, sinon les flancs reflètent le ciel ;
    - UV en uint16.

    Ce format fait 16 octets par sommet au lieu de 32.

## Niveaux de détail (`"lods": true`, depuis le 2026-11-11)

Les niveaux sont dans le même fichier, avec les mêmes matériaux et textures. Le jeu les met à part (`src/carGltf.js`, `lods`) et les choisit selon la distance au joueur (`src/traffic.js`, `LOD_LIMITS` = 20 / 50 / 120 m, avec 10 % de marge pour éviter les allers-retours).

| Niveau | Distance | Triangles | Contenu |
|---|---|---|---|
| LOD0 | 0–20 m | 13 000–24 000 (budget 22 000, tout compris) | le modèle complet, roues qui tournent |
| LOD1 | 20–50 m | 7 000 | `LOD1_peinture`, `LOD1_vitres`, `LOD1_reste` : les pièces réduites, roues fondues dans le reste |
| LOD2 | 50–120 m | 2 000 | `LOD2_coque` : une seule pièce avec sa texture de 256 px |
| LOD3 | au-delà | 500 | `LOD3_coque` : une seule pièce avec sa texture de 128 px |

- **Fabrication des coques (LOD2, LOD3) :** les panneaux sont épaissis de 7 cm puis refondus en voxels de 3,5 cm. On garde la plus grande pièce, la peau extérieure, on la réduit, puis on cuit dessus les couleurs du LOD0.
- **Méthodes écartées :**
  - la réduction directe déchirait les panneaux séparés (trous, pointes) ;
  - une boîte rétractée sur la voiture tendait une toile entre l'enseigne du taxi et le capot.
- **Couleur :** le jeu teinte les coques avec la couleur de la voiture quand la famille est recolorée (`car.glb`, carrosserie blanche).
- **Résultat dans le jeu (49 voitures de la circulation, `tools/diagnostics/shot_lods.mjs`) :** 814 000 → 43 000 triangles, 154 → 54 appels de dessin (`?off=lods` pour comparer).
- **Voiture du joueur :** elle garde un fichier sans niveaux, en pleine qualité (`voitures/mercedes_s600.json`). La circulation utilise `mercedes_s600_trafic.json`.

## Réglages possibles (`voitures/<voiture>.json`)

| Clé | Rôle |
|---|---|
| `classes` | Force la classe d'un matériau : `paint`, `glass`, `cover`, `wheel`, `rest`, `drop`. |
| `paint` | Nom du matériau peinture. |
| `tire` | Expression régulière du matériau pneu. |
| `front` | Sens de l'avant dans Blender : `+x`, `-x`, `+y` ou `-y`. |
| `cover_colors` | Couleur sRGB d'un cache de feu. |
| `darken` | Facteur de couleur d'un matériau à la cuisson. |
| `uv_weights` | Place dans la texture, par expression régulière sur le nom du matériau. |
| `budget` | Budget de départ en triangles. |
| `max_bytes` | Taille maximale du fichier. |
| `atlas` | Taille de la texture (1024 par défaut). |
| `share` | Parts du budget entre peinture, détails, métal et roue. |
| `instance_wheels` | Une seule roue partagée par les 4 coins (activé par défaut). |
| `paint_textured` | Force une peinture texturée (ou non). |
| `game_coat` | Ajoute le vernis de la voiture du joueur. |
| `lods` | Ajoute les niveaux de détail LOD1–3 (budget LOD0 de départ : 22 000). |
| `lod_tris` | Triangles des niveaux LOD1–3 (`[7000, 2000, 500]`). |
| `lod_texture` | Taille des textures des coques (`[0, 0, 256, 128]`). |
| `lod_thickness` | Épaississement des panneaux avant la refonte (0,07 m). |
| `lod_voxel` | Taille des voxels de la refonte (0,035 m). |

## Résultats (toutes dans la circulation depuis le 2026-11-10)

| Voiture | Avant | Après | Réglages |
|---|---|---|---|
| Mercedes S600 (joueur + trafic) | 2,98 Mo, 28 matériaux | 0,99 Mo, 3 matériaux | quelques-uns |
| Petit taxi | 3,71 Mo, 12 matériaux | 0,98 Mo, 3 matériaux | aucun |
| Grand taxi | 3,02 Mo, 12 matériaux | 0,99 Mo, 3 matériaux | aucun (texture de peinture réduite à 512) |
| `car.glb` (CLS) | 3,23 Mo, 33 matériaux | 0,80 Mo, 3 matériaux | aucun |
| Lamborghini Aventador | 2,81 Mo, 8 matériaux | 0,91 Mo, 3 matériaux | aucun |
| Tesla Model S | 2,83 Mo, 8 matériaux | 1,00 Mo, 3 matériaux | aucun |
| Ferrari FF | 3,22 Mo, 7 matériaux | 0,96 Mo, 3 matériaux | aucun |
| Lamborghini Gallardo | 2,53 Mo, 7 matériaux | 0,94 Mo, 3 matériaux | aucun |
| Ford Fusion | 1,30 Mo, 18 matériaux | 0,98 Mo, 3 matériaux | sens de l'avant (`front`) |

## Limites connues

- Les petits textes (chiffres des plaques) restent flous à cette taille de texture.
- Les étriers de frein des modèles à roues nommées restent fixes avec la carrosserie (ils ne suivent pas la direction).
- Les halos des feux (`*_glows`) et les copies « allumées » sont retirés : plus de halo de feu stop sur ces voitures.
- Le jeu prend le rayon de la première roue du fichier pour les quatre roues ; l'outil garde donc l'ordre des roues de l'original.
- Une décalcomanie transparente posée sur une autre pièce perd ses parties semi-transparentes.
