# commissariat_3d_v2 — touche Claude (2026-10-29)

## Écarts relevés (référence vs modèle Codex v23)
- Bâtiment trop trapu : bandeau de façade bas (~1 m), acrotère qui laisse voir la toiture plate grise.
- Voûte cintrée qui couvre toute la moitié arrière et dépasse le bandeau avant : vue de face, on voit une toiture grise dominante.
  Sur la référence, la voûte est derrière, plus basse que l'acrotère, et déborde à droite sur poteaux (abri latéral).
- Bandeau latéral en pente (4,59 → 4,04 m) alors que la référence a un bandeau horizontal épais.
- Porche peu lisible : colonne inclinée, pas de poutre basse ni de sous-face, panneau « POLICE » collé au bandeau.
- Pylône et drapeau séparés ; sur la référence le mât du drapeau sort du sommet du pylône.

## Changements (script `tools/touche_claude/commissariat_3d_v2/build_claude.py`, copie modifiée de `tools/build_commissariat_3d_v2.py`)
- Murs avant 3,72 → 4,17 m ; bandeau avant épais 4,00 → 5,25 m (au lieu de 3,61 → 4,59), débord de 0,5 m avec sous-face, larmier et couvertine alu.
- Bandeaux latéraux horizontaux (droite + acrotère gauche) jusqu'à la voûte ; acrotère arrière du toit plat ; étanchéité gris clair cachée derrière l'acrotère.
- Voûte cintrée recentrée sur l'arrière (y 4,45 → 8,55), naissance 4,35 m, faîte 5,35 m ; prolongée de 1,2 m au-delà du mur droit sur deux poteaux avec consoles et longrines (arc métallique visible de côté) ; tympan gauche vitré conservé.
- Porche : colonne droite légèrement fuselée sur base et chapiteau, poutre basse de porche, sous-face, retour gauche, seuil avancé.
- Enseigne « Sûreté nationale » agrandie (4,70 × 1,00 m) ; plaque « POLICE » en drapeau suspendue à une barre au bout du bandeau.
- Pylône sur socle (3,7 m) ; mât du drapeau qui sort du sommet du pylône ; haubans vers les angles de l'acrotère ; caméras remontées sous le débord.
- Vitrages photographiques V23 (vitre_porche / vitre_angle / vitre_laterale) réappliqués ; pierres, grilles, portes, buisson, clôture conservés.

## Chiffres
| | Avant (Codex v23) | Après (Claude) |
|---|---|---|
| Fichier | 4,80 Mo | 4,63 Mo |
| Triangles | 54 804 | 58 096 |
| Bounds Blender (Z haut) min | (-1,70 ; -2,55 ; -0,14) | (-1,70 ; -2,55 ; -0,14) |
| Bounds max | (13,70 ; 9,70 ; 8,79) | (13,70 ; 9,70 ; 10,12) |

Même échelle, même orientation (façade vers -Y Blender / +Z glTF), même origine au sol, même emprise (parvis inchangé) : remplaçable à la même place. Seule la hauteur max augmente (drapeau au-dessus du pylône).

## Limites
- Le bâtiment reste plus large que sur la référence (emprise conservée volontairement, ~12 m de façade).
- Volumes arrière et côté gauche toujours estimés (non visibles sur la référence).
- Vitrages photographiques opaques ; textures de pierre identiques à l'ancien modèle.
