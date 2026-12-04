# hotel_val_anfa — touche Claude (2026-10-29)

Source : `tools/touche_claude/hotel_val_anfa/build.py` (copie améliorée de `tools/val_anfa_v23/build.py`,
mêmes textures/annotations V2.3 lues en lecture seule). Reproduction : `tools/touche_claude/hotel_val_anfa/run.sh`.

## Écarts relevés (référence vs Codex)
- Façade avant plate : sur la référence, les ailes latérales avancent devant le corps central, les
  piliers-enseignes gris « HOTEL CLUB VAL D'ANFA » sont très saillants, dépassent l'acrotère et finissent en pointe.
- Bandes de claustra traitées en simple aplat : sur la référence ce sont des pilastres en relief, collés aux piliers.
- Angles vifs : la référence a des angles en pilier (arrondis/à pans) qui dépassent la toiture.
- Pas de couronnement : la référence a un bandeau/corniche haut et une couvertine.
- Enseignes de toit trop petites et reculées de 4 m : sur la référence elles sont grandes, au bord de la façade, sur charpente.
- Soubassement sombre sous les claustras du rez absent.

## Changements
- Ailes avancées de 0,6 m (mur épais, baies/brise-soleil/allèges/claustras du rez/joints décalés).
- Piliers-enseignes : 0,8 m de saillie, montent à 19,1 m + pointe à 19,85 m, emblème, lettres recalées.
- Bandes claustra en pilastres saillants (joues + chapiteau), bande gauche recollée au pilier comme sur la référence.
- 4 piliers d'angle arrondis (bevel) dépassant l'acrotère, avec socle gris.
- Corniche de couronnement saillante + couvertine sur les 4 faces (suivant les ressauts).
- Enseignes avancées (y≈1,5–2,2 m), agrandies (~+15–20 %, proportions des textures conservées), treillis sous panneau.
- Plinthe grise de soubassement.

## Chiffres
- Triangles : 194 826 → 197 866 ; poids : 12,15 Mo → 12,35 Mo ; 30 images embarquées (inchangé), pas de Draco.
- Bounds (Blender Z-haut, m) avant : min (-1.59, -1.59, -0.24) max (41.59, 28.59, 21.55)
- Bounds après : min (-1.59, -1.59, -0.24) max (41.59, 28.59, 22.75) — même emprise/origine/orientation,
  seule la hauteur max monte (enseignes surélevées).

## Limites restantes
- Le plan reste rectangulaire : la légère cassure en plan de la façade (vue aérienne) n'est pas reproduite.
- Élévations latérales/arrière inchangées (arcs déjà présents) ; teinte pierre un peu plus claire que la photo.
- Les variantes `allege` de Codex ne sont pas reprises.
