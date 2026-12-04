# Quatrième immeuble résidentiel — commerce au RDC

Référence : `C:\Users\anass\Pictures\974a414d-89a9-4e8e-8160-8393547134f2.png`
Sortie : `assets/buildings/immeuble_residence_974a.glb`

## Relevés

Vue de face extraite de la planche : 497 × 752 px.

Dimensions retenues : **8,5 m × 10,0 m au sol, 12,5 m de haut**.

| niveau | hauteur |
|---|---|
| soubassement | 0,50 m |
| RDC (commerce + rideau) | 3,2 m |
| étages 1 à 3 | 2,8 m |
| local toit | 0,9 m |

## Scripts

```
python tools/immeuble_residence_974a/prepare.py
blender -b --python tools/immeuble_residence_974a/build.py -- \
    assets/buildings/immeuble_residence_974a/immeuble_residence_974a.glb \
    assets/buildings/immeuble_residence_974a/controle
```

- `prepare.py` extrait la façade avant et génère les textures procédurales.
- `build.py` construit :
  - soubassement rouge/noir,
  - corps principal (façade avant photo),
  - bandeaux entre étages sur pignons/arrière,
  - toit plat + parapet,
  - petit local sur le toit,
  - fenêtres de pignons/arrière,
  - parabole sur le toit,
  - lampadaire sur le pignon droit,
  - câbles électriques.

## Résultat

`assets/buildings/immeuble_residence_974a.glb` — **0,39 Mo, 218 triangles**.

Comparaison : `assets/buildings/immeuble_residence_974a/controle/compare_immeuble4.jpg`

## Placement

Le modèle n'est pas encore référencé dans le jeu.
