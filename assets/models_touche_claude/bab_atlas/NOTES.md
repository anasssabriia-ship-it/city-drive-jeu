# bab_atlas — touche Claude (2026-10-29)

Source : `assets/all_new_models_v23/bab_atlas/bab_atlas_3d_v3.glb` (scan Hi3D + plans V23 : panneau, baies, enseignes).
Script : `tools/touche_claude/bab_atlas/build.py` (+ `render.py`, `compose.py`).
Commande : `blender -b -t 4 --python build.py -- <glb V23> bab_atlas_claude.glb`

## Écarts relevés (référence vs V23)
- Auvent rouge de l'étage : mince et aux arêtes molles (scan), pas de nez net ni de larmier.
- Couronnement du bloc rouge (acrotère) : bord flou, sans corniche.
- Nez de dalle du balcon : bord gris peu lisible entre le garde-corps et le bandeau d'enseignes.
- Garde-corps : texture floue sur maillage scanné, barreaux illisibles.
- Treillis du panneau : blob scanné (barres fondues, fragments), structure simplifiée.

## Changements
- Scan conservé (murs, RDC, baies, enseignes, face du panneau aplanie par Codex).
- Faces du scan retirées (~43 k triangles) : treillis sous/derrière le panneau, garde-corps scanné, montant parasite au-dessus de l'auvent droit.
- Auvent rouge balayé : débord 2,0 m, nez vertical chanfreiné 9,66→10,66 m, pente vers le mur, sous-face et bande sombre de larmier.
- Corniche d'acrotère rouge sombre (débord 0,46 m, 11,74→12,30 m).
- Nez de dalle du balcon gris clair chanfreiné (5,46→6,03 m, jusqu'à x = 7,08) + filet rouge sombre.
- Garde-corps acier : main courante tubulaire, 2 lisses, poteaux tous les ~1,9 m, barreaux tous les 13 cm, retours latéraux aux deux extrémités.
- Panneau : cadre périphérique sombre, 4 lisses et 7 montants au dos ; treillis : 7 poteaux avant, croix de Saint-André entre poteaux, lisses basse/médiane, 7 jambes de force arrière avec bracons et semelles, platines au sol ; caillebotis en pied de panneau.
- 7 matériaux unis ajoutés (rouge (176,40,34), rouge sombre, sous-face, béton clair, acier garde-corps, acier treillis, cadre), un objet par matériau.

## Chiffres
- Triangles : 241 338 → 201 665 (−43,3 k scan, +3,6 k géométrie nette).
- Poids : 9,56 Mo → 8,65 Mo. Textures inchangées (≤ 2048 px), pas de Draco.
- Bounds (Blender, Z haut) : avant (−7,00 ; −11,49 ; 0,00)→(7,00 ; 11,51 ; 23,00) ; après (−7,00 ; −11,52 ; 0,00)→(7,08 ; 11,52 ; 23,00). Même origine, même orientation, façade vers +X (Blender).

## Limites
- RDC (bandes noir/blanc des piliers, devantures) et mur rouge latéral restent ceux du scan (texture un peu sale).
- Le bloc rouge au-dessus de l'auvent reste moins haut que sur la référence (géométrie du scan conservée).
- Le cadre du panneau couvre ~5 cm du bord de l'affiche.
