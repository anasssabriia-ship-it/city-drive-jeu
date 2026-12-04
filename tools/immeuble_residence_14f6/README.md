# Troisième immeuble résidentiel — forme en L

Référence : `C:\Users\anass\Pictures\14f640b4-5311-4de0-b584-8a37e67b919b.png`
Sortie : `assets/buildings/immeuble_residence_14f6.glb`

## Relevés

Vue de face extraite de la planche : 518 × 610 px.
Le bâtiment se compose de **deux volumes** :

| volume | largeur | profondeur | hauteur |
|---|---|---|---|
| A (gauche, bas) | 4,6 m | 8,0 m | 8,7 m |
| B (droite, haut) | 4,7 m | 5,5 m | 11,5 m |

RDC 3,0 m ; étages ~2,8 m ; garde-corps de toit 0,85 m.

## Scripts

```
python tools/immeuble_residence_14f6/prepare.py
blender -b --python tools/immeuble_residence_14f6/build.py -- \
    assets/buildings/immeuble_residence_14f6/immeuble_residence_14f6.glb \
    assets/buildings/immeuble_residence_14f6/controle
```

- `prepare.py` découpe la façade avant en deux textures (`facade_avant_A.jpg` et `facade_avant_B.jpg`) pour
  les deux volumes, et génère les textures procédurales.
- `build.py` construit :
  - soubassement gris,
  - les deux volumes principaux,
  - bande bleue au-dessus du soubassement,
  - dalles de toit,
  **garde-corps métallique** sur les toits,
  - fenêtres de pignons/arrière,
  - parabole et lampadaire sur le pignon droit,
  - câbles électriques.

## Résultat

`assets/buildings/immeuble_residence_14f6.glb` — **0,48 Mo, 666 triangles**.

Comparaison : `assets/buildings/immeuble_residence_14f6/controle/compare_immeuble3.jpg`

## Placement

Le modèle n'est pas encore référencé dans le jeu. Donne-moi l'emplacement (adresse, coords, ou repère Casa).
