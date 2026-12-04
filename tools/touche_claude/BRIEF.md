# Brief — « touche Claude » sur les bâtiments all_new_models_v23

Jeu : ~/Documents/videtics/gitlab/game (three.js/Electron ; carte éditée dans Godot ~/mygame).
Les 24 bâtiments de `assets/all_new_models_v23/<key>/` ont été faits par Codex (pipelines V2/V2.3,
voir `codex_changes.txt` à la racine et `assets/all_new_models_v23/inventaire.json` : clé `items`,
champs `primary`, `reference`, `output`, `note`). L'utilisateur les a placés dans le jeu. Le rendu est
correct mais **souvent trop carré** et s'éloigne des images de référence. Mission : améliorer UN
bâtiment pour qu'il ressemble davantage à sa référence.

## Ce qu'il faut améliorer (par ordre d'importance)
1. **Silhouette et volumes** fidèles à la référence : arrondis d'angles, courbes, retraits/gradins
   d'étages, avancées, porte-à-faux, toitures (pentes, débords, acrotères), proportions largeur/hauteur.
2. **Profondeur de façade** : corniches, bandeaux saillants, encadrements, balcons, auvents/marquises,
   brise-soleil, pilastres — casser les grands pans plats.
3. **Éléments signature** visibles sur la référence et absents/approximatifs (enseignes, tours, logos
   en relief, drapeaux, structures).
4. Matériaux/couleurs plus proches de la référence (teintes échantillonnées sur l'image).
Ne pas « tout refaire » si un aspect est déjà bon : garder ce qui marche.

## Méthode
- Regarder la référence (`assets/all_new_models_v23/<key>/reference.png` et/ou le chemin `reference`
  de l'inventaire) et les rendus actuels (`facade.png`, `avant.png`, `hauteur.png`, `geometrie.png`).
  Lister précisément les écarts AVANT de coder.
- Retrouver la pipeline : `tools/<nom>_v2/`, `tools/<nom>_v23/`, `tools/all_new_models_v23/`
  (revise_build.py, remaining_specs.py, jobs.json…), le `.blend` dans le dossier du modèle.
  Modèles procéduraux → copier le script dans `tools/touche_claude/<key>/` et l'améliorer.
  Modèles Hi3D (maillage scanné : azur_hotel, bab_atlas, opra, pershing, commercial_orange, dome…)
  → partir du GLB actuel et ajouter/remplacer des parties en géométrie (corniches, auvents, enseignes
  en relief, arrondis) par un script Blender dans `tools/touche_claude/<key>/`.
- Blender : `~/Documents/videtics/gitlab/game/blender-5.0.0-linux-x64/blender -b -t 4 --python ...`
  (`-t 4` obligatoire : un autre agent tourne en parallèle, PC de 14 Go de RAM). Une seule instance
  Blender à la fois par agent. Ne pas lancer le jeu ni Godot.
- **Ne jamais modifier** les fichiers existants (`assets/all_new_models*`, `assets/godot/`, scripts
  existants de `tools/`, `~/mygame`). Tout le nouveau va dans :
  - `tools/touche_claude/<key>/` (scripts reproductibles),
  - `assets/models_touche_claude/<key>/` (sorties).
- **Compatibilité jeu** : même échelle, même orientation (+Y haut, même façade avant), même origine
  au sol et même emprise approximative que le GLB actuel, pour que l'utilisateur puisse le remplacer
  à la même place. Vérifier les bounds ancien/nouveau et les écrire dans NOTES.md.
- Textures embarquées dans le GLB, ≤ 2048 px, pas d'extension obligatoire (pas de Draco). Poids libre
  (l'utilisateur privilégie les détails) mais rester raisonnable (< ~40 Mo, triangles du même ordre
  ou un peu plus que l'ancien).

- Images finales (comparaisons, contrôles) : TOUJOURS dans le dépôt (dossier de sortie du bâtiment ou `comparaisons/<sujet>_<date>/`).
- Fichiers temporaires : UNIQUEMENT dans
  `/tmp/claude-1000/-home-videtics/ce653a94-5ef2-4738-9c06-bb4ad78483c7/scratchpad/<key>/`
  (un autre agent tourne en parallèle : jamais de chemin temporaire partagé ou générique).

## Livrables dans `assets/models_touche_claude/<key>/`
- `<key>_claude.glb` (nouveau modèle)
- `comparaison.jpg` : 3 panneaux côte à côte avec titres « Référence | Avant (Codex) | Après (Claude) ».
  Avant et Après rendus **avec la même caméra**, angle proche de celui de la référence, même éclairage
  (Eevee ou Cycles faibles échantillons), fond clair. Les deux GLB sont réimportés pour le rendu.
- `apres_trois_quarts.png` (autre angle du nouveau modèle).
- `NOTES.md` court en français : écarts relevés, ce qui a été changé, triangles/poids avant→après,
  bounds avant→après, limites restantes.
- Puis, à la racine du dépôt, AJOUTER une entrée (ne pas réécrire le fichier) à `claude_changes.txt`
  (le créer s'il n'existe pas, format : `2026-10-29 — <key> : résumé… fichiers…`).

## Contrôle qualité avant de finir
Regarder vraiment `comparaison.jpg` : l'« Après » doit être visiblement plus proche de la référence
que l'« Avant », sans défauts (faces manquantes/inversées, éléments flottants, z-fighting, textures
étirées). Faire au moins une itération de correction après le premier rendu. Limiter le nombre
d'images lues (les lire en taille réduite) pour économiser le contexte.

## Rapport final (court)
5–8 lignes : ce qui a changé, chiffres avant→après, défauts restants, chemin de comparaison.jpg.
