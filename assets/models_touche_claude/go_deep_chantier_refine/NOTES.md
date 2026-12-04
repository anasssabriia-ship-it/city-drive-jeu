# Chantier GO DEEP. — refinement Codex du 11 novembre 2026

Base : `go_deep_chantier/go_deep_chantier_claude.glb`, sauvegardée et vérifiée par SHA-256. Les originaux de Claude restent intacts.

Écarts observés : Les anciennes fenêtres se retrouvaient derrière les montants des H ; les trous visibles devaient suivre les vides de l’isolant. Les diagonales étaient des barres rondes.

## Modifications

- Six fenêtres réelles réalignées dans les vides des trois H, avec cadres et ouvertures du mur.
- Impression bleue de l’isolant nettoyée des fragments de fenêtres photographiées.
- Deux poutres diagonales en profil I, platines, boulons et fixations du caisson.
- Grilles arrière et poignée de service, vitrages nuancés.

## Mesures et contrôle

- Triangles : 27,228 → 28,272.
- GLB : 1,822,516 → 1,919,244 octets (1.92 Mo).
- 73 primitives exportées ; textures embarquées ≤ 2 048 px, sans extension obligatoire.
- Même origine, échelle en mètres, orientation et socle ; export glTF +Y haut. Les limites ci-dessous sont en axes Blender (Z haut) et incluent les végétaux.
- Bounds avant : `[[-27.350000381469727, -0.8280000686645508, 0.0], [30.0, 17.299999237060547, 13.0]]`.
- Bounds après : `[[-27.350000381469727, -0.8280003070831299, 0.0], [30.0, 17.299999237060547, 13.0]]`.
- Les différences d’enveloppe de l’hôtel et de l’immeuble courbe viennent des nouvelles palmes ; les volumes bâtis restent dans le socle existant.
- Réimport du GLB, contrôle des ouvertures par rayons, coordonnées finies, dimensions, conservation des textures et de la source : `validation.json`.
- Sept vues de contrôle après, deux vues avant. Caméras avant/après identiques vérifiées dans `render_manifest.json`.
- La comparaison montre les vrais GLB réimportés. Les images de référence ne sont pas des rendus du modèle.

## Limites

Dimensions interprétées depuis la planche. Les faces cachées et les détails de construction restent une interprétation. Pas d’intérieur habitable complet. Aucun nouveau placement dans la ville, ni lancement du jeu/Godot pour cette passe. Pas de LOD ajouté : les palmes détaillées augmentent le coût géométrique ; le poids GLB ne mesure pas les FPS. Les perforations de l’immeuble courbe restent une découpe alpha (MASK), sans épaisseur d’alésage.

Premières passes et corrections conservées dans `comparaisons/trois_batiments_refinement_20261111/iterations/`. Corrections après inspection : conservation des textures embarquées de l’hôtel, alignement des six fenêtres GO DEEP., raccord et lissage du pied de la lame.

Pipeline reproductible : `tools/touche_claude/trois_planches_refinement_20261111/README.md`.
