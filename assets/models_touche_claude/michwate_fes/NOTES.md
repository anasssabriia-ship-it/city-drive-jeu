# Michwate Fès — touche Claude (2026-10-29)

Scripts : `tools/touche_claude/michwate_fes/` (`run.sh` = build → rendus → comparaison ; `build.py` dérivé de `tools/michwate_fes_v23/build.py`).

## Écarts relevés (planche vs Codex V2.3)
- Étage : deux cubes à arêtes vives, bloc droit trop large (jusqu'à x = 15,2) ; la planche montre un bloc droit
  plus étroit (≈ 6,2–12,2 m, haut 8,0 m), un bloc gauche à 7,7 m, une annexe basse à gauche, une terrasse d'angle à droite.
- Fascia bois plat (0,5 m d'épaisseur) ; planche : grand bandeau en saillie formant auvent, garde-corps fin au-dessus, piliers habillés larges.
- Pergola réduite à des solives ; planche : bandeau bois continu au même langage que le fascia, poteaux intermédiaires.
- Local vitré latéral simplifié (petite loggia) ; belvédère cubique ; cage bois à l'arrière gauche (planche : arrière droit).
- Volets : encadrements minces, pas de pilastre ; pas de couvertines ni d'arrondis.

## Changements
- Volumes d'étage pleins à arêtes arrondies (bevel 0,14 m) avec toit-terrasse creusé, acrotère et couvertine en débord ;
  proportions relevées sur l'élévation (x = (px − 252) × 0,0259 m). Annexe basse à gauche (haut 6,2 m), volume crème arrière droit.
- Fenêtres et volets réellement creusés (booléens) ; encadrements de volets épais en saillie (0,16/0,26 m), appuis, pilastre clair.
- Fascia bois profond : débord 0,72 m, hauteur 1,44 m, couvertine sombre, sous-face avec spots encastrés, retours latéraux ;
  enseignes FR/AR (contours d'origine) avancées sur la nouvelle face ; garde-corps fin sur la terrasse.
- Piliers bois élargis (pilier d'angle droit 1,3 m) sur socles pierre, éclairage rasant, soubassement pierre.
- Pergola : bandeau bois avant/latéral rainuré, 2 poteaux intermédiaires, solives plus épaisses.
- Local vitré d'angle (cadre sombre, dalle débordante), belvédère en porte-à-faux (boîte supérieure plus large que son socle) avec bande de fenêtres,
  grille technique à côté, cheminées recalées (sommet ≈ 10,3 m), climatiseurs sur le bloc droit, cage bois déplacée à l'arrière droit.
- Conservés : murs/vitrines du RDC, textures, enseignes tracées, mobilier, jardinières, descentes d'eau.

## Chiffres
| | Avant (Codex) | Après (Claude) |
|---|---|---|
| Fichier | 1 678 768 o | 1 879 312 o |
| Triangles | 22 976 | 26 000 |
| Images intégrées | 9 | 9 |
| Bounds min (Blender, Z haut) | (−5,05 ; −1,0 ; −0,08) | (−5,05 ; −1,0 ; −0,08) |
| Bounds max | (16,25 ; 14,2 ; 10,92) | (16,15 ; 14,2 ; 10,5) |

Même échelle, origine, orientation (façade avant vers −Y Blender) et emprise : remplaçable à la même place.

## Limites
- Volumes cachés et arrière toujours estimés (planche non cohérente en perspective).
- Vitrages photographiques opaques ; la caméra de la comparaison n'est qu'approchée de la vue planche (focale plus longue).
- Signes diacritiques arabes flottants hérités du tracé d'origine.
