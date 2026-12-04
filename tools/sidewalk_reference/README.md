> Intervention annulée à la demande de l’utilisateur : anciens marquages et anciens trottoirs restaurés le 10 novembre 2026. Les outils et aperçus ci-dessous sont conservés comme archives.

# Trottoirs d'après SIDEWALK — 10 novembre 2026

Les règles de `src/main.js` utilisent le béton du modèle fourni dans
`/home/videtics/Téléchargements/sidewalk.glb` : quatre dalles sur une répétition
de 1,2 × 1,2 m, joints, grain et fissures photographiés. Bordures extraites du
même atlas. Les cartes de relief suivent les mêmes joints que la couleur.
Les trottoirs des tuiles et des routes ajoutées déjà soumises à ces règles sont
mis à jour ; chemins et sol adjacent reprennent la même grille. Depuis la
correction d'alignement, cette grille tourne selon l'axe de la rue la plus
proche : joints parallèles au trottoir, échelle métrique constante, y compris
aux carrefours. Un même axe garde sa phase entre segments et tuiles. Les modèles
avec matériaux embarqués indépendants gardent leur propre traitement.

Le maillage existant, les collisions et la hauteur des bordures restent en place.
Le GLB complet n'est pas ajouté au chargement. L'esplanade à son matériau dédié
reste régie par sa zone existante. Attribution dans les crédits et dans
`assets/textures/sidewalk/reference/ATTRIBUTION.md`.

## Coût

- Source : 4 480 816 octets, 503 triangles, deux atlas 2048².
- Six nouvelles images : 1 394 139 octets sur disque (environ 1,4 Mo ajoutés au
  paquet car les anciennes images servent encore à d'autres éléments).
- Trois images 1024² pour les dalles, trois images 512 × 128 pour la bordure.
- Allocation théorique RGBA8 avec mipmaps : **17 Mio**, contre **25,19 Mio**
  pour l'ensemble des six cartes auparavant référencées par ces règles.
  Ce bilan est celui des matériaux ; il ne mesure pas la mémoire totale du jeu.
  Certaines anciennes cartes restent utilisées par d'autres objets.
- Même nombre de cartes par matériau, aucun triangle ni appel de dessin ajouté.
  Aucune baisse sensible de FPS n'est attendue de ce remplacement, mais les FPS
  ne sont pas mesurés dans cette session (périphériques GPU non exposés).

## Vérification et reproduction

```sh
python3 tools/sidewalk_reference/prepare.py '/home/videtics/Téléchargements/sidewalk.glb'
node --experimental-default-type=module tools/sidewalk_reference/validate.mjs
node --experimental-default-type=module --check src/main.js
node --experimental-default-type=module --test tests/asphalt-continuity.test.mjs tests/paving-detail.test.mjs tests/urban-surfaces.test.mjs tests/sidewalk-alignment.test.mjs
blender -b -t 4 --python-exit-code 1 --python tools/sidewalk_reference/render.py
```

La validation emploie les vraies règles avant/après et `retexture()` du jeu :
positions, triangles et groupes identiques, UV au raccord de deux morceaux,
alignement des cartes, chemins des fichiers et présence des hooks pluie/PBR.
Les quatre fichiers de tests passent, notamment les régressions sur l'orientation
en diagonale, les carrefours, la phase entre tuiles et les fins de segments.
L'orientation est préparée au chargement des maillages, sans coût supplémentaire
par image ni nouvelle texture/géométrie. Rapports :
`render-backups/sidewalk_reference_20261110/{textures,validation}.json`.
Sauvegarde du fichier source au début de cette intervention : `main.before.js`
dans le même dossier (elle inclut les modifications préexistantes du projet).

`comparaisons/trottoirs_20261110/` contient les rendus avant/après et une planche
comparative : aperçu de matériau sur un trottoir de studio avec les vraies
cartes, mêmes géométrie, lumière et caméra. Ce n'est pas une capture du jeu et
le rendu Blender ne reproduit pas les effets météo/post-traitement Three.js.
