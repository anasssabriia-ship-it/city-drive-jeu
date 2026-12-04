# Parvis de la mosquée Hassan II — 30 octobre 2026

Pavage extrait des deux captures fournies par l’utilisateur, avec la petite
trame étoilée et les grandes frises en T. Aucune image générée par IA.
Attribution visible sur les captures : **Image © 2026 Airbus**.

## Application dans le jeu

- `src/main.js` charge `assets/textures/esplanade_hassan2/layout.json`.
- Trois règles existantes (trottoirs, surfaces piétonnes, terrain) reçoivent
  cette surface uniquement dans le contour du parvis. Les autres matériaux
  restent ceux de la ville. Les façades, les pelouses et les routes ne sont
  pas des couches éligibles.
- Le dessus du seul maillage `Terrasse_dalle` de la mosquée utilise le même
  pavage ; la couleur des faces verticales est conservée.
- `src/retexture.js` vérifie les limites rectangulaires des zones avant le
  contour détaillé, afin de ne pas parcourir ses 127 sommets sur toute la ville.
- Aucun changement des positions, des collisions, de la conduite ou du joueur.

L’atlas couleur de 2048² couvre une période de 512 m, avec les UV mondiales
`(x/512,z/512)`. La normale de 1024² et l’ORM de 256² donnent un relief discret.
Les trois cartes occupent environ 1,9 Mo sur disque et 28 Mo en mémoire GPU
avec leurs mipmaps. La même surface est partagée entre les tuiles.

## Préparation et limites

Les originaux, le relevé des triangles et le recalage sont conservés dans
`render-backups/esplanade_hassan2_20261030/`.

`registration.json` contient le recalage SIFT entre les captures (385
correspondances retenues sur 439) et six points d’appui manuels du plan du jeu.
Le recalage dans le monde est approximatif : écarts de 3,8 à 13,4 m aux appuis,
dus notamment aux différences entre les contours du décor et la vue aérienne.
Ce n’est pas un relevé topographique. Les frises suivent leur orientation réelle
et la partie centrale du parvis ; les surfaces non photographiées utilisent
un morceau de pavage nettoyé et répété. La définition des captures limite le
détail visible de très près. Des petits points/ombres de la photo peuvent
subsister dans la zone centrale.

Les bâtiments, routes, jardins, base blanche du modèle Google Earth et le
bandeau de copyright sont exclus de la zone photographique transférée.
Les fontaines les plus visibles sont masquées. Les originaux sont conservés
intacts dans le dossier de sauvegarde.

Depuis la racine du dépôt :

```bash
python3 tools/esplanade_hassan2/prepare.py
/home/videtics/.local/node/bin/node --experimental-default-type=module tools/esplanade_hassan2/validate.mjs
blender -b -t 6 --python tools/esplanade_hassan2/render.py
```

`inspect.mjs` extrait les vrais triangles des quatre tuiles locales si un
nouveau diagnostic est nécessaire. Les relevés initiaux `plaza_polygon.json`
et `registration.json` sont les entrées manuelles conservées.

## Vérification et retour arrière

`validation.json` contrôle 3 153 triangles sélectionnés, 9 459 UV et l’absence
de déplacement des sommets. Les couches superposées sont comptées séparément
dans la surface totale ; ce n’est pas la superficie nette du parvis.
Les 104 tests existants passent (`tests.json` et journaux individuels).

`avant.png` et `apres.png` sont des aperçus Blender des vrais triangles et du
modèle actuellement placé, avec les mêmes UV. Ce ne sont pas des captures du
jeu : éclairage simplifié, végétation et effets du jeu absents.
Le lancement interactif d’Electron reste à vérifier dans la session utilisateur.

## Correction du flou de près — 30 octobre 2026

L’atlas photographique ne fournit que **4 pixels par mètre**, ce qui suffit au
tracé aérien mais devient flou depuis un personnage au sol. Il est conservé
octet pour octet, avec son contour, sa taille et son recalage.

`detail.py` ajoute un détail reconstruit pour les vues proches : étoiles à huit
pointes, joints de pierre de quelques millimètres et grain minéral. Ce sont des
motifs interprétés, pas de nouveaux détails extraits de la capture. Texture de
1024² répétée tous les 4 m (**256 pixels par mètre**), relief de joints de 2 mm,
cartes de normales et rugosité propres. Le shader de `retexture.js` module la
couleur du pavage avec cette petite carte linéaire ; la modulation disparaît
progressivement entre 12 et 60 m. Les UV mondiales restent continues entre les
tuiles. Mipmaps conservées et anisotropie 16 sur ce matériau. Coût supplémentaire
de la couleur fine : environ 5,3 Mio GPU avec mipmaps et une lecture de texture
par fragment de parvis ; pas de géométrie ajoutée. La nouvelle normale fine
remplace en mémoire celle dérivée de la photographie. Environ 32 Mio GPU au total.

`prepare.py` appelle automatiquement cette étape après l’extraction. Pour
refaire seulement le détail ou son aperçu :

```bash
python3 tools/esplanade_hassan2/detail.py
python3 tools/esplanade_hassan2/preview_detail.py
/home/videtics/.local/node/bin/node --experimental-default-type=module tests/paving-detail.test.mjs
```

Nouvelle sauvegarde avant correction et diagnostic :
`render-backups/esplanade_hassan2_sharp_20261030/`. Lancement Electron tenté :
échec système `shutdown: Operation not permitted` ; accès X11 également refusé.
Le résultat en session interactive ne peut donc pas être affirmé ici.
`comparaison_detail.jpg` représente uniquement la composition des textures à
l’échelle de 6 × 6 m, sans éclairage ni caméra du jeu.

Le script `render.py` antérieur montre l’atlas photographique seul. Ses vues
larges ne constituent pas une vérification du nouveau shader de proximité.

Les versions antérieures de `src/main.js` et `src/retexture.js` sont sauvegardées
dans `render-backups/esplanade_hassan2_20261030/src/`. Pour annuler uniquement ce
travail, retirer le chargement `MOSQUE_PAVING`, ses trois `zones` et la règle
`retexture` de `MOSQUE` dans `main.js`. Les fichiers de texture deviennent alors
inutilisés. Le filtre rectangulaire de `retexture.js` est rétrocompatible.
