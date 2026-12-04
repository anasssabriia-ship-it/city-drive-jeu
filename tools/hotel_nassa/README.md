# Hôtel Nassa — reconstruction depuis la planche architecturale

Livraison dans `assets/custom_buildings/hotel_nassa/` : GLB autonome à textures embarquées, source Blender et rendus du GLB réimporté.

Méthode identique au Café Vespucci : géométrie construite dans Blender, ouvertures réelles, détails en volume, matériaux exportables en glTF, regroupement des objets par famille puis contrôle après réimport.

## Éléments reconstruits

- Bloc principal : quatre rangées de treize fenêtres, vitrage en retrait, encadrements, appuis et joues inclinées ; rez-de-chaussée distinct.
- Ailes secondaires avec ouvertures et bandeaux bleus ; cage d’escalier vitrée arrière.
- Entrée en arche réellement ouverte, marches, enseigne HOTEL NASSA en relief et mur de pierre à joints.
- Clôtures : pilastres, balustres tournés, barreaux et volutes métalliques en géométrie.
- Jardin : palmiers avec folioles, araucarias étagés, haies fleuries, massifs, allées, globes et mâts.
- Toitures : acrotères, édicule, groupes de climatisation, grilles et descentes pluviales.

## Limites et dimensions

La planche ne contient pas de cotes. Les dimensions absolues, la profondeur des ailes, les parties cachées, les petits ornements et la végétation sont interprétés. Emprise retenue : 60 × 38 m ; bloc principal : 39 × 11,5 m, acrotère à 15,6 m. Il s’agit d’une reconstruction visuelle, pas d’un relevé architectural. Les chambres ne sont pas aménagées ; les vitrages teintés sont opaques pour limiter le coût et les problèmes de tri des transparences en jeu.

Le GLB utilise Y vertical et des mètres ; Blender utilise Z vertical. La façade regarde vers +Z dans le GLB, -Y dans Blender. Le fichier reste autonome : aucun emplacement dans la carte n’a été choisi. Performances Electron non mesurées.

## Reconstruction et validation

Depuis la racine du projet :

```sh
./blender-5.0.0-linux-x64/blender -b -t 6 --python tools/hotel_nassa/build.py
./blender-5.0.0-linux-x64/blender -b -t 6 --python tools/hotel_nassa/render.py
```

`validation.json` consigne les contrôles sur le GLB réimporté et son empreinte SHA-256. Les vues perspective, façade, toiture, arrière et entrée servent au contrôle visuel.

## Aperçu interactif

Avec le serveur du projet (`npm run serve`), ouvrir `/tools/hotel_nassa/preview.html`. Rotation libre et vues ensemble, entrée et façade. Cet aperçu n’a pas été testé dans Electron pendant la reconstruction.

## Livraison détaillée

Le modèle complet comporte environ 285 000 triangles, végétation et ferronneries comprises, pour environ 17,9 Mo en GLB non compressé. Il s’agit du modèle détaillé ; aucune performance en jeu ni version LOD n’est validée ici.

Les contrôles géométriques incluent les 52 ouvertures principales, le retrait des 52 vitrages et le passage libre sous l’arche. Les appuis et piliers superposés repérés au premier rendu ont été corrigés. `render_manifest.json` associe les cinq vues au SHA-256 du GLB livré.
