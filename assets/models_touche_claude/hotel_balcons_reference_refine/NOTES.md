# Hôtel à balcons — refinement Codex du 11 novembre 2026

Base : `hotel_balcons_reference/hotel_balcons_reference_claude.glb`, sauvegardée et vérifiée par SHA-256. Les originaux de Claude restent intacts.

Écarts observés : Les petites palmes étaient plates, les vitrages uniformes et la plaque arabe conservait des fragments du fond photographié.

## Modifications

- Vitrages nuancés par baie, en gardant les cadres et les ouvertures de Claude.
- Couronnements et platines des garde-corps, profil de marquise et portail doré.
- Plaque arabe nettoyée depuis les glyphes fournis, sans recopier la pierre autour.
- Deux petits palmiers repris en folioles courbes, sans modifier les pots ni les troncs.

## Mesures et contrôle

- Triangles : 79,534 → 101,094.
- GLB : 5,160,212 → 6,529,016 octets (6.53 Mo).
- 78 primitives exportées ; textures embarquées ≤ 2 048 px, sans extension obligatoire.
- Même origine, échelle en mètres, orientation et socle ; export glTF +Y haut. Les limites ci-dessous sont en axes Blender (Z haut) et incluent les végétaux.
- Bounds avant : `[[-13.235312461853027, -3.5299999713897705, 0.0], [13.474079132080078, 16.299999237060547, 25.790000915527344]]`.
- Bounds après : `[[-13.189146041870117, -3.5299999713897705, 0.0], [13.411266326904297, 16.299999237060547, 25.790000915527344]]`.
- Les différences d’enveloppe de l’hôtel et de l’immeuble courbe viennent des nouvelles palmes ; les volumes bâtis restent dans le socle existant.
- Réimport du GLB, contrôle des ouvertures par rayons, coordonnées finies, dimensions, conservation des textures et de la source : `validation.json`.
- Sept vues de contrôle après, deux vues avant. Caméras avant/après identiques vérifiées dans `render_manifest.json`.
- La comparaison montre les vrais GLB réimportés. Les images de référence ne sont pas des rendus du modèle.

## Limites

Dimensions interprétées depuis la planche. Les faces cachées et les détails de construction restent une interprétation. Pas d’intérieur habitable complet. Aucun nouveau placement dans la ville, ni lancement du jeu/Godot pour cette passe. Pas de LOD ajouté : les palmes détaillées augmentent le coût géométrique ; le poids GLB ne mesure pas les FPS. Les perforations de l’immeuble courbe restent une découpe alpha (MASK), sans épaisseur d’alésage.

Premières passes et corrections conservées dans `comparaisons/trois_batiments_refinement_20261111/iterations/`. Corrections après inspection : conservation des textures embarquées de l’hôtel, alignement des six fenêtres GO DEEP., raccord et lissage du pied de la lame.

Pipeline reproductible : `tools/touche_claude/trois_planches_refinement_20261111/README.md`.
