# Relief architectural — 9 novembre 2026

Cette deuxième passe ajoute du volume réel aux éléments proches, avec les teintes et textures existantes.

- `src/facadeRelief.js` : encadrements et appuis des fenêtres des façades générées. Le placement suit les UV, leur phase et la disposition du générateur `proceduralTextures.js`. Les quatre coins doivent appartenir au même mur ; les façades photographiées et vitrées intégrales sont ignorées.
- `src/props.js` : profil biseauté des bandeaux et couronnements existants ; cadre et neuf barreaux réels pour les grilles d'évacuation. Emplacements, matériaux et emprises conservés.
- `src/city.js`, `src/retexture.js` : préparation des détails lors du chargement, métadonnées de famille et de couleur de bordure.
- `src/tiles.js` : portée propre des détails, sans réactiver leurs ombres.

## Budget

Maximum 192 fenêtres et 8 lots de dessin ajoutés par tuile. Chaque ensemble encadrement/appui utilise 60 triangles, soit un plafond de 11 520 triangles par tuile pour les fenêtres. Pas de texture supplémentaire. Les détails sont regroupés en cellules de 96 m, masqués au-delà de 95 m de la sphère du lot et ne projettent pas d'ombres. Les fenêtres concernées sont limitées à la partie basse des façades (coordonnées verticales entre 4,3 m et 16 m dans cette passe). La préparation rend régulièrement la main pendant le chargement.

Un bandeau passe de 12 à 28 triangles ; une grille passe de 2 à 156 triangles. Les bandeaux et grilles gardent leurs lots de dessin existants. Le coût FPS dans Electron n'est pas mesuré. `?off=relief` désactive seulement les nouveaux encadrements pour comparaison.

## Contrôles

`tests/facade-relief.test.mjs` : alignement UV, diagonale de triangulation, orientation du mur, absence de détails sur les photographies ou trous, plafonds de fenêtres/lots, portée, ombres et préparation coopérative.

`tests/architectural-props.test.mjs` : dimensions des biseaux et grilles, ouvertures réelles entre les barreaux.

Les suites ciblées de surfaces, matériaux et streaming passent également. Le test ancien `static-merge.test.mjs` échoue avant toute assertion de géométrie parce qu'il compare la promesse de `mergeStatic()` à un nombre sans attendre l'API devenue asynchrone. `src/meshUtils.js` et ce test n'ont pas été modifiés par cette passe.

`node tools/graphics_relief/audit.mjs` contrôle le planificateur sur trois tuiles GLB existantes. Pour stresser le budget, il emploie un style de façade généré unique ; les choix de matériaux et découpes exacts du jeu ne sont pas reproduits.

## Aperçus

```sh
node tools/graphics_relief/review.mjs
./blender-5.0.0-linux-x64/blender -b -t 8 --python tools/graphics_relief/render.py
```

`render-backups/graphics_relief_20261109/before_facade.png` et `after_facade.png` montrent la géométrie réelle sur un mur témoin. La texture est représentée par des rectangles neutres, avec les teintes existantes. Éclairage de contrôle Blender : ce ne sont pas des captures Electron. Les sauvegardes des trois premiers fichiers modifiés sont dans le même répertoire ; le changement de `tiles.js` se limite à la portée et aux ombres des nouveaux détails.
