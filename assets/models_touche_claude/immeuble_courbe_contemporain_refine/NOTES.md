# Immeuble contemporain courbe — refinement Codex du 11 novembre 2026

Base : `immeuble_courbe_contemporain/immeuble_courbe_contemporain_claude.glb`, sauvegardée et vérifiée par SHA-256. Les originaux de Claude restent intacts.

Écarts observés : La lame descendait trop loin à droite ; son pied présentait des raccords par tranches. Les UV des perforations changeaient d’axe dans le virage et celles du toit créaient des stries.

## Modifications

- Lame continue de Claude resserrée : déport du centre pied/sommet de 10,5 à 5,4 m.
- Pied raccordé à la lame, peau continue sans cloisons internes et matériau uni pour enlever les stries.
- Perforations en découpe alpha conservées, UV continus selon la longueur de l’arrondi ; attaches ajoutées.
- Traverses des vitrages, UV du toit corrigées, couvre-joint d’angle, haie épaissie.
- Deux couronnes de palmiers en folioles courbes, troncs et positions conservés.

## Mesures et contrôle

- Triangles : 52,914 → 90,566.
- GLB : 3,797,468 → 6,151,720 octets (6.15 Mo).
- 52 primitives exportées ; textures embarquées ≤ 2 048 px, sans extension obligatoire.
- Même origine, échelle en mètres, orientation et socle ; export glTF +Y haut. Les limites ci-dessous sont en axes Blender (Z haut) et incluent les végétaux.
- Bounds avant : `[[-15.5, -7.10654878616333, -0.05000000074505806], [15.0, 15.399999618530273, 20.510000228881836]]`.
- Bounds après : `[[-15.5, -7.686420917510986, -0.05000000074505806], [15.0, 15.399999618530273, 20.510000228881836]]`.
- Les différences d’enveloppe de l’hôtel et de l’immeuble courbe viennent des nouvelles palmes ; les volumes bâtis restent dans le socle existant.
- Réimport du GLB, contrôle des ouvertures par rayons, coordonnées finies, dimensions, conservation des textures et de la source : `validation.json`.
- Sept vues de contrôle après, deux vues avant. Caméras avant/après identiques vérifiées dans `render_manifest.json`.
- La comparaison montre les vrais GLB réimportés. Les images de référence ne sont pas des rendus du modèle.

## Limites

Dimensions interprétées depuis la planche. Les faces cachées et les détails de construction restent une interprétation. Pas d’intérieur habitable complet. Aucun nouveau placement dans la ville, ni lancement du jeu/Godot pour cette passe. Pas de LOD ajouté : les palmes détaillées augmentent le coût géométrique ; le poids GLB ne mesure pas les FPS. Les perforations de l’immeuble courbe restent une découpe alpha (MASK), sans épaisseur d’alésage.

Premières passes et corrections conservées dans `comparaisons/trois_batiments_refinement_20261111/iterations/`. Corrections après inspection : conservation des textures embarquées de l’hôtel, alignement des six fenêtres GO DEEP., raccord et lissage du pied de la lame.

Pipeline reproductible : `tools/touche_claude/trois_planches_refinement_20261111/README.md`.
