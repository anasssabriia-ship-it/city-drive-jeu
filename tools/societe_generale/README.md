# Agence Société Générale — bâtiment modélisé d'après planche (23 novembre 2026)

L'utilisateur a fourni une fiche architecturale style GTA V, « resultats_codex/Fiche architecturale GTA V – Société
Générale.png » (1448 x 1086), avec cinq vues (héros, face, côté, arrière, isométrique) et un carton de matériaux.
Objectif : le modéliser comme asset de jeu réutilisable, en un seul GLB.

## Cotes

Elles sont **mesurées sur la planche**, pas devinées. La vue de face donne l'échelle : la masse de pierre court de
y = 555 (corniche) à y = 722 (pied du mur), soit 167 px, et la fiche annonce deux niveaux plus acrotère — 8,60 m
d'un sol à l'autre, donc **19,4 px/m**. Avec ça :

| relevé | px | mètres |
|---|---|---|
| façade avant (mur de pierre, vue de face) | 403 | 20,80 |
| profondeur (vue de côté) | 383 | 19,70 |
| emprise totale de la parcelle (avant) | 449 | 23,10 |
| socle vu de côté | 424 | 21,90 |

D'où un **anneau de jardin d'environ 1,10 m seulement** entre le bâti et la bordure — détail important : c'est ce qui
a fait planter les palmiers *sur* le toit au premier essai (voir plus bas).

Programme retenu : RDC 0,18..3,30 sous face (4,20 m), plancher 0,55, étage 4,20..7,55, acrotère 8,60 sur le corps
haut A et 7,30 sur le corps bas C, vide central (le « central open frame » de la fiche) entre x = 1,00 et 4,40,
fond de niche à y = -6,10.

## Deux scripts, dans l'ordre

```
python tools/societe_generale/prepare.py
blender -b --python tools/societe_generale/build.py -- assets/societe_generale/societe_generale.glb \
         assets/societe_generale/controle
```

- `prepare.py` produit **deux familles de textures**, parce que le mapping n'a rien à voir :
  - *tuilées en mètres* : `pierre.jpg` (panneaux 1,20 x 0,60), `coping.jpg`, `pavage.jpg` (0,90), `toit.jpg`,
    `granit.jpg`, `jalouse.jpg` ;
  - *atlas 2048²* pour ce qui est unique : **découpé dans la vue héros** de la planche (l'enseigne avec son texte
    arabe — redessiner de l'arabe sans shaping donne des lettres détachées —, le logo rouge/noir, les reflets de
    palmiers dans les grands vitrages, les portes d'entrée, le soubassement), plus les vitrages à petits bois et les
    pastilles de couleur, **dont les teintes sont levées sur la fiche** (pierre #dec4a6, etc.).
  - `calques.png` (1024² RGBA) réunit haie, dracaena et barreaudage pour une seule matière à alpha.
- `build.py` construit la géométrie (boîtes + façades percées en cellules), pose le mobilier de toiture, la parcelle,
  le muret de jardin, le garde-corps, la haie, les pots, et **six images de contrôle** (héros, face, côté, arrière,
  aérien, entrée) dans `controle/`.

## Sortie

`assets/societe_generale/societe_generale.glb` — **1,62 Mo, 4 946 triangles** (1 898 pour le bâti + un palmier partagé
en six instances), 9 matériaux sur le maillage du bâtiment + 3 pour le palmier, textures embarquées. Échelle réelle,
origine au centre de la parcelle, façade principale vers -Y, z 0 = chaussée.

## Quatre pièges corrigés en route

1. **Fantômes de fenêtres dans le parement.** Le grain du mur était relevé sur une photo de façade : répété en tuiles
   de 6 x 3 m, il imprimait joints, fenêtre et ombre de palmier sur tout le bâtiment. Le parement est devenu
   purement bruité (deux longueurs d'onde).
2. **Ouvertures bouchées.** Les panneaux de façade percés étaient posés exactement au même plan que les faces du
   massif : le massif dessinait par-dessus. Les noyaux sont maintenant **en retrait de 0,35 m**, le panneau percé
   tient le nu, et l'épaisseur de l'ouverture se voit enfin.
3. **Cartes invisibles.** EEVEE ne rend qu'une face : haies, garde-corps et vitrages en cartes simple-face
   disparaissaient selon le côté d'où l'on regardait. Le sens des sommets est maintenant choisi d'après la normale
   calculée sur les sommets (`BMFace` n'a pas de `calc_normal()` en 5.0) et, pour le pourtour, vers l'extérieur de la
   parcelle.
4. **Palmiers fantômes dans le modèle.** `palmier_canaries_grand.glb` contient LOD0, LOD1 et LOD2 : seul LOD0 était
   assemblé, LOD1/LOD2 restaient en scène et partaient à l'export, calés sur l'origine — sous le bâtiment. Le
   diagnostic du GLB (`tools/rochers_plage/diagnostic.py`) l'a montré : 7 132 triangles annoncés pour 4 946 utiles.
   Ils sont supprimés avant l'export.

Restent, à l'œil, des joints de toiture un peu marqués et le dessus de haie légèrement « peigné » ; la fiche, elle,
montre une grille de panneaux très nette, ce qui a guidé le réglage des joints en **pixels** et non en millimètres
réels (à 12 mm, soit 2 px, la trame disparaissait dès qu'on prenait du recul).

## Intégration possible (non faite)

Le GLB est prêt à être posé en ville, mais rien n'a été branché :
- navigateur : une entrée dans la liste des bâtiments de `src/main.js` (comme `assets/mosquee_hassan2.glb`), avec sa
  position sur le plan ;
- Casa (Unreal) : import par le pipeline Interchange du projet, comme les autres repères.

Dire où il doit tenir (angle d'avenue, face à la mer, à la place du modèle existant s'il y en a un) et je fais le
raccord.
