# Rochers et sols scannées allégés — 23 novembre 2026

Quatre modèles de Codex, « reconstruits en version allégée avec le même rendu visuel pour qu'on puisse les réutiliser » :

- `resultats_codex/concarneau_beach_rock_formation.glb`
- `resultats_codex/beach-rocks13 (1).glb` — octet pour octet identique à `beach-rocks13.glb` (doublon de téléchargement,
  une seule source gardée)
- `resultats_codex/ground_decimated_3d_scan.glb`
- `resultats_codex/road__avenue__street.glb`

(La cible est nommée « rochers_plage » pour avoir commencé par les rochers ; elle sert maintenant de dépôt unique aux
scans lourds de Codex : rochers, sol, chaussée.)

## Chaque fichier a son propre problème, donc son propre remède

| entrée | triangles | textures | poids | diagnostic |
|---|---|---|---|---|
| concarneau | **1 535** | 8192×8192 JPEG (42,97 Mo) + 8192² PNG ORM | 43,4 Mo | géométrie déjà minimale : **tout est dans la texture** (~700 kpx/m²) |
| beach-rocks13 | **84 313** pour 2,16 × 1,73 × 0,38 m | 8192×2048 | 7,7 Mo | **le maillage** est hors proportion (116 000 tri/m²) |
| ground scan | **302 297** en 4 couches superposées du même sol | 4 × 1024² PNG, alpha plein mais opaque | 19,35 Mo | les deux à la fois, et les PNG coûtent 8,8 Mo pour rien |
| road / avenue | **620** (un plan de 1 × 1,5 km) | 3 × 2048² PNG : couleur, ORM, **normales** | 14,78 Mo | 100 % images ; la carte de normales seule fait 7,88 Mo — et un JPEG dessus se voit d'habitude |

## Sorties

| sortie | réglages | résultat | écart visuel |
|---|---|---|---|
| `assets/rochers_plage/rocher_concarneau_lite.glb` | géométrie intacte, textures 8192² → 4096² | 43,4 Mo → **6,87 Mo** (−84 %) | 0,15/255 ; **0,00 %** des pixels |
| `assets/rochers_plage/rocher_beach_rocks13_lite.glb` | 25 000 tri, texture → 4096×1024 | 7,7 Mo → **1,63 Mo** (−79 %) | 1,30/255 ; **2,77 %** |
| `assets/rochers_plage/sol_scan_lite.glb` | 150 000 tri (ratio global), PNG → JPEG q88 à 1024² | 19,35 Mo → **7,68 Mo** (−60 %) | 0,59/255 ; **0,23 %** |
| `assets/rochers_plage/route_avenue_lite.glb` | géométrie intacte (620 tri, tangentes rendues), couleur → JPEG 2048, ORM + normales → PNG 1024 | 14,78 Mo → **3,70 Mo** (−75 %) | 0,19/255 ; **0,01 %** (vue plongeante) et 0,04/255 ; **0,02 %** (vue rasante) |

## Les réglages viennent de mesures, pas d'intuition

**beach-rocks13** : à 25 000 triangles, passer la texture de 2048 à 4096 fait tomber l'écart de 5,75 % à 2,77 % des
pixels, alors que 12 000 → 25 000 triangles ne le fait que de 6,71 % à 5,75 %. Sur ce modèle **c'est la texture qui coûte
le rendu**, pas le maillage.

**ground scan**, isolé cause par cause (une seule modification à la fois, même caméra) :

| variant | poids | pixels sensiblement différents |
|---|---|---|
| source | 19,35 Mo | — |
| décimation seule → 75 000 tri | 12,45 Mo | 3,87 % |
| PNG → JPEG seul (maillage intact) | 11,55 Mo | **0,00 %** (écart max 10/255) |
| 150 000 tri + JPEG | **7,68 Mo** | **0,23 %** |
| 75 000 tri + JPEG | 5,45 Mo | 3,90 % |
| 37 500 tri + JPEG | 3,68 Mo | 7,38 % |

La ré-encode PNG → JPEG est **gratuite visuellement** et enlève 7,8 Mo : la prendre ou non n'était pas une question de
goût. Le point de bascule de la décimation est 150 000 triangles ; à 75 000 on commence à voir le micro-relief s'écraser.
C'est donc 150 000 qui est livré. Si un usage veut encore moins lourd, `alleger.py ... 75000 1024 --recode` rend la
variante 5,45 Mo déjà mesurée ici.

**road / avenue** : comme la carte de normales fait à elle seule 7,88 Mo, trois sorties ont été mesurées, chacune
photographiée **de dessus et à ras le bitume** (`--rasant` : c'est là que le JPEG d'une normale se voit) :

| variant | poids | pixels différents (dessus / rasant) |
|---|---|---|
| couleur JPEG, ORM + normales PNG à 2048 | 12,02 Mo | (non rendu : écart connu nul sur les données, la couleur seule est déjà mesurée ailleurs) |
| **couleur JPEG 2048, ORM + normales PNG 1024** ← livré | **3,70 Mo** | **0,01 % / 0,02 %** |
| tout en JPEG à 2048 | 4,08 Mo | 0,01 % / 0,01 % |

Rétrospectivement instructif : sur *cette* texture, le tout-JPEG est **plus gros** (4,08 Mo) que les cartes de données
réduites de moitié en PNG (3,70 Mo), pour un écart visuel équivalent. Le PNG 1024 gagne donc des deux côtés.

## Scripts

- `diagnostic.py — python tools/rochers_plage/diagnostic.py modele.glb [...]`
  répartition du poids (maillage vs images), triangles et emprise par primitive, transformations des nœuds (la lecture
  d'un `matrix` vaut mieux que `scale` : beaucoup de fichiers n'ont que ça), et pour chaque image taille, format, poids
  et **si son alpha sert vraiment**. À lancer avant de choisir les réglages.
- `alleger.py — blender -b --python tools/rochers_plage/alleger.py -- entree.glb sortie.glb [triangles] [texture_max] [--weld] [--recode] [--data-max=N] [--tout-jpeg]`
  décimation (collapse, `delimit NORMAL/MATERIAL/SEAM/UV` pour que les coutures tiennent et qu'aucune fente ne s'ouvre),
  réduction et/ou ré-encodage des images, export GLB embarqué.
  `--recode` : ré-encode aussi les images déjà à bonne taille (les PNG de scan pèsent lourd pour rien).
  `--data-max=N` : plafond séparé pour les cartes **Non-Color** (normales, ORM), qui ne doivent pas passer en JPEG.
  `--tout-jpeg` : n'existe que pour mesurer ce que coûte le JPEG sur ces cartes (voir la chaussée).
- `rendu.py — blender -b --python tools/rochers_plage/rendu.py -- modele.glb sortie.png [cadre] [camera.txt] [--rasant]`
  image de contrôle cadrée sur la boîte englobante, caméra **figeable** par fichier `.cam.txt`, et `--rasant` pour un
  point de vue à 6° au-dessus du sol (l'angle où les artefacts de normales se voient).
- `comparer.py — python tools/rochers_plage/comparer.py dossier source.png lite.png nom`
  écart pixel moyen, part des pixels où l'œil voit une différence, et JPG côte à côte.

### Pièges relevés, traités dans le code

1. **`img.has_data` vaut `False`** sur les images d'un GLB importé : filtrer là-dessus fait croire que toutes les images
   sont déjà petites — 43 Mo ressortaient 43 Mo. C'est `img.size` qu'il faut regarder.
2. **Toucher `file_format` recharge le tampon à sa taille source** : le `scale()` doit venir *après* `filepath_raw`,
    `file_format` et `source`, sinon il est annulé ; et il faut `pack()` après `save()`, sinon l'exporteur glTF réutilise
    les anciens octets embarqués.
3. **Le test d'alpha ne peut pas passer par Pillow** (absent du Python de Blender) : il sonde le tampon lui-même. Les
   PNG du scan arrivent en RGBA avec alpha calé à 255 — sans ce test, 8,8 Mo de PNG inutiles restaient dans le fichier.
4. **L'exporteur laisse tomber les TANGENTES** que la source portait (chaussée avec carte de normales) : elles sont
   maintenant rendues, mais **seulement quand la source en avait** — l'option activée pour tout ajouterait ~12 octets par
   sommet à des modèles qui n'en avaient pas (le scan de sol : +2,6 Mo pour rien).
5. **Un argument se reconnaît à sa forme, pas à sa place** : passer la caméra avant le cadre (ou un drapeau entre les
   deux) faisait lire un chemin `.cam.txt` comme un nombre, et le rendu ne partait pas du tout.

Deux corrections d'outil apportées par le scan :

- le **ratio de décimation est global**, pas par maillage : « 60 000 triangles » sur un sol en quatre couches signifiait
  60 000 *par couche*, donc 240 000 au total ;
- la **caméra de contrôle est figée** : la boîte englobante change après décimation, et sans `.cam.txt` le rendu
  décalé faisait mesurer 14,48 % d'écart là où la perte réelle était 3,90 %.

L'espace couleur de chaque image est noté avant, remis après : un `metallicRoughness` repassé en sRGB changerait la
rugosité, donc le rendu. Le `--recode` ne touche jamais une image dont l'alpha sert vraiment.

## Réutilisation

Les GLB de sortie sont autonomes (images embarquées), **hiérarchie et échelle conservées** — vérifié sur le scan, dont
le nœud parent est à l'échelle 100 : la source et l'allégé gardent les mêmes coordonnées locales (X −16,04..16,76) et le
même `scale=[100,100,100]` sur `gound01_low`. Même nom de matériau, mêmes UV : ils se chargent comme n'importe quel
autre GLB du jeu (`loadShared`/`city.js` côté navigateur, pipeline Interchange côté Casa). Les originaux restent dans
`source/`, les images de contrôle dans `controle/`.
