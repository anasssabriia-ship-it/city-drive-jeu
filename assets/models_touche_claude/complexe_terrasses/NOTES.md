# complexe_terrasses — touche Claude (2026-10-29)

Base : `tools/complexe_terrasses_v23/build.py` (Codex, procédural). Copie améliorée :
`tools/touche_claude/complexe_terrasses/` (`run.sh` = prepare → build → render ×3 → compose).

## Écarts relevés (référence vs Codex)
- Dalles fines (0,28–0,3 m) sans débord : la référence montre des dalles épaisses (0,8–1 m) en
  porte-à-faux, surtout la grande dalle sombre au-dessus du 1er étage du bloc gauche, sous-face claire.
- Auvent incliné en bois : 3 pans pleins presque fermés, pente raide ; référence = grandes lames
  rasantes ouvertes sur chevrons.
- Bandeau de lames du pavillon peu profond, sans fond sombre.
- Pilier en pierre brune appareillée à l'entrée absent.
- Végétation : petites jardinières isolées à arbustes « feuilles », la référence montre des
  jardinières continues en pierre claire garnies de buis boules serrés + petits arbres tiges.
- Toits : cubes gris clairs dispersés (dont un sur le couronnement) ; référence = blocs sombres
  groupés + long local technique noir.
- Teintes : pierre sombre trop grise/froide (réf. ~ (43,36,30)–(66,62,55)), parvis trop gris.

## Changements
- Dalles en porte-à-faux à chaque niveau : nez sombre épais (0,7–1,0 m, retour sur les côtés,
  joint creux, couvertine métal), sous-face claire, terrasse carrelée ; grande dalle du bloc gauche
  à 2,2 m devant la façade. Garde-corps verre remontés sur les nez.
- Auvent : 17 lames bois inclinées dans la pente (~32°), 7 chevrons, poutre basse, tirants/bielles.
- Pavillon : 11 lames de 36 cm de profondeur + fond bois sombre ; cadre d'enseigne métal + bague du logo.
- Pilier + retour en pierre brune appareillée à l'entrée ; bornes en pierre claire de part et d'autre.
- Jardinières continues (façade, côtés, bord de chaque terrasse) avec boules taillées (icosphères
  lissées, 4 verts) et tiges ; arbres conservés.
- Toit : 4 blocs de clim sombres groupés + local technique à lames ; édicule beige sur le couronnement.
- Textures recolorées (échantillonnées sur reference.png) : pierre sombre chaude, pierre beige,
  parvis chaud, pierre brune, bois veiné.

## Chiffres (avant → après)
- Triangles : 70 052 → 51 904 (les arbustes « 100 feuilles » remplacés par des boules ; détail
  architectural en hausse).
- Poids GLB : 5,9 Mo → 3,7 Mo ; 14 textures embarquées ≤ 512 px ; pas d'extension obligatoire.
- Bounds (Blender, Z haut) : min (-2,40 ; -4,20 ; -0,36) max (36,80 ; 25,00 ; 17,10) → identiques.
  Même origine, même orientation, même façade avant (−Y Blender = +Z glTF).

## Limites
- Vitrages toujours photographiques plats (pas d'intérieur).
- Auvent en un seul pan (la référence en montre deux superposés) ; pas de palmiers.
- Façades arrière/latérales inchangées (estimées).
