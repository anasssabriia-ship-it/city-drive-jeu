# Immeuble résidentiel — modèle procédural d'après la planche de vues

Référence : `C:\Users\anass\Pictures\bbbc38f4-4283-40a6-bca6-7e50feea0c09.png`
Sortie : `assets/buildings/immeuble_residence_bbc.glb`

## Relevés sur l'image

La planche fournit une vue de face quasi orthogonale (474 × 710 px dans l'image 1536 × 1024) :

| élément | px | rapporté à la hauteur H |
|---|---|---|
| hauteur totale | 710 | 1,00 H |
| largeur façade | 474 | 0,67 H |
| soubassement | 30 | 0,04 H |
| RDC | 180 | 0,25 H |
| étage 1 | 175 | 0,25 H |
| étage 2 | 175 | 0,25 H |
| local de toit | 124 | 0,18 H |

Dimensions retenues : **7,6 m × 9,0 m au sol, 11,4 m de haut**.

## Scripts

```
python tools/immeuble_residence_bbc/prepare.py
blender -b --python tools/immeuble_residence_bbc/build.py -- \
    assets/buildings/immeuble_residence_bbc/immeuble_residence_bbc.glb \
    assets/buildings/immeuble_residence_bbc/controle
```

- `prepare.py` extrait la façade avant de la planche et génère les textures procédurales
  (`mur_lateral.jpg`, `toit.jpg`, `beton_attic.jpg`, `soubassement.jpg`, `bordure.jpg`).
- `build.py` construit :
  - le soubassement noir,
  - le corps principal (façade avant mappée avec la photo, pignons/arrière en crépi),
  - les bandeaux rouges entre étages sur pignons/arrière,
  - le toit plat,
  - le petit local technique sur le toit avec toit en pente,
  - l'antenne, la parabole, les fenêtres de pignon.

## Résultat

`assets/buildings/immeuble_residence_bbc.glb` — **0,43 Mo, 200 triangles**.

Comparaison : `assets/buildings/immeuble_residence_bbc/controle/compare_immeuble.jpg`

## Placement dans le jeu

Le modèle n'est pas encore référencé dans `src/main.js` ni dans Casa. Donne-moi l'adresse ou
les coordonnées (web : longitude/latitude ou x/y en mètres ; Casa : repère dans la scène) et
je l'intègre comme les autres bâtiments du quartier.
