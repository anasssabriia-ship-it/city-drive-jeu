# Cinquième immeuble — style Art déco / carreaux jaunes

Référence : `C:\Users\anass\Pictures\9fd55385-aebb-4b2c-b01d-e160d816b9d7.png`
Sortie : `assets/buildings/immeuble_residence_9fd5.glb`

## Relevés

Vue de face extraite de la planche : 505 × 745 px.

Dimensions retenues : **8,8 m × 10,5 m au sol, 13,0 m de haut**.

| niveau | hauteur |
|---|---|
| soubassement | 0,50 m |
| RDC (portes métalliques + entrée décorée) | 3,2 m |
| étages 1 à 3 | 2,8 m |
| attic / local toit | 1,4 m |

## Scripts

```
python tools/immeuble_residence_9fd5/prepare.py
blender -b --python tools/immeuble_residence_9fd5/build.py -- \
    assets/buildings/immeuble_residence_9fd5/immeuble_residence_9fd5.glb \
    assets/buildings/immeuble_residence_9fd5/controle
```

- `prepare.py` extrait la façade avant et génère les textures procédurales.
- `build.py` construit :
  - soubassement foncé,
  - corps principal (façade avant photo),
  **frises grises décoratives** entre étages sur pignons/arrière,
  - toit plat + parapet,
  - petit local sur le toit,
  - fenêtres de pignons/arrière,
  - parabole sur le toit.

## Résultat

`assets/buildings/immeuble_residence_9fd5.glb` — **0,42 Mo, 198 triangles**.

Comparaison : `assets/buildings/immeuble_residence_9fd5/controle/compare_immeuble5.jpg`

## Placement

Le modèle n'est pas encore référencé dans le jeu.
