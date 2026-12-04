## Version installée du 9 novembre 2026

Complément installé : [correction des déformations pendant l’entrée en voiture](../vehicle_entry/deformation_fix/README.md). Attaches locales aux os affinées, même taille et mêmes textures ; marche/course/saut conservés.

Base de la version actuelle : [mouvement complet, appuis et mains affinées](natural/README.md), modèle de 2,79 Mo et 27 tests réussis. [Comparatif global](natural/comparaison.jpg), [marche](natural/marche_avant_apres.gif), [course](natural/course_avant_apres.gif), [saut](natural/saut_avant_apres.gif). Les descriptions ci-dessous retracent les étapes antérieures.

Dernière passe : épaules et bras de course corrigés, poids du haut du torse repris. Voir [shoulders/README.md](shoulders/README.md), le [comparatif](shoulders/comparaison_epaules.jpg) et l'[aperçu animé](shoulders/course_avant_apres.gif). Cette étape complète la première passe ci-dessous ; 18 tests réussis, modèle de 2,69 Mo.

Silhouette affinée et animations transférées depuis `mr_man_walking.glb` et `neymar_runing.glb`, fournis par l’utilisateur. Fichier du jeu : 2,69 Mo. Voir [refinement/README.md](refinement/README.md) pour la méthode, les sauvegardes et les contrôles. Les sections ci-dessous décrivent les versions précédentes.

# Personnage fourni + mouvements du GIF

Le personnage utilisé provient maintenant du fichier `base_basic_pbr.glb` fourni
par l'utilisateur, dans son dossier Téléchargements. La géométrie du visage,
des vêtements et les textures PBR sont celles de ce modèle. Les originaux
n'ont pas été modifiés.

Le modèle est réduit de 500 000 à environ 24 000 triangles et ses trois cartes
PBR à 1024 × 1024. Un squelette de 21 os lui est ajouté. Le GLB livré contient
les textures et les animations, sans téléchargement complémentaire.

## Mouvements

`track_gif.py` relève les repères colorés des 12 images du GIF (140 ms par image).
Les coordonnées et les quelques repères masqués estimés sont enregistrés dans
`gif-motion.json`. `gif_animation.py` adapte ces poses aux longueurs des os.

- `Idle` : pose initiale.
- `Walk` : poses de marche ; demi-cycle complété par symétrie pour boucler.
- `Run` : poses de course ; demi-cycle complété par symétrie pour boucler.
- `Jump` : préparation, impulsion, regroupement et réception.
- `GIFReference` : enchaînement complet de **1,68 seconde**, pour comparaison.

Le GIF est une vue 2D, pas une capture de mouvement 3D : la profondeur des
membres et les repères occultés sont estimés. La gestuelle suit les repères,
mais une identité parfaite sous tous les angles n'est pas garantie.
Dans le jeu, `Player` conserve la gestion des déplacements, collisions et de
la hauteur du saut. Les boucles restent donc sur place ; `GIFReference`
conserve les variations de position du bassin pour l'aperçu.

## Fichiers

- `../../assets/characters/morocco/morocco.glb` : modèle chargé par le jeu.
- `provided/morocco_pbr.blend` : source Blender modifiable.
- `provided/morocco_pbr.glb` : export vérifié avant installation.
- `provided/build-info.json` : mesures du dernier export.
- `provided/front.png`, `three-quarter.png`, `back.png`, `walk.png`, `run.png`,
  `jump.png`, `gifreference.png` : rendus de contrôle.
- `preview.html` : aperçu interactif avec les animations et le bouton
  « Séquence du GIF ».

Les fichiers de travail restent dans `tools` et ne sont pas inclus dans les
assets distribués. L'ancienne reconstruction est conservée dans `output`.

## Vérifier et reconstruire

Depuis le dossier du jeu :

```sh
python3 tools/morocco_character/track_gif.py
./blender-5.0.0-linux-x64/blender -b --python tools/morocco_character/prepare_provided.py
node tools/morocco_character/clean_contact.mjs
MOROCCO_GLB=tools/morocco_character/provided/morocco_pbr.glb node tests/morocco-character.test.mjs
```

Après vérification des rendus et des tests, copier `provided/morocco_pbr.glb`
vers `assets/characters/morocco/morocco.glb` pour installer le nouvel export.
`clean_contact.mjs` vérifie les déformations du GLB avec Three.js et retire
les éventuels triangles résiduels du contact généré entre un doigt et le jean.
Le bilan est enregistré dans `provided/contact-validation.json`.
`build.py` est l'ancien générateur depuis la planche 2D ; ne pas l'utiliser
pour reconstruire cette version issue du modèle fourni.

Pour l'aperçu, lancer `npm run serve`, puis ouvrir
`http://localhost:8000/tools/morocco_character/preview.html`.
Les contrôles du jeu restent Z/W ou flèches, Maj pour courir et Espace pour sauter.

Les tests chargent les vrais maillages, le squelette et les clips avec Three.js.
Ils vérifient le poids du fichier, les transitions, les sauts successifs, le
retour de l'aperçu à la locomotion et la durée de la séquence de référence.
Le navigateur ne peut pas démarrer dans l'environnement de travail, à cause
des restrictions système sur les sockets : la vérification dans Electron
reste à faire au lancement local. Les rendus sont vérifiés avec Blender.

## Ajouts du 7 novembre (Claude)

- **Logo** : le logo de marque du maillot est remplacé par un chevron blanc générique
  (`replace_logo.py`, couleur + relief + rugosité). À relancer après chaque `prepare_provided.py` :
  `python3 tools/morocco_character/replace_logo.py tools/morocco_character/provided/morocco_pbr.glb`
  (puis copie vers `assets/`). Sauvegarde d'avant : `logo/morocco.avant_logo.glb`.
- **Mouvements** (repris le 7 novembre à la demande de l'utilisateur : la capture de mouvement essayée
  a été retirée, les clips du GIF restent la référence) : `gif_animation.py` amélioré (copie d'origine :
  `gif_animation.codex.py`) — buste et tête penchés vers la caméra d'après le raccourcissement du tronc
  dans chaque image (course ~30°, saut ~40°, regard gardé droit devant), pieds à plat au sol et pointe
  vers le bas en l'air, avant-bras mesurés sur leur plus grande longueur apparente, et correction du
  maillage fourni qui est vrillé (bas du corps -9,5°, tête -21°) pour qu'il soit de face comme le GIF.
  Mesure : `gif_fit/compare.py` (rendu de face de GIFReference vs repères du GIF, déplacements depuis
  l'image 0) : 6,8 -> 5,4 ; planches `gif_fit/cmp_essai.jpg`. Itération rapide sans tout reconstruire :
  `gif_fit/reanimate.py`. Chaîne complète : prepare_provided.py, clean_contact.mjs, replace_logo.py,
  test, copie vers assets.
