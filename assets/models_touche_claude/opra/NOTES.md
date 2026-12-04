# opra — touche Claude (2026-10-29)

Source : `assets/all_new_models_v23/opra/opra_3d_v3.glb` (scan Hi3D + enseignes Codex), conservé tel quel ;
géométrie nette ajoutée par `tools/touche_claude/opra/build.py` (texture pierre : `stone_tex.py`).

## Écarts relevés (référence → Codex)
- Arêtes molles du scan : pas d'acrotère net, angles arrondis/bosselés, pignons irréguliers.
- Mur de pierre à chevron (diagonale montante à gauche) peu lisible : simple trait sur bardage gris.
- Lettres dorées très fines (5 cm), doré terne ; entrée sans encadrement doré marqué ; pas d'appliques.

## Changements
- Acrotères à couvertine débordante (14 cm) + relevés sur les 3 volumes, cornières verticales aux angles,
  bandeau d'acrotère plan sur le volume droit (masque le bombé du scan).
- Parement de pierre en relief (44 cm, texture ledgestone sombre + normal map, 2 m/tuile) : diagonale du
  volume gauche avec tableaux autour des 4 fentes, soubassement du volume droit percé aux 2 fenêtres
  (détectées par raycast) ; listels noirs sur la diagonale et les arases.
- Bardage noir plan au-dessus de la diagonale et sur les deux pignons, couvre-joints fins.
- Lettres/logos des deux enseignes extrudés ×3,2 (≈16 cm), matériau laiton doré métallique.
- Entrée : bandeau et jambages en laiton, cadre doré de l'enseigne arabe, 5 downlights ; appliques
  lumineuses (émissives) en façade et sur le pignon gauche.

## Chiffres
- Triangles : 255 135 → 256 263 ; poids : 9,8 Mo → 11,2 Mo (texture pierre 1024 px embarquée).
- Bounds glTF (Y haut) : avant x[-7.43, 7.57] y[0, 13.49] z[-24.00, 24.01]
  → après x[-7.59, 7.57] y[0, 13.62] z[-24.12, 24.01] (origine au sol et orientation inchangées).

## Limites
- Le scan reste dessous : la toiture, l'arrière et la zone de l'entrée en retrait gardent son aspect mou.
- Lumières = matériaux émissifs (pas de vraies sources). Plantes et vitrages d'origine conservés.
