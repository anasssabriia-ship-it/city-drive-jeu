# Deuxième immeuble résidentiel — modèle procédural

Référence : `C:\Users\anass\Pictures\6e853269-12a6-46e6-ad26-428f59071217.png`
Sortie : `assets/buildings/immeuble_residence_6e85.glb`

## Relevés

Vue de face extraite de la planche : 632 × 697 px.

| élément | rapport à H |
|---|---|
| largeur / hauteur | 0,91 |
| soubassement | 0,04 H |
| RDC | 0,25 H |
| étage 1 | 0,24 H |
| étage 2 | 0,23 H |
| étage 3 | 0,21 H |
| parapet/balustrade | 0,08 H |

Dimensions retenues : **11,0 m × 12,0 m au sol, 12,2 m de haut**.

## Scripts

```
python tools/immeuble_residence_6e85/prepare.py
blender -b --python tools/immeuble_residence_6e85/build.py -- \
    assets/buildings/immeuble_residence_6e85/immeuble_residence_6e85.glb \
    assets/buildings/immeuble_residence_6e85/controle
```

- `prepare.py` extrait la façade avant de la planche et génère les textures procédurales.
- `build.py` construit :
  - soubassement,
  - corps principal avec façade avant photo et pignons/arrière en crépi,
  - bandeaux rouges entre étages sur pignons/arrière,
  - toit plat,
  **balustrade en béton sur le devant et le pignon de rue**,
  - parapet plein arrière/droit,
  - petit local technique sur le toit,
  - fenêtres de pignon, câbles électriques.

## Résultat

`assets/buildings/immeuble_residence_6e85.glb` — **0,52 Mo, 706 triangles**.

Comparaison : `assets/buildings/immeuble_residence_6e85/controle/compare_immeuble2.jpg`

## Placement

Le modèle n'est pas encore référencé dans le jeu. Donne-moi l'emplacement (adresse, coords, ou repère Casa) pour l'intégrer.
