# Mercedes : GLB autonomes de moins de 3 000 000 octets

Les originaux dans `~/Téléchargements` restent intacts. Les fichiers livrés portent
le suffixe `_3mo.glb` dans le même dossier. Le jeu n’est pas modifié par cet outil.

## Méthode

- Réduction distincte de l’habitacle, du moteur et des pièces extérieures. L’A45
  conserve son capot, les bas de caisse portant des décors, les vitrages, rétroviseurs,
  logos et grilles, ainsi que les tôles fines sous le capot. Les autres éléments
  extérieurs sont simplifiés ; les normales et UV du parement peint sont transférées
  depuis les triangles de référence pour éviter les faux creux et les décors ondulés.
- La Classe S conserve la géométrie extérieure d’origine ; seuls les deux groupes
  intérieurs sont simplifiés. Elle reste en majorité limitée par ses textures.
- Textures intérieures ramenées au maximum à 64 px ; couleurs extérieures jusqu’à
  512 px, normales de pneus à 384 px, autres cartes de données jusqu’à 256 px.
  Les petites images restent à leur taille source. Les alpha réels restent en PNG.
  Couleurs opaques en JPEG qualité 90 seulement si plus léger ; normales et données
  en PNG. Les palettes ne sont utilisées pour les données que si l’erreur maximale
  est de 3/255 et la moyenne de 0,3/255 au plus par rapport à l’image redimensionnée.
- Géométrie en 16 bits avec `KHR_mesh_quantization`, sans Draco, Meshopt, KTX2 ni
  décodeur additionnel. Positions et normales signées 16 bits, UV 16 bits quand
  comprises dans [0,1], UV répétées conservées en flottants. Les tangentes et couches
  UV inutilisées sont retirées. Les tangentes des normales peuvent être reconstruites
  par le moteur. Soudure des seuls sommets identiques dans tous leurs attributs.
- Transformations, unités d’origine, matériaux PBR, couleurs, noms des groupes et
  hiérarchie sont conservés. Chaque maillage reçoit un enfant uniforme de décodage
  de position, sous son parent d’origine ; les pivots de portes/roues restent séparés.

## Outils

Depuis la racine du projet :

```
./blender-5.0.0-linux-x64/blender -b -t 4 --python tools/mercedes_3mb/geometry.py
python tools/mercedes_3mb/pack.py
./blender-5.0.0-linux-x64/blender -b -t 4 --python tools/mercedes_3mb/validate.py
node tools/mercedes_3mb/validate_loader.mjs
./blender-5.0.0-linux-x64/blender -b -t 4 --python tools/mercedes_3mb/render.py
python tools/mercedes_3mb/compose.py
```

Les étapes intermédiaires et rapports sont dans
`render-backups/mercedes_3mb_20261109/`. `CAR_SCALE` règle la réduction extérieure de
l’A45 (valeur livrée 0,35) ; `CAR_SELECTED` permet de traiter un seul nom de source.
`CAR_RENDER_MODES=after` réutilise les cadrages de référence enregistrés.

La conversion glTF Y haut → Blender Z haut et la conversion verticale des UV sont
inversées avant de réinsérer les données dans le GLB d’origine. Les contrôles de
surface utilisent les triangles des sources, avec les deux véhicules normalisés à
5 m pour comparer les erreurs ; les fichiers eux-mêmes conservent leurs unités.

`validate.py` vérifie les poids, attributs, UV, hiérarchies, matériaux, primitives et
écarts bidirectionnels échantillonnés aux surfaces de référence. Le chargeur Three.js
du projet est réellement exécuté par `validate_loader.mjs` pour contrôler les deux
GLB et leurs boîtes englobantes. Ce contrôle Node remplace seulement le décodage
bitmap par un objet temporaire ; les vraies images sont contrôlées séparément avec
Pillow et rendues dans Blender. Les vues utilisent les mêmes caméras et lumières,
avec une normalisation de taille limitée au studio. Aucun FPS en jeu n’est mesuré.
