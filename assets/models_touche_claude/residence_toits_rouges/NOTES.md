# residence_toits_rouges — touche Claude (2026-10-29)

Script : `tools/touche_claude/residence_toits_rouges/build.py` (+ `render.py`, `compose.py`, `run.sh` qui enchaîne tout).
Base : pipeline V2.3 de Codex (`tools/residence_toits_rouges_v23/build.py`), rez-de-chaussée conservé
(15 baies mesurées et leurs textures, portail, marches, clôture/lanternes, fenêtres latérales/arrière).

## Écarts relevés (référence = planche multi-vues)
- Étage : la référence a un étage **continu en retrait** (vitrages + garde-corps vitré) sur tout le
  rez-de-chaussée ; le V2.3 avait une grande terrasse vide avec des cubes isolés.
- Toits rouges : pavillons en avancée sous de grands toits à croupes **avec débord**, planche de rive
  blanche, génoise, auvents dorés inclinés dessous ; le V2.3 avait des pyramides sans débord.
- Rez-de-chaussée : pilastres entre les baies, entablement épais, acrotère plein + verre ; le V2.3
  était un mur plat avec deux corniches minces.
- Attiques à couverture dorée sur poteaux (3e niveau) visibles en vue haute ; absents.

## Changements
- Étage en retrait (4 ailes + 2 liaisons, 4,77→7,55 m) avec baies, bandeau, corniche, muret + garde-corps
  vitré découpés automatiquement là où un autre volume les masquerait.
- 6 pavillons en avancée (avant/arrière) jusqu'à 7,95 m, toits à croupes vrais (faîtage si
  rectangulaire), pente 34°, débord 0,72 m, sous-face, planche de rive, chevrons apparents, génoise
  (rang de tuiles canal + rang enduit), tuiles galbées individuelles conservées ; auvent doré incliné
  avec lambrequin orangé au-dessus des baies.
- Toit du portail refait avec le même système (pente 40°, débord 0,45 m) ; portail rehaussé à 6,0 m
  pour dominer l'acrotère comme sur la planche.
- Rez-de-chaussée : pilastres + bases + chapiteaux (façade et côtés), soubassement, entablement à trois
  ressauts sur les 4 faces, acrotère plein avec couvertine, garde-corps vitré.
- 4 attiques à couverture dorée, pergolas dorées, climatiseurs replacés.

## Chiffres
| | Avant (Codex) | Après (Claude) |
|---|---|---|
| Triangles | 67 256 | 117 024 (tuiles 67 k, génoise 7,7 k) |
| Poids GLB | 4,22 Mo | 7,29 Mo (19 images embarquées, sans extension requise) |
| Bounds Blender (Z haut) min | (-0,25 ; -3,07 ; 0) | (-0,39 ; -3,07 ; 0) |
| Bounds max | (44,25 ; 21,42 ; 10,07) | (44,39 ; 21,42 ; 10,77) |
Même origine, orientation (façade avant vers -Y Blender) et emprise ; +0,7 m de hauteur max (faîtages).

## Limites
- Plan de l'étage interprété (la planche n'est pas géométriquement cohérente entre vues).
- Vitrages toujours photographiques opaques, sans intérieur.
- Génoise/chevrons fins : peu lisibles de loin. Triangles ×1,75 surtout à cause des tuiles 3D.
