# Sixième immeuble — vieillissant avec volets marron et linge

Référence : `C:\Users\anass\Pictures\Atlas architectural d'un immeuble vieillissant.png`
Sortie : `assets/buildings/immeuble_residence_atlas.glb`

## Relevés

Vue de face extraite de la planche : 514 × 748 px.

Dimensions retenues : **9,0 m × 10,5 m au sol, 13,0 m de haut**.

| niveau | hauteur |
|---|---|
| soubassement | 0,50 m |
| RDC | 3,2 m |
| étages 1 à 3 | 2,8 m |
| attic / local toit | 1,4 m |

## Scripts

```
python tools/immeuble_residence_atlas/prepare.py
blender -b --python tools/immeuble_residence_atlas/build.py -- \
    assets/buildings/immeuble_residence_atlas/immeuble_residence_atlas.glb \
    assets/buildings/immeuble_residence_atlas/controle
```

- `prepare.py` extrait la façade avant et génère les textures procédurales.
- `build.py` construit :
  - soubassement usé,
  - corps principal (façade avant photo),
  - frises vertes/corniches entre étages sur pignons/arrière,
  - toit plat + parapet,
  - petit local sur le toit,
  - fenêtres de pignons/arrière,
  - **linge qui sèche** au premier étage (corde + drap blanc + petit linge rouge),
  - câbles électriques.

## Résultat

`assets/buildings/immeuble_residence_atlas.glb` — **0,43 Mo, 176 triangles**.

Comparaison : `assets/buildings/immeuble_residence_atlas/controle/compare_immeuble6.jpg`

## Placement

Le modèle n'est pas encore référencé dans le jeu.
