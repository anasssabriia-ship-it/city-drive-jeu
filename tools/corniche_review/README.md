# Corniche Mégarama → Val d’Anfa — 9 novembre 2026

Deux demandes traitées : examiner le trajet et les petits accessoires trop uniformes/clairs, puis retirer les arbres non palmiers de cette zone et remplacer les palmiers par le plus haut des trois modèles fournis dans `palm_tree_pack_lowpoly.glb`.

## Inspection et corrections

Le contrôle parcourt les 1 418 m du plan de route à pas de 2 m, sur six positions transversales : **4 242 points sur la géométrie exportée**, sans trou de chaussée détecté. Les six tests historiques des raccords, pointillés, accès et angles passent. Ce contrôle ne reproduit pas toute la simulation et les découpes du monde en fonctionnement.

Défauts corrigés :

- **16 maillages sans coordonnées UV**, sur les deux morceaux de corniche : bancs, poteaux/têtes de lampes, montants/tubes de rambarde, boules et poubelles. Les montants avaient même une image de pierre, mais aucune UV pour l’afficher correctement.
- Matériaux trop uniformes/brillants : grain neutre du béton/pierre, peinture poudrée et métal brossé ; cartes de normales et de rugosité de 256 × 256. Les bancs en bois du mobilier procédural ont un veinage. Les couleurs de base, la métallicité et les émissions lumineuses restent identiques ; les cartes de couleur grises modulent légèrement la valeur sans introduire une nouvelle teinte. Soleil, exposition, étalonnage et éclairage du jeu conservés.
- **Un pied de banc dépassait l’ouverture dans la promenade** près de `(-4228, 1218)`. Le banc entier est déplacé de `(-0,20 ; 0 ; -0,80) m`, soit environ 82 cm. Ses huit coins de pieds reposent ensuite sur le sol. Même correction dans sa géométrie distante.

Les poubelles de bord de chaussée sont hors des seules surfaces de promenade indexées par l’audit : ce résultat n’est pas interprété comme une poubelle flottante. Les trottoirs des tuiles ne sont pas inclus dans ce sous-contrôle.

Les GLB proches, leurs variantes KTX2, les UV des deux LOD distants et les registres/empreintes ont été actualisés. Aucun triangle ajouté aux accessoires ; positions conservées hors du banc réparé. `src/streetPropMaterials.js` fournit trois jeux de cartes partagés au mobilier procédural : ces mêmes accessoires bénéficient aussi des finitions ailleurs dans la ville. L’export de contrôle de leurs 25 placements conserve **50 instances de pièces / 16 lots**, avant comme après.

## Palmiers et suppression des arbres

Mesure des trois modèles, transformations de la source appliquées :

| Modèle | Hauteur native |
|---|---:|
| PALMLOW | 9,673 m |
| PALMLOW2 | 9,119 m |
| **PALMLOW3 retenu** | **11,067 m** |

`assets/plants/corniche_pack_tall.glb` ne contient que PALMLOW3, avec le pied recentré et trois niveaux de détail **2 994 / 1 707 / 985 triangles**. Textures au plus 1024 px (données de base à 512 px), alpha des palmes conservé avec découpe MASK ; mêmes quatre images partagées entre les niveaux. Source fournie : 34,22 Mo. Modèle préparé : **1,46 Mo**, variante KTX2 chargée par le jeu : environ **2,20 Mo**. L’encodage KTX2 est plus gros sur disque ici mais réduit le budget des textures en mémoire graphique.

`src/cornicheVegetation.js` définit un couloir de 110 m autour de l’axe actuel du trajet, comprenant la promenade et les jardins immédiats des deux côtés. Dans ce couloir :

- arbres feuillus/ficus et pins retirés, avec leurs fosses/collisions lorsqu’ils étaient générés comme arbres de rue ;
- palmiers existants remplacés par PALMLOW3, **19 m en jeu**, et **25 m** pour les emplacements auparavant marqués grands palmiers ; positions conservées ;
- haies, buissons et agaves conservés ;
- règle appliquée aux objets placés, aux arbres automatiques des tuiles et aux plantations aléatoires. Les tirages aléatoires sont consommés dans l’ordre d’origine pour garder exactement les transformations de la végétation hors du couloir.

L’inventaire trouve **48 candidats d’arbres explicitement placés à retirer, 253 candidats de palmiers à remplacer et 256 candidats de haies/buissons conservés**. Ces nombres décrivent les sources avant les masques de chargement de la ville ; ils ne sont pas des nombres d’objets visibles à l’écran. Les arbres automatiques/scatter sont traités en plus par la règle du moteur. Les modèles de plantes d’origine et les données de placement restent disponibles.

## Coût et vérifications

- 12 petites cartes de mobilier : **573 722 octets** sur disque. Estimation des cartes supplémentaires en mémoire, avec deux copies compressées des textures de corniche et trois profils procéduraux partagés : environ 4,5 Mio sur un GPU utilisant BC7/ETC. Ce n’est pas une mesure de mémoire GPU en jeu.
- Deux GLB de corniche : +2,61 Mo de sources ; deux variantes KTX2 : +2,43 Mo ; deux fichiers LOD : +0,52 Mo. Principal coût géométrique : les UV manquants, sans triangles supplémentaires. Le palmier ajoute les fichiers indiqués ci-dessus.
- **45 tests réussis** : matériaux 2, accessoires architecturaux 2, géométrie corniche 6, remplacement végétation 5, échantillonnage 8, chargement végétation 1, qualité de scène 7, matériaux des monuments 5, cache/streaming 9.
- Validation des vrais buffers GLB : géométrie et attributs existants conservés hors translation du banc ; palette/émission/métallicité inchangées ; UV finies ; géométries proches/KTX2 identiques, dont le nouveau palmier ; empreintes de source/LOD/KTX2 cohérentes. Tests sur les deux chemins de végétation, avec égalité exacte des transformations hors zone.

Les rapports, captures, sauvegardes et montages sont dans `render-backups/corniche_review_20261109/` : `before.json`, `after.json`, `bench-support.json`, `materials-report.json`, `palm-report.json`, `vegetation.json`, `validation.json`, `mobilier_avant_apres.jpg`, `parcours_controle.jpg`.

**Limite de vérification :** Electron échoue au démarrage avec `sandbox_host_linux.cc: shutdown Operation not permitted`, y compris lors de l’essai de cette passe. Aucun trajet joué en direct ni FPS revendiqué. Les 13 vues du parcours et les gros plans sont des contrôles Blender des vrais modèles, de placements sélectionnés et des nouvelles finitions ; ils ne reproduisent pas le retexturage procédural de la route, les ombres complètes, toutes les plantations ou les effets d’écran du jeu.

## Outils et reproduction de cette passe

`apply.py` reconstruit les retouches des deux corniches depuis les sauvegardes de cette passe (`before/`), pour éviter d’accumuler les modifications ; il ne représente pas un correcteur générique de futurs modèles reconstruits. Les fichiers du moteur sont sauvegardés dans `before/src/` et `before_vegetation/src/`.

```sh
python3 tools/corniche_review/materials.py
python3 tools/corniche_review/bench_support.py
python3 tools/corniche_review/apply.py
./blender-5.0.0-linux-x64/blender -b -t 4 --python tools/corniche_review/prepare_palm.py
python3 tools/corniche_review/optimize_palm.py
python3 tools/corniche_review/update_compressed.py
python3 tools/corniche_review/audit.py after
python3 tools/corniche_review/validate.py
node tests/corniche-vegetation.test.mjs
node tests/street-prop-materials.test.mjs
node tools/corniche_review/vegetation_inventory.mjs
node tools/corniche_review/export_furniture.mjs
REVIEW_MODE=before ./blender-5.0.0-linux-x64/blender -b -t 4 --python tools/corniche_review/render.py
REVIEW_MODE=after ./blender-5.0.0-linux-x64/blender -b -t 4 --python tools/corniche_review/render.py
python3 tools/corniche_review/compose.py
```
