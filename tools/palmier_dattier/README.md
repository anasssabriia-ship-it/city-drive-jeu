# Palmier dattier — modèle procédural d'après la planche PNG de l'utilisateur

Référence : `C:\Users\anass\Pictures\pngtree-date-palm-tree-on-transparent-background-png-image_12747333.png`
(360 x 360, Phoenix dactylifera). Sortie : `assets/plants/palmier_dattier.glb`.

## Ce qui a été relevé sur l'image, et ce qu'il en découle

Lecture de la silhouette bande par bande (29 px de large pour 327 px de haut au niveau du fût, 267 px de large de
couronne) :

| relevé | en pixels | rapporté à la hauteur H |
|---|---|---|
| diamètre du fût | 29 | 0,089 H |
| diamètre du pied évasé | 49 | 0,15 H |
| largeur de couronne | 267 | 0,82 H |
| feuillage (bandes 1 à 7/10) | — | les 70 % supérieurs |
| teinte feuillage | — | (89,94,72) → (103,104,77) |
| teinte fût | — | (105,86,60) en haut → (136,113,84) au pied |

D'où, dans la hauteur **finale** H : sommet du fût à 0,58 H, jeunes palmes montant de 0,42 H au-dessus du fût
(jusqu'au sommet réel), palmes externes retombant à ~0,28 H, rayon de couronne 0,41 H.

**Piège de la première version** : ces relevés sont des *diamètres* et des *largeurs*. Pris pour des rayons, le fût
sortait deux fois trop gros. Second piège : exprimer les proportions dans une échelle intermédiaire puis normaliser la
hauteur multipliait tout par 1,37 — le fût regrossissait et la couronne dépassait le 0,82 H visé. Les constantes sont
donc écrites directement dans H, et la normalisation finale ne fait plus que 0,9993.

## Deux scripts

```
python tools/palmier_dattier/preparer.py
blender -b --python tools/palmier_dattier/build.py -- assets/plants/palmier_dattier.glb 6.8 \
         assets/plants/palmier_dattier/controle
```

- `preparer.py` dessine les deux textures (aucun fichier externe) :
  - `tronc.jpg` 512 x 1024 — spirale de bases de feuilles en losanges (26 rangs, 16 colonnes, rangs pairs décalés),
    plus claire vers le pied, nervure et ombre portées ;
  - `palmes.png` 512 x 1024 alpha — six cellules, chacune une palme pennée : rachis courbe, **deux paires de pinnes
    par cran** (à une seule, on voyait le fond entre les lanières), lanières fines qui pendent, teinte qui s'éclaircit
    vers la pointe et cellule par cellule.
- `build.py` génère le fût (anneaux, pied en bulbe, renflement sous la couronne, léger arc), l'armure de bases au
  collet, et la couronne en **courbe paramétrée rayon/hauteur** — pas en direction qui balaie un angle : cette
  version-là faisait des coudes recroquevillés sur le fût, puis un parasol plat. Trois étages :
  21 jeunes palmes dressées (bosselage du sommet), 40 palmes mûres sur toute la gamme d'inclinaison avec voûte
  (elles montent avant de s'étaler), 14 palmes pendantes contre le fût (sinon le tronc reste nu au milieu).
  Azimut à l'angle d'or, variation de longueur/envergure/cellule par palme.

## Sortie

`assets/plants/palmier_dattier.glb` — **0,89 Mo, 7 514 triangles** pour l'ensemble des LOD :
lod0 5 916 (54 palmes × 2 rubans), lod1 1 314, lod2 284. Hauteur cuite dans les sommets (0 → 6,80 m), origine au pied,
Z vers le haut, deux matériaux (fût opaque, palmes en alpha clip). Comparaison :
`assets/plants/palmier_dattier/controle/compare_palmier_dattier.jpg` (planche à gauche, rendu face, rendu trois quarts).

## Autres hauteurs

Le deuxième argument est la hauteur réelle : `... 4.2` pour un sujet jeune, `... 9.5` pour un vieux dattier. Les
proportions suivent (tout est en fractions de H). Pour de la variété en ville, changer la graine plutôt que la
hauteur : `random.Random(5)` et `EPS = random.Random(5)` en tête de build.py.

## Planter en ville (non fait)

Comme les autres palmiers : une entrée `('palmier_dattier', x, y, z, ...)` dans les fichiers `.props.json` que lit
`src/main.js`, ou un repère dans Casa. Le GLB n'est référencé nulle part pour l'instant.
