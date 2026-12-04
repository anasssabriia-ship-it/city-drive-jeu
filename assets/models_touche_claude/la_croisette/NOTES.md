# La Croisette — touche Claude (2026-10-29)

Base : pipeline procédurale Codex V2.3 (`tools/la_croisette_v23/build.py`), copiée et enrichie dans
`tools/touche_claude/la_croisette/` (`run.sh <tmp>` : prepare.py → build.py → render.py → compose.py ; `stats.py` pour les bounds).

## Écarts relevés (référence = planche multi-vues)
- RDC : murs entre baies à **bandes alternées gris/crème** (autour de l'ancre, de la porte et à droite) → l'Avant avait des pilastres gris lisses et un panneau d'ancre plaqué.
- Pas de **linteau granit** au-dessus des vitrines ni d'**appui crème** continu sous elles ; baies sans encadrement.
- Frise : **corniche granit foncée en saillie** (acrotère de la terrasse basse) absente (simple couvertine fine).
- Étage : fenêtres à **encadrements foncés épais** et appuis ; **corniche haute** sous le garde-corps ; parement à **joints horizontaux** partout (l'Avant : 3 joints géométriques, aplats).
- Toit plat nu, teinte vert-gris ; climatisation arrière gauche flottant au-dessus de l'aile basse.

## Changements
- Textures régénérées (1024 px, tuile 3 m) : parement crème à assises de 30 cm et joints verticaux décalés, granit moucheté plus foncé (échantillonné ~ (95,90,86)), membrane de toit gris clair à lés.
- RDC : parement rayé gris/crème en relief sur tous les trumeaux à droite de x≈7.7 m (ancre rapprochée du mur, fixée par boulons), linteau granit, bandeau sous frise, appui crème continu, encadrements foncés saillants des 6 vitrines et des 6 baies latérales.
- Corniche de frise à deux ressauts (débord 0,43 m) sur avant/côtés/arrière ; corniche haute à deux ressauts de l'étage ; socle d'étage.
- Étage : encadrements saillants + appuis sur les 5 fenêtres avant et les 6 latérales.
- Toiture : lanterneau vitré à profils, trappe, 5 ventilations, relevé sur la terrasse basse ; joints géométriques supprimés (portés par la texture).
- Groupes/structure, enseigne dorée extrudée, ancre 3D, baies photo, garde-corps conservés.

## Chiffres
| | Avant (Codex) | Après (Claude) |
|---|---|---|
| Triangles | 41 324 | 42 980 |
| Poids GLB | 2 200 208 o | 2 713 168 o |
| Bounds Blender min (x,y,z) | (-1.15, -1.85, -0.24) | (-1.15, -1.85, -0.24) |
| Bounds Blender max (x,y,z) | (24.15, 15.05, 9.08) | (24.15, 15.05, 9.10) |

Même échelle, même orientation (+Y haut glTF, façade avant vers -Z glTF / -Y Blender), même origine : remplacement direct.
18 images embarquées, pas d'extension requise.

## Limites
- Volume escalier/palier de gauche et pergola encore simplifiés (référence : volume plus haut et plus ouvert).
- Façade arrière et faces cachées toujours estimées ; vitrages photographiques opaques.
- Parement rayé limité à la partie droite du RDC (comme la référence) ; teintes de la référence légèrement plus contrastées/sales.
