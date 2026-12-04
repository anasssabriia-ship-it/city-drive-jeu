# City Drive (prototype 3D)

Petit jeu 3D en [Three.js](https://threejs.org/) : un personnage et une voiture à Casablanca, autour de la mosquée Hassan II.

## Lancer le jeu

### Application de bureau (exécutable)

```bash
npm install        # une seule fois : dépendances (Three.js, Electron…)
npm run dist       # crée dist/City Drive-<version>.AppImage
```

Puis double-clic sur `dist/City Drive-0.1.0.AppImage` (ou `./dist/City\ Drive-0.1.0.AppImage` dans un terminal). Le jeu s'ouvre dans sa propre fenêtre, sans navigateur ni connexion internet. F11 : plein écran, F12 : outils de développement.

Pendant le développement : `npm start` lance le jeu dans Electron sans créer l'exécutable.

Node.js est nécessaire pour construire (pas pour jouer). Il a été installé dans `~/.local/node` : ajouter `export PATH=$HOME/.local/node/bin:$PATH` à `~/.bashrc`.

#### Fluidité sur le portable (NVIDIA + AMD)

- Le mode d'énergie « économie » (`power-saver`) bride la carte graphique : environ 15 FPS au lieu de 40. Passer en « équilibré » (`powerprofilesctl set balanced`).
- En mode `prime-select on-demand`, le jeu tourne sur la NVIDIA par délestage (EGL) : Chromium compose alors la fenêtre sans le GPU et relit chaque image (environ 7 ms par image en 1080p). Le chemin Vulkan, qui l'éviterait, ne compile pas les shaders avec le pilote NVIDIA 580 (« NVVM compilation failed »). Avec `sudo prime-select nvidia` puis une reconnexion, tout l'affichage passe sur la NVIDIA et le lanceur utilise le chemin par défaut de Chromium, avec composition GPU (non mesuré).
- Côté jeu : les objets immobiles (tuiles, monuments, tram, rambardes) sont figés (`freeze()` dans `src/meshUtils.js`, et la scène elle-même), sinon three recalcule à chaque image les matrices de toute la scène ; les immeubles d'une tuile sont fusionnés par matériau (`mergeBuildings` dans `src/city.js`) ; la voiture du joueur aussi (`mergeByMaterial` dans `src/carGltf.js`, 137 → 44 objets).

### Dans un navigateur

```bash
npm install        # copie les bibliothèques dans vendor/
python3 -m http.server 8000
```

Puis ouvrir http://localhost:8000.

## Contrôles

| Action | À pied | En voiture |
|---|---|---|
| Z/W Q/A S D ou flèches | marcher | accélérer / freiner / tourner |
| Maj | courir | – |
| Espace | sauter | frein à main |
| E (ou F) | monter dans une voiture, ou la voler si quelqu'un la conduit | descendre (à basse vitesse) |
| Clic gauche | frapper / tirer (vers le viseur) | – |
| 1 2 3 ou molette | poings, pistolet, mitraillette | – |
| Souris (clic pour verrouiller) | caméra | caméra (revient derrière la voiture) |
| R | revenir au point de départ | idem |
| M | carte de Casablanca (molette : zoom, glisser : déplacer, double-clic : repère) | idem |
| N | couper / remettre le son | idem |
| P | activer / désactiver la police (aussi via le bouton sous les étoiles, mémorisé) | idem |
| G | graphismes élevés (par défaut : occlusion ambiante, ombres plus fines) ou rapides, mémorisé | idem |
| H | masquer l'aide | idem |

Les touches utilisent la position physique du clavier : ZQSD en AZERTY et WASD en QWERTY fonctionnent tous les deux.

## Police, missions, combats

Repris d'[OVERDRIVE CITY](https://github.com/appleweiping/overdrive-city) (licence MIT) et adapté à la vraie ville, aux vraies voitures et aux passants du jeu :

- **Passants** : on peut les renverser ou les frapper. Ils tombent, un petit nuage de poussière apparaît, puis ils disparaissent (sans sang). Les autres s'enfuient en entendant des coups de feu ou un accident.
- **Recherché (étoiles)** : chaque délit ajoute de la « chaleur », et une étoile s'allume tous les 20 points (5 au maximum). Les délits : coup de feu, coup de poing, vol de voiture avec conducteur, passant ou policier renversé, voiture détruite. Pour que les étoiles baissent, aucun policier ne doit te voir pendant 4 s. La vue des policiers est un vrai rayon lancé contre les bâtiments : il faut donc se cacher.
- **Police** : des agents à pied, puis des voitures de police (CLS blanches à gyrophare) qui calculent leur trajet sur le réseau routier de Casablanca (A*). En dessous de 3 étoiles, elles s'arrêtent près de toi et un agent descend ; à partir de 3 étoiles, elles te foncent dessus. Les agents tirent à partir de 2 étoiles. Si tu restes immobile près d'un policier, tu es **ARRÊTÉ** (−20 % de ton argent) ; si tu meurs, **MORT** (−30 %). Tant que tu survis à 3 étoiles ou plus, tu gagnes 100 DH toutes les 30 s.
- **Voitures** : toutes ont des points de vie. Les chocs (murs, autres voitures) et les balles les abîment. Elles fument quand elles sont très abîmées, puis explosent et laissent une carcasse qui brûle. On peut voler n'importe quelle voiture de la circulation (le conducteur est éjecté) ou une voiture de police.
- **Armes** : poings, pistolet, mitraillette. Le tir part de la caméra vers le viseur, avec la caméra par-dessus l'épaule. Les balles s'arrêtent sur les murs.
- **Missions** : des balises colorées autour de toi proposent dix types de travail, tirés au hasard : coursier, heure de pointe (plusieurs livraisons), taxi clandestin, livraison discrète (sans étoile), vol sur commande, cavale, circuit urbain (or, argent, bronze), drift, tenir le terrain (vagues de voyous) et prime (cible protégée). La récompense augmente avec la distance, et elle est plus élevée la nuit (×1,2). L'argent des missions criminelles n'est versé qu'une fois la police semée.
- **Heure** : fixée à 15 h (`START_HOUR` en haut de la partie gameplay de `src/main.js`). Le cycle jour/nuit existe toujours : mettre `HOURS_PER_SECOND = 1 / 60` pour qu'une heure de jeu dure une minute. Le soleil suit alors sa vraie course sur Casablanca, avec le ciel, la lumière, la brume et les reflets. La nuit, la lune éclaire en bleuté, les lampadaires s'allument et ta voiture a des phares.

### Repris de REDRIVER2 (Driver 2)

D'après le code de [REDRIVER2](https://github.com/OpenDriver2/REDRIVER2) (OpenDriver2, licence MIT), en plus de la circulation :

- **Infractions** (`felony.c` → `src/felony.js`) : elles ne comptent que si un policier les **voit**, sauf le vol de voiture de police. Les infractions sont : excès de vitesse (60 km/h sur les boulevards, 40 ailleurs, avec la même marge que le jeu), feu rouge grillé, sens interdit ou voie de gauche, conduite dangereuse (dérapage), collision avec une voiture, un policier ou un bâtiment, mobilier cassé, piétons effrayés, phares cassés la nuit, vol de voiture de police (étoiles au maximum). Ce que vaut chaque infraction, et le temps avant qu'elle compte de nouveau, sont ceux du jeu.
- **Patrouilles et barrages** (`cop_ai.c`, `civ_ai.c`) : deux voitures de police circulent avec le trafic. Un policier voit autour de lui (20 m) et loin devant (60 m sur 90°) ; pendant une poursuite, c'est 40 m autour et 120 m sur 180°. Dès qu'une poursuite commence, les patrouilles proches s'y joignent. À partir de 2 étoiles, un **barrage** de voitures de police est posé en travers de la route, 110 m devant toi, toutes les 25 à 40 s.
- **Mobilier cassable** (`objcoll.c` → `src/smashables.js`) : les poubelles, bancs et panneaux sont renversés par les voitures et les explosions, puis remis en place quand tu es loin. À pied, ils bloquent le passage. Les lampadaires et les feux restent solides.
- **Dégâts des voitures** (`denting.c`, `cosmetic.c`) : la carrosserie s'enfonce à l'endroit du choc (jusqu'à 30 cm), les enjoliveurs se détachent et roulent. Le moteur fume, puis prend feu. Les pots d'échappement fument quand tu accélères, et les phares d'une voiture très abîmée ne marchent plus.
- **Poursuite et filature** (`leadai.c` → `src/lead.js`) : deux nouvelles missions. En **POURSUITE**, une voiture s'enfuit par les rues : détruis-la, ou bloque-la pendant 3 s. En **FILATURE**, il faut suivre une voiture jusqu'à sa destination en restant entre 20 et 140 m.
- **Météo** (`debris.c` → `src/weather.js`) : le temps change de lui-même, entre ciel dégagé, pluie et orage. Sous la pluie, le ciel se couvre, les rues mouillées brillent et foncent, et les pneus adhèrent moins. Pendant un orage, il y a des éclairs, puis le tonnerre.

L'argent est affiché en haut à droite, sous les étoiles et à côté de l'heure ; le meilleur total est gardé dans le navigateur. Les sons (moteur, sirène, tirs, explosions, jingles) sont synthétisés, il n'y a pas de fichier audio.

## Changer de voiture

Remplace `assets/car.glb` par un autre modèle glTF/GLB, avec l'avant vers +z et y vers le haut (c'est l'export glTF par défaut de Blender), et une taille réelle en mètres. Les roues sont détectées automatiquement, même si elles sont fusionnées avec la carrosserie, à condition d'être des pièces séparées dans le maillage.

## Changer de ville

Les villes disponibles sont dans `CITIES` en haut de `src/main.js` (fichier, échelle, points de départ). Par défaut c'est **tout Casablanca** (`CITIES.casablancaFull`) : la carte entière (20 km × 20 km) découpée en 429 tuiles de 1 km (`assets/casablanca_tiles/`), chargées automatiquement autour du joueur (rayon 900 m) et libérées quand il s'éloigne. Pour changer de ville, modifie la ligne `const CITY = CITIES.casablancaFull;` (autres choix : `casablancaMosque`, `casablanca`, `ccity`).

Pour regénérer les tuiles (≈ 4 min, 4 Go de RAM) :

```bash
blender -b --python tools/tile_city.py -- 2025-M-049.fbx assets/casablanca_tiles -900 3950 34.21592712402344 1000
python3 tools/hollow_tiles.py assets/casablanca_tiles   # puis vider les immeubles (voir « Immeubles vides »)
```

Les quartiers de Casablanca ont été découpés dans le modèle complet (20 km × 20 km, 5 millions de triangles, trop lourd pour un navigateur) avec `tools/crop_city.py` : voir l'en-tête du script pour découper un autre quartier. Celui de la mosquée : `blender -b --python tools/crop_city.py -- 2025-M-049.fbx assets/casablanca_mosque.glb -900 3950 700`.

### Retouches à la main

`tools/overrides.json` contient des zones dessinées à la main (coordonnées de la carte source), appliquées lors du découpage : par exemple les pelouses de la corniche à côté de la mosquée (`layer: vegetation`, `remove_buildings: true` pour supprimer les bâtiments dessous). Après modification, regénérer les tuiles avec `tools/tile_city.py`.

Pour comparer avec une photo aérienne, depuis la console (F12) : `game.freeCamera = { center: [x, 20, z], half: 275, ortho: true }` (vue de dessus, nord en haut) ; `game.freeCamera = null` pour revenir au jeu.

### Quartier aux immeubles détaillés

Dans la zone x −1112…−548, z 172…444 (au sud de la corniche, ~1 km à l'ouest du départ), les bâtiments de la carte sont remplacés par 574 immeubles marocains détaillés, choisis au hasard et alignés sur les rues :

```bash
# 1. modèles : allègement en 4 niveaux de détail (≈ 8 min)
blender -b --python tools/prepare_buildings.py -- assets/buildings <modèles .glb>...
# 2. placement le long des façades de la zone (1 s)
python3 tools/place_buildings.py assets/casablanca_tiles assets/buildings assets/buildings/zone_medina.json -1112 -548 172 444
```

La zone est déclarée dans `src/main.js` (`detailedZones` et `replaceZones`). Pour une autre zone, relancer l'étape 2 avec d'autres limites et ajouter les deux entrées.

### Twin Center

Les deux tours du Twin Center (boulevard Zerktouni) sont un modèle construit par script d'après des photos : tours blanches de 115 m avec la grille de fenêtres au milieu des grandes faces et des colonnes de fenêtres près des angles, frise de triangles en haut, auvents ; socle en V en terrasses avec rubans vitrés et enseigne « Casablanca Twin Center » ; terrasse entre les tours, accessible par un escalier. Les textures (béton à panneaux pointillés, verre avec reflets et stores, montants, dalles) sont générées par le script. Empreintes et hauteurs reprises des tuiles (OpenStreetMap). Il remplace les volumes de la carte et bloque le joueur et la voiture.

```bash
blender -b --python tools/build_twin_center.py -- assets/twin_center.glb
```

### Immeuble du rond-point de la mosquée

L'immeuble de bureaux au sud-ouest du rond-point, à l'ouest de la mosquée Hassan II, est un modèle construit par script d'après une photo. On y retrouve :

- des piliers blancs en saillie entre des murs-rideaux de verre bleu ;
- des panneaux de moucharabieh blancs (étoiles à huit branches dans des octogones) devant le verre ;
- une fente de fenêtres empilées sur des panneaux beiges, au-dessus de l'entrée et de sa marquise ;
- des couronnements blancs : bandeau épais, dernier étage en retrait avec des spots, dalle de toit en porte-à-faux ;
- un pilastre et un socle en pierre beige.

L'empreinte vient des tuiles. La hauteur (rez-de-chaussée et 7 étages, environ 28 m) vient de la photo, car OpenStreetMap n'indique que 17,7 m. Le modèle remplace le bloc de la carte.

```bash
blender -b --python tools/build_roundabout_building.py -- assets/roundabout_building.glb
```

### Immeuble d'angle Zerktouni / Brahim Roudani

L'immeuble à l'angle ouest du carrefour du boulevard Zerktouni et de la rue Brahim Roudani est un modèle généré (Hi3D) posé **tel quel** : le fichier fourni, sans aucune retouche (maillage complet de 2 millions de triangles, textures d'origine de 8192 px). `src/main.js` le tourne et le met à l'échelle de façon uniforme (×43 : 31 × 34 m, 37 m de haut). Son angle sur le mur mitoyen est posé sur l'angle de l'emprise des tuiles côté boulevard.

Il est dans la bande reconstruite du boulevard : son emprise est exclue dans `tools/zerktouni_blocks.json` (clé `exclude`), sinon l'immeuble reconstruit et ses devantures le recouvrent (relancer `tools/build_zone_buildings.py`, `tools/build_cafes.py` puis `tools/hollow_models.py` sur les deux fichiers).

### Hôtel Melliber

L'hôtel Melliber (Appart Hotel, 138 boulevard Moulay Youssef), au sud-est de la mosquée, à l'angle de la rue de Tiznit, est un modèle généré (Hi3D) posé **tel quel** : maillage complet (2 millions de triangles) et textures d'origine (8192 px). Le fichier n'est pas repassé par Blender. `src/main.js` le tourne et le met à l'échelle (uniforme ×55 : 54 × 38 m, 29,5 m de haut, 8 étages comme dans OpenStreetMap) sur l'îlot de l'hôtel et de ses deux voisins (`tools/osm/melliber.osm`). L'îlot était vide dans la ville (immeubles absents du modèle de la ville). `tools/hollow_models.py` n'en retire que 0,1 % (faces invisibles) ; les textures restent identiques octet pour octet.

### Préfecture d'arrondissements Casablanca-Anfa

La préfecture, boulevard Moulay Youssef, est collée au nord de l'hôtel Melliber. C'est un modèle généré (Hi3D), avec son maillage, ses matériaux et ses textures d'origine. Seul son mur latéral contre l'hôtel est retiré : 7 % des triangles, invisibles puisque cachés par l'hôtel (`tools/prepare_prefecture_anfa.py`). Le jeu le pose dans l'alignement de l'hôtel (même orientation, façade sur le boulevard), son angle côté hôtel sur l'angle nord-ouest de l'hôtel, à l'échelle ×36 (29 × 35 m, 21 m de haut).

```bash
python3 tools/prepare_prefecture_anfa.py <modèle Hi3D>.glb assets/prefecture_anfa.glb
```

### Lycée Chaouki (Chawki)

Le lycée Chaouki, boulevard Zerktouni (au nord-est du boulevard, entre le carrefour Roudani et le boulevard Mohamed Abdou), est construit par `tools/build_lycee_chaouki.py` d'après des photos de sa façade, la vue aérienne et OpenStreetMap (`tools/osm/chaouki.osm`) :

- le long bâtiment blanc sur le boulevard (100 m, 3 niveaux, 13,6 m) et son aile vers la cour, sur l'emprise des tuiles ;
- des rangées de fenêtres à châssis gris, des volets gris au premier étage, des barreaux au rez-de-chaussée, un socle beige ;
- la tour d'escalier percée d'une grille de petites ouvertures carrées au bout sud-est ;
- devant, une cour plantée de palmiers derrière un mur blanc, avec des grilles bleues de part et d'autre du portail et des bougainvilliers.

L'entrée vient telle quelle du modèle généré (Hi3D), avec son maillage et ses textures d'origine : la porte bleue dans son cadre jaune et son treillis vert, la marquise jaune, l'enseigne « الثانوية التأهيلية شوقي », le drapeau et les fenêtres du premier étage, puis le portail bleu et ses grilles. Le reste de ce modèle (toit, palmier, panneau, personnages) n'est pas repris.

Le campus continue jusqu'au boulevard Brahim Roudani (vue aérienne) : une cour en asphalte avec la piste d'athlétisme autour d'un terrain de handball, un terrain bleu, et le même mur blanc le long des deux boulevards, doublé d'une rangée d'arbres.

Les modèles générés (immeuble d'angle, hôtel, entrée du lycée) ont des textures presque blanches que les reflets du ciel délavent : leurs reflets sont ramenés à 0,3 (`HI3D_REFLECTIONS` dans `src/main.js`), ce qui les rend comme dans un rendu neutre du modèle. Leurs fichiers ne sont pas modifiés.

Le bâtiment dépasse de 40 cm l'emprise des tuiles sur chaque côté. Les murs du bâtiment des tuiles (d'un seul tenant avec tout le campus) se retrouvent ainsi à l'intérieur, et le jeu les retire. L'emprise est exclue de la bande reconstruite du boulevard (`tools/zerktouni_blocks.json`).

```bash
blender -b --python tools/build_lycee_chaouki.py -- <modèle Hi3D>.glb assets/lycee_chaouki.glb
python3 tools/hollow_models.py assets/lycee_chaouki.glb
```

### Hôpital Moulay Youssef

Le Centre Hospitalier Régional Moulay Youssef occupe tout son îlot au sud-est de la mosquée : entre le boulevard Moulay Youssef, la rue de Laaroussiyine, la rue du Zaïre et la rue de Boucraa. C'est la zone marquée sur la carte ; dans OpenStreetMap, « Hôpital Moulay Youssef ». `tools/build_hospital_moulay_youssef.py` le construit d'après une image de l'hôpital :

- le bâtiment principal sur le boulevard (100 m, 4 niveaux) : travées ocre entre pilastres crème, pavillons d'angle, grande baie vitrée bleue à sommet en arc au milieu, marquise d'entrée sur des marches ;
- sur le toit : la coupole en treillis d'acier avec le drapeau, des groupes de climatisation, et les noms en français et en arabe ;
- deux ailes en retour autour d'un jardin, une annexe d'un niveau au nord ;
- devant : un parking (places tracées, terre-plein planté, bordures rouges et blanches) ;
- sur le boulevard : le portail, une poutre crème sur deux piliers avec les noms sur des panneaux noirs et la guérite au milieu ;
- tout autour : un muret blanc et une grille sombre entre des piliers blancs.

Le script écrit aussi `assets/hospital_moulay_youssef.json`, que le jeu lit avec `replaceZoneFiles` :

- les bâtiments de la ville dans l'îlot sont retirés (`replace`) ;
- le sol de la ville y est découpé (`cut`), puisque le modèle a son propre sol ;
- les voies internes sont fermées à la circulation (`closedRoads`).

Les palmiers et arbres sont dans `assets/hospital_moulay_youssef.props.json` (`extraProps`).

```bash
blender -b --python tools/build_hospital_moulay_youssef.py -- assets/hospital_moulay_youssef.glb
```

### École Mohamed Ibn Abdellah et immeuble de la rue de Regraga

L'îlot entre le boulevard Sidi Mohammed Ben Abdellah et la rue derrière (à l'ouest du rond-point de la mosquée) est l'école Mohamed Ibn Abdellah, faite avec le modèle généré (Hi3D) d'une partie du lycée. `tools/prepare_lycee_ibn_abdellah_kit.py` découpe ce modèle en pièces, sans toucher au maillage, aux UV ni aux textures (octets copiés tels quels), à l'échelle 40 :
- le bâtiment avec ses jardinières ;
- son escalier bleu et rose ;
- les deux jardinières plantées (muret de pierre, arbustes, arbres).

Chaque pièce a deux versions allégées pour le lointain. `tools/build_lycee_ibn_abdellah.py` place les jardinières en clôture tout autour de l'îlot (bord intérieur des trottoirs) et répète le bâtiment le long de l'îlot. Un seul exemplaire, en travers, garde son escalier, tourné vers le boulevard (visible depuis la corniche). Ce script écrit `assets/lycee_ibn_abdellah/layout.json` et `zone.json` (bâtiments de la ville retirés). `src/kitLayout.js` dessine les pièces en instances, avec le niveau de détail selon la distance (modèle exact à moins de 45 m).

À l'angle de la rue de Regraga, `assets/immeuble_regraga.glb` est le modèle généré tel que livré (landmark `IMMEUBLE_REGRAGA`, échelle 30) : son angle (balcons, porte en arc) est sur l'angle du bâtiment de la ville, et son long côté longe la rue de Regraga.
L'ancien immeuble de l'angle est retiré partout : le bâtiment des tuiles par `assets/immeuble_regraga.json` (zone de remplacement), sa version reconstruite et son café par une exclusion dans `tools/zerktouni_blocks.json` (l'îlot de l'école y est exclu aussi).

### Terre-plein du boulevard Sidi Mohammed Ben Abdellah

Le boulevard qui longe la corniche, du carrefour Zerktouni au rond-point de la mosquée, a un terre-plein central planté (246 m, 4,4 m de large), d'après une photo du boulevard et un modèle généré de bord de route (Hi3D).

Le modèle est un seul maillage soudé (pelouse, agaves, palmiers, panneau, lampadaires) avec un atlas de textures. `tools/prepare_median_kit.py` en découpe les éléments :

- quatre agaves, un grand palmier, deux palmiers moyens, le panneau publicitaire, un lampadaire ;
- chacun garde le maillage, les UV et la texture du modèle ;
- chacun est mis à sa taille réelle par une échelle uniforme ;
- chaque élément a deux versions allégées pour la distance.

La pelouse et les bordures du terre-plein reprennent l'image de la pelouse et du dallage du modèle, rendue de dessus avec sa propre texture.

`tools/build_median.py` pose le terre-plein sur la ligne médiane de la circulation (les voitures roulent à 3,4 m de chaque côté). Il y place :

- des palmiers tous les 14 m, grands et moyens en alternance ;
- deux rangées d'agaves en quinconce ;
- le panneau, face à la circulation ;
- des lampadaires.

`src/median.js` dessine chaque élément avec le maillage du modèle à moins de 40 m, puis des versions allégées. Il ajoute aussi les collisions : bordures, troncs et poteaux.

```bash
blender -b --python tools/prepare_median_kit.py -- <modèle Hi3D>.glb assets/median
python3 tools/prepare_median_kit.py --clean assets/median/median_kit.glb
python3 tools/build_median.py assets/roads.json assets/median/median.json
```

### Rues, trottoirs, arbres et palmiers

Les rues, trottoirs, bordures et pelouses prennent les textures du modèle « Road », telles qu'elles sont dans le modèle (`assets/textures/road/`) :

- l'asphalte (4096 × 2048 px, 16 m × 8 m) est posé dans le sens de chaque rue, d'après les lignes médianes de la circulation (`assets/roads.json`, `setStreets` dans `src/retexture.js`). En travers, il est ajusté à la largeur de la rue, une bande par 7 m environ : ses bords sombres (caniveaux) tombent sur les bordures. Aux carrefours, seul le milieu de la texture est utilisé ;
- les trottoirs ont la mosaïque du modèle, les bordures son béton, les pelouses son herbe ;
- les sols restent lisses : sous la pluie, ils gardent l'aspect mouillé et les flaques, sans fissures ni bosses (sol `smooth` de `src/surfaceFx.js`).

Les seuls arbres du jeu sont l'arbre « Fast Urban Tree » (feuillus des rues, pelouses, bandes du boulevard) et le palmier « Palm Tree tall » (palmiers), avec leurs textures d'origine :

```bash
KEEP_TEXTURES=1 LOD0_FOLIAGE=15000 blender -b --python tools/prepare_plants.py -- fast_urban_tree.glb assets/plants/urban_tree.glb 0.28 1 4000
KEEP_TEXTURES=1 blender -b --python tools/prepare_plants.py -- palm_tree_tall.glb assets/plants/palm_tree_tall.glb 1 1 2000
```

L'arbre passe de 96 000 à 20 000 triangles de près (branches simplifiées, 15 000 triangles de feuilles) et 4 000 de loin. Le palmier (2 000 triangles) reste entier. Les arbres posés à la main (cour du lycée, campus) sont dans `assets/lycee_chaouki.props.json` (`extraProps`, types `ficus_free` et `palm_free`).

### Barres près du rond-point de la mosquée

Les quatre barres d'immeubles alignées entre le boulevard et le bâtiment rond, au sud-ouest du rond-point, prennent l'aspect du modèle « Procedural Hong Kong building ». Pour chaque barre :

- deux copies du modèle couvrent sa longueur de 37,5 m (19 m de haut) ;
- la profondeur est ajustée à la largeur de la barre ;
- les commerces font face au boulevard.

Le modèle complet (176 000 triangles) est affiché jusqu'à 60 m. Au-delà, on voit un imposteur : une boîte dont les faces sont des rendus du modèle. On procède ainsi parce que la simplification automatique abîmait ce modèle.

```bash
blender -b --python tools/prepare_buildings.py -- assets/buildings/hk procedural_hong_kong_building.glb --lods=1000000,1000000,700,700
blender -b --python tools/impostor_lods.py -- assets/buildings/hk/hong_kong_building.glb
python3 tools/place_slabs.py assets/buildings/hk hong_kong_building assets/buildings/hk/zone_slabs.json
```

Les polygones affichés par `place_slabs.py` sont ajoutés à `replaceZones` dans `src/main.js`. Une zone y est soit un rectangle `[minX, maxX, minZ, maxZ]`, soit un polygone `[[x, z], …]`.

### Boulevard Zerktouni

La bande tracée sur la carte le long du boulevard Zerktouni (du nord jusqu'au Twin Center), un îlot au sud de la corniche et la bande du boulevard de la vidéo (voir plus bas) sont **reconstruits bâtiment par bâtiment sur leur emprise réelle**, dans le style de la vidéo du boulevard (`tools/build_zone_buildings.py`). Chaque toit des tuiles de la ville devient un immeuble :

- son contour est exact : aucun chevauchement, aucun trou, rien d'écrasé ;
- sa hauteur est arrondie à des étages entiers, avec au moins 7 étages le long des grands boulevards ;
- les murs qui donnent sur la rue ont des fenêtres, des commerces au rez-de-chaussée, et les balcons, oriels ou bandeaux de leur style ;
- les murs contre un voisin plus bas sont aveugles, parfois avec un panneau publicitaire ; les murs cachés par un voisin ne sont pas dessinés ;
- le toit est plat, avec un acrotère, une cage d'escalier et des réservoirs d'eau.

Les styles (textures dessinées par `tools/casa_style.py`) sont : blanc à balcons, crème à oriels, Art déco à bandeaux, bureaux vitrés, beige, et tour blanche pour les immeubles de plus de 12 étages. L'ensemble fait environ 360 000 triangles, découpés en carrés de 250 m pour que les parties hors du champ ne soient pas dessinées. Le Twin Center et le quartier aux immeubles détaillés sont exclus : leurs bâtiments sont gardés.

```bash
python3 tools/build_zone_buildings.py assets/casablanca_tiles tools/zerktouni_blocks.json assets/zerktouni_buildings   # 40 s
```

Le fichier `tools/zerktouni_blocks.json` donne les zones et les exclusions ; la clé `boulevard` est écrite par `tools/build_boulevard_zones.py`. Le jeu pose `assets/zerktouni_buildings.glb` comme monument, et `assets/zerktouni_buildings.json` lui indique les bâtiments de la carte à retirer.

Une première version rangeait des modèles d'immeubles le long des rues (`tools/place_buildings.py`). Les modèles se chevauchaient (20 % de la surface) ou étaient écrasés en profondeur (40 % d'entre eux) pour tenir dans les parcelles. Ces modèles, ceux fournis (tour et barre soviétiques, immeuble ancien, bloc en béton, tour carrée, tour de verre) comme ceux générés (`tools/build_casa_buildings.py`), sont gardés dans `assets/old/blocks/`.

### Stations-service

Les 243 stations-service d'OpenStreetMap situées sur la carte de la ville sont construites à partir du modèle « Gas station ». Le modèle est allégé : décor, asphalte, produits en rayon et cuves enterrées sont retirés. Chaque station prend les couleurs de sa marque, sans logo :

- **Afriquia** (35) : bandeaux, totem et pompes bleus ;
- **Shell** (55) : bandeaux et totem jaunes, pompes rouges ;
- **autres marques** (153) : blanc et gris.

Le nom de la station est écrit sur les quatre côtés du bandeau de l'auvent et sur le panneau du totem, dans les couleurs de la marque. La taille suit la superficie indiquée par OpenStreetMap :

- **emprise de l'auvent** (`building=roof`) : l'auvent du modèle est mis à l'échelle et centré dessus ;
- **emprise de toute la station** : la station est ajustée dedans, et le sol est pavé exactement sur ce contour ;
- **simple point** : la station est placée à moins de 30 m, là où elle couvre le moins de bâtiments et de routes, à l'échelle 0,6 à 0,85.

L'avant (pompes, totem) fait face à la route la plus proche. On peut entrer en voiture : seuls la boutique, les piliers et le totem bloquent. Les bâtiments de la carte situés sur la parcelle sont retirés, et les immeubles reconstruits du boulevard la laissent libre (clé `free` de `tools/zerktouni_blocks.json`). Les stations sont instanciées (`src/detailedBuildings.js`, 3 modèles, 4 niveaux de détail).

Les coordonnées OpenStreetMap sont converties par `tools/geo.py` : la carte de la ville est en UTM 29N, dont le nord est tourné d'environ 0,8° par rapport au nord vrai.

```bash
blender -b --python tools/prepare_gas_station.py -- gas_station.glb /tmp/gas   # 3 modèles + tools/station_parts.json
blender -b --python tools/prepare_buildings.py -- assets/stations /tmp/gas/afriquia.glb /tmp/gas/shell.glb /tmp/gas/station.glb --lods=11000,6000,2500,700
python3 tools/place_stations.py assets/casablanca_tiles assets/stations tools/osm/fuel_casablanca.json tools/station_parts.json
# puis tools/build_zone_buildings.py et tools/build_cafes.py, pour libérer les parcelles sur le boulevard
```

`tools/osm/fuel_casablanca.json` est l'export Overpass des `amenity=fuel` de Casablanca.

### Cafés et rez-de-chaussée

Les 55 cafés et restaurants d'OpenStreetMap situés le long des immeubles reconstruits (dont l'Amistad, sur Zerktouni) sont installés au rez-de-chaussée de l'immeuble le plus proche, dans le style des cafés du boulevard (`tools/build_cafes.py`) :

- **Façade** : enseigne au vrai nom, en lettres blanches lumineuses sur un bandeau sombre (elle brille la nuit), et devanture vitrée en aluminium blanc.
- **Trottoir**, selon la largeur libre jusqu'à la chaussée :
  - une véranda vitrée avec plafonniers ;
  - ou une terrasse avec de grands parasols carrés blancs ;
  - ou seulement la devanture si le trottoir est trop étroit.
- **Mobilier** : chaises blanches, tables rondes avec tasses et verres.
- **Clients assis** (626 au total) : vêtements, teints et coiffures variés, dont des femmes voilées.

Sur les autres commerces, des stores de couleur (533) et des croix de pharmacie (46) varient les rez-de-chaussée. Tout est généré sans Blender (`tools/glb_writer.py` écrit le fichier) et découpé en carrés de 250 m.

```bash
# après tools/build_zone_buildings.py, qui écrit les devantures sur rue dans assets/zerktouni_buildings.json
python3 tools/build_cafes.py assets/casablanca_tiles assets/zerktouni_buildings.json assets/cafes.glb tools/osm/*.osm
```

### Le boulevard de la vidéo (Zerktouni, Mövenpick, Résistance)

D'après une vidéo du trajet en voiture, de la corniche au boulevard Mohammed VI : boulevard Zerktouni, Twin Center, trémie du Mövenpick, puis boulevard de la Résistance (Al Moukawama).

- **Immeubles** : sur une bande de 55 m de chaque côté du boulevard, du nord de Zerktouni au bout de la Résistance, les bâtiments sont reconstruits sur leur emprise dans le style de la vidéo (voir « Boulevard Zerktouni » plus haut).
- **Chaussée** : les boulevards principaux (routes « primary ») ont un enrobé neuf gris anthracite, et les lignes centrales sont blanches comme au Maroc.
- **Arbres de rue** : palmiers au nord du Twin Center, grands arbres feuillus du Twin Center à la trémie, palmiers ensuite.
- **Trémie du Mövenpick** (`tools/build_underpass.py`) : tracé et parties couvertes repris d'OpenStreetMap, puis recalés sur le boulevard du jeu. Elle fait 650 m :
  - les deux voies centrales descendent à 6 m sous la rue (rampes d'environ 4 %) ;
  - elles passent sous une rue transversale (29 m), puis sous le carrefour du boulevard Hassan II (70 m) ;
  - les contre-allées restent au niveau de la rue ;
  - on y voit des murs de soutènement en béton, une bordure peinte en jaune, un garde-corps beige à poteaux, des plafonds éclairés et une double ligne blanche ;
  - le sol de la ville est découpé au-dessus des parties ouvertes (`cutZones` dans `src/city.js`), et la circulation qui suit le boulevard descend dedans (`src/underpass.js`).

```bash
# bande d'immeubles et zones d'arbres, à partir des extraits OpenStreetMap de tools/osm/, puis les immeubles
python3 tools/build_boulevard_zones.py assets/casablanca_tiles tools/zerktouni_blocks.json assets/boulevard.json tools/osm/*.osm
python3 tools/build_zone_buildings.py assets/casablanca_tiles tools/zerktouni_blocks.json assets/zerktouni_buildings
# trémie
blender -b --python tools/build_underpass.py -- assets/underpass.glb assets/underpass.json
```

Les coordonnées OpenStreetMap (latitude, longitude) sont converties en coordonnées du jeu à partir de la mosquée Hassan II et du Twin Center. Autour du boulevard, la carte du jeu est décalée d'environ 30 m : le décalage est mesuré sur les routes des tuiles.

### Textures allégées

Les textures des modèles d'immeubles sont ramenées à 1024 px et celles des voitures de la circulation à 512 px (`tools/shrink_textures.py`). Les fichiers d'origine sont gardés dans `assets/old/full_textures/`. La mémoire du jeu passe ainsi d'environ 5,4 Go à 2,5 Go.

### Immeubles vides

Les immeubles ne gardent que les faces visibles de l'extérieur :

- tuiles de la ville : `tools/hollow_tiles.py` enlève les murs cachés à l'intérieur d'un autre immeuble (murs mitoyens, bloc bas collé à une tour), testés tous les 50 cm sur une carte des hauteurs des toits. Les immeubles de la carte n'ont ni planchers ni intérieurs : cela ne retire que 0,9 % de leurs faces. Les sommets sont gardés (leur numéro choisit l'aspect de chaque immeuble) ;
- modèles détaillés (médina, tour de Hong Kong, stations-service, préfecture, immeuble d'angle Zerktouni, Twin Center, mosquée, Zerktouni, cafés, terrains) : `tools/hollow_models.py` dessine chaque modèle (chaque niveau de détail à part) avec une couleur par triangle sous 160 directions et enlève ce qui n'est jamais vu (pièces, escaliers, intérieur des pompes : 4 à 30 % des triangles). Le verre et les découpes ne cachent rien : ce qu'on voit par une vitrine reste. Le passage souterrain n'est pas traité (on roule dedans).

```bash
pip install playwright   # utilise Google Chrome
python3 tools/hollow_models.py assets/buildings/stylized_house.glb ...   # --dry-run pour compter seulement
```

Les deux outils modifient les fichiers sur place et ne retirent plus rien la deuxième fois (sauvegardes : `../game_backups/tiles-avant-vide`, `../game_backups/modeles-avant-vide`).

### Terrains de foot

Les terrains vus sur la photo aérienne au sud de la mosquée sont construits à partir des pièces du modèle « football stade » : trois terrains côte à côte le long de la rue à l'est du boulevard de la mosquée (105,6 × 66,4 m, 59,9 × 41,4 m et 37,6 × 21,2 m) et un terrain près des terrains de sport au sud-ouest (89,8 × 45,7 m). Pour chacun :

- la pelouse a les dimensions mesurées, et ses marquages sont dessinés à l'échelle (surfaces de réparation et rond central réduits sur les petits terrains) ;
- une bordure en béton, puis une clôture (poteaux, lisses et filet ajouré), plus haute derrière les buts, avec un portillon sur un grand côté ;
- les buts, projecteurs et bancs du modèle, allégés et mis à leur taille réelle (buts de 7,32 m sur le grand terrain).

Les positions ont été mesurées sur la photo, puis ajustées pour ne chevaucher ni route ni bâtiment des tuiles. Les terrains sont posés comme un monument (`PITCHES` dans `src/main.js`).

```bash
blender -b --python tools/build_pitches.py -- football_stade.glb assets/pitches.glb
```

### Arbres du boulevard de la mosquée et de la corniche

D'après la photo aérienne et les photos de la promenade maritime :

- **Boulevard** (du rond-point de la corniche au rond-point suivant au sud) : plus d'arbres sur les trottoirs ; le terre-plein central garde une ligne de petits palmiers sur sa moitié sud.
- **Pelouses de la corniche** : dégagées, avec quelques palmiers seulement.

Les zones sont dans `src/main.js` (`MOSQUE_BOULEVARD`, `MOSQUE_BOULEVARD_MEDIAN`, `CORNICHE_LAWN`) : `treeZones` change ou retire les arbres de rue, et `outside` / `inside` limitent les plantes semées sur les espaces verts.

### Rambarde du front de mer

Une rambarde en fer (muret en béton, poteaux, mains courantes, barreaux serrés) longe la mer sur 2,8 km : la corniche, le tour de l'esplanade de la mosquée Hassan II et la côte à l'est. Elle bloque le joueur et la voiture. Son tracé suit le bord de l'eau, retrouvé dans les tuiles :

```bash
# zone : minX maxX minZ maxZ (2 s)
python3 tools/build_railings.py assets/casablanca_tiles assets/railings.json -1500 650 -900 100
```

### Circulation

Des voitures circulent autour du joueur (≈ 35, apparaissent entre 120 et 300 m, disparaissent au-delà de 380 m) sur le réseau routier extrait des tuiles : elles roulent à droite, choisissent une route à chaque carrefour (tout droit de préférence), ralentissent dans les virages, gardent leurs distances (modèle IDM), passent chacune leur tour aux carrefours, s'arrêtent aux feux rouges et freinent devant le joueur. Un choc les arrête quelques secondes. Elles apparaissent en gris sur la mini-carte.

```bash
# Réseau routier (squelette des routes → graphe de carrefours, voies, sens uniques), ≈ 15 min
python3 tools/build_roads.py assets/casablanca_tiles assets/roads.json
```

Modèles : la CLS et l'Aventador, repeintes au hasard, et trois packs de voitures (47 modèles, couleurs d'origine) : voitures des années 80-2000, fourgons, utilitaires, citadines, Lada. Chaque voiture tire d'abord une famille au hasard (CLS, Aventador, un des packs), puis un modèle dedans. Les packs sont découpés en un fichier par voiture :

```bash
# un dossier car_XX.glb par pack ; "flip" retourne les voitures dont l'avant est à l'arrière
blender -b --python tools/split_car_packs.py -- assets/traffic/low_poly_cars_pack low_poly_cars_pack.glb flip 9 11 14 19 23 27 30 31 32 33 34 35 36 37 38
blender -b --python tools/split_car_packs.py -- assets/traffic/low-poly_cars low-poly_cars.glb flip 0 1 2 3
blender -b --python tools/split_car_packs.py -- assets/traffic/zhiguli_soviet_cars zhiguli_soviet_cars.glb
```

## Structure

- `electron/main.cjs` – lanceur de l'application de bureau
- `scripts/vendor.cjs` – copie Three.js et three-mesh-bvh dans `vendor/` (après `npm install`)
- `src/main.js` – boucle de jeu, passage à pied ↔ voiture, HUD
- `src/graphics.js` – rendu « GTA V » : ciel physique (soleil bas de fin d'après-midi), éclairage et reflets venant du ciel, ombres 4096 px, brume, puis occlusion ambiante (GTAO), bloom, étalonnage des couleurs + vignette, anti-crénelage SMAA ; réglages en haut du fichier
- `src/city.js` – chargement de la ville (mise à l'échelle, nettoyage optionnel des défauts d'export) et des monuments détaillés placés dessus (`landmarks`), qui remplacent les bâtiments simples qu'ils recouvrent
- `src/proceduralTextures.js` – façades en enduit marocain et vagues de la mer, dessinées en code
- `src/props.js` – mobilier urbain (lampadaires, feux tricolores animés, abribus, panneaux, bancs, poubelles, arbres) et équipements de toit, modélisés en code et instanciés
- `src/retexture.js` – remplace les couleurs unies de la ville par des textures (UV générées : sols vus de dessus, murs à la verticale ; une façade différente par immeuble)
- `src/vegetation.js` – plante des palmiers et arbres sur les espaces verts (instanciés)
- `src/meshUtils.js` – fonctions communes sur les maillages
- `src/ocean.js` – mer animée (vagues du modèle « Animated Ocean Scene » répétées sur toute la mer, écume sur le rivage et moutons au large) d'après `assets/map/shore.png` ; `tools/build_ocean_waves.py` transforme l'animation du modèle (100 morph targets) en atlas `assets/ocean/waves.png` (pentes + hauteur, 80 images bouclées à 12 images/s)
- `src/crowd.js` – passants générés en code qui marchent sur les trottoirs (instanciés, animation de marche) ; santé, chutes, fuite, policiers et voyous armés, personnages de mission
- `src/traffic.js` – circulation (d'après l'IA des civils de REDRIVER2) ; `tools/build_roads.py` construit son réseau routier ; vol de voiture (la voiture devient physique) et itinéraires (A*)
- `tools/build_underpass.py`, `src/underpass.js` – trémie du Mövenpick (modèle, sol découpé, circulation)
- `tools/build_zone_buildings.py` – immeubles reconstruits sur leur emprise dans le style du boulevard ; `tools/casa_style.py` – leurs textures de façade ; `tools/build_boulevard_zones.py` – bandes d'immeubles et arbres le long du boulevard ; `tools/shrink_textures.py` – textures des .glb réduites
- `tools/prepare_gas_station.py`, `tools/place_stations.py` – stations-service (modèles par marque, placement, noms) ; `tools/geo.py` – latitude / longitude → coordonnées du jeu
- `tools/build_cafes.py` – cafés et terrasses, stores et pharmacies des rez-de-chaussée ; `tools/glb_writer.py` – écriture de fichiers .glb sans Blender
- `tools/build_pitches.py` – terrains de foot (`assets/pitches.glb`) à partir des pièces du modèle « football stade »
- `tools/zerktouni_blocks.json` – zones, exclusions et modèles du boulevard Zerktouni pour `tools/place_buildings.py`
- `tools/place_slabs.py` – modèle répété sur des barres d'immeubles ; `tools/impostor_lods.py` – niveaux de détail lointains en imposteur (boîte texturée par des rendus du modèle)
- `tools/build_roundabout_building.py` – immeuble du rond-point de la mosquée (`assets/roundabout_building.glb`)
- `tools/build_hospital_moulay_youssef.py` – hôpital Moulay Youssef sur tout son îlot (`assets/hospital_moulay_youssef.glb`, zone et arbres à côté)
- `tools/prepare_prefecture_anfa.py` – préfecture Casablanca-Anfa contre l'hôtel Melliber (`assets/prefecture_anfa.glb`, modèle Hi3D sans son mur caché)
- `tools/prepare_median_kit.py`, `tools/build_median.py`, `src/median.js` – terre-plein planté du boulevard Sidi Mohammed Ben Abdellah (`assets/median/`)
- `tools/build_lycee_chaouki.py` – lycée Chaouki sur le boulevard Zerktouni (`assets/lycee_chaouki.glb`), entrée reprise du modèle Hi3D
- `tools/build_twin_center.py` – modèle du Twin Center (`assets/twin_center.glb`, posé comme monument dans `src/main.js`)
- `src/railings.js` – rambarde du front de mer (boîtes instanciées par morceaux de 150 m, collisions) ; `tools/build_railings.py` trace le bord de mer
- `src/minimap.js` – mini-carte (en bas à gauche) et carte plein écran (M)
- `tools/build_map.py` – dessine la carte de toute la ville vue de dessus à partir des tuiles, et la distance au rivage pour les vagues (`assets/map/`) ; à relancer après avoir regénéré les tuiles
- `src/detailedBuildings.js` – immeubles détaillés instanciés (4 niveaux de détail selon la distance, culling, collisions)
- `tools/prepare_buildings.py`, `tools/place_buildings.py` – préparation et placement de ces immeubles
- `src/tiles.js` – ville en tuiles chargées/libérées autour du joueur
- `tools/reality_compare.py`, `tools/reality/` – corrections d'après des données réelles ouvertes (immeubles Microsoft + OpenStreetMap, arbres canopée Meta + OpenStreetMap, arrêts Casabus OpenStreetMap), appliquées par `tools/city_processing.py` à la régénération des tuiles ; zone pilote x, z de −1000 à 1000 (voir `tools/reality/README.md`) ; `tools/glb_reader.py` – lecture de .glb sans Blender
- `tools/hollow_tiles.py`, `tools/hollow_models.py` (+ `.html`), `tools/glb_edit.py` – immeubles vidés de leurs faces invisibles ; lecture et retouche des GLB sans Blender
- `tools/green_areas.py` – parcs, jardins, pelouses et bois d'OpenStreetMap absents de la carte, ajoutés sur toute la ville (`tools/reality/green.json`)
- `tools/prepare_plants.py` – arbres détaillés en deux niveaux de détail (`assets/plants/urban_tree.glb`, `assets/plants/palm_tree_tall.glb`), affichés selon la distance par `src/tiles.js` ; `KEEP_TEXTURES=1` garde les textures d'origine, `LOD0_FOLIAGE=n` éclaircit le niveau proche en retirant des cartes de feuilles entières
- `src/collision.js` – collisions contre le maillage de la ville (sol, marches, murs), accélérées par un BVH
- `src/player.js` – personnage (déplacements, saut, animation ; bonhomme en blocs si `assets/character.glb` est absent)
- `src/skinnedCharacter.js` – personnages avec squelette (Mixamo) : animation d'attente du fichier + marche/course/saut sur les os
- `src/characterModel.js` – chargement de `assets/character.glb` et création automatique d'un squelette pour l'animer
- `src/felony.js` – infractions vues par la police (d'après `felony.c` de REDRIVER2)
- `src/route.js` – suivi d'itinéraire sur le réseau routier (police, voitures de mission) ; `src/lead.js` – conduite des voitures à poursuivre ou à suivre
- `src/smashables.js` – mobilier cassable et pièces qui volent
- `src/weather.js` – pluie, sol mouillé, orages
- `src/police.js` – niveau de recherche (chaleur, étoiles, ligne de vue), agents et voitures de police (poursuite sur le réseau routier), arrestation
- `src/missions.js` – les dix types de missions et leurs balises
- `src/weapons.js` – armes (tir instantané contre passants, voitures et ville)
- `src/effects.js` – particules (étincelles, poussière, fumée, feu), traçantes, boules de feu, flash
- `src/audio.js` – sons synthétisés (Web Audio)
- `src/hud.js` – étoiles, argent, heure, objectif, santé, arme, bannières et messages
- `src/car.js` – physique de la voiture : 4 roues avec suspension, modèle de pneus d'après KinetiForge (glissement, relaxation, adhérence selon la charge, courbe de Pacejka, ellipse de friction), moteur V8 avec convertisseur et boîte automatique 5 rapports, freins avec ABS, antipatinage, frein à main, aide au contre-braquage
- `tools/prepare_models.py` – prépare les modèles scannés (sol retiré, échelle, orientation, allègement, roues découpées) ; à lancer dans Blender
- `src/carGltf.js` – chargement de `assets/car.glb` (détection automatique des roues)
- `src/carModel.js` – voiture de secours dessinée en code, utilisée si `assets/car.glb` est absent
- `src/camera.js` – caméra troisième personne
- `src/physics.js` – petites fonctions de collision et de lissage
- `src/input.js` – clavier et souris

## Crédits

- Modèle de pneus et rotation des roues de `src/car.js` : portés de [KinetiForge](https://github.com/myoozy/KinetiForge) (Zhengyi Miao, licence MIT), via [Unreal Open World Starter](https://github.com/GameForgeStudio/Unreal-Open-World-Starter).
- Circulation (`src/traffic.js`), infractions (`src/felony.js`), patrouilles et barrages (`src/police.js`), mobilier cassable (`src/smashables.js`), bosses et enjoliveurs (`src/car.js`), voitures en fuite (`src/lead.js`) et météo (`src/weather.js`) : d'après `civ_ai.c`, `felony.c`, `cop_ai.c`, `objcoll.c`, `denting.c`, `cosmetic.c`, `leadai.c` et `debris.c` de [REDRIVER2](https://github.com/OpenDriver2/REDRIVER2) (OpenDriver2, licence MIT, Copyright (c) 2020 SoapyMan). La logique est réécrite ; aucune donnée du jeu n'est reprise. Voitures de la circulation : la CLS ci-dessous et [« Lamborghini Aventador LP 700-4 »](https://sketchfab.com/3d-models/lamborghini-aventador-lp-700-4-0afe8c3d06b4497ba5b7f02b115a826c) par [amogusstrikesback2](https://sketchfab.com/amogusstrikesback2), sous licence [CC BY 4.0](http://creativecommons.org/licenses/by/4.0/) (`assets/traffic/`), repeintes de couleurs au hasard dans le jeu (fichiers inchangés) ; [« Low Poly cars pack »](https://sketchfab.com/3d-models/low-poly-cars-pack-1d942e1a2f564690a5d703fdc08657b3) par [matisosanimation](https://sketchfab.com/matisosanimation), [« low-poly Cars »](https://sketchfab.com/3d-models/low-poly-cars-a6052152abde4da1bb103f09eb1b8b7c) par [MaX3Dd](https://sketchfab.com/MaX3Dd) et [« Zhiguli Soviet Cars »](https://sketchfab.com/3d-models/zhiguli-soviet-cars-7c3f4bee5d37401d853d2206dc7859fc) par [spacelynxcanfly](https://sketchfab.com/spacelynxcanfly), sous licence [CC BY 4.0](http://creativecommons.org/licenses/by/4.0/), découpés en une voiture par fichier et retournés si besoin (`tools/split_car_packs.py`, modèles inchangés).
- Anciens modèles du boulevard Zerktouni, plus utilisés dans le jeu (`assets/old/blocks/`) : [« Soviet Residential Building 2 »](https://sketchfab.com/3d-models/soviet-residential-building-2-cb5c1471b2ab4f12a308f6f8931af332) par [Full_Metal_Dipshit](https://sketchfab.com/Potato_Pizza), licence Sketchfab Standard ; [« MODERN BUILDING 002 »](https://sketchfab.com/3d-models/modern-building-002-7cd50fe9c4544c8d8dba573f597f95a6) par [Metaroy](https://sketchfab.com/Metaroy), [« Building 06 »](https://sketchfab.com/3d-models/building-06-162a09fdfe7a4accb69bedb04b633e7f) par [Shalmon](https://sketchfab.com/nashalanandas), [« Abandoned building »](https://sketchfab.com/3d-models/abandoned-building-1aa481727ca54c59834a4f311b43e0cd) par [Federico Paredes](https://sketchfab.com/EmilioPa), [« Old Residential Building [4k] »](https://sketchfab.com/3d-models/old-residential-building-4k-dd400ed693cf416e940c5b8e3107205e) par [Andrej Grave](https://sketchfab.com/andrej.grave) et [« LOW POLY - SOVIET APARTMENT BUILDING 8K »](https://sketchfab.com/3d-models/low-poly-soviet-apartment-building-8k-05229ac1d1f94e6c8cacaad91110c602) par [Colin.Greenall](https://sketchfab.com/Colin.Greenall), licence [CC BY 4.0](http://creativecommons.org/licenses/by/4.0/). Modèles fusionnés, allégés en niveaux de détail ; terrain retiré du « MODERN BUILDING 002 ».
- Stations-service (`assets/stations/`) : [« Gas station »](https://sketchfab.com/3d-models/gas-station-eeb913b90b4344ddbd7852f82a7ef160) par [Elbolillo](https://sketchfab.com/Elbolilloduro), licence [CC BY 4.0](http://creativecommons.org/licenses/by/4.0/) ; le modèle a été allégé et recoloré (sans logo), et les noms, marques et emplacements viennent d'OpenStreetMap.
- Cafés (`assets/cafes.glb`) : noms et emplacements d'après © contributeurs OpenStreetMap ; enseignes écrites avec la police DejaVu Sans Bold (licence libre DejaVu / Bitstream Vera).
- Terrains de foot (`assets/pitches.glb`) : buts, projecteurs et bancs de [« football stade »](https://sketchfab.com/3d-models/football-stade-cda2fcbaefb84fa280a5bf7213c67a71) par [mohamed ouartassi](https://sketchfab.com/mohamedouartassi), licence [CC BY 4.0](http://creativecommons.org/licenses/by/4.0/), allégés et remis à l'échelle ; pelouses, marquages et clôtures refaits par `tools/build_pitches.py`.
- Barres près du rond-point de la mosquée (`assets/buildings/hk/`) : [« Procedural Hong Kong building »](https://sketchfab.com/3d-models/procedural-hong-kong-building-528a732e84c44fd49c4726f341014a23) par [uday](https://sketchfab.com/udayjeet), licence [CC BY 4.0](http://creativecommons.org/licenses/by/4.0/). Le modèle a été fusionné, ses textures réduites, et des niveaux de détail lointains rendus à partir du modèle ont été ajoutés.
- Immeubles détaillés du quartier au sud de la corniche (`assets/buildings/`) : série « Stylized Tier I » (Moroccan urban block / apartment / mixed facade / storefronts, stylized building / house, auto repair facade) par [Mrigua Mohamed](https://sketchfab.com/), sous licence [CC BY 4.0](http://creativecommons.org/licenses/by/4.0/).
- Personnage : [« joe_ex4 personnage 1 »](https://sketchfab.com/3d-models/joe-ex4-personnage-1-45d3ae5be4e14022b2b9ca16e37f7313) par [JoeAbouAbdallah](https://sketchfab.com/JoeAbouAbdallah), sous licence [CC BY 4.0](http://creativecommons.org/licenses/by/4.0/) (fichier utilisé tel quel : son squelette Mixamo et son animation d'attente, la marche et la course sont faites dans `src/skinnedCharacter.js`).
- Voiture : [« 2008 Mercedes-Benz CLS 55 »](https://sketchfab.com/3d-models/2008-mercedes-benz-cls-55-3312a299d6204b72a06d234e896e5bc0) par [ActsOfDoge](https://sketchfab.com/ActsOfDoge), licence Sketchfab Standard (fichier utilisé tel quel). Modèle issu du jeu Need for Speed: Undercover (Electronic Arts) : à réserver à un usage personnel.
- Anciens modèles (Lamborghini Aventador, Mercedes W123, Kratos, Paul Walker) gardés dans `assets/old/`.
- Style de la ville (façades, sols, panneaux, équipements de toit), d'après :
  - [« Asian City Scene »](https://sketchfab.com/3d-models/asian-city-scene-5ecf9daf4ab24784843daece45dcd58c) par [golukumar](https://sketchfab.com/mortalityrexotable), licence Sketchfab Standard ;
  - [« Procedural City 5 »](https://sketchfab.com/3d-models/procedural-city-5-c2a33cf0165b497cabd5e4a22599277b) par [abhayexe](https://sketchfab.com/abhayexe), licence Sketchfab Standard.
  Les textures en sont extraites par `tools/extract_textures.py` puis découpées par `tools/build_textures.py` (→ `assets/textures/v2/`).
- Asphalte, trottoirs (mosaïque), bordures et pelouses (`assets/textures/road/`, fichiers d'origine) : extraits de [« Road »](https://sketchfab.com/3d-models/road-1c5c2dc9995c437882eb7da6d25156ba) par [mamont nikita](https://sketchfab.com/mamontnikita62), sous licence [CC BY 4.0](http://creativecommons.org/licenses/by/4.0/)
- Arbres (`assets/plants/urban_tree.glb`) : [« Fast Urban Tree »](https://sketchfab.com/3d-models/fast-urban-tree-c6c7cebef37544ee8a80780034a03737) par [gelmi.com.br](https://sketchfab.com/rodrigogelmi), sous licence [CC BY 4.0](http://creativecommons.org/licenses/by/4.0/) ; palmiers (`assets/plants/palm_tree_tall.glb`) : [« Palm Tree tall »](https://sketchfab.com/3d-models/palm-tree-tall-557ea8d4527f47e8bbc657e2764b7cab) par [pizzaguyty](https://sketchfab.com/pizzaguyty), sous licence [CC BY 4.0](http://creativecommons.org/licenses/by/4.0/) ; seuls arbres et palmiers du jeu
- Textures des bâtiments (`assets/textures/`) : extraites de [« city »](https://sketchfab.com/3d-models/city-2e358ed084524a8f963c146a19637815) par [golukumar](https://sketchfab.com/mortalityrexotable), sous licence [CC BY 4.0](http://creativecommons.org/licenses/by/4.0/) (l'asphalte et le sol ont été rendus raccordables).
- Mer (`assets/ocean/`) : vagues de [« Animated Ocean Scene Tutorial Example 1 »](https://sketchfab.com/3d-models/animated-ocean-scene-tutorial-example-1-f2f8e84f6eb443ff95cf6a40f624fdec) par [3DHaupt](https://sketchfab.com/dennish2010), licence [CC BY 4.0](http://creativecommons.org/licenses/by/4.0/). L'animation a été convertie en texture (hauteurs et pentes) et ses dernières images fondues dans les premières pour qu'elle boucle.
- Mosquée : [« Hassan II Mosque: Casablanca Architectural »](https://sketchfab.com/3d-models/hassan-ii-mosque-casablanca-architectural-83e038c6a8664eb695a2de3ed0310bf6) par [abdlilah ben](https://sketchfab.com/m152027350), sous licence [CC BY 4.0](http://creativecommons.org/licenses/by/4.0/).
- Ville : quartier de Casablanca, découpé dans le modèle acheté « 2025-M-049 » (licence commerciale ; ne pas redistribuer le fichier). Données cartographiques © [contributeurs OpenStreetMap](https://www.openstreetmap.org/copyright), licence ODbL.
- Ville alternative (`CITIES.ccity` dans `src/main.js`) : [« CCity Building Set 1 »](https://sketchfab.com/3d-models/ccity-building-set-1-a2d5c7bfcc2148fb8994864c43dfcc97) par [Neberkenezer](https://sketchfab.com/neberkenezer), sous licence [CC BY 4.0](http://creativecommons.org/licenses/by/4.0/).
