# Historique du jeu (City Drive — Casablanca)

Ce qu'on a fait, jour par jour, du plus ancien au plus récent. Une entrée = quoi, pourquoi, où (fichiers), résultat.

Autres fichiers utiles :
- `A_FAIRE.txt` : ce qui reste à faire, et l'état détaillé des chantiers en cours (fluidité, graphismes…).
- `claude_changes.txt` : journal détaillé des modèles retouchés depuis le 29 octobre (une ligne longue par modèle).
- `codex_changes.txt` : ce qu'a fait Codex.
- `comparaisons/<sujet>_<date>/` : les images avant / après de chaque travail.
- Anciennes versions des fichiers : `old/` et `assets/old/` (un dossier par date).

---

## Octobre 2026

### 17-18 octobre — Godot → jeu, modèles allégés
- Synchronisation Godot → jeu : `~/mygame/tools/play.sh` = `sync.sh` (modèles ajoutés copiés dans `assets/godot/`, `edits.json`) puis lancement du jeu.
- Méthode pour alléger les modèles lourds (scans Hi3D de 1 à 3 millions de triangles) : `~/mygame/tools/lighten_model.py` (Blender, décimation après soudure des coutures), puis gltfpack pour les scans qui se froissent. Originaux dans `~/mygame/originals/`.
- Collisions légères à part (`tools/make_collisions.py` → `<modèle>.collision.glb`) : le chargement de la ville ne bloque plus.
- Textures réduites à 2048 px (`tools/shrink_glb_textures.py`, lancé par `sync.sh`) : plus de plantage mémoire vers la corniche.
- Premiers bâtiments faits d'après photo : Collège Idrissi (`tools/build_college_idrissi.py`), Centre du Rein, Annexe Melliber, trois bâtiments bd Sidi Mohamed Ben Abdellah.

### 19 octobre — Corniche et centre-ville
- Promenade de la corniche (`tools/build_promenade.py`), angle Marina (`build_marina_corner.py`), rangée de 16 immeubles de la corniche (`build_corniche_row.py`), cimetière d'El Hank (`build_cemetery.py`).
- Correction `src/city.js` : les bâtiments voisins d'un monument ne perdent plus leurs murs.
- Tuiles de la ville refaites (`tools/tile_city.py`, ~1 h) : 297 ronds-points en vrais cercles, lignes de rive, jardins arrondis.

### 20 octobre — El Hank, villas, chargement en flux
- Station d'El Hank (clôture), terrains de basket.
- Quartier des villas d'Anfa refait d'après les photos de l'utilisateur (~1 700 villas collées, murs, ficus, palmiers de Californie) : chaîne `tools/villa_variants.py` → `build_villa_models.py` → `plan_villa_rows.py`.
- Monuments chargés / libérés selon la distance (`src/tiles.js`) : départ 38 s, mémoire maîtrisée.

### 21-22 octobre — El Hank, performances, outils 3D
- Zone sportive d'El Hank (padel, basket, volley, terrains), jardin du front de mer, pointe d'El Hank (phare, sémaphore, falaise de rochers).
- Performances : arbres en niveaux de détail un par un, voitures lointaines simplifiées (villas 43 → 54 images/s).
- À-coups près de la mosquée et de l'hôpital : 1,6 s → 0,2 s (raycasts limités, textures envoyées une par image).
- Installation locale de Hunyuan3D-2mini (photo → forme 3D) dans `~/tools/Hunyuan3D-2`.
- Modèles « models6 » d'après photos (villa blanche, immeuble classique, Anfaplace, Cascade, garde-corps, commissariat, villa Haris).

### 23-24 octobre — Rendu « GTA » (étapes 1 à 4)
- Lumière et étalonnage (`src/graphics.js` LOOK), matériaux PBR des rues et trottoirs (cartes ambientCG), rayons de soleil (`src/sunShafts.js`), intérieurs derrière les vitres (`src/surfaceFx.js`).
- Façades marocaines découpées dans les scans (`tools/build_facade_kit.py`), bandeaux de façade, bouches d'égout et taches d'huile, grilles d'avaloir.
- Sauvegarde du rendu validé : `assets/old/rendu_gta_20261023/`.

### 25 octobre — Corniche (suite)
- Garde-corps près du McDo, mur de soutènement, talus rocheux, rond-point de Megarama (« we CASA blanca »), immeuble d'angle courbé, garde-corps arborés, corniche d'Aïn Diab (promenade, palmiers, paillotes).

### 29 octobre — Les 24 bâtiments de Codex retouchés
- Les 24 bâtiments de `assets/all_new_models_v23` rendus moins « carrés » (débords, corniches, enseignes en relief…) : `tools/touche_claude/<nom>/`, résultats `assets/models_touche_claude/<nom>/` (détail dans `claude_changes.txt`), puis mis dans le jeu et dans Godot.
- Paillotes d'Aïn Diab : plage descendue de 3,5 m sous la promenade (mer abaissée localement, `src/ocean.js` addDrop), chaume « Hut ».

### 30 octobre — Mosquée Hassan II, palmiers
- Mosquée remplacée (modèle IA hybride, puis version Codex `mosquee_ocean_v3` avec le minaret de Claude, tournée face à la mer).
- Bd Moulay Youssef : 114 palmiers du terre-plein → palmiers de Californie.
- Dunes de la corniche : commencées puis arrêtées (trop long).

---

## Novembre 2026

### 1er novembre — Corniche sud, mémoire
- Corniche d'Aïn Diab prolongée jusqu'à Bellevue (même script, `CORNICHE_CFG`).
- Mémoire : images des textures libérées après leur envoi à la carte graphique (2,7 → 1,9 Go).
- Essai de la carte NVIDIA seule (prime-select nvidia) : 42 → 58 images/s à la mosquée.

### 2 novembre — Mall, McDo, marche du joueur, premiers blocages
- Corniche Val d'Anfa → Aksal Mall d'après la planche (pergola, palmiers dattiers, ixoras).
- Îlot du McDonald's d'Aïn Diab (haies, terrasse, vitrines avec intérieurs).
- Marche et course du joueur reprises d'une animation (`src/retarget.js`).
- Blocages en jeu : libération mémoire corrigée, shaders précompilés pour la bonne cible de rendu, textures 4096 → 2048, enregistreur de blocages en jeu (`render-backups/accrocs/`).

### 3 novembre — Corniche élargie, parking Megarama, café
- Corniche à sens unique sur 4 voies du rond-point de Megarama à Val d'Anfa, côté terre reculé de 7 m.
- Megarama coupé, parking (mur bleu et blanc, promenade), rangée « Restaurant le » recollée, café d'après la planche.
- Grand mur blanc côté terre tracé exactement sur les traits rouges de l'utilisateur.

### 5 novembre — Modèles d'après planches, rendu « GTA IV »
- **Cage à gaz** générique (`tools/cage_gaz/build.py`). Le modèle Sketchfab demandé (payant, « noai ») n'a pas été copié.
- **Agrandissement d'images par IA** : `tools/upscale_x4.py` (Real-ESRGAN x4, poids dans `~/tools/realesrgan/`), pour tirer des textures nettes des planches.
- **Hanout de quartier** d'après la planche de l'utilisateur : `tools/hanout/prepare.py` (atlas unique) + `build.py` → `assets/hanout/hanout.glb` (7 968 triangles, 1 matériau ; « Coca-Cola » remplacé par « Cola »). Pas encore placé.
- **Café moderne** d'après la planche : `tools/cafe_moderne/` → `assets/cafe_moderne/cafe_moderne.glb` (7 180 triangles, 3 matériaux, lettres « Café » en relief lumineuses). Pas encore placé.
- **GTA IV** : lancé via Steam, sans succès (la fenêtre de Steam attend un clic).
- **Rendu « GTA IV »** (par défaut, touche **K** pour revenir au classique) : `src/gta4Look.js`.
  - Halo calculé en petites images + une seule passe finale : image douce, flou des contours (remplace le SMAA), lointain flou, tons, étalonnage, vignette, grain.
  - Occlusion ambiante à mi-résolution, ombres 2048.
  - Mesuré à 1,5× la résolution : 22-24 ms → 12-17 ms par image.
  - Couleurs : l'étalonnage du rendu classique est gardé (demande de l'utilisateur).
  - Ajouts : flou de mouvement de la caméra (pas sur le premier plan) et adaptation de l'œil.
  - Réglages : `LOOK_GTA4` dans `src/graphics.js`, en direct `game.graphics.applyLook({...})`.
  - Ancien code : `old/src_20261105_rendu/`.

### 6 novembre — Fluidité : analyse partie par partie
Outils de mesure créés (dans `tools/diagnostics/`) :
- `analyse_trajet.py` : la cause de chaque image lente d'un trajet.
- `census.mjs` : le nombre de dessins par objet.
- `scene_count.mjs` : le nombre d'objets de la scène.
- `post_cost.mjs` : le coût de chaque effet d'image.
- `look_compare.mjs` : comparaison des styles d'image.
- `shot_view.mjs` : capture d'une vue fixe.
- `list_glbs.mjs` : la liste des modèles chargés.
- `attendre_calme.sh` : attend que Malwarebytes soit au repos.
- `comparer_ktx2.sh` : trajets alternés avec et sans KTX2.

`drive_route.mjs` (trajet automatique de 5,7 km) a aussi de nouvelles options : `ROUTE_STYLE`, `ROUTE_SHOTS`, et il ignore le sens unique s'il le faut.

Constats :
- Les gros gels de 3-4 s du 3 novembre venaient de rendus Blender lancés en même temps, pas du jeu.
- Brave occupait 7 Go de mémoire : swap presque plein.
- Le jeu est limité par le processeur (préparation de chaque dessin par three.js), pas par la carte graphique.
- **Malwarebytes** qui analyse des fichiers fait tomber le jeu de ~53 à ~42 images/s et multiplie les à-coups par 5.

Changements :
- Missions coupées dans les outils de test (`game.missions.disabled`), elles interrompaient les trajets. Le jeu normal les garde.
- **Bâtiments à deux niveaux de détail regroupés à nouveau** (`src/buildingLods.js`) : les 682 rochers d'El Hank étaient dessinés un par un. Dessins à la corniche : 1 365 → 658.
- Ombres refaites une image sur deux en rendu GTA IV (`graphics.shadowEvery`).
- Mobilier et arbres regroupés par cases de 400 m (`src/props.js` PROP_CELL).
- **Textures compressées KTX2** pour 185 modèles :
  - `tools/glb_to_ktx2.py` convertit un modèle (toktx dans `~/tools/ktx`), `tools/ktx2_build.py` fait les copies `<nom>.k.glb` et l'index `assets/ktx2_index.json`.
  - Le jeu charge la copie quand elle existe (`?ktx2=0` pour comparer). Les originaux restent pour Blender et Godot, et `sync.sh` refait les copies.
  - Mesure propre : +2 % d'images/s, 1 Go de mémoire en moins, à-coups de textures 6-7 → 1.
- Voitures du trafic : shaders et textures préparés pendant le chargement (la 1re voiture d'un modèle bloquait jusqu'à 0,95 s).
- `mergeStatic` rend la main au jeu toutes les 6 ms. Effet neutre, gardé quand même.
- Essayé puis retiré : précompiler un shader à la fois (pire, une compilation seule dépasse 100 ms).
- `src/city.js` : zones d'arbres filtrées une fois par quartier, emprises des bâtiments construites dans le fil des collisions.
  - Mesure propre : blocages > 100 ms en route 35-40 → 24-30.

Restent à faire : voir `A_FAIRE.txt`, section « Fluidité » (shaders à la 1re partie, lecture des modèles, démarrage).

### 6 novembre (soir) — Le jeu ne démarrait plus ; tests à grande vitesse
- **Bug réparé** : `sync.sh` recopie les modèles à chaque `play.sh` (date récente), et la mise à jour des copies KTX2 les
  reconvertissait tous (plusieurs minutes sans rien afficher : « le jeu ne démarre plus »). `tools/ktx2_build.py` compare
  maintenant le contenu (empreintes dans `assets/ktx2_sources.json`) : 1,3 s quand rien n'a changé. Copies écrites dans un
  fichier temporaire puis renommées (jamais de copie à moitié écrite).
- Partie de l'utilisateur relevée par l'enregistreur : il roule à ~65 m/s (~240 km/h), 5x plus vite que les tests.
  À 60 m/s : ~19 blocages > 100 ms par minute (contre ~4 à 14 m/s) : chaque nouveau bâtiment / quartier coûte, et il en
  arrive 5x plus par minute.
- **Tour d'horizon au départ** (`main.js` warmViews) : la scène dessinée dans 8 directions pendant « Préparation de
  l'affichage… » : blocages des 25 premières secondes 15-17 -> 10-13.
- Essayé puis retiré : chargement en avance (priorité devant le joueur, rien derrière, rayon selon la vitesse) : aucun
  effet mesuré à 60 m/s (23-26 blocages avec, 23-25 sans). Code gardé dans `old/src_20261105_rendu/tiles_avec_avance_retire.js`.

### 7 novembre — Vitesse limitée à 150 km/h
- `src/car.js` : limiteur électronique de la voiture (`vmax`) 250 -> 150 km/h, à la demande de l'utilisateur. À ~240 km/h
  les quartiers arrivaient 5 fois plus vite que le jeu ne les prépare (~19 blocages par minute contre ~4 à 50 km/h).
- Essayé puis retiré (7 novembre) : réunir les exemplaires d'un même objet posé dans Godot (immeubles d'El Hank x34…)
  en un seul chargement par case de 300 m. Chargements en route 156 -> 116, mais blocages inchangés à 150 km/h
  (26-27 avec, 21-25 sans). Code gardé dans `old/src_20261105_rendu/*_avec_groupes_retire.js`.
- Gardé : `CITY_DRIVE_QUERY` (electron/main.cjs) pour passer des paramètres d'adresse aux outils de test (ex. `ktx2=0`).
- Mesure à 150 km/h : ~11-14 blocages > 100 ms par minute en route (contre ~4 à 50 km/h et ~19 à 215 km/h).
- Parking de Megarama allégé (le modèle le plus souvent présent pendant les blocages en route à 150 km/h) :
  `tools/corniche_elargie/build_parking.py`. Buissons de bougainvillier : ixora lod1 (1 797 triangles au lieu de 6 994,
  35 copies : 63 000 triangles à regrouper au chargement au lieu de 245 000). Voitures du parking : images identiques
  fusionnées d'après leur contenu, matériaux identiques fusionnés, couleurs unies écrites dans les sommets, les 34
  voitures en une pièce : 116 -> 30 matériaux. Anciens fichiers : `assets/old/parking_20261107/`. Contrôle :
  `comparaisons/regroupement_20261107/parking_apres.png`.
- Dunes de la corniche allégées : `tools/decimate_glb.py` (nouvel outil : décimation pièce par pièce selon le nom,
  couleurs aux sommets et matériaux gardés) « sand=0.25 » « edge=0.45 » : 308 849 -> 106 432 triangles, 9,5 -> 4,7 Mo,
  identique à l'œil (`comparaisons/dunes_allegees_20261107/`). Ancien fichier : `assets/old/dunes_20261107/`.
- Quartier des villas d'Anfa retiré pour l'instant (villas, murs de jardin et leurs arbres), à la demande de l'utilisateur :
  interrupteur `VILLAS_ANFA` dans `src/main.js` (false) ; fichiers gardés dans `assets/villas/anfa2/`. Les immeubles simples
  de la carte d'origine reviennent à leur place. Image : `comparaisons/villas_retirees_20261107/`.
- Lycée Ibn Abdellah allégé (`assets/lycee_ibn_abdellah/kit.glb`) : niveaux de détail 0 et 1 décimés avec
  `tools/decimate_glb.py --angle=30` (normales recalculées avec arêtes vives au-delà de 30°) : 1 585 989 -> 872 988 triangles,
  identique à l'œil. Premier essai (soudure des coutures + réduction plus forte) refusé : bâtiment « fondu », escalier
  déformé. Comparaisons : `comparaisons/lycee_allege_20261107/` (comparaison.jpg = essai refusé, comparaison2.jpg = gardé).
  Original : `assets/old/lycee_ibn_abdellah_20261107/`.
- Trois autres modèles allégés avec `tools/decimate_glb.py --angle=30` (l'outil réduit maintenant chaque forme une seule
  fois même partagée par plusieurs objets : pilastres, rochers…), identiques à l'œil (0,2-0,6 % de pixels différents) :
  - Hôtel Val d'Anfa (pilastres et claustras répétés) : 819 558 -> 488 458 triangles, 25,9 -> 23,1 Mo ;
  - Anfa Place (arbustes, chevrons, feuillage) : 536 096 -> 359 696 triangles, 38,7 -> 26,2 Mo ;
  - Pointe d'El Hank (342 rochers et pans de falaise) : 576 764 -> 262 362 triangles.
  Versions allégées aussi dans `~/mygame` (sinon `sync.sh` remettait les anciennes) ; originaux dans
  `~/mygame/originals/*_avant_allegement_20261107.glb` et `assets/old/allegement_20261107/`.
  Planche : `comparaisons/allegement_20261107/planche_avant_apres.jpg` (vue d'ensemble + gros plan).
- Total des 6 allègements du jour (dunes, lycée, hôtel, Anfa Place, El Hank, parking) : ~3,9 millions -> ~2,1 millions
  de triangles pour ces modèles.

### 7 novembre (suite) — Idées de performance reprises de Saints Reborn
Analyse du dépôt `~/Documents/videtics/gitlab/SaintsReborn` (portage PC de Saints Row 2006, licence Apache 2.0 : idées
reprises, rien de Saints Row). Mis dans le jeu (`src/main.js`, `src/graphics.js`, `electron/main.cjs`) :
- **Limite d'images/s** : touche **F10** (aucune / 30 / 60 / 90 / 120), mémorisée.
- **Fenêtre pas au premier plan : 30 images/s** (moins de chauffe, place pour Blender / Godot). `?bg=0` pour ne pas
  brider ; les outils de test (`tools/diagnostics/gameSession.mjs`) l'ajoutent d'office.
- **Compteur d'images/s** : touche **F1** (images/s, temps moyen et pire image, dessins, triangles).
- **Journal de performance** toutes les 2 s (comme leur `gpu_timing`) : touche **F3** ou `?perf=1` ; lignes « [PERF] »
  écrites par Electron dans `render-backups/perf/perf_<date>.jsonl` : images/s, médiane / p95 / pire image, images
  > 50 et > 100 ms, dessins et triangles par image, textures envoyées (nombre et temps), shaders et formes nouveaux,
  chargements en cours, mémoire JS, position, vitesse, limite, focus.
- Compteurs de dessins de three.js remis à zéro une fois par image (`graphics.render`) : ils comptent toute l'image
  (ombres et passes d'effets comprises) au lieu de la dernière passe seulement.
- Déjà là avant : cache mémoire des fichiers (memoryCache), interrupteurs pour couper une optimisation (`?ktx2=0`, K…).
- Touche J réparée : en rendu GTA IV, les deux modes FSR (0,77 et 0,59) donnaient un écran noir. La passe finale lit la
  carte de profondeur accrochée aux tampons du post-traitement ; dessiner dans l'un d'eux (mode FSR) = lire et écrire la
  même texture, WebGL refusait le dessin. Elle dessine maintenant dans son propre tampon sans profondeur, que le FSR
  agrandit (`src/gta4Look.js`, `src/graphics.js`). Les 4 modes vérifiés : `comparaisons/modes_image_20261107/modes.jpg`.
  Noms des modes sans « + SMAA » (plus utilisé en rendu GTA IV) ; le choix enregistré sous l'ancien nom est retrouvé.
- Mur blanc de la corniche (halle devant Megarama -> immeuble devant l'hôtel Val d'Anfa) : interrupteur `MUR_CORNICHE_ON`
  dans `src/main.js` (true). Retiré par erreur quelques minutes (mauvaise compréhension), remis ; vérifié présent sur
  toute sa longueur (`comparaisons/mur_corniche_20261107/`).

### 7 novembre (soir) — Personnage marocain : reprise du travail de Codex (en cours)
- État trouvé (`tools/morocco_character/`, Codex) : v1 sculptée d'après la planche (`assets/characters/morocco/morocco.glb`,
  chargée par le jeu) ; v2 = le modèle PBR de l'utilisateur (`provided/`), bras qui se déchirent en marche (squelette de
  la v1 réutilisé sans le recaler) et mouvements tirés d'un GIF vu de face (raides). v2 pas branchée.
- Nouveau : `tools/morocco_character/rig_provided.py` -> `assets/characters/morocco/morocco_v2.glb` (pas encore branché) :
  squelette de 21 os mesuré sur le modèle (repères dans `v2/reperes.json`), peau automatique, avant-bras / mains séparés
  du jean (distance aux os rapportée à l'épaisseur des membres + couleur peau), retouche de texture sous les mains.
  Rendus en pose : `comparaisons/personnage_v2_20261107/rig_mesure_poses.jpg` : bras et coudes corrects, mais de petits
  morceaux de main / la montre restent collés à la hanche quand le bras s'écarte. Cause : dans le modèle source, les
  mains sont soudées au jean et leur texture est mélangée (paume bleue, jean couleur peau) : pas séparable proprement
  par une règle. Piste : régénérer le modèle bras écartés du corps (pose en A), ou séparer les mains à la main dans Blender.

### 7 novembre (nuit) — Personnage marocain v3 : régénéré, squelette, mouvements du GIF, branché dans le jeu
- Forme régénérée bras détachés (Hunyuan3D-2mini local, vue de face agrandie x4 de la planche) : `v3/forme.glb`.
- Texture projetée depuis les 4 vues de la planche (`v3/texture_views.py`) : recalage des silhouettes, visibilité par
  rayons, fond rejeté, couleur de secours selon la hauteur -> `v3/texture.glb` (40 000 triangles, texture 2048).
- `tools/morocco_character/rig_v3.py` -> `assets/characters/morocco/morocco_v3.glb` (6,3 Mo) : squelette de 21 os mesuré
  sur le modèle, peau calculée sur une copie remaillée (voxels) puis transférée. Les 171 faces qui reliaient les mains
  aux cuisses sont coupées (elles tendaient une toile main -> genou en marche), les sommets du bras (reliés à l'épaule,
  coutures UV comprises) ne suivent que les os du bras, le dedans des mains (bleu jean, vu par aucune vue) repeint peau.
- `tools/morocco_character/anim_v3.py` : clips Idle (2 s), Walk (1,03 s), Run (0,7 s), Jump (0,67 s) posés d'après le GIF
  de l'utilisateur : marche bras presque tendus, course coudes pliés à 90° buste penché, saut genoux remontés bras
  écartés puis jambes fléchies pour la réception. Mêmes noms / durées que la v1 (src/embeddedCharacter.js inchangé).
- `src/main.js` charge `morocco_v3.glb` ; secours : v1 (`morocco.glb`), puis le personnage cyberpunk.
- Vérifié en jeu (`tools/diagnostics/shot_player.mjs`, nouveau : repos, marche, course, saut filmés de trois quarts
  devant) : `comparaisons/personnage_v3_20261107/planche_jeu.jpg` ; rendus Blender : `blender_clips.jpg`.
- Reste : traînées couleur peau / orange sur les côtés du maillot (sous les bras, aucune vue de la planche ne les montre
  bien) ; mains un peu plus foncées que les bras.

### 7 novembre (nuit, suite) — Villa côtière : modèle de référence des zones villa (planche de l'utilisateur)
- Planche : `tools/villa_cotiere/reference.png` (agrandie x4 : `reference_x4.png`, Real-ESRGAN). Vue héros = autorité ;
  cotes relevées sur les vues de face / de côté (mur sable 1,75 m, haie 2,7-2,95 m, villa : corniche à 6,4 m).
- Kit réutilisable (Blender, bmesh) `tools/villa_cotiere/kit.py` : murs à piliers + chaperons, balustrade, bacs à
  bordure blanche, haie taillée (grille par face, arêtes arrondies, bosselée), massif libre (dessus ondulé), buisson,
  petit arbre, lampadaire bleu, poteau bois, fenêtres creusées, façades percées, couronnement (débord + acrotère),
  franges de feuilles (cartes transparentes : contours feuillus et relief, couleurs tirées des textures de la planche),
  palmier des Canaries (tronc en losanges, palmes en arc à folioles pendantes, dattes), pin de Norfolk (étages de bras
  « fougère » relevés au bout).
- Textures `tools/villa_cotiere/textures.py` -> `assets/villa_cotiere/tex/` : pastilles et plages de la planche rendues
  raccordables par collage de morceaux (sans motif), fenêtres découpées dans la vue héros, palme / rameau / feuilles
  dessinés, écorce reprise du dattier PlantCatalog.
- `tools/villa_cotiere/build.py` -> `assets/villa_cotiere/villa_cotiere.glb` (59 000 triangles avec franges ; les haies
  faisaient 200 000 triangles avant la grille par face) + `villa_cotiere.plantes.json` (palmiers, pin : props du jeu).
  Rendus et comparaisons planche / modèle : `comparaisons/villa_cotiere_20261107/` (comparaison.jpg, details.jpg).
- `tools/villa_cotiere/plants.py` -> `assets/plants/palmier_canaries_{jeune,petit,moyen,grand}.glb` et
  `assets/plants/pin_norfolk.glb` (lod0/1/2 : palmier ~2 800 / 1 900 / 300 triangles, pin 6 500 / 1 200 / 600) ;
  déclarés dans `src/props.js` (tree_12..16, `palm_canary_*_free`, `pine_norfolk_free`). Pas encore placés en jeu.
- Textures plus réalistes (demande de l'utilisateur, même soir) : matières ambientCG CC0 (`tools/villa_cotiere/pbr_src/`,
  crédits `assets/villa_cotiere/tex/CREDITS.txt`) retintées à la teinte des pastilles de la planche, avec relief (normal)
  et rugosité (ORM) : stuc de la villa, enduit sable des murs, chaperons, bordures blanches, bordure béton, dallage
  terre cuite (dalles de 40 cm, teinte variable, joints), terre des bacs, écorce, portail métal. Salissures en bandes
  transparentes (pied des murs, coulures sous chaperons et corniche), relief tiré de la luminosité pour le tronc des
  palmiers et le coeur des haies, feuilles des franges en deux tons (nervure). Gros plans : `details_textures.jpg`.
  villa_cotiere.glb : 59 000 triangles, 15 Mo (textures 1024 ; KTX2 au passage de sync).
- Essai : palmiers de la villa remplacés par le dattier de la corniche vers le mall (date_palm.glb à 7 / 9 / 11 m) ;
  l'utilisateur a préféré les palmiers des Canaries d'origine -> remis (build.py et src/props.js comme avant l'essai).
- Rapprochements de la planche (points visibles depuis la rue, demande de l'utilisateur) : haies et buissons plus vifs
  (vert franc, reflets jaune-vert) ; pin de Norfolk à 19 m, bras plus larges, 3e carte relevée (étages « en nuage ») ;
  gros buisson de l'entrée plus gros, massif de l'angle coeur vert + pointes bronze, plus rond ; corniche moulurée
  (`kit.profile_ring` : dessous incliné, larmier, glacis) ; fenêtres avec encadrement clair en saillie et appui marqué,
  fenêtres étroites redessinées (châssis brun, reflet, rideau) ; palmiers de devant +0,7 m et couronnes plus denses
  (56 palmes) ; entrée : auvent plus large, portail en retrait de 2,3 m. Non faits (moins visibles, choix de
  l'utilisateur) : maison en L, jardin arrière, toit.
- Allègement de la villa côtière (même aspect, avant / après : `comparaisons/villa_cotiere_allegee_20261107/avant_apres.jpg`) :
  59 700 -> 30 300 triangles, 31 -> 11 matériaux (appels de dessin), 15 -> 8,5 Mo. Haies et massifs à grille plus
  grossière (coeur caché par les franges), buissons moins subdivisés, 40 % de cartes de feuilles en moins (plus
  grandes). Images regroupées (`textures.py`) : feuilles (5 franges -> feuilles_atlas.png), un seul coeur de massif,
  fenêtres + vitres + châssis (fenetres_atlas.jpg), petites pièces en pastilles (divers_atlas.jpg : lampadaire, poteau,
  portail, terre, allée, écorce), salissures (coulures + pied) ; UV ramenées dans leur case, un objet par matériau
  (`consolidate` dans build.py). Version lointaine `assets/villa_cotiere/villa_cotiere_loin.glb` (6 300 triangles,
  sans franges ni salissures, coeurs décimés) pour le niveau « far » des bâtiments (createLandmarkLod, ~110 m).

### 7 novembre (après-midi) — Personnage de Codex intégré
- `src/main.js` charge d'abord `assets/characters/morocco/morocco.glb` (personnage de Codex : modèle PBR fourni par
  l'utilisateur, 24 000 triangles, textures 1024, 21 os, clips Idle / Walk / Run / Jump / GIFReference d'après le GIF ;
  `tools/morocco_character/prepare_provided.py`, README.md). Secours : la v3 (`morocco_v3.glb`), puis le cyberpunk.
- Vérifié : `tests/morocco-character.test.mjs` (4/4) et en jeu (repos, marche, course, saut ; aucune erreur) :
  `comparaisons/personnage_codex_20261107/planche_jeu.jpg`.
- Personnage : logo de marque du maillot remplacé par un chevron blanc générique (`tools/morocco_character/replace_logo.py`,
  couleur + relief + rugosité ; sauvegarde `tools/morocco_character/logo/morocco.avant_logo.glb`).
- Mouvements : marche, course et repos du personnage = la capture de mouvement `walkrun_and_idle.glb` transférée sur son
  squelette au chargement (`src/embeddedCharacter.js` + `src/retarget.js`, option `motions` passée par
  `src/characterModel.js`, déclarée dans `src/main.js`), cadence limitée à 1,3x comme le cyberpunk ; le saut de Codex
  est gardé ; ses clips restent en secours. Tests 4/4, vérifié en jeu : `comparaisons/personnage_codex_mouvements_20261107/`.

### 7 novembre (après-midi) — Godot ne se lançait plus (mémoire)
- Cause : earlyoom tuait l'éditeur à 8-10 Go (swap plein ; Brave, Slack, Steam ouverts). Mesures : textures Hi3D en
  8192 (≈ 5 Go en mémoire graphique estimée), tuiles = 20,4 M de sommets dont 9,3 M pour les trottoirs.
- Godot seulement (le jeu a ses propres tuiles et textures, rien ne change pour lui) :
  - 88 textures > 2048 limitées à 2048 à l'import Godot (`process/size_limit`), 2 non compressées passées en VRAM
    compressé ; réglages d'avant : `~/mygame/originals/imports_avant_limite_2048_20261107.tar.gz`.
  - copies Godot des 429 tuiles allégées (`~/mygame/tools/alleger_tuiles_godot.py`, `alleger_toutes_tuiles.sh`) : faces
    coplanaires fusionnées sur trottoirs, marquages, routes, terrain (12,6 M -> 3,1 M sommets), immeubles des tuiles
    intacts (sync_to_game.gd exporte leurs maillages), noms de noeuds / maillages / matériaux vérifiés identiques ;
    originaux : `~/mygame/originals/tuiles_godot_avant_allegement_20261107/`.
- Résultat : l'éditeur s'ouvre, pic 8,3 Go puis ~7,6 Go stable (Steam et Slack fermés, Brave ouvert). Encore juste :
  ne pas lancer le jeu en même temps que Godot. Si les tuiles sont régénérées (tile_city.py), relancer le script.

### 7 novembre (après-midi) — Mur halle -> Val d'Anfa remis
- Le mur blanc (portes de garage, verdure au-dessus) qui va de la halle devant Megarama jusqu'à l'immeuble devant l'hôtel
  Val d'Anfa (demande du 1er novembre) avait été coupé le 3 novembre (`NO_WALL=1`) quand le mur unique de la corniche a
  été tracé ; le mur vérifié le 7 au matin était l'autre (MUR_CORNICHE). Reconstruit avec les réglages du 3 sans
  NO_WALL : `ROUTE_PLAN=tools/corniche_elargie/route_plan.json SHIFT=7 HALL_SY=0.65 blender -b --python
  tools/touche_claude/opera_val_anfa/build.py` -> `assets/opera_val_anfa/mur_jardin.glb` (1 062 m, 13 portes ; halle,
  zone et jardin identiques), KTX2 refait (`tools/ktx2_build.py`). Les deux murs ne se recouvrent pas (1 % des sommets à
  < 3 m). Avant : `assets/old/opera_val_anfa_20261107/`. Vérifié en jeu : `comparaisons/mur_halle_val_anfa_20261107/`.
- Même mur, redressé (l'utilisateur, capture du 1er nov. : « le mur doit être droit et ne dépasse pas le trottoir ») :
  le décalage de 7 m de la corniche élargie le posait par endroits sur le nouveau trottoir, et le tracé suivait le bord
  du trottoir mètre par mètre (ondulations, décrochement). `tools/touche_claude/opera_val_anfa/espace_rue.py` (espace de
  rue actuel : chaussées + trottoirs des tuiles + corniche élargie, grille 25 cm -> espace_rue.npz) ; build.py avec
  `MUR_DROIT=1` : 11 lignes droites (Douglas-Peucker 3 m), chacune 10 cm derrière le point le plus en retrait du bord du
  trottoir (débouchés et entrées ignorés), angles à l'intersection des lignes. Commande complète :
  `ROUTE_PLAN=tools/corniche_elargie/route_plan.json SHIFT=7 HALL_SY=0.65 MUR_DROIT=1 blender -b --python
  tools/touche_claude/opera_val_anfa/build.py` puis `python3 tools/ktx2_build.py`. Avant / après vu de dessus :
  `comparaisons/mur_halle_val_anfa_20261107/avant_apres_dessus.jpg`.

### 7 novembre (fin d'après-midi) — Personnage : retour aux mouvements du GIF, perfectionnés
- L'utilisateur : la capture de mouvement (walkrun_and_idle) était moins bien que les clips de Codex -> retirée de
  `src/main.js` (le code reste possible dans embeddedCharacter.js mais n'est plus utilisé). Logo remplacé gardé.
- Clips du GIF perfectionnés (`tools/morocco_character/gif_animation.py`, original `gif_animation.codex.py`) : buste et
  tête penchés selon le raccourcissement du tronc mesuré dans chaque image (course ~30°, saut ~40°, regard droit), pieds
  à plat / pointe vers le bas en l'air, avant-bras mesurés sur leur plus grande longueur, maillage fourni dé-vrillé
  (bas du corps -9,5°, tête -21° : il était tourné vers sa droite) -> de face comme le GIF.
- Mesure image par image (`tools/morocco_character/gif_fit/compare.py`) : écart de mouvement 6,8 -> 5,4 ; chaîne
  complète refaite (prepare_provided, clean_contact, replace_logo), tests 4/4, vérifié en jeu :
  `comparaisons/personnage_gif_v2_20261107/` (gif_vs_modele.jpg, planche_jeu.jpg). Avant : `tools/morocco_character/logo/morocco.avant_gif_v2.glb`.

### 8 novembre — Corniche Aïn Diab : murs sur la route, doubles murs, entrée Megarama
(captures de l'utilisateur 2026-11-08_14-13, 14-13_1, 14-14 ; images avant / après : `comparaisons/corniche_corrections_20261108/`)
- Mur unique de la corniche (MUR_CORNICHE) : tracé nettoyé par `tools/corniche_elargie/nettoie_mur.py`
  (mur_plan_cut.json -> mur_plan_net.json, lu en priorité par build_mur.py) : morceaux posés sur une chaussée retirés
  (dont le bloc de 3 m au milieu de la corniche vers (-3609, 853), et des bouts qui barraient des rues transversales,
  124 m en tout), parties qui doublaient le mur halle -> Val d'Anfa le long de la halle retirées (57 m), tronçons en double
  (le squelette des traits du 3 novembre donnait certains bords aller et retour, et une boucle dans la rue vers
  (-3976, 960)) retirés (35 m). 1 652 -> 1 434 m. Avant : `assets/old/corniche_mur_20261108/`.
- Entrée de la corniche au rond-point Megarama (trait jaune) : la chaussée élargie est prolongée de 35 m jusqu'au
  rond-point, même largeur (bordure côté terre dans l'alignement, jusqu'au bout du trait jaune recalé sur nos vues
  (-3258, 971) ; côté mer jusqu'à l'îlot de l'accès Megarama, 14 à 16 m), 4 voies et lignes refaites jusqu'à l'anneau,
  bordure et trottoir de 3 m derrière, ancien trottoir et anciens marquages des tuiles découpés dessous.
  `tools/corniche_elargie/entree_megarama.py` -> entree_megarama.json, lu par build_route.py et par
  opera_val_anfa/build.py (jardin de palmiers recoupé derrière le trottoir, 1 076 -> 862 m², 5 palmiers retirés).
  Avant : `assets/old/corniche_entree_20261108/`, `assets/old/opera_val_anfa_20261108/`.
- Chaîne : `python3 tools/corniche_elargie/entree_megarama.py ; blender -b --python tools/corniche_elargie/build_route.py ;
  ROUTE_PLAN=tools/corniche_elargie/route_plan.json SHIFT=7 HALL_SY=0.65 MUR_DROIT=1 blender -b --python
  tools/touche_claude/opera_val_anfa/build.py ; python3 tools/corniche_elargie/nettoie_mur.py ; blender -b --python
  tools/corniche_elargie/build_mur.py ; python3 tools/ktx2_build.py`. Vérifié en jeu, aucune erreur.
- Outil : `tools/diagnostics/shot_series.mjs` accepte des vues de dessus ({center, half}) et l'heure (HEURE=12.5).
- (Codex, 15 h 07 - 15 h 24, `tools/ain_diab_review/README.md`) finitions sur la même zone, à partir de ce qui précède :
  `tools/corniche_elargie/geometry.py` (raccord du trottoir à l'entrée Megarama : écart de 71 cm fermé, pointillés coupés
  exactement 3 m / 5 m et en phase d'un fichier à l'autre, lignes des voies droites aux débouchés de rues, bord intérieur
  replié dans le virage de Val d'Anfa (échantillons 1380-1405) lissé, murs d'épaisseur constante aux angles, couture de
  50 cm refermée), utilisé par build_route.py et build_mur.py ; 6 tests `tests/ain_diab_geometry_test.py`, contrôle
  `tools/ain_diab_review/validate.py`. Sauvegarde : `render-backups/ain_diab_review_20261108`. Codex n'avait pas pu
  lancer le jeu : vérifié en jeu par Claude (tests 6/6, aucune erreur) :
  `comparaisons/corniche_corrections_20261108/apres_codex_en_jeu.jpg`.

### 8 novembre (après-midi) — Corniche : lignes de voies refaites (« des courbes, des bosses »)
(captures 2026-11-08_15-32, 15-32_1, 15-33)
- Les séparateurs des 4 voies étaient placés en proportion de la largeur locale : chaque bosse de bordure ou de l'axe
  (débouchés de rues, devant la halle) et le virage de l'entrée Megarama les tordaient tous. `build_route.py` les trace
  maintenant comme des lignes continues (entrée + corniche), rééchantillonnées au mètre et lissées (gaussienne 12 m),
  pointillés 3 / 5 m le long de leur propre longueur, en phase avec la corniche.
- Carrefour de Val d'Anfa : plus de lignes de voies ni de lignes de rive peintes en travers du carrefour : elles
  s'arrêtent à l'échantillon 1376 (`MARK_END`), avant le carrefour.
- Tests de Codex 6/6, `tools/ain_diab_review/validate.py` sans défaut (aucun marquage hors chaussée), KTX2 refaits
  (`tools/ain_diab_review/update_compressed.py`), vérifié en jeu : `comparaisons/corniche_lignes_20261108/`.
  Avant : `render-backups/build_route.avant_lignes_lissees_20261108.py`.

## 2026-11-08 (soir) — Corniche : murs = traits rouges, lignes de bord = traits bleus
- 13 captures annotées par l'utilisateur (mes vues de dessus `comparaisons/corniche_vue_haut_20261108/`, copiées dans `tools/corniche_elargie/mur_user_20261108/`) recalées par SIFT à l'échelle 1 → `tools/corniche_elargie/traits_20261108.py` → `traits_20261108.json` (rouge, bleu, bleu ramené 0,3 m dans la chaussée, emprises des captures).
- Murs : `mur_rouge.py` → `mur_plan_rouge.json` (lu en priorité par `build_mur.py`). Dans les emprises des captures, tout ancien mur est retiré et remplacé par les traits rouges (rues latérales fermées comme dessinées). Hors des captures, rien ne change. Mur Opéra → Val d'Anfa : ouvert dans les emprises (`MUR_ROUGE=1` dans `opera_val_anfa/build.py`, 149 m), le reste est gardé.
- Lignes : `build_route.py` peint les lignes de bord le long des traits bleus et n'y dessine plus les anciennes. Les 4 tirets manquants de l'anneau du rond-point Val d'Anfa sont remis au même rythme que les autres.
- `validate.py` : la peinture peut aussi être sur les routes des tuiles. 0 peinture hors chaussée, 0 mur sur la chaussée.
- Commande : `traits_20261108.py` → `mur_rouge.py` → `build_route.py` → opera `ROUTE_PLAN=tools/corniche_elargie/route_plan.json SHIFT=7 HALL_SY=0.65 MUR_DROIT=1 MUR_ROUGE=1 blender -b --python tools/touche_claude/opera_val_anfa/build.py` → `build_mur.py` → `update_compressed.py` + `tools/ktx2_build.py` → `validate.py`.
- Sauvegardes : `assets/old/corniche_murs_rouges_20261108/`, `render-backups/build_route.avant_lignes_bleues_20261108.py`. Images : `comparaisons/corniche_murs_lignes_20261108/` (avant_apres_*.jpg, apres/).

## 2026-11-08 (nuit) — Entrées de club sur la corniche d'Aïn Diab (copies « Tahiti » posées dans Godot)
- Copies tahiti_beach2..5 de `main.tscn` : chacune a son modèle, `~/mygame/models8/club_corniche_<k>.glb` (`main.tscn` sauvegardé dans `~/mygame/originals/main.tscn.avant_clubs_corniche_20261108`). Le modèle est fait par `CLUB_K=<k> blender -b --python tools/build_tahiti_beach.py -- <out.glb>`, d'après `tools/clubs_corniche/plan.py` → `clubs.json` et les textures des noms dans `assets/clubs_corniche/club_<k>/`.
- Noms : Oasis Beach Club (AZUR / LE KIOSQUE), Bahia Beach (MARINA / BAR À JUS), Sunset Lounge (LA PERGOLA / COCO BAR), Atlantica Beach (OCÉANE / LE CABANON).
- Les garde-corps bois/inox du modèle sont retirés. La terrasse va jusqu'à 9 m au-dessus de la plage, bordée du garde-corps de la corniche (lames de pierre, tubes inox). Le garde-corps de la promenade est ouvert sur la largeur de chaque terrasse.
- Sous chaque terrasse, sur le sable : un bâtiment bas, vitré côté mer, en enduit de l'Opéra blanc (clubs 2 et 4) ou noir (clubs 3 et 5).
- Corniche (`build_corniche_ain_diab.py`, lit `clubs.json`) : la paillote de 70 m (sous le club 2) est retirée, celles de 180 et 290 m sont décalées à 172,9 et 283,9 m. Pas de canisses sous les terrasses. Commande : `FAR_SHIFT=7 VILLA_WALL=0 blender -b --python tools/build_corniche_ain_diab.py -- assets/corniche_ain_diab.glb`, puis `tools/ktx2_build.py` et `~/mygame/tools/sync.sh`.
- tahiti_beach6 (au coin, hors promenade) n'est pas touché.
- Sauvegardes : `assets/old/clubs_corniche_20261108/`, `render-backups/build_corniche_ain_diab.avant_clubs_20261108.py`, `render-backups/build_tahiti_beach.avant_clubs_20261108.py`. Images : `comparaisons/clubs_corniche_20261108/`.
- (suite) L'utilisateur ne voyait pas le bâtiment. Il continue maintenant derrière la terrasse, sur le sable, sur 7 m de profondeur, et monte à 3,6 m au-dessus de la promenade (environ 7 m depuis le sable) : il se voit depuis la rue. Côté terrasse : vitrage, et une porte derrière le pavillon. Côté mer : deux niveaux vitrés. Toit en béton derrière l'acrotère.
- Piste de la promenade (chemin sinueux et bandes) : texture `assets/models9/corniche/ocre.jpg` recolorée en béton beige rosé d'après l'image de l'utilisateur (`tools/corniche_piste_texture.py`, ancienne texture dans `assets/old/corniche_piste_20261108/`). Les deux corniches sont reconstruites (`FAR_SHIFT=7 VILLA_WALL=0`, la seconde avec `CORNICHE_CFG=tools/corniche_ain_diab_sud_cfg.json`), plus `merge_sea_drops`.

## 2026-11-08 (nuit) — Café de la corniche affiné + panneau de beach club
- Café posé par l'utilisateur dans Godot (`vespucci_beach_cafe_3d_v2`, u 562–600 de la corniche) :
  - `tools/vespucci_beach_cafe/build_v3.py` (d'après le `build.py` de Codex) → `assets/custom_buildings/cafe_corniche/`, copié sous le même nom dans `~/mygame/models8/vespucci_beach_cafe_3d_v2.glb` (original : `~/mygame/originals/vespucci_beach_cafe_3d_v2_codex_20261103.glb`) ;
  - enseigne en grosses lettres gris ardoise en relief, renommée « AÏN DIAB BEACH CAFÉ & SNACK » (le nom de la planche vient de GTA) ;
  - stores plus profonds et plus pentus, avec rouleau blanc et lambrequin ; poteaux inclinés avec bras ;
  - bande gris-vert au bout droit, menu bordeaux, socle descendu à −1,2 m (son arrière est au-dessus du sable).
- Panneau de beach club d'après l'image de l'utilisateur :
  - textures dessinées par `tools/enseigne_club/textures.py`, modèle par `tools/enseigne_club/build.py` → `assets/enseigne_club/enseigne_club.glb` et `~/mygame/models8/enseigne_club.glb` ;
  - 5 poteaux bleus en escalier, 6 drapeaux (Maroc, France, Royaume-Uni, Espagne, Allemagne, États-Unis), ovale « Riviera Space / BEACH CLUB » (nom inventé : celui de l'image est une vraie marque), tableau des activités.
  - Il prend la place du palmier repère `palm_tree_tall3`.
- Corniche : garde-corps ouvert le long du café et autour du panneau, pas de lampadaire ni de banc sous le café (`clubs.json` : `ouvertures`, `emprises`).
- (suite, Godot fermé) Dans `~/mygame/main.tscn`, le palmier repère `palm_tree_tall3` est remplacé par `enseigne_club` (même place ; sauvegarde `~/mygame/originals/main.tscn.avant_enseigne_club_20261108`). Import, puis sync.
- Lampadaire et bancs retirés devant le panneau (`emprises`).
- Nouvelle zone `assets/clubs_corniche/zone.json` (dans `replaceZoneFiles` de `src/main.js`) : sous le café, ni circulation, ni objets, ni arbres de la carte.
- Vérifié en jeu : `comparaisons/cafe_enseigne_corniche_20261108/`.

## 2026-11-08 (nuit) — KōSakura affiné
- `tools/touche_claude/kosakura/build.py` (pipeline V3 de Codex, `run.sh`) : corrections d'après les profils de la vue de face de la planche (parapet à y 46, sol à y 246 pour 8,50 m).
  - Les fenêtres hautes vont jusque sous la casquette (5,19 à 6,80 m ; le relevé de Codex les coupait à 6,36 m).
  - Les vitrines du rez vont de 1,36 à 3,32 m.
  - La casquette est une dalle épaisse (0,26 m), saillante de 0,8 m, dessous à 6,95 m, avec les spots dessous.
  - Le volume en bardage bois dépasse aussi au-dessus du toit blanc, en retrait, à partir de x = 5,1 m.
- Le modèle (`assets/models_touche_claude/kosakura/kosakura_v3.glb`) est copié sous le même nom dans `~/mygame/models8/` (ancien dans `~/mygame/originals/kosakura_v3_avant_affinage_20261108.glb` et `assets/old/kosakura_20261108/`). Il n'est pas placé dans la carte.
- Images : `comparaisons/kosakura_affinage_20261108/`.

## 2026-11-08 (nuit) — Îlot de l'Hôtel Azur (derrière et à gauche de Bab Atlas)
- D'après la planche de l'utilisateur (`~/Téléchargements/Planche architecturale de l'Hôtel Azur.png`), sans les vues de gauche et de droite, à sa demande.
- Scripts : `tools/azur_quartier/plan.py` (repère de l'îlot, emprise de Bab Atlas, bords du trottoir), puis `blender -b --python tools/azur_quartier/build.py`.
- Sortie : `assets/azur_quartier/azur_quartier.glb` (landmark `AZUR_QUARTIER` dans `src/main.js`), `zone.json` (les 3 bâtiments des tuiles retirés), `palmiers.props.json`.
- Contenu :
  - maison blanche d'angle à un niveau (porte en bois, fenêtres, applique) ;
  - ancien bâtiment en pierre patinée avec terrasse à balustrade, partie plus haute ;
  - volumes blancs bas le long de la rue latérale et un volume blanc haut ;
  - tour de l'Hôtel Azur (24,8 m, aile à 21,5 m, attique vitré, enseigne HOTEL AZUR ★★★★ sur cadre) ;
  - bloc beige, volume rouge derrière le mur (terrasse, garde-corps, parasol rouge sans marque), volume rouge derrière Bab Atlas ;
  - piliers sur le mur blanc de la corniche (le mur lui-même est inchangé) ;
  - trottoir en carrelage rose, bordure peinte rouge et blanc (aussi devant Bab Atlas), trois palmiers.
- Façade resserrée : environ 37 m sur la planche, 26 m disponibles jusqu'à la rue ; hauteurs gardées.
- Matériau des fenêtres nommé `az_fenetre_sombre`, car un nom contenant « vitre » déclenche le verre « ciel » de `landmarkLook.js`.
- Images : `comparaisons/azur_quartier_20261108/` (avant/, apres/, avant_apres.jpg, planche_finale.jpg).
- (suite) L'utilisateur trouvait la maison d'angle mal faite (« normalement il y a une clôture et une maison derrière »). L'angle est refait d'après la planche :
  - sur la rue, une clôture blanche à panneaux (joints horizontaux), la porte en bois dans son cadre avec seuil, une partie en pente, puis la clôture basse à piliers chapeautés, avec un retour sur la rue latérale ;
  - derrière, la maison : partie gauche plus haute (5,6 m, corniche saillante, applique), partie droite plus basse (4,3 m, trois fenêtres au-dessus de la clôture), toits plats gris.
  - Rendus Blender de contrôle : `comparaisons/azur_quartier_20261108/angle_face.png` et `angle_biais.png` (le jeu tournait, pas de capture en jeu).

## 2026-11-08 (nuit) — Villa d'angle, maison collée à l'Opéra, verdure sur le mur de la corniche
- Repères posés par l'utilisateur dans Godot : un palmier à l'angle corniche / rue latérale (−3685, 889), une borne au coin nord-ouest de l'Opéra (−3463, 853). Les deux sont retirés de `~/mygame/main.tscn` ; la borne était agrandie ×17,9 et faisait un pilier noir de 15 m. Sauvegarde : `~/mygame/originals/main.tscn.avant_villa_corniche_20261108`.
- Scripts : `tools/villa_corniche/plan.py` (repères, coupes du mur, zones), puis `blender -b --python tools/villa_corniche/build.py` → `assets/villa_corniche/villa.glb`, `maison_opera.glb`, `villa.props.json`, `zone.json` (landmarks `VILLA_CORNICHE` dans `src/main.js`).
- Villa, d'après la planche `~/Téléchargements/Villa moderne sans véhicules.png` :
  - mur d'enceinte BLANC (demande de l'utilisateur) sur un soubassement de pierre grise, piliers chapeautés, appliques, portail brun à deux battants ;
  - maison beige clair : corps principal, bloc plus haut à l'ouest, marquise, fenêtres à barreaux, climatisation ;
  - palmiers et ixoras.
- Maison collée à l'Opéra : le code de l'angle de l'îlot Azur (`tools/azur_quartier/build.py`) exécuté dans le repère de la borne (une seule source).
- Mur de la corniche :
  - `mur_rouge.py` retire les 65 m que les clôtures remplacent (`coupes` de `villa_corniche/plan.json`) ;
  - verdure des jardins par-dessus le mur (comme dans Godot, qui montre encore l'ancien mur des villas) : `tools/corniche_elargie/verdure_mur.py` (côté terrain = sans chaussée ni trottoir) → `verdure.json` → `build_mur.py`, 297 cartes de plantes (`assets/models9/mur_soutenement`) à 1,2 et 3 m derrière le mur.
- Chaîne du mur : `mur_rouge.py` → `verdure_mur.py` → `build_mur.py` → `update_compressed.py` → `validate.py` (validation OK).
- Images : `comparaisons/villa_opera_20261108/` (avant/, apres/, `planche_apres.jpg`).

## 2026-11-09 — Villa collée à KōSakura, jusqu'à l'angle de la rue
- L'utilisateur a posé KōSakura dans Godot (−4188, 1114), plus deux palmiers repères : contre KōSakura, et à l'angle de la rue latérale (57 m au sud). Les deux palmiers sont retirés de `main.tscn` (sauvegarde `~/mygame/originals/main.tscn.avant_villa_kosakura_20261109`), puis sync.
- `tools/villa_corniche/plan.py` (repère `kosakura` : façade sur le fond du trottoir de la corniche, côté nord contre la face sud de KōSakura, côté sud sur le mur de la rue latérale) et `build.py` → `assets/villa_corniche/villa_kosakura.glb` (dans `VILLA_CORNICHE` de `src/main.js`).
- Contenu :
  - l'angle de l'îlot Azur (clôture, porte, maison) contre KōSakura, plus une aile à trois fenêtres ;
  - la clôture basse à piliers jusqu'au mur de la rue latérale, avec un portail brun ;
  - la clôture du fond ;
  - palmiers et ixoras.
- Correction de la zone de `villa_corniche` : plus de `clearTrees`, qui retirait aussi nos palmiers placés (`tiles.js` filtre les extraProps « arbres » dans clearTreeZones). La villa d'angle de la corniche retrouve ses palmiers.
- Images : `comparaisons/villa_kosakura_20261109/`.

## 2026-11-09 — Godot mis à jour avec ce qu'il y a dans le jeu
- `~/mygame/tools/maj_depuis_jeu.py <defs.json>` (liste des monuments sondée dans le jeu, `game.city.options.landmarks`) :
  - les 45 monuments du jeu absents de Godot sont copiés dans `~/mygame/landmarks/jeu/`, déclarés dans `landmarks/landmarks.json` et posés sous Landmarks : corniche élargie (route, mur et verdure), îlot Azur, villas, mur et halle Opéra → Val d'Anfa, parking Megarama, café, corniche sud, dunes, corniche du mall, McDo, Anfa Place enterrée, Cascade, mosquée… `centre_buildings` (37 Mo, loin de la corniche) est laissé de côté ;
  - 9 copies périmées de `landmarks/` sont remplacées (dont `corniche_ain_diab`, qui affichait encore l'ancien mur des villas) ;
  - les déplacements que le jeu applique aux modèles de Godot sont reportés dans `main.tscn` (corniche élargie : Opéra, Eurolux ×2, Bab Atlas, Hôtel Azur, Calypso, Pershing ; Bellevue : commissariat, rotation de l'hôtel). Le jeu ne les applique qu'au placement d'origine, donc pas de double déplacement.
- Pour ne pas faire planter Godot : textures des nouveaux modèles limitées à 1024 px et compressées en mémoire vidéo (`.import`), import fait sans écran. Chargement de la scène : 2 227 → 2 348 Mo (+121 Mo).
- Synchro vérifiée : `edits.json` identique pour le jeu (aucun ajout, rien de recopié ; écarts d'arrondi de 4e-6 seulement).
- Sauvegardes : `~/mygame/originals/main.tscn.avant_maj_jeu_20261109`, `~/mygame/originals/landmarks.avant_maj_jeu_20261109.json`.
- Non reporté dans Godot : les bâtiments des tuiles retirés par les zones du jeu (îlot Azur, villas…), toujours visibles dans Godot.

## 2026-11-09 — Maison moderne blanche sur la plage, mur végétal sur les bornes
- Repères de l'utilisateur dans Godot : un palmier (bâtiment), 4 bornes (mur), et un buisson agrandi ×18 (supprimé à sa demande). Tous retirés de `main.tscn` (sauvegarde `~/mygame/originals/main.tscn.avant_batiment_blanc_20261109`), puis sync.
- `tools/maison_blanche/plan.json` + `build.py` → `assets/maison_blanche/maison.glb`, `mur_vegetal.glb`, `zone.json` (landmarks `MAISON_BLANCHE` dans `src/main.js`).
- La maison, d'après `~/Téléchargements/Planche architecturale d'une maison moderne blanche.png` (le « bâtiment abandonné » de l'utilisateur, l'image jointe étant arrivée en double ; à confirmer) :
  - posée sur le sable (3,34 m sous la promenade), façade vers le garde-corps ;
  - bloc gauche, tour inclinée de 14 m, bloc central à l'extrémité en pente, rotonde en béton beige à deux niveaux vitrés ;
  - fenêtres anthracite, fentes, auvents ;
  - terrasse dallée, son garde-corps (muret et lisses grises), agaves.
- Le mur : celui de la Cascade (enduit et chaperon du cimetière, 4,4 m, panneau végétal à l'extérieur), en boucle sur les 4 bornes (52 m).
- Corniche sud : paillotes écartées de la maison (`club_u` 155 → 145, 215 → 225 dans `tools/corniche_ain_diab_sud_cfg.json`), reconstruite, plus `merge_sea_drops`.
- En attente : le nouveau tracé du garde-corps (ligne rouge de la capture Godot) ; une vue de dessus à annoter est dans `comparaisons/batiment_abandonne_20261109/a_tracer_garde_corps.jpg`.
- (suite) Le garde-corps suit maintenant la ligne rouge de l'utilisateur. Elle a été tracée sur ma vue iso, recalée par SIFT et projetée sur le sol (`tools/maison_blanche/garde_corps_trait.json`), puis sa fin a été ramenée contre le mur ouest du commissariat, à sa demande.
  - Corniche sud : le nouveau réglage `prom_override` (largeur de la promenade, donc position du garde-corps, en fonction de u) de u 285 jusqu'au commissariat, et `beach_end` 330 → 361,5 pour que le garde-corps continue jusque-là. Lu par `W(u)` dans `build_corniche_ain_diab.py`.
  - L'enclos du mur végétal est collé au garde-corps : ses deux bornes côté mer sont poussées jusqu'à sa face (plan.json, 54 m de mur).

## 2026-11-09 — Hôtel Nassa affiné (V3)
- L'utilisateur trouvait le modèle de Codex « un peu nul ». Nouveau script `tools/hotel_nassa/build_v3.py`, dérivé du `build.py` de Codex, qui reste intact ; rendus par `render_v3.py`.
- Sortie : `assets/custom_buildings/hotel_nassa_v3/hotel_nassa_v3_3d_v2.glb` et `jardin.glb` (mêmes coordonnées).
- La façade du grand bloc est refaite comme la planche : bandeaux d'étage épais, fenêtres par paires enfoncées de 0,9 m, aileron en coin avec gargouille entre les deux, panneaux pleins en saillie (joints d'ombre) en quinconce d'un étage à l'autre, linteaux.
- La végétation dessinée par Codex (palmiers « fougères », araucarias, haies) est remplacée par les modèles du jeu en copies liées dans `jardin.glb` : pin de Norfolk, washingtonia, palmiers des Canaries, ixoras, haie basse (47 plantes, 5,7 Mo).
- Le bâtiment passe de 285 000 à 107 000 triangles, et de 18 Mo à beaucoup moins.
- Inchangé (travail de Codex) : ailes à bandeaux bleus, arche, mur de pierre, ferronneries, balustres, toitures.
- Pas encore placé dans la carte.
- Images : `comparaisons/hotel_nassa_20261109/reference_avant_apres.jpg`.
- (suite) Portails en fer forgé de la planche (à la place des grilles simples de Codex) : grands panneaux blancs entre gros piliers chapeautés de 2,7 m, cadre, barreaux, éventails rayonnants en haut et en bas, une rosace à quatre feuilles par module, frises de volutes en C. Balustrade sur muret plein entre les portails. Haie et ixoras reculés (ils traversaient le muret).
- L'Hôtel Nassa V3 remplace l'extension blanche de l'Hôtel Bellevue (à la demande de l'utilisateur), sur le même terrain, façade sur la rue, centré entre le Bellevue et le commissariat :
  - placement dans `assets/custom_buildings/hotel_nassa_v3/place.json` (repère du terrain de `tools/touche_claude/bellevue_extension`) ;
  - `src/main.js` : `BELLEVUE_EXT` charge le Nassa et son jardin ; `bellevue_extension/jardin.props.json` est retiré des objets ;
  - le Bellevue lui-même, sa rotation et le recul du commissariat restent inchangés (`bellevue_extension/zone.json`).
- Godot : le nœud de l'extension est remplacé par le Nassa et son jardin (`landmarks/jeu/hotel_nassa_v3*.glb`, déclarés dans `landmarks.json`), textures limitées à 1024 px et compressées, puis import et sync. `edits.json` est inchangé côté jeu. Sauvegardes : `~/mygame/originals/main.tscn.avant_nassa_20261109`, `~/mygame/originals/landmarks.avant_nassa_20261109.json`.
- Images : `comparaisons/hotel_nassa_20261109/planche_en_jeu.jpg` ; portails : `assets/custom_buildings/hotel_nassa_v3/v3_portails.png`.
- (suite) Retouches demandées par l'utilisateur sur l'ensemble Bellevue / Nassa / commissariat :
  - **Nassa élargi** pour toucher la clôture du Bellevue d'un côté et le commissariat de l'autre : `build_v3.py` avec `NASSA_EXT=37.5` (terrain de 97,5 m) et `NASSA_EXTB=30` (grand bloc de 69 m, même motif de façade, plus de baies ; clôtures, portails, palmiers et haie prolongés). `place.json` recalé (le terrain commence à u 34,4 du lot, au ras de la clôture du Bellevue).
  - **Commissariat** agrandi de 25 % (nœud Godot `commissariat_3d_v3`, origine gardée).
  - **Entrée du Bellevue à 45°**, vers la promenade : `tools/bellevue_entree/build.py` modifie `~/mygame/props/plants/hotel_bellevue_3d_v2.glb` (original : `~/mygame/originals/hotel_bellevue_3d_v2_avant_entree45_20261109.glb`). L'angle nord-est de la clôture (et sa haie) est coupé à 45° par un plan, le portail (piliers, panneaux) est posé sur le pan coupé, et l'ancienne ouverture de la clôture nord est fermée avec un morceau de la même clôture.
  - **Haie supprimée** (le « mur végétal ») devant les deux hôtels : nouveau réglage `sans_haie` [[355, 512]] dans `tools/corniche_ain_diab_sud_cfg.json`, lu par `build_corniche_ain_diab.py` (la bordure reste). Corniche sud reconstruite, plus `merge_sea_drops`.
  - Godot à jour (Nassa replacé dans `landmarks.json` et `main.tscn`), puis sync : `edits.json` sans changement de monument. Sauvegardes : `~/mygame/originals/main.tscn.avant_nassa_elargi_20261109`, `~/mygame/originals/landmarks.avant_nassa_elargi_20261109.json`.
  - Images : `comparaisons/hotel_nassa_20261109/planche_en_jeu_v2.jpg`, `bv_angle*.png`.

## 2026-11-09 — Café Les Vagues, bâtiment Tío Paco, mur végétal, vieux mur blanc (Eurolux)
Demande de l'utilisateur sur trois de mes vues de haut annotées (captures 02-34, 02-35, 02-29) : bleu = café, rose = bâtiment bas, jaune = mur végétal, vert = vieux mur blanc de 4 m collé à Eurolux.
- Traits : `tools/cafe_vagues/traits.py` (captures recalées par SIFT sur `comparaisons/vue_haut_kosakura_valdanfa_20261109/`) → `traits.json` ; `plan.py` → `plan.json` (emprises, tracés, coupes).
- Textures (`textures.py`) : prises sur les deux planches de l'utilisateur, agrandies x4 (Real-ESRGAN) : enseigne CAFE LES VAGUES (arabe), panneau UNION TOWN, carré bleu aux vagues, salle derrière les vitres, pierre, terre cuite ; pour Tío Paco, une baie à trois vitres, la porte roulante en bois, les dalles. Les enduits sont le crépi du jeu teinté aux couleurs des planches.
- **Café Les Vagues** (`assets/cafe_vagues/cafe.glb`), à la place de l'immeuble de 5 étages de la tuile, dans la forme bleue (angle nord-ouest arrondi). Un niveau, acrotère 4,6 m. Il a un bloc de pierre au coin sud, une façade vitrée à montants bleus et une terrasse en terre cuite de 3,2 m sous quatre stores bleus (poteaux et consoles cintrées). On y trouve 8 tables, 32 chaises et des potelets inox. En haut : l'enseigne, le panneau UNION TOWN et le carré bleu. À l'arrière : fenêtres, porte de service, climatiseurs.
- **Tío Paco** (`assets/cafe_vagues/tio_paco.glb`), d'après la planche « TIO PEPE ». Le nom (une marque réelle) est changé et le logo GTA n'est pas repris.
  - Il occupe la zone rose, entre la rue latérale et le grand immeuble, collé à celui-ci.
  - Murs de 4,8 m : enduit bleu pâle, soubassement beige, grand toit avec climatiseurs et garde-corps sur les côtés vus de la rue.
  - Bloc d'entrée gris foncé plus haut (5,7 m), avec les lettres rouges TÍO PACO, la porte roulante en bois et deux appliques.
  - Sept baies à trois vitres, chacune avec son applique, et des petites fenêtres au coin.
  - Grilles d'aération, plaque bleue, potelets.
- **Mur végétal** (`mur_vegetal.glb`, 145 m), celui de la Cascade : enduit et chaperon du cimetière, 4,4 m, panneau végétal côté rue. Il suit le trait jaune, du coin du café jusqu'à x −3999,9.
  - Il remplace le trait rouge du 2026-11-08 le long de l'immeuble en L, prolongé jusqu'au café.
  - Il remplace aussi le bout du mur Opéra → Val d'Anfa, en suivant son tracé réellement construit : `opera_val_anfa/build.py` écrit maintenant `runs_construits.json`.
- **Vieux mur blanc** (`mur_blanc.glb`, 53 m, 4 m) : enduit taché du cimetière et chaperon. Il part du coin sud-ouest d'Eurolux, au nu de sa façade, longe la rue, puis suit le mur du jardin jusqu'à la fin du trait vert.
- Coupes de l'ancien mur : `plan.json` `coupes` (rectangles le long des tronçons remplacés, plus l'emprise du café). Elles sont lues par `tools/corniche_elargie/mur_rouge.py` et par `opera_val_anfa/build.py` (`MUR_ROUGE=1`).
- `src/main.js` : `CAFE_VAGUES` (4 modèles en coordonnées du monde) et `assets/cafe_vagues/zone.json` (immeuble de la tuile retiré, rien de la carte sous le café ni sous Tío Paco).
- Chaîne : `traits.py` → `plan.py` → opera `ROUTE_PLAN=tools/corniche_elargie/route_plan.json SHIFT=7 HALL_SY=0.65 MUR_DROIT=1 MUR_ROUGE=1 blender -b --python tools/touche_claude/opera_val_anfa/build.py` → `mur_rouge.py` → `verdure_mur.py` → `build_mur.py` → `update_compressed.py` + `tools/ktx2_build.py` → `blender -b --python tools/cafe_vagues/build.py` (rendus : `render.py`).
- Godot : les 4 modèles sont ajoutés sous Landmarks (`landmarks/jeu/cafe_vagues__*.glb`, déclarés dans `landmarks.json`, textures 1024 px compressées) et les copies des murs refaits sont mises à jour.
  - `maj_depuis_jeu.py` accepte maintenant `SANS_DEPLACEMENTS=1` (ne rajoute pas les déplacements déjà reportés) et prend des ids libres.
  - Import, puis sync : `edits.json` identique.
  - Sauvegardes : `~/mygame/originals/main.tscn.avant_cafe_vagues_20261109`, `~/mygame/originals/landmarks.avant_cafe_vagues_20261109.json`.
- Images : `comparaisons/cafe_vagues_20261109/planche_avant_apres.jpg` (et `apres*_*.jpg`, `rendu_*.png`).
- (suite, retouches de l'utilisateur)
  - **Café collé au mur** : le mur végétal se prolonge jusque dans le coin de son bloc de pierre (`plan.py`, fin du trait jaune = coin du café). Le vide où se trouvait le banc est fermé.
  - **Tío Paco, l'angle vers la grande route refait comme la vue principale de la planche** (`build.py`) :
    - le petit côté sur la grande route a trois fenêtres groupées, deux appliques et le soubassement beige ;
    - le bloc d'entrée gris foncé est collé à l'angle et monte à 6,5 m, au-dessus du garde-corps, avec les lettres TÍO PACO plus grandes, la porte roulante et ses appliques ;
    - viennent ensuite les baies à trois vitres (3,6 × 1,45 m) avec une applique en spot au-dessus de chacune, sur toute la longue façade ;
    - le toit est plus sombre.
  - Godot : copies mises à jour, puis import et sync (`edits.json` identique).
  - Images : `comparaisons/cafe_vagues_20261109/v2_*.jpg`, `rendu_tio_coin.png`.

## 2026-11-09 — Passes graphiques de Codex (style GTA IV, sans toucher la lumière) — notées et vérifiées
Travail de Codex, décrit dans `à_faire_codex.txt` et dans `tools/graphics_budget|graphics_relief|graphics_deep/README.md`. Il ne l'avait pas noté ici.
- **Passe 1** : usure irrégulière des marquages, grain fin et réparations rares sur l'asphalte, grain sur les bordures. Les vitrages ordinaires ne sont plus forcés en métal. Couleurs et lumière inchangées.
- **Passe 2** : vrais encadrements et appuis de fenêtres en géométrie sur les façades générées (au plus 192 par tuile et 8 lots, en bas des façades, masqués au loin), petits biseaux sur les bandeaux, grilles d'évacuation à barreaux.
- **Passe 3** (`src/photoFacadeLayouts.js`, `photoFacadeRelief.js`, `facadeProjection.js`, `trafficFinish.js`, `vehicleFinish.js`, `bodyNormals.js`, `lodSelection.js` ; anciennes versions dans `render-backups/graphics_deep_20261109/src/`) :
  - 29 ouvertures en relief sur six photos de façades ;
  - les voitures lointaines gardent la finition de leurs pneus, plastiques et chromes ;
  - la BMW a un vernis, des vitres non métalliques, des pneus mats et des normales de carrosserie lissées ;
  - une marge de 10 % sur les seuils de détail évite les oscillations.
- **Ma vérification** dans le vrai jeu, que Codex n'avait pas pu lancer :
  - les tests de Codex passent (43 sur 43) et la page n'affiche aucune erreur ;
  - mes ajouts dans `main.js` (café Les Vagues) sont conservés ;
  - FPS comparés avec et sans ses 6 fichiers modifiés (`tools/diagnostics/fps_vues.mjs`, 4 vues) : pratiquement identiques, 60/53/46/56 contre 60/53/48/58 i/s, la différence reste dans le bruit du chargement. Les appels de dessin varient entre −35 et +23.
  - Résultats : `render-backups/codex_verif_20261109/` (`avant/`, `apres/`, `comparaison.jpg`).

## 2026-11-09 — Table de couleurs « image retouchée » (touche L)
L'utilisateur voulait un modèle qui fasse en 3D ce que fait le modèle de retouche d'image. Première étape retenue : les couleurs.
- `tools/lut_reference/fit_lut.py` calcule une table de couleurs 3D (33³) entre `jeu_mosquee.png` (capture du jeu au départ) et `ia_mosquee.png` (la même vue retouchée par IA), avec l'interface du jeu masquée.
  - Méthode retenue : un étalonnage contraint en Lab (courbe de clarté, saturation et légère dominante selon la clarté).
  - Deux méthodes écartées : la régression pixel à pixel ternissait l'image ; le transfert de distribution 3D complet donnait des ombres violettes.
  - Sortie : `assets/look/lut_mosquee.bin` (et `.json` de contrôle).
- `src/colorLut.js` : chargement de la table 3D et code GLSL `applyLut`. La table est appliquée tout à la fin des deux rendus (`UberPass` du rendu GTA IV, `GradeShader` du rendu classique), sans passe supplémentaire.
  - `graphics.setLut(table, dosage)` ; la table s'efface la nuit et à moitié par temps couvert.
  - `main.js` : chargée au démarrage, **L** l'active ou la coupe (réglage gardé dans `citydrive_lut`) ; aide mise à jour dans `index.html`.
- Vérifié en jeu (`tools/diagnostics/lut_avant_apres.mjs`) : aucune erreur, image plus claire (moyenne 0,36 → 0,42), plus chaude, ombres débouchées.
  - Piège : `precision highp sampler3D;` est obligatoire, sinon le shader échoue et l'écran est noir.
- Images : `comparaisons/lut_mosquee_20261109/` (`planche.jpg` hors jeu, `jeu_sans_avec.jpg` en jeu).
- (suite) L'utilisateur trouve le rendu pire avec la table : elle est désactivée par défaut (`citydrive_lut` doit valoir `'1'` pour l'activer, touche L). Les propositions de la soirée sont notées dans `A_FAIRE.txt` (« Propositions de Claude du 2026-11-09 »).

## 2026-11-09 — Le jeu et Godot sous git, sauvegardés sur GitHub (privé)
- Dépôts locaux : le jeu (`~/Documents/videtics/gitlab/game`, 12 Go de fichiers LFS) et Godot (`~/mygame`, 4,3 Go). Les modèles, images et scènes binaires sont en Git LFS (`.gitattributes`).
  - Exclus du jeu (`.gitignore`) : `node_modules`, `vendor`, `dist`, Blender, `tools/pylib`, les copies `.k.glb` (à regénérer par `tools/ktx2_build.py` après un clone), les journaux.
  - Exclu de Godot : le cache `.godot`.
- Auteur : Anass Sabri <anass.sabri.ia@gmail.com> (configuration locale des deux dépôts). Rien sur le GitLab de l'entreprise.
- En ligne, dépôts **privés** du compte GitHub `anasssabriia-ship-it` : `city-drive` (le jeu) et `city-drive-godot`.
  - Clé SSH à part : `~/.ssh/id_ed25519_github`, raccourci `github-perso` dans `~/.ssh/config`.
- Pièges :
  - GitHub refuse les fichiers de plus de 100 Mo hors LFS (`props/greenery.scn`, d'où `*.scn` / `*.res` / `*.mesh` en LFS) ;
  - le premier envoi a coupé la connexion SSH après le long envoi LFS : `GIT_SSH_COMMAND="ssh -o ServerAliveInterval=30"`.
- Usage : `git add -A && git commit -m "…" && git push` dans chacun des deux dossiers. Codex et Claude travaillant sur les mêmes fichiers, `git status` / `git diff` montrent maintenant qui a changé quoi.

## 2026-11-09 — Passe « qualité de la scène de départ » de Codex — vérifiée
Faite avant le premier commit git (`tools/scene_quality/README.md`) :
- marges des atlas du café Aria et de l'immeuble marocain : le noir ne déborde plus de loin ;
- palmiers du terre-plein remplacés par le palmier des Canaries texturé, sur trois niveaux de détail ;
- végétation non métallique ;
- herbe courte sur les terre-pleins ;
- détails de façade attribués autour du joueur (`src/nearbyFacadeDetails.js`) ;
- vitres de la voiture de secours non métalliques.

**Ma vérification**
- 58 tests sur 58 passent, et la page n'affiche aucune erreur.
- FPS aux 4 vues : 60 / 51 / 44 / 54 i/s, contre 60 / 53 / 46 / 56 avant sa passe. C'est légèrement plus bas, à la limite du bruit de mesure : à surveiller.
- Au départ, la différence visible est faible : herbe du terre-plein, palmiers (`render-backups/codex_verif_20261109/scene_quality_depart.jpg`).

**Problème trouvé et corrigé** : la synchronisation Godot → jeu recopie `angle_cafe_light.glb` et `marocain_light.glb` dans `assets/godot/`, ce qui aurait effacé ses marges.
- `~/mygame/tools/sync.sh` rejoue maintenant `tools/scene_quality/pad_atlases.py --apply` et `refresh_compressed.py` après la copie.
- Vérifié : le résultat est identique, octet pour octet, à ses fichiers.
- Si ces deux modèles changent dans Godot, il faut supprimer leur sauvegarde dans `render-backups/scene_quality_20261109/assets/godot/` : sinon l'ancienne version reviendrait.

## 2026-11-09 — Coffee shop devant l'Opéra affiné, creux de la rangée comblés, versions de loin à jour
- **Coffee shop** (`tools/cafe_corniche`, demande de l'utilisateur : l'écriture « coffee shop », les fenêtres, les escaliers) :
  - `enseignes_v3.py` redessine nettement toutes les inscriptions : panneau vertical COFFEESHOP / CAFÉ & ROASTERY, médaillon vert à la tasse, « Specialty Coffee / Pastries » en cursive ; caisson de la terrasse ; médaillon gravé blanc des vitrines ; toile des stores. Avant, les découpes de la planche faisaient environ 85 × 145 px et étaient illisibles.
  - Vitrines : d'un seul tenant, comme sur la planche. Elles montrent la 3e baie de la planche agrandie x4 (reflets de palmiers, suspension allumée, banquette), une baie sur deux en miroir, avec le médaillon net par-dessus et un appui noir. L'ancien verre du jeu, qui les rendait bleues et vides, est retiré.
  - Escalier : six marches de pierre beige de 15 cm, avec un nez de marche plus clair et une joue en stuc.
  - Construction : `build.py` (v3), puis `assets/cafe_corniche/cafe.glb`.
- **Creux entre les bâtiments** (`comblement.py`, puis `assets/cafe_corniche/comblement.glb`, landmark `CAFE_COMBLEMENT`) :
  - les bâtiments de la rangée « Restaurant le » sont en escalier par rapport à la rue ;
  - entre deux voisins, le creux est calculé entre leurs deux faces qui se regardent, dans une bande parallèle à la rue, en laissant libres les marches, les rampes, l'affiche et la porte ;
  - il est rempli d'un volume à la texture de la rangée : brique ocre de 4,3 m entre le café et la tour, enduit blanc de 4,2 m entre la tour et le cube, et entre le cube et le grand bâtiment (26 m²) ;
  - le bout d'escalier égaré dans ce dernier creux est recouvert.
- **Versions de loin des bâtiments** (`assets/building_lods`, au-delà de 180 m) : 7 sur 64 étaient calculées sur d'anciens modèles. De loin, elles montraient la rangée avant son recollage, la corniche d'Aïn Diab avec sa haie et le Bellevue sans l'entrée à 45°.
  - Elles sont refaites avec `tools/build_building_lods.py` ; les anciennes sont dans `render-backups/building_lods_perimes_20261109/`.
  - Nouvel outil : `python3 tools/lods_perimes.py [--refaire]`, à lancer après la reconstruction d'un modèle qui a une version de loin.
- Godot : `comblement.glb` ajouté, copie du café mise à jour, import et sync ; `edits.json` identique.
- Reste à faire : une voiture noire est garée **sur le toit** de la tour en briques (voiture garée de la ville posée sur le toit) ; non corrigé.
- Images : `comparaisons/cafe_opera_20261109/` (`rendu/cafe_hero.png`, `apres_*.jpg`, `comblement_plan.png`).

## 2026-11-09 — Retouches de la corniche Mégarama → Val d'Anfa (captures annotées de l'utilisateur)
Réponses de l'utilisateur : la corniche seulement (trottoirs et promenade), Washingtonia très hauts.
- **Mur d'Eurolux** : 4 → 7 m (`tools/cafe_vagues/build.py`).
- **Mur du parking** : les panneaux bleus prennent l'enduit blanc cassé de la halle de Mégarama, extrait dans `assets/parking_megarama/enduit_megarama.jpg` (`build_parking.py`).
- **Petites villas et maison d'angle Azur**, d'un blanc un peu usé : `assets/villa_corniche/enduit_blanc_use.jpg` et `enduit_beige_use.jpg` (enduit d'origine grisé, faibles traces du vieux mur). Villas : `villa_corniche/build.py` ; maison d'angle : `'blanc_use'` dans la section de l'angle d'`azur_quartier/build.py`.
- **Kosakura** : tourné de 10,75° (façade parallèle à la rue) et reculé de 4,95 m au nu de la villa voisine. Le nœud Godot `kosakura_v3` a été modifié dans `main.tscn` (sauvegarde : `~/mygame/originals/main.tscn.avant_kosakura_recul_20261109`), puis la sync a mis à jour `edits.json`.
- **Hôtel Nassa** (`build_v3.py`) :
  - grand bloc plus profond (`NASSA_BACK=22`, 18 m de côté) avec 5 fenêtres par étage sur les côtés ; cage d'escalier repoussée ;
  - clôture prolongée en retour au bout du terrain, jusqu'à la façade du commissariat (`NASSA_YCOMM=5.4`, 13 m de retrait).
- **Terrasse du McDo prolongée** sur la pelouse à l'ouest : `tools/mcdo_terrasse2.py`, puis `assets/aindiab_mcdo/terrasse2.glb` (même dallage, tables-bancs et parasols, 5 tables). Les travées de 13 m de `build_mcdo_terrace.py` ne tenaient pas sur cette pelouse ; ce script a gardé une option `mur_proche`.
- **Rue au pied de l'Opéra devenue trottoir** (`tools/opera_rue_trottoir.py`, puis `assets/opera_rue_trottoir/`) :
  - dalle de trottoir sur l'ancienne chaussée, entre les deux murs ;
  - circulation fermée ; l'entrée est refermée dans la corniche (`build_route.py`, points 145-169 : trottoir et ligne de rive continus) ;
  - la peinture de la carte y est retirée (nouvelle option de zone `cutMarkings`, dans `src/main.js` et `src/city.js`).
- **Lignes de rive** (`build_route.py`, cercles rouges) : le long d'une bordure (< 2 m), les traits bleus sont calés à 0,35 m de celle-ci, comme les anciennes lignes, puis lissés sur 2 m. Ça corrige les décrochés du Mégarama et du club de plage.
- **Sol de la tuile au-dessus de la plage**, entre le garde-corps et la maison blanche : découpé (`assets/maison_blanche/coupe_terrain.json`).
- **Gazons** de la corniche, du McDo et du parking : même texture et même relief que les pelouses des rond-points (règle `GAZON` dans `src/main.js`).
- **Arbres et palmiers** (`tools/corniche_palmiers.py`) :
  - dans le couloir de la corniche, les arbres générés par la ville sont retirés (nouvelle option de zone `noStreetTrees`, `assets/corniche_elargie/arbres_zone.json`) ;
  - 98 palmiers posés à la main deviennent des Washingtonia (`palm_la_tall`, 25 m ; un sur trois `palm_la`, 19 m) ;
  - une rangée de 71 Washingtonia est plantée sur le trottoir côté ville (`washingtonia.props.json`) ;
  - les ficus derrière le mur, dans les terrains, restent ; originaux dans `render-backups/corniche_palmiers_20261109/`.
- **Drapeaux qui flottent** (`src/flagWave.js`, appelé au chargement des monuments) : clubs de plage, rond-point de Mégarama, commissariat, enseigne du club ; 29 en jeu. L'onde est calculée dans le shader, nulle au mât ; le drapeau en 4 sommets est redécoupé en grille. Ceux des hôtels restent immobiles.
- Godot : copies mises à jour, `terrasse2.glb` et `trottoir.glb` ajoutés, import et sync (seul `kosakura_v3` a changé dans `edits.json`).
- Images : `comparaisons/refine_cote_20261109/` (`apres_planche_1..4.jpg`).
- (suite) **Mur entre la halle de Mégarama et le jardin de palmiers** (trait jaune de la capture 11-05, l'utilisateur : « il y avait un mur à cet endroit et tu l'as supprimé ») : c'est le début du mur Opéra → Val d'Anfa (run 1, environ 31 m depuis le coin de la halle). Le 2026-11-08, `MUR_ROUGE=1` l'avait ouvert, comme tout mur hors des traits rouges dans les emprises annotées. Il est rétabli par la nouvelle liste des morceaux à garder, `tools/touche_claude/opera_val_anfa/garder.json`, lue par `build.py`. Image : `comparaisons/refine_cote_20261109/y_01_mur_halle_haut.jpg`.

## 2026-11-09 — Petit taxi rouge (Dacia Logan)

- L'utilisateur a demandé de reconstruire le taxi d'un modèle IA (zip). Ce travail a été arrêté à sa demande, puis remplacé par : « transforme juste ça en taxi (peins-le en rouge avec le porte-bagage) », à partir de `dacia_logan.glb` (Sketchfab « Dacia Logan », romanian_guy_0069, CC BY 4.0), copié dans `assets/taxi_marocain/source/logan.glb`.
- `tools/taxi_marocain/logan_textures.py` retire les marques des textures. Les monogrammes chromés (DACIA, LOGAN, RENAULT) sont effacés, et les plaques « LOGAN » et roumaine sont remplacées par une plaque marocaine inventée. Les textures nettes (enseigne PETIT TAXI / TAXI, plaque) viennent de `tools/taxi_marocain/prep.py`.
- `blender -b --python tools/taxi_marocain/logan_taxi.py` produit `assets/traffic/petit_taxi.glb` :
  - carrosserie rouge taxi ;
  - écusson de la calandre et du coffre retiré ;
  - galerie (2 barres, 4 pieds posés sur le toit) et enseigne sur la barre avant, lisible devant et derrière ;
  - échelle réelle (4,29 m) ;
  - roues séparées et nommées `WheelFL/FR/RL/RR`, car sinon le jeu prenait le toit et le capot pour des roues (rayon 0,59 m) ;
  - vitres placées en premier dans le fichier, car au-delà de 45 m (`farModel`) toutes les pièces transparentes prennent le matériau de la première, et c'était le monogramme presque invisible : les vitres disparaissaient.
- Ajouté à la circulation (`src/main.js`, famille `{ urls: [petit_taxi.glb], keepColors: true }`, environ 1 voiture sur 8).
- Images : `comparaisons/taxi_logan_20261109/jeu_planche.jpg`.
- (suite) **Plus de taxis** (l'utilisateur : « intègre-le dans le jeu », réponse : plus de taxis) : chaque famille de voitures a maintenant un poids de tirage (`weight`, 1 par défaut, `Traffic.pickFamily` dans `src/traffic.js`). Le petit taxi a 3,5 sur 9,5, soit environ 37 % de la circulation (en jeu : 18 voitures sur 49). Image : `comparaisons/taxi_logan_20261109/circulation.jpg`.

## 2026-11-09 — Grand taxi blanc à damiers turquoise (Dacia Lodgy)

- L'utilisateur : « reconstruis ce taxi blanc avec les mêmes matériaux que tu as utilisés avant ». Le modèle IA du zip (2 M de triangles, une seule texture) est dans `assets/taxi_blanc/source/lodgy_ia.glb`, la photo de référence dans `reference.png`.
- `tools/taxi_blanc/decime.py` soude le modèle, l'allège à 45 000 triangles et le met à l'échelle réelle (4,50 m). `tools/taxi_blanc/vues.py` produit les vues de mesure, `tools/taxi_blanc/prep.py` les dessins nets (dôme « تاكسي / TAXI », emblème aux lauriers, plaque inventée).
- `blender -b --python tools/taxi_blanc/build.py` produit `assets/traffic/grand_taxi.glb` :
  - vrais matériaux par face, comme le taxi rouge : peinture blanche brillante (`taxi_peinture_body`), vitres, plastique noir, feux, pneus, jantes ;
  - roues nommées `WheelFL..RR` ;
  - texture repeinte d'après la position 3D de chaque pixel : bande à damiers turquoise nette (2 rangées de 6 cm), emblème des portières avant, plaques avant et arrière, logo de la calandre masqué ;
  - dôme du toit refait.
- Pièges rencontrés : le matériau d'origine occupait le premier emplacement et décalait tous les autres. Et sans « body » dans le nom de la peinture, le jeu prenait le plastique pour la peinture et le taxi devenait gris au loin.
- Dans la circulation (`src/main.js`) : poids 2. Avec le petit taxi (3,5), environ la moitié des voitures sont des taxis.
- Images : `comparaisons/taxi_blanc_20261109/` (`jeu_planche.jpg`, `loin_pres.jpg`).
- (suite) **Vitres transparentes** (l'utilisateur : « les vitres du taxi doivent être transparentes comme celles du taxi rouge ») :
  - les vitres sont repérées par leur place : vitres latérales au-dessus de la ceinture de caisse, pare-brise, lunette arrière. Les montants noirs restent opaques ;
  - leur matériau `taxi_vitres` est noir, alpha 0,46 et lisse, comme `Windowmask1Mtl` de la Logan ;
  - le modèle IA était une coque vide (habitacle peint sur le verre). On y installe donc l'intérieur du petit taxi (sièges, tableau de bord, contre-portes), avancé de 0,25 m et monté de 0,10 m, avec sa banquette recopiée en 3e rangée ;
  - garnitures sombres ajoutées : plancher, ciel de toit sous la partie couverte, contre-portes, fond de coffre ;
  - 1 383 faces parasites de l'IA dans la cabine sont supprimées.
  - Images : `comparaisons/taxi_blanc_20261109/vitres_planche.jpg`.

## 2026-11-09 — McDo d'Aïn Diab, troisième version (capture annotée de l'utilisateur)
- Capture annotée : `tools/mcdo_aindiab_v3/annotations.png`. Les traits sont ramenés au sol en coordonnées du jeu par `tools/mcdo_aindiab_v3/traits.py`, depuis la caméra de la vue de dessus. Le plan est fait par `plan_v3.py` → `plan_v3.json`.
- **Jaune, lignes de route :** le long du McDo, d'anciens traits de ligne de rive tracés à main levée (traits bleus du 8 novembre) tremblaient. `tools/corniche_elargie/build_route.py` les écarte maintenant dans la boîte du McDo, et la ligne de rive régulière du plan revient. `route_2.glb` a été reconstruit, puis le nez de trottoir arrondi de Codex (-4102 ; 988) y a été réappliqué (`tools/mcdo_aindiab_v3/nez_trottoir.py`, copie de son `sidewalk.py`).
- **Vert, mur végétal :** la bande sombre entre l'ancienne haie et la promenade rejoint la pelouse. La haie haute fait tout le tour du nouveau contour, 0,7 m en dedans (172 pièces).
- **Rouge :** la terrasse aux parasols entre la haie et la promenade (`terrasse2.glb`) est retirée de `src/main.js`.
- **Mauve :**
  - à droite, la terrasse du McDo d'Anfa Place est refaite sur le contour mauve (`tools/build_mcdo_terrace.py`, option `mur_proche`) : 2 travées, 18 tables-bancs. La pelouse a maintenant un trou sous la terrasse, ce qui supprime le combat de profondeur entre le damier et le gazon (de loin, le damier disparaissait) ;
  - à gauche, une terrasse au même damier, avec deux pergolas en arc et leurs bancs (celles de la première version).
- **Bleu, commissariat :** déplacé de (-7,84 ; +5,47) m dans le rectangle bleu (`assets/aindiab_mcdo/moves.json`, lu par `src/main.js` avec les autres déplacements). Les tables de café qui s'y trouvaient sont retirées. Son ancienne place et le bout de pelouse à l'est deviennent du trottoir dallé.
- **Bleu ciel et rose :** le chemin de béton qui montait du commissariat à la promenade est recouvert des dalles de la promenade et fermé à la circulation. Le long du trait rose, un trottoir continu avec sa bordure et des boules en inox.
- Script du site : `tools/mcdo_aindiab_v3/build_site.py`. Il remplace les sorties de `tools/build_aindiab_mcdo.py` (`site.glb`, `zone.json`, `haie.props.json`, `terrasse_site.json`). Copies KTX2 refaites. Sauvegardes dans `render-backups/mcdo_aindiab_v3_20261109/`.
- Images : `comparaisons/mcdo_aindiab_v3_20261109/` (`avant/`, `apres/`).
- (la piste couleur saumon : prolongée dans la suite ci-dessous)
- (suite, 2026-11-09, deuxième capture annotée `tools/mcdo_aindiab_v3/annotations2.png` → `traits2.json`) :
  - **rouge :** la bande à l'est du commissariat redevient de la chaussée, pour que la route continue (`assets/aindiab_mcdo/raccord.glb`, retexturée comme les routes des tuiles) ;
  - **jaune :** 9 boules en inox au bord de cette route, côté promenade (celles du trait rose sont retirées) ;
  - **bleu :** la promenade sud (`corniche_ain_diab_sud.glb`, qui s'arrêtait à x = -4095,5) est prolongée jusqu'à celle de `corniche_ain_diab.glb`, avec les mêmes matériaux : dalle béton, vague ocre continuée (creux et période mesurés), une jardinière et deux palmiers dans l'alignement ;
  - **terrasse de gauche :** les pergolas sont remplacées par 16 tables-bancs du McDo sous parasols carrés (`tools/mcdo_aindiab_v3/terrasse_gauche.py` → `terrasse_gauche.glb`) ;
  - **commissariat :** son dos est collé au mur végétal (la zone est coupée au ras de son mur, la haie y est à 0,5 m du bord).
  - Images : `comparaisons/mcdo_aindiab_v3_20261109/apres/v2_*`.
- (suite, 2026-11-09, troisième capture `tools/mcdo_aindiab_v3/annotations3.png`, cercle jaune : « pas fluide, pas de bonne transition, l'entrée de la petite route n'a pas la même épaisseur que le reste ») :
  - la bande de route le long de la haie, le raccord et le débouché trop large de la carte sont remplacés par une seule route de 5 m, en courbe douce (Chaikin), de la haie jusqu'à la rue en diagonale, avec des angles arrondis de 3 m (`raccord.glb`) ;
  - les restes de la route de la carte autour deviennent du trottoir avec sa bordure ;
  - 16 boules en inox le long du bord extérieur de la route.
  - Images : `comparaisons/mcdo_aindiab_v3_20261109/apres/v3_*`.
- (suite, 2026-11-09, quatrième capture `tools/mcdo_aindiab_v3/annotations4.png`, « presque parfait ») :
  - **jaune, long trait :** les pointes de pavés sombres à droite de la route venaient des trottoirs des tuiles (à 0,20 m), qui perçaient la promenade de `corniche_ain_diab.glb` (à 0,16 m). Le sol des tuiles est découpé sous cette promenade et à droite du trait. Un peu de béton clair comble le reste, et mon trottoir s'arrête au trait ;
  - **jaune, trait court :** les petits pavés de trottoir de la deuxième version (« bouches ») qui restaient dans l'entrée de la route, et y faisaient une grille sombre, sont retirés ;
  - **rouge :** la vague ocre est raccordée à la piste de `corniche_ain_diab.glb` par une courbe de Bézier de même largeur, jusqu'à son bout ouest mesuré.
  - Images : `comparaisons/mcdo_aindiab_v3_20261109/apres/v6_1_dessus_coin.jpg`.

## 2026-11-09 — Les deux Mercedes de Codex dans le jeu, la S600 voiture du joueur
- Les deux GLB allégés par Codex (`tools/mercedes_3mb`, moins de 3 Mo) sont mis dans le jeu par `tools/mercedes_jeu/` :
  - `sans_logos.py` retire les primitives des badges, plaques de nom et logos directement dans le JSON du GLB (images et attributs inchangés) → `assets/cars/mercedes_s600.glb` et `mercedes_a45.glb` ;
  - `a45_jeu.py` remet l'A45 à l'échelle réelle (elle était au 1/100, 4,445 m), regroupe par coin pneu + jante + disque en WheelFL/FR/RL/RR, nomme les étriers CaliperXX, et retire les marques en relief (étoile de calandre, plaquette AMG, étoile du hayon, lettrages AMG et A45 S : 1 027 faces d'îlots du chrome). Sans cela, le jeu la retournait sur le toit.
- **Voiture du joueur :** la Classe S W140 (« S600 », 5,11 m). La BMW M8 reste en secours si elle ne se charge pas (`src/main.js`).
- **Circulation :** les deux Mercedes y sont ajoutées, poids 1 chacune.
- **`src/carGltf.js` :** les attributs quantifiés (KHR_mesh_quantization, entiers 16 bits normalisés) sont d'abord reconvertis en flottants. Sinon, les transformations écrasaient toutes les positions entre -1 et 1, et la voiture faisait 2 m sur 2 m.
- **Licences :**
  - Classe S : « Mercedes S-Class » de dmas, Sketchfab, CC BY 4.0 ;
  - A45 : « 2023 Mercedes-Benz A45 S AMG 4Matic » de Ddiaz Design, Sketchfab, CC BY-NC-SA 4.0 (pas d'usage commercial).
- **Contrôle en jeu :** dimensions et roues des deux voitures correctes. La S600 accélère de 0 à 100 km/h en environ 6,5 s, et l'entrée animée de Codex ouvre bien sa porte.
- Images : `comparaisons/mercedes_20261109/`.

## 2026-11-09 — Cinq voitures de l'utilisateur dans la circulation
- Tesla Model S, Ferrari FF, Lamborghini Gallardo (amogusstrikesback2, Sketchfab, « CC BY 4.0 »), Honda Civic Si et Ford Fusion (ActsOfDoge, Sketchfab, licence « Standard »).
  - **Provenance :** les trois premières sont extraites du jeu Asphalt 8 (Gameloft : leurs plaques le montraient), et leur licence n'est probablement pas valable. Les deux autres sont sous licence de boutique. Elles sont intégrées à la demande explicite de l'utilisateur (projet privé), après avertissement.
- `tools/voitures_jeu/prepare.py` → `assets/cars/<nom>.glb` :
  - logos en relief retirés (îlots de géométrie entièrement dans une boîte de logo, avant, arrière, ailes, centre des roues nommées) ;
  - logos peints repeints, texel par texel, de la couleur voisine, d'après leur position 3D ;
  - plaques « ASPHALT 8 AIRBORNE » remplacées par la plaque marocaine inventée ;
  - couleurs de sommet retirées (le jeu les multipliait avec la texture : la Honda et la Ford étaient noires).
  - Piège : les plans de halos des feux dépassent loin devant la voiture. Les bouts de la voiture sont mesurés sans eux.
- Dans la circulation : `src/main.js`, poids 1 chacune. En jeu : 4 roues, longueurs de 4,36 à 5,08 m.
- Images : `comparaisons/voitures_20261109/`.

## 2026-11-09/10 — Blocages : les corrections de l'étude de Codex (`etude_blocages_codex.md`)
Mesure avant/après : `tools/diagnose_driving.mjs`, zones Mégarama/Aïn Diab et hôtels de Val d'Anfa, premier passage puis retour (`render-backups/diagnostic_zones_20261101/{avant,apres,apres2}_20261109/`). L'outil attend maintenant la fin de l'entrée animée en voiture (`tools/diagnostics/drivingPage.mjs`).

| Passage | Avant | Après |
|---|---|---|
| Mégarama, premier | 39 i/s, pire 750 ms, 6 images > 100 ms | 50 i/s, pire 150 ms, 1 image > 100 ms |
| Val d'Anfa, premier (après téléportation, chargement en cours) | 38 i/s, 6 images > 100 ms | 47 i/s, 3 images > 100 ms |
| Retours | 35-37 i/s | 50 i/s, rien au-delà de 50 ms |
| Temps de rendu par image | 21-25 ms | 16-17 ms |

- **P0, vitres :** le verre réfractant (KHR_materials_transmission) de la Civic, de la Fusion et de l'A45 devient un verre transparent simple (`src/carGltf.js`). Sinon, une seule de ces voitures visible faisait redessiner toute la ville une deuxième fois.
- **P0, textures fermées :** la taille des images est mémorisée avant leur fermeture (`rememberTextureSize` / `textureSize`, `src/sceneResources.js`). Le cache compte donc encore la copie sur la carte graphique, et les décisions « couleur plate ≤ 32 px » (trafic, police, missions, préchauffage) ne prennent plus un atlas de 512 px pour une couleur.
- **P1, trafic lointain :** vraie simplification par regroupement de sommets, avec un budget par partie, sans fusionner à travers les coutures d'atlas (`clusterSimplify`, `src/traffic.js`). Exemples : S600 de 95 788 à 23 259 triangles, A45 de 83 080 à 27 848. Triangles dessinés par image à Mégarama : environ 7,4 M → 5,4 M.
- **P1, libération des ressources :** une voiture de trafic retirée pour de bon libère sa peinture (`discardCar`). Le transfert vers une voiture conduite et l'entrée annulée de Codex ne libèrent rien. Une voiture conduite supprimée libère ses copies de carrosserie cabossée.
- **P1, préchauffage :** un vrai dessin hors écran du groupe de préchauffage du trafic, dans la scène et avec ses ombres, envoie les géométries à la carte graphique pendant le chargement.
- **Cause principale trouvée (trace Chrome) :** les gros blocages restants étaient des attentes `GetProgramiv`, c'est-à-dire des shaders compilés au premier dessin. Les phares (2 projecteurs) et le flash des effets (1 lumière ponctuelle) étaient créés après tout le préchauffage. Le nombre de lumières faisant partie de la clé de chaque shader éclairé, tout ce qui était préchauffé se recompilait en jeu. Ces 3 lumières sont maintenant créées juste après la scène (`src/main.js`, `src/effects.js`). Résultat : 161 programmes préparés au lieu de 262, et 2 compilés en conduite au lieu de 12.
- **P2, textures :** le jardin de Nassa et les clubs de la corniche 2 à 5 ont maintenant leur copie KTX2 (`tools/ktx2_list.json`).
- **P2, gros ensembles :** `zerktouni_buildings`, `cafes` et `centre_buildings` (de 2 à 3,4 km) sont découpés en cases de 700 m (`tools/decoupe_ensembles.py`, au niveau du JSON du GLB, données recopiées octet pour octet ; versions de loin découpées de même). Avant, leur version de loin ne prenait le relais qu'à environ 2 km, donc presque jamais. Vue avant/après identique (`comparaisons/blocages_20261109/centre_avant_apres.jpg`).
- **P2, versions de loin périmées :** les 10 sont refaites (`tools/lods_perimes.py --refaire`). Celles des 9 bâtiments de Codex restent avec son travail non commité.
- **P3, mini-carte :** dessinée une image sur deux, depuis un extrait de la carte autour du joueur découpé hors du fil principal (`src/minimap.js`). Coût : 0,30 → 0,12 ms par image.
- **Reste à surveiller :** le tas JavaScript fait environ 3 Go, dont seulement 0,3 Go d'objets ; le reste, ce sont des tampons de géométrie. Le ramasse-miettes fait au plus 56 ms dans la trace : ce n'est pas la cause des gels.

## 2026-11-10 — Blocages, deuxième passe (tour des 8 zones de `tools/diagnose_driving.mjs`)
Causes trouvées par profil CPU et trace, et corrigées :
- **Herbe (`src/grass.js`) :** le recalcul (tous les 2 m) parcourait toutes les touffes des tuiles proches (jusqu'à 150 000 par tuile) et interrogeait la hauteur des terre-pleins pour chacune, soit jusqu'à 0,58 s d'un coup. Désormais :
  - une grille de 24 m par tuile ;
  - la réponse « sous un terre-plein » est mémorisée pour chaque touffe ;
  - même ordre de placement qu'avant.
- **Mini-carte (`src/minimap.js`) :** l'extrait découpé en cours de partie (`createImageBitmap`) bloquait en fait le fil principal environ 130 ms. La carte est maintenant découpée en 8 × 8 morceaux au chargement, et seuls les 2 à 4 visibles sont dessinés.
- **Géométries (`src/main.js`, `CITY.precompile`) :** elles sont envoyées à la carte graphique après les fusions, par petits lots (4 ms par image). Avant, le premier dessin d'un bâtiment coûtait 70 à 130 ms de `bufferData`. Une première version les envoyait avant les fusions, donc pour rien, et doublait le nombre de géométries : corrigé.
- **Shaders encore compilés en conduite**, tous préparés maintenant :
  - les parties cachées pendant la précompilation (niveaux de loin des plantes et bâtiments, réserve des trams, bâtiments détaillés à 0 exemplaire), rendues visibles le temps de l'appel synchrone ;
  - les modèles des détails de façade en version instanciée (`facadeWarmMeshes`, `src/nearbyFacadeDetails.js`) ;
  - le mobilier renversé en version non instanciée (`smashables`) ;
  - la couleur par exemplaire de la foule, créée dès le départ (`src/crowd.js`) ;
  - les ombres des matériaux à découpe alpha (deux petits plans pendant le tour d'horizon de `warmViews`).
- **Outil de mesure :** il essaie plusieurs places autour de la voiture si l'entrée animée est refusée (`tools/diagnostics/drivingPage.mjs`).

Résultats :
- **Sessions courtes :** Twin Center, pire image 33 ms (550 ms avant) ; mosquée 50 ms (183 ms avant).
- **Long tour de 8 zones :** tous les retours restent au plus à 100 ms. Les premiers passages juste après une téléportation de plusieurs kilomètres restent lourds (Twin Center environ 400 ms, Mégarama environ 900 ms), car tout se charge d'un coup.
- **Mémoire de la machine :** pendant ces essais, le swap de 8 Go était plein et un processus Python occupait 2,2 Go. earlyoom a arrêté le jeu (4 Go) à la 8e zone.

## 2026-11-10 — Mémoire du jeu : de 3 Go à 1,5-2 Go, et découpage du sol plus rapide
- **Mesure :** comptage des tampons de géométrie par propriétaire, avec ramassage forcé. Les objets JavaScript ne pèsent que 0,35 Go ; le reste, ce sont des tampons de géométrie, dont environ 1,3 Go non référencé par la scène.
- **Fuite trouvée (`src/tiles.js`, `releaseLandmark`) :** `collisionMeshes`, la liste des maillages détaillés des monuments qui ont une version de loin, ne sert qu'au chargement (empreinte et collisions). Elle restait pourtant attachée au monument après son déchargement. Or au démarrage le jeu charge tous les monuments une fois : leurs géométries détaillées restaient donc toutes en mémoire, et le total grossissait au fil de la partie. Elle est maintenant libérée avec `colliders` et `soups`.
- **Résultat :** tas de 2,7-3,2 Go → 1,4-1,7 Go sur les mêmes trajets, au plus 2,0 Go après le tour des 8 zones (3,6 Go avant). Le tour complet ne se fait plus arrêter par earlyoom.
- **`cutHoles` (`src/city.js`) :** le découpage du sol des tuiles sous les monuments et les zones refaites donne un résultat strictement identique (vérifié octet pour octet sur 20 000 triangles et 300 polygones) et va 3 fois plus vite :
  - les positions monde sont calculées une seule fois, en double précision comme avant ;
  - les polygones sont indexés sur une grille de 32 m ;
  - les triangles non touchés sont recopiés directement, dans un tableau typé ;
  - la fonction rend la main toutes les 8 ms environ (`soon`). Avant, elle prenait jusqu'à 1,1 s d'un bloc sur une grosse tuile.
- **Long trajet continu** (4,5 km de la mosquée à Aïn Diab à 72 km/h, ligne droite à travers la ville) : 47-50 images/s, une image au-delà de 500 ms, aucune tâche du moteur JavaScript au-delà de 150 ms. Les images lentes restantes attendent le processus graphique pendant les chargements (envoi de textures, mipmaps).

## 2026-11-10 — Circulation : voitures retirées
- **Demande de l'utilisateur :** retirer de la circulation les voitures low-poly, la Honda Civic, la Jigouli GTA, la Mercedes A45 et les Jigouli soviétiques.
- **`src/main.js` (liste du trafic) :** retirés `zhiguli_gta.glb`, `mercedes_a45.glb`, `honda_civic.glb`, les packs `low_poly_cars_pack` (39 modèles) et `low-poly_cars` (4), et `zhiguli_soviet_cars` (4). L'aide `pack()` est supprimée, car elle ne sert plus.
- **Reste dans la circulation :** `car.glb`, Aventador, petit taxi (poids 3,5), grand taxi (poids 2), Mercedes S600, Tesla Model S, Ferrari FF, Lamborghini Gallardo, Ford Fusion. Les taxis font maintenant environ 44 % des voitures.
- **Fichiers des modèles :** gardés dans `assets/`. Les voitures garées du parking Megarama sont figées dans `assets/parking_megarama/voitures.glb` (copies du pack low-poly) et restent donc visibles.
- **Sauvegarde :** `render-backups/main.avant_retrait_voitures_20261110.js`.

## 2026-11-10 — S600 légère : matériaux à la manière de l'Aventador, moins de 1 Mo
- **Demande de l'utilisateur :** reconstruire la S600 avec les mêmes matériaux que la Lamborghini Aventador et rester sous 1 Mo.
- **Résultat :** `assets/cars/mercedes_s600_lite.glb`, 0,86 Mo au lieu de 2,98 Mo.
  - Triangles affichés : 47 900 au lieu de 95 800.
  - 3 matériaux au lieu de 28 : `body_paint` (noir, mat), `Window_Glass` (noire, alpha 0,5, rugosité 0,6, comme l'Aventador) et `s600_details` (une seule texture 1024 en JPEG, mate). Les trois sont non métalliques, rugosité 0,82 pour la peinture et les détails.
  - 32 textures au lieu d'une seule.
  - Les 4 roues partagent un seul modèle de roue (`WheelFL/FR/RL/RR`), tourné d'un demi-tour pour les roues de droite.
- **Chaîne (`tools/s600_lite`) :**
  - `build.py` (Blender) trie les pièces en peinture, vitres, reste et roues, puis réduit les triangles : d'abord les surfaces planes, puis une réduction symétrique gauche-droite.
  - Le reste et les roues sont cuits dans un atlas commun. Le métal est mis à 0 avant la cuisson, sinon le chrome sort noir, et le chrome est assombri de moitié.
  - Les phares transparents sont rendus opaques et gardés entiers. Les feux arrière rouges et orange sont opaques.
  - `quantize.py` compresse ensuite les positions, normales et UV (`KHR_mesh_quantization`) : 1,34 → 0,86 Mo.
  - `render.py` fait les vues de contrôle.
- **Jeu (`src/main.js`) :** voiture du joueur et famille du trafic. L'originale `mercedes_s600.glb` reste en secours si le chargement échoue.
- **Contrôle :** `comparaisons/s600_lite_20261110/` contient les planches avant/après v1 à v5 et `en_jeu/` (capture en jeu, aucune erreur de chargement). Nouvel outil de capture : `tools/diagnostics/shot_car.mjs` (lancer avec `node --experimental-websocket`).
- **Différence visible :** la peinture est mate, gris très foncé, au lieu du noir brillant. C'est le principe des matériaux de l'Aventador. Le bord du phare droit et les liserés chromés des vitres sont un peu moins nets.
- **Sauvegarde :** `render-backups/main.avant_s600_lite_20261110.js`.

## 2026-11-10 — S600 légère v2 : noir brillant et retouches
- **Demande de l'utilisateur :** une peinture noir brillant et la correction de quelques défauts.
- **Peinture (`body_paint`) :** noir (0,012), rugosité 0,2, avec un vernis (clearcoat 1, rugosité 0,04, `KHR_materials_clearcoat`). Les deux autres matériaux restent mats, comme ceux de l'Aventador.
- **Carrosserie :**
  - 22 000 triangles au lieu de 16 000.
  - Plus de passe « surfaces planes » : ses longs triangles fins faisaient des traînées dans les reflets.
  - Les normales de l'original sont recopiées sur le modèle réduit, pour des reflets lisses.
- **Chromes (liserés des vitres, calandre) :** réduits à part, moins fortement (5 000 triangles), pour qu'ils ne sortent plus en pointillés.
- **Phares :**
  - leur coque intérieure (184 faces tournées vers l'arrière, superposée à la coque extérieure) est retirée ;
  - leur couleur est un gris clair uni, peint directement dans l'atlas.
- **Résultat :** 0,95 Mo, 56 000 triangles affichés.
- **Contrôle :** `comparaisons/s600_lite_20261110/` (`planche_v6.jpg` et `planche_v7.jpg`, `en_jeu_brillant/`).

## 2026-11-10 — S600 légère v3 : le même noir que l'originale
- **Demande de l'utilisateur :** on ne voyait pas que la voiture était noire comme l'originale, et il restait des défauts.
- **Vraie cause, trouvée en comparant avec l'originale dans le jeu (`en_jeu_originale/`) :** un bug dans `tools/s600_lite/quantize.py`.
  - Les positions sont mises à l'échelle par le nœud (échelle 1,04 / 0,65 / 2,5), et cette échelle s'applique aussi aux normales.
  - Les normales étaient stockées sans correction : les flancs penchaient vers le haut et reflétaient le ciel, d'où le gris-bleu.
  - Correction : les normales sont stockées multipliées par l'échelle, puis renormalisées.
  - Les rendus Blender des versions précédentes avaient le même défaut.
- **Peinture :** mêmes réglages que l'originale, noir métallisé (couleur 0,041, métal 0,84, rugosité 0), plus le vernis que le jeu ajoute à l'originale (0,65 / 0,14).
- **Phares :** gris moyen (0,46) au lieu de blanc, comme l'originale vue dans le jeu.
- **Contrôle :** `comparaisons/s600_lite_20261110/jeu_originale_vs_v3.jpg` (même endroit, mêmes angles). Fichier final de 0,95 Mo.

## 2026-11-10 — S600 légère v4 : feux arrière, jantes, petits défauts
- **Feux arrière :** la bande blanche sous les feux (cache transparent clair des feux de recul), retirée jusqu'ici, est rétablie. On voyait les lampes en dessous, en pointillés gris.
- **Caches des feux :** tous traités comme les phares : gardés entiers, sans leur coque intérieure (402 faces, cette fois les faces tournées vers l'intérieur de la voiture), et peints d'une couleur unie dans l'atlas. Couleurs : phares gris 0,46, blanc 0,86, rouge 0,5 / 0,02 / 0,02, orange 0,9 / 0,52 / 0,08.
- **Remplissage de couleur :** il ne déborde plus que d'1 px au lieu de 2,5 px, pour ne plus mordre sur les pièces voisines de l'atlas.
- **Jantes :** cuites à 0,68 de leur couleur, parce qu'elles sont à moitié métalliques sur l'originale et donc plus sombres en jeu. Plus de passe « surfaces planes » sur les roues.
- **Outils :** `tools/s600_lite/render.py` accepte un 4e argument pour les gros plans (portière, pare-chocs arrière).
- **Contrôle :** `comparaisons/s600_lite_20261110/jeu_originale_vs_v4.jpg` et `gros_plans/`. Fichier final de 0,97 Mo.
- **Reste :** un petit reflet du soleil sur une arête de la portière avant droite (pli de la carrosserie réduite), visible de très près.

## 2026-11-10 — Outil générique « voiture légère » pour toutes les voitures
- **Demande de l'utilisateur :** tirer de la S600 un algorithme applicable à toutes les voitures.
- **`tools/voiture_legere/` :**
  - `build.py` (Blender) contient l'algorithme ;
  - `voiture_legere.py` ajuste le budget de triangles jusqu'à 1 Mo et fait les vues ;
  - `quantize.py` et `render.py` servent à la compression et aux rendus ;
  - `voitures/*.json` contient les réglages par voiture ;
  - `README.md` décrit l'algorithme étape par étape.
- **Ce qui est automatique :** reconnaissance des pièces (peinture, vitres, caches de feux, décalcomanies, roues nommées ou trouvées par le cylindre du pneu), sens de l'avant, partage du budget, priorités dans la texture (intérieur 0,35, textes 3) et vernis d'origine.
- **S600 :** refaite par l'outil avec quelques réglages, même résultat que la v4 (0,98 Mo, captures en jeu identiques). `tools/s600_lite` reste pour l'historique.
- **Petit taxi :** sans aucun réglage, 3,71 → 0,98 Mo. Il ressemble à l'original dans le jeu. Il est seulement construit (`assets/traffic/petit_taxi_lite.glb`), pas encore utilisé par le trafic.
- **Jeu :**
  - `src/main.js` accepte `?voiture=<glb>` pour essayer un modèle comme voiture du joueur (outil `shot_car.mjs`, variable `CITY_DRIVE_QUERY`) ;
  - le vernis « voiture du joueur » n'est ajouté qu'avec l'option `game_coat`, car le trafic n'en reçoit pas.
- **Contrôles :** `comparaisons/voiture_legere/s600/` et `comparaisons/voiture_legere/petit_taxi/` (planche Blender et `jeu_vs_original.jpg`).

2026-11-10 — Trottoirs repris d’après le SIDEWALK fourni par l’utilisateur (zogorman, CC BY 4.0). Extraction des dalles et du béton de bordure de l’atlas ; nouvelles cartes couleur/normales/ORM optimisées, 1 394 139 octets au total. Règles src/main.js : dalles ~60 cm, répétition 1,2 m, grille mondiale commune aux trottoirs, chemins et sol adjacent ; maillages/collisions conservés. Aucun triangle ni appel de dessin ajouté. Crédits index.html et attribution dans assets/textures/sidewalk/reference/. Ensemble des six nouvelles cartes : 17 Mio RGBA8+mipmaps théoriques, contre 25,19 Mio pour les six anciennes cartes référencées ; bilan local aux matériaux, anciennes cartes encore utilisées ailleurs, pas une mesure VRAM globale/FPS. Contrôle des vraies règles avant/après avec retexture(), raccords UV, positions/groupes identiques et hooks pluie/PBR ; trois fichiers de tests existants passent, syntaxe vérifiée. Aperçu Blender CPU de matériau, pas capture du jeu : comparaisons/trottoirs_20261110/avant_apres.jpg. Outils et documentation : tools/sidewalk_reference/. Sauvegarde main avant intervention et rapports : render-backups/sidewalk_reference_20261110/. Modifications préexistantes préservées.

2026-11-10 — Correction demandée : joints des dalles parallèles aux trottoirs. src/retexture.js ajoute streetAligned : rotation rigide de la grille UV selon l’axe de la rue proche, sans déformation liée à la largeur ni projection radiale en fin de segment ; maintien de phase pour les segments colinéaires et entre tuiles. Activation dans les trois règles de dallage src/main.js, remplacement de la grille fixe nord/sud. Aucun nouveau maillage, image ou calcul par frame ; orientation calculée à la préparation des maillages. Tests sidewalk-alignment (diagonales/carrefours, segments inversés/tuiles, fin de segment), urban-surfaces, asphalt-continuity et paving-detail : réussis ; validation des règles réelles et syntaxe main réussies. Sauvegardes main.before_alignment.js et retexture.before_alignment.js dans render-backups/sidewalk_reference_20261110/.

## 2026-11-10 — Toutes les voitures de la circulation en version légère
- **Demande de l'utilisateur :** appliquer l'outil à toutes les voitures restantes.
- **Voitures traitées (`tools/voiture_legere`, `tout.sh`) :** `car.glb`, Aventador, grand taxi, Tesla Model S, Ferrari FF, Lamborghini Gallardo, Ford Fusion, en plus de la S600 et du petit taxi. Toutes font moins de 1 Mo et ont 3 matériaux. Le tableau est dans `tools/voiture_legere/README.md`.
- **Règles ajoutées à l'algorithme en chemin :**
  - Les halos des feux (`*_glows`) et les copies « allumées » (`lit`) sont retirés : fusionnés à la carrosserie, ils devenaient de grands plans noirs et rouges.
  - Les vitres à réfraction (`KHR_materials_transmission`, Fusion) sont reconnues comme vitres.
  - Les roues sans nom sont trouvées par leur forme : pièces rondes posées au sol, une par coin.
  - Une seule roue partagée par les 4 coins seulement au-delà de 2 000 triangles par roue.
  - L'ordre des roues de l'original est gardé, parce que le jeu prend le rayon de la première roue pour les quatre. Sur la Ferrari, les roues arrière font 0,71 m et les avant 0,67 m.
  - Une peinture texturée garde sa propre texture et ses UV, réduites à 1024 puis 512 si besoin, au lieu d'être recuite : la cuisson rendait clairs les passages de roue noirs des modèles Asphalt. L'image est recréée à partir de ses pixels, sinon Blender réexportait le JPEG d'origine.
  - Une pièce qui n'a pas besoin d'être réduite garde ses normales d'origine.
  - Les UV hors de l'intervalle 0–1 restent en flottants dans la compression.
  - Le budget est cherché par dichotomie, au plus près de 1 Mo.
- **Ford Fusion :** réglage `front: +y`. L'original roulait à l'envers, la version légère est dans le bon sens.
- **Jeu (`src/main.js`) :** la circulation charge les 9 versions `*_lite.glb` (50 voitures, 9 modèles, aucune erreur). Les originaux restent dans `assets/`. Sauvegarde : `render-backups/main.avant_voitures_legeres_20261110.js`.
- **Contrôles :** `comparaisons/voiture_legere/<voiture>/` (planche Blender, `en_jeu/`, journal) et `comparaisons/voiture_legere/toutes_en_jeu_final.jpg`.

## 2026-11-10 — Ford Fusion retirée de la circulation
- **Demande de l'utilisateur :** supprimer la Ford Fusion.
- **`src/main.js` :** la Ford Fusion n'est plus dans la liste du trafic. Il reste 8 modèles : `car.glb`, Aventador, petit taxi, grand taxi, S600, Tesla, Ferrari, Gallardo.
- **Fichiers :** `ford_fusion.glb` et `ford_fusion_lite.glb` sont gardés dans `assets/cars/`, avec les réglages `tools/voiture_legere/voitures/ford_fusion.json`.

2026-11-10 — Marquages routiers retracés à la demande de l’utilisateur : axes de grandes routes raccordés et lissés depuis roads.json, séparateurs blancs réguliers (14 cm, pointillés 3 m / intervalle 5 m), interruptions aux carrefours ; rives de 12 cm reprises sur les emprises réelles de chaussée, petits résidus de découpe retirés. 269 tuiles avec marquages remplacés après examen des 429 tuiles, quatre tronçons de corniche et leurs variantes KTX2 synchronisés. Géométries hors peinture vérifiées par empreinte avant/après, matériaux et images conservés ; les angles de trottoirs précédemment corrigés restent intacts.
Peinture, sources uniques : 1,108,436 → 549,942 triangles (50.4 % de moins). Taille des sources : -37,904,184 octets ; variantes KTX2 : -1,058,612 octets. Aucun nouvel objet de dessin ou texture, aucun calcul ajouté par frame ; pas de mesure FPS/GPU. Validation : contrôles des longueurs/espacements/phases/courbes et faces ; confinement des triangles sur la chaussée ; élimination des triangles effondrés en float32 ; 273 GLB chargés par le vrai GLTFLoader Three.js (géométrie/matériaux, décodage bitmap simulé sous Node), six tests corniche réussis. Le test d’images compare maintenant les références d’images de chaque GLB après renumérotation légitime des bufferViews.
Outils et README : tools/road_markings/. Sauvegardes immuables des fichiers avant intervention, candidats et rapports (installed.json, corniche.json, loader-validation.json, summary.json) : render-backups/road_markings_20261110/. Aperçus en plan des maillages, sans bâtiments ni effets du jeu : comparaisons/marquages_20261110/. Tracés estimés depuis le réseau existant ; pas une restitution de la signalisation réelle de chaque rue. Autres routes propres à des aménagements autonomes conservées.

2026-11-10 — Annulation demandée par l’utilisateur : anciens tracés routiers et anciens trottoirs restaurés. Les 269 tuiles modifiées, quatre tronçons de corniche et leurs quatre variantes KTX2 (277 GLB) sont identiques octet pour octet aux sauvegardes. Seules les règles de trottoirs/chemins/sol adjacent ont été rétablies dans main.js ; les changements ultérieurs de circulation et gameplay sont préservés. Restauration du retexture.js antérieur à l’alignement et des quatre empreintes KTX2 concernées sans écraser les autres entrées. Textures SIDEWALK et test d’alignement archivés hors des assets/tests actifs ; crédit ajouté retiré. Rapport : render-backups/road_markings_20261110/rollback.json.

2026-11-10 — Couleur des anciens trottoirs éclaircie et légèrement réchauffée d’après la capture 2026-11-10_14-20.png fournie par l’utilisateur : teinte #fffaf2, multiplicateur linéaire 1,38 dans les trois règles de dallage (trottoirs, chemins piétons et sol adjacent) de src/main.js. Textures et joints existants conservés, aucune nouvelle texture/géométrie/passe de rendu. Comparaison au fichier avant : seules ces trois règles et leur commentaire changent. Syntaxe et tests urban-surfaces/paving-detail vérifiés. Sauvegarde et rapport : render-backups/sidewalk_colour_20261110/. Couleur de matériau ajustée ; éclairage et météo influent sur la couleur affichée dans le jeu.

2026-11-10 — Blocages persistants en conduite : cause reproduite et corrigée sur le vrai jeu Electron/RTX 3060, après deux trajets de référence. Gel récurrent vers x=-3101, z=902 : 983 ms dans before_clean, dont ~717 ms dans cutHoles et ~235 ms de ramassage mémoire (profil CPU aligné par CDP NavigationStart). Les sections habituelles de rendu ne voyaient pas ce calcul asynchrone entre deux images.
Correction src/city.js : vérification du budget de préparation de 4 ms à l’intérieur des listes de polygones, tous les 64 triangles source et pendant transformations/copies ; reprise après une vraie opportunité d’affichage ; pool de sommets temporaires/Float32Array pour limiter les allocations. Un seul grand triangle de terrain pouvait auparavant traiter des centaines de coupes sans pause, malgré le faible nombre de triangles du maillage. Géométries/attributs identiques avant/après sur 40 maillages de trois vraies tuiles. Le coût total de calcul n’est pas nécessairement réduit : il est réparti pour éviter le gel.
Mesures comparables, conduite physique avec trafic/foule, 1600×900, AO/ombres actives : corniche avant 983,3 ms maximum, 43,1 i/s, 481 m ; après 116,7 ms maximum, 43,8 i/s, 458 m. Autre zone, mosquée après : 133,5 ms maximum, 51,7 i/s, 398 m. Zéro image >500 ms dans les deux trajets après valides. Des à-coups courts subsistent (chargement glTF, allocations et diagnostics de shaders), aucune garantie de zéro accroc partout. Essai after_long exclu des comparaisons : réapparition automatique, validDriving=false et distance brute contenant une téléportation.
Vérifications réussies : trois nouveaux tests ground-cuts (fréquence de rendu sur un grand triangle, surface/UV/transformation préservées, pool sans écrasement, hors zone inchangé), tests collision-worker, tile-vegetation-handoff et memory-cache ; syntaxe et diff contrôlés. Aucun changement des graphismes, des véhicules, des actifs, des anciens tracés rétablis ou de la dernière teinte de trottoirs. Outils : tools/diagnostics/freeze_live.mjs, cut_geometry_check.mjs ; explications : tools/diagnostics/FREEZE_20261110.md. Profils CPU, statistiques de chaque image, compteurs GL, sources avant et rapports cause/comparison/geometry-validation : render-backups/freeze_live_20261110/.


2026-11-10 — Reprise du diagnostic des blocages après le retour utilisateur « aucun changement ».
Le premier trajet court ne couvrait pas tous les accrocs. Nouvelle référence sur 5,6 km mosquée–corniche–Val d’Anfa, avec la première correction cutHoles déjà active : 30 images >100 ms, maximum 333,4 ms, 47,3 i/s. Test de chargement Electron/RTX 3060, 1600×900, AO/ombres actives, circulation/foule conservées ; position de voiture contrôlée à 35 m/s pour comparer le même parcours, police désactivée seulement dans cette session isolée. Ce parcours complet ne teste pas le braquage ni les collisions physiques.
Corrections : décodage JPEG/PNG intégré en worker séquentiel avec fallback et cache/clones conservés ; KTX2 intégré directement vers le transcodeur existant, sans Blob/URL/fetch ; fusion statique sans doubles copies complètes et transformations/collisions fractionnées ; dimensions de tous les alias de bitmap mémorisées avant fermeture unique ; buffers des instances préparés avant affichage ; checkpoints des façades fondés sur le travail tenté, indépendants du nombre de fenêtres acceptées ; reprises après une opportunité d’affichage pour façades/végétation et budgets cumulés de préparation des tuiles. Les diagnostics synchrones détaillés de shaders sont accessibles par ?shaderDebug=1.
Les variantes de shaders de la corniche sont préparées pendant le chargement via 48 représentants légers hors de la scène visible, avec textures de 1 pixel et mêmes classes/attributs/hooks. Les 51 clés capturées lors du parcours de référence sont présentes dès le départ ; aucun nouveau programme en roulant dans remaining_final. La préparation peut allonger le démarrage ; les variantes absentes restent prises en charge par le chargement ordinaire. Le chemin interne KTX2 _createTexture est gardé et lié à Three.js 0.160.0 : à vérifier lors d’une mise à jour.
Version finale, même parcours commandé : 5611,5 m, 49,2 i/s, P95 33,4 ms, 100,0 ms maximum, zéro intervalle >100 ms (contre 30), zéro >500 ms. Aucune exception JavaScript ni échec/fallback de décodeur. Validation GPU : JPEG 1848×1900 exactement identique sur les 14 044 800 octets RGBA ; KTX2 exactement identique sur 12 niveaux/2 796 240 octets compressés. Des images à 50–100 ms restent présentes ; aucune garantie de 60 i/s constants ou d’absence d’accroc dans toute la carte.
Onze fichiers de tests ciblés réussis : images, collision/soupes, fusion statique, découpes, façades, représentants shaders, végétation déterministe, chargement différé et cache. Les graphismes, assets, véhicules, anciens tracés et dernière couleur des trottoirs sont conservés par cette intervention ; autres modifications préexistantes préservées. Outils/doc : tools/diagnostics/FREEZE_20261110.md, freeze_live.mjs, cornicheRoute.mjs, shader_recipes.mjs ; données, profils, comparaisons et sources avant/après : render-backups/freeze_live_20261110/remaining_*, remaining-comparison.json et shader-coverage.json.

Contrôle final en physique normale (remaining_physics) : 45 s, 508,4 m, 52,6 i/s, 66,6 ms maximum, aucune image >100 ms, conduite valide avec trafic/piétons/police conservés. 152 programmes GPU vérifiés au départ, aucun échec de liaison.


2026-11-10 — Conduite, trafic, piétons, sons et traces : adaptation après étude de REDRIVER2 et du dépôt gta-vice-city-wasm demandé ensuite par l’utilisateur.
Références : dépôt local REDRIVER2 (ProcessCarPad, wheelforces, CivSteerAngle/CivAccel, BuildCarCollisionBox/SetupCivJump, AddTyreTrack, ComputeDoppler). Le dépôt local ne contient pas les niveaux/exécutable nécessaires pour lancer REDRIVER2. Dépôt Vice City examiné : https://github.com/joncodeofficial/gta-vice-city-wasm ; lecture du lanceur src/main.js/public/game.js et comparaison avec CarCtrl.cpp, Automobile.cpp et les routines de piétons du moteur reVC cité en amont. Le client WASM gère surtout lancement/stockage/commandes ; aucun moteur complet ou fichier commercial de ces jeux n’est importé.
Conduite (driverControls.js, car.js) : braquage numérique progressif inspiré de ProcessCarPad, retour au centre plus rapide, petites commandes analogiques lissées, amplitude de pédale analogique conservée ; freinage du sens réel de déplacement avant marche arrière/avant. Solveur physique à quatre roues, transmission, suspensions et limite de vitesse existants conservés. Marche/course/saut et animation d’entrée du personnage préservés.
Trafic (trafficLanes.js, traffic.js) : centres de voies selon largeur/sens unique, raccords de Bézier entre routes, guidage continu et position visible/collision commune. Simplification et splines des polylignes en escalier ; courbure et longueur réelle prises en compte pour vitesse, apparition et freinage ; cache limité à 512 routes. Conservation des décalages de surface au-dessus des trémies, testés avec leur valeur réelle. Roues avant braquées, légère assiette, feux stop existants et feux conservés lors de la prise d’une voiture. Distances de sécurité selon dimensions/orientation, freinage progressif, état de début de frame partagé par les conducteurs, piétons comme obstacles. Le nombre de voies reste estimé depuis la largeur du graphe : pas une lecture des peintures. Les civils restent cinématiques.
Correction des feux : le trafic utilise maintenant la même horloge absolue que les lampes ; recherche répétée d’un feu dont la tuile n’était pas encore chargée. Suppression des liaisons de longueur nulle dans les voisins de carrefour, pas seulement la liste globale : 111 boucles dégénérées repérées dans les routes, aucune ne relie deux nœuds distincts. Elles pouvaient interrompre la simulation. Le banc refuse désormais exceptions et parcours incomplet.
Piétons (pedestrianTraffic.js, crowd.js) : anticipation d’environ 1,35 s de tous les véhicules et de leur vitesse réelle, y compris glissade latérale ; fuite perpendiculaire avec choix d’un côté praticable et petite esquive visuelle. Pas de panique systématique pour une voiture immobile, déjà passée ou sur un autre niveau. Collisions avec les voitures civiles prises en compte. Textures partagées existantes enrichies (col, boutons, poche de chemise, ceinture/poches du pantalon) sans nouvelle image lourde ni dessin de foule ajouté.
Sons (trafficAudio.js, audio.js) : six voix fixes pour voitures proches, vitesse/charge, distance, stéréo caméra et Doppler, roulement et bref klaxon de conducteur bloqué. Klaxon joueur sur B, aide mise à jour. Moteur joueur et crissement existants conservés ; nouveaux sons synthétisés, sourdine/volume général respectés.
Traces (tireTracks.js, effects.js) : bandes continues au contact de chaque roue, glissement/blocage au frein à main, rupture après décollage/téléportation, effacement progressif sur 55 s. Tampon circulaire : 1536 segments, 3072 triangles maximum, un dessin, environ 270 Kio de tableaux. Remplace les points noirs éphémères. Anciens marquages et trottoirs, leur dernière teinte, modèles et ressources préexistantes préservés.
Vérification : 16 nouveaux cas ciblés réussis, dont sept vraies routes avec le contrôleur de vitesse réel, le décalage de trémie de 11,5 m, liaisons nulles, arrêts/feux, file derrière véhicule arrêté, physique à 30/60 Hz, vraie réaction de piéton, traces et contrôles audio. Tests existants de mouvements, entrée en voiture, textures/poses de foule et moteur audio réussis. Les rapports intermédiaires interrompus ne constituent pas une validation finale.
Documentation détaillée : tools/diagnostics/REDRIVER2_20261110.md. Sources avant/après et empreintes : render-backups/redriver2_behavior_20261110/before et installed ; outil de démo : tools/diagnostics/redriver_demo.mjs. Licence REDRIVER2 conservée dans licenses/REDRIVER2-MIT.txt et ajoutée aux fichiers de distribution. Il s’agit d’une adaptation à notre moteur, pas d’une reproduction à l’identique de tous les comportements, sons et graphismes des jeux de référence. Relancer la version du projet avec npm start pour charger les changements.

Validation de cette adaptation : 16 nouveaux tests comportementaux et six fichiers de tests finaux réussis. Parcours de chargement redriver_validated de 5609,7 m terminé, 50,0 i/s, maximum 166,6 ms, quatre intervalles >100 ms, zéro >500 ms, aucune exception et 157 programmes GPU liés sans échec. Ce trajet précède le dernier ajustement de deux raccords très courts, contrôlés ensuite séparément ; quelques accrocs de chargement persistent.
Démo physique enregistrée validated : 414,9 m / 45 s, 49,6 i/s, 83,3 ms maximum, zéro >100 ms, écart maximal au trajet 2,56 m, aucune exception. Dans cette démo, trafic sans saut et position visible/collision identique ; angle maximal entre deux images 0,110 rad. AudioWorklet actif, voix de circulation effectivement utilisées, vidéo stéréo sans saturation (pic −11,7 dB). Vidéos : comparaisons/conduite_redriver2_20261110/conduite.webm et freinage.webm. Sources finales et empreintes : render-backups/redriver2_behavior_20261110/installed_final/. Limites et distinction des versions/test physique/test de chargement détaillées dans tools/diagnostics/REDRIVER2_20261110.md.

Contrôle Electron ciblé des deux raccords courts, avec vitesse d’apparition adaptée comme dans le trafic normal : deux passages terminés, aucune exception, écart position visible/collision nul, variation maximale de direction de 0,034 et 0,040 rad entre deux images. Rapport : render-backups/redriver2_behavior_20261110/junctions/report.json. Sources installées identiques aux empreintes finales archivées.


2026-11-11 — Sons par voiture, textures Vice City, entrée/sortie et taxis (demande du 10 novembre).
- Sons : cinq enregistrements réels recherchés et intégrés (M8, FF, Aventador, Gallardo, Logan), 15 boucles mono, 403 318 octets de WAV ; sources et attributions dans licenses/engine-recordings.md. Neuf profils conservés lors du vol d'une voiture du trafic. S600/CLS/Tesla synthétiques ; Lodgy = adaptation du Logan. Régimes des boucles estimés. Chargement asynchrone partagé, repli synthétique, fondu des voix, mute commun.
- Piétons : huit jeux originaux DFF/TXD extraits de l'archive locale game.tar.gz de l'utilisateur ; UV propres à chaque personnage reprojectées sur les géométries existantes. Neuf atlas 512x256 partagés, environ 6 Mio GPU avec mipmaps ; douze maillages instanciés conservés. Uniformes policiers et robes conservés. Ce ne sont pas les modèles complets de GTA. Dernier ajustement de projection des visages après les captures (hauteur propre au personnage, profondeur du visage).
- Entrée conservée et affinée : le plafond provient de la carrosserie, sans prendre l'enseigne/galerie des taxis pour le toit. Sortie animée 0,80 + 1,55 + 0,65 s : arrêt, ouverture, passage du seuil, appui, redressement, fermeture. Même IK et même porte temporaire ; côté passager si conducteur bloqué, contrôle du débattement, réservations et annulation.
- Taxis de Claude repris depuis les GLB légers existants : peinture/vitres, lissage borné 6/12 mm, huit vitres et montants propres sur le blanc. Roues et atlas source vérifiés identiques. Rouge 889 024 octets ; blanc 861 624 octets.
- Correction trouvée en jeu : les nœuds LOD1/2/3 étaient fusionnés avec LOD0 et superposaient leurs coques grossières. Le chargeur les exclut du modèle proche. Test du nombre exact de triangles et des quatre roues mobiles.
- Vérifications : onze fichiers de tests passent (dont conduite, moteurs, foule, interaction, entrée, déformation de peau, sortie et LOD), syntaxe et diff propres. Vidéo d'entrée/sortie, exemple sonore, captures dans comparaisons/vehicle_refine_20261110/README.md. Session isolated validated : 5 banques chargées, travaillet actif, aucune erreur JS, 60 i/s environ sur 5 s à l'arrêt (maximum 33,4 ms). Ne constitue pas un nouveau contrôle du streaming en roulant.
- Poids des ressources nouvelles, net des deux taxis : environ 0,58 Mo. Détails, sauvegardes, résultats et empreintes dans render-backups/vehicle_refine_20261110 ; méthode dans tools/vehicle_refine/README.md.


2026-11-11 — Écran de chargement CasaStreets demandé par l'utilisateur.
Image fournie copiée sans modification dans assets/ui/loading-casastreets.png (empreinte identique à la source). Écran HTML/CSS visible avant le chargement des modules du jeu, image entière sans déformation, texte « Chargement… ». Masquage automatique après le chargement et la préparation graphique ; réaffichage pendant le retour au départ. L'image reste en dehors du rendu WebGL.
Vérification réelle en session isolée : image 1672 × 941 affichée pendant le démarrage, écran masqué automatiquement une fois prêt, aucune exception JavaScript. Capture et rapport : comparaisons/chargement_casastreets_20261111/. Contrôles syntaxe et diff propres.

## 2026-11-11 — Niveaux de détail des voitures de la circulation (LOD0 à LOD3)
- **Demande de l'utilisateur :** un tableau LOD0 15 000–25 000, LOD1 5 000–10 000, LOD2 1 000–3 000, LOD3 200–800 triangles, appliqué à toutes les voitures d'un coup.
- **Outil (`tools/voiture_legere/build.py`, réglage `lods`) :**
  - le LOD0 est budgété à 22 000 triangles affichés (4 roues et caches de feux compris) ;
  - le LOD1 (7 000) reprend les pièces réduites ;
  - le LOD2 (2 000) et le LOD3 (500) sont une seule coque fermée (panneaux épaissis puis refondus en voxels, peau extérieure gardée), avec une petite texture cuite de 256 ou 128 px.
- **Jeu :**
  - `src/carGltf.js` met les nœuds `LOD*` à part et les renvoie dans `lods`. Le filtre que Codex venait d'ajouter, qui ignorait ces nœuds, est remplacé.
  - `src/traffic.js` choisit le niveau avec `selectLod` à 20, 50 et 120 m du joueur. Les coques sont teintées pour la famille recolorée. `?off=lods` permet de comparer.
  - Sauvegardes : `render-backups/traffic.avant_lods_20261111.js` et `carGltf.avant_lods_20261111.js`.
- **Voiture du joueur :** elle garde `mercedes_s600_lite.glb`. La circulation charge `mercedes_s600_trafic.glb` (`src/main.js`).
- **Mesure en jeu (49 voitures) :** 814 000 → 43 000 triangles et 154 → 54 appels de dessin pour la circulation (`tools/diagnostics/shot_lods.mjs`).
- **Contrôles :**
  - `comparaisons/voiture_legere/lods_toutes.jpg` : les 4 niveaux des 8 voitures ;
  - `comparaisons/voiture_legere/<voiture>/lods.jpg` ;
  - `comparaisons/voiture_legere/lods_en_jeu/`.
- **À surveiller :**
  - les LOD0 de la Tesla, de la Ferrari et de la Gallardo descendent à 13 000–15 000 triangles pour tenir sous 1 Mo ;
  - les coques lointaines de la S600 paraissent un peu grises par rapport au noir brillant du LOD0.

## 2026-11-11 — Sons de voitures (La Sonothèque) et nouvelles boucles moteur
- **Demande de l'utilisateur :** sons de voitures normales et sportives depuis lasonotheque.org ; les sons de Codex sont « éclatés ».
- **Téléchargement :** 36 sons CC0 (38 Mo) dans `assets/audio/sonotheque/` (`CREDITS.txt`). Ils viennent de BigSoundBank (même auteur, mêmes numéros), car lasonotheque.org bloque les téléchargements automatiques. Contenu : moteurs, diesels, passages, pneus, klaxons, portières, clignotant en boucle, frein à main, ceinture, sirènes de police, ambiances.
- **Cause des sons « éclatés » :** des boucles de 0,4 à 0,8 s en 22 kHz, tirées de vidéos, lues jusqu'à 3 fois plus vite.
- **Nouvelles boucles (`tools/sons_moteur/banques.py`) :** passages à régime stable repérés par analyse, boucles de 0,9 à 6 s en 44,1 kHz, jointure en fondu enchaîné, niveau à -18 dB.
  - **diesel :** ralenti du Kia Carnival (990 tr/min) et régime tenu de l'Iveco (3 000 tr/min) — les taxis ;
  - **essence :** ralenti de la Saxo (850) et croisière de la 107 (2 300) — la S600 ;
  - **sport :** ralenti de l'AC Cobra V8 (1 000) et montée de l'Aston Martin (3 800) — CLS, BMW, Aventador, Ferrari, Gallardo.
- **Branchement :** `src/engineProfiles.js` pointe sur ces banques. Le manifeste `assets/audio/engines/recordings.json` ne garde que les 3 banques. Les anciennes boucles sont dans `render-backups/sons_codex_20261110/`. Les tests `tests/engine-profiles.test.mjs` sont mis à jour et réussis.
- **Démos à écouter :** `comparaisons/sons_moteur_20261111/demo_<banque>.wav` (`tools/sons_moteur/demo.py`).
- **Limite :** aucun enregistrement de sportive ne tient un haut régime stable ; la couche haute de la banque sport ne fait que 0,9 s.

## 2026-11-11 — Les trois bâtiments commencés par Codex, terminés
- **Demande de l'utilisateur :** finir la génération des 3 bâtiments que Codex avait commencés.
- **Outil :** `tools/touche_claude/trois_planches_20261111/build.py`. Les versions de Codex sont gardées : `build_codex_20261111.py` et `common_codex_20261111.py`.
- **Chantier GO DEEP (v2, 27 000 triangles, 1,8 Mo) :** proportions de la référence, 54 × 17 × 12,3 m.
  - Rez-de-chaussée vitré avec pilastres noirs et bandeau noir, 2 étages, bandeau béton en haut.
  - Tour d'angle noire, 3 « H » d'isolant imprimé avec 2 rangées de fenêtres.
  - Grand caisson GO DEEP (lettres de 3,6 m).
  - Partie droite en chantier : dalle, garde-corps, ossature acier, montants, grande poutre diagonale, travée ouverte en porte-à-faux, cloison claire.
  - Arrière béton avec rideau métallique, porte, grilles et armoires électriques.
  - La v1 était trop basse et trop longue, sans tour d'angle, avec de petits « H ».
- **Immeuble courbe (v2, 53 000 triangles, 3,8 Mo au lieu de 225 000 et 12 Mo) :**
  - Bloc blanc à gauche avec une colonne de fenêtres devant et sur le côté.
  - Lame blanche épaisse en une seule pièce, du sol au centre jusqu'en haut du bloc, avec un pied qui s'évase.
  - Dalles arrondies en bandeaux qui tournent l'angle droit.
  - Garde-corps perforés en tronçons décalés et parapet de toit incliné. Les perforations sont une texture découpée (`perfore_alpha.png`, mode MASK) au lieu de 8 785 trous modélisés.
  - Arrière avec 3 × 4 fenêtres, pignon droit, jardinière avec lierre, palmiers plus fournis.
- **Hôtel :** l'enseigne était déformée (« HOTEL » de 2,5 m de haut). La fonction de texte commune (`common.py`) remesure maintenant les lettres sur le maillage réel. Le bâtiment est reconstruit (79 500 triangles, 5,2 Mo).
- **Contrôles :** validations réussies pour les 3 (ouvertures, textures, réimport). Planche : `comparaisons/trois_batiments_20261111/planche_finale_claude.jpg`. Rendus dans `assets/models_touche_claude/<bâtiment>/`.
- **Pas encore fait :** placement dans la ville et niveaux de détail.

## 2026-11-11 — Six éléments modélisés d'après les planches de l'utilisateur
- **Demande de l'utilisateur :** modéliser avec précision 6 planches (`~/Images/3d_chatgpt_à_faire_game/`) pour les mettre en jeu ensuite.
- **Outil :** `tools/touche_claude/planches_20261111/`.
  - `build.py` (Blender, une fonction par élément), `textures.py` (textures générées ou découpées sur les planches), `vue.py`, `zoom.py`.
  - Polices libres `polices/` : Satisfy (Apache 2.0) et Kaushan Script (OFL), avec leurs licences.
  - `common.py` est une copie de celle des trois bâtiments, avec les faces réorientées vers l'extérieur à l'export et un biseau réglable pour le texte.
- **Résultats** (`assets/models_touche_claude/<élément>/`, toutes les validations réussies) :

| Élément | Triangles | Poids | Dimensions |
|---|---|---|---|
| Clôture végétalisée : socle granit, poteaux plats, 5 lisses, portillon, haies, 2 palmiers de type cycas | 36 100 | 2,6 Mo | 13 + 2,2 m |
| Entrée La Gazelle de Babylone : pavillon à auvent évasé en lattes, barreaux noirs, lettrage cursif, haies-enclos, enseigne en travertin redressée depuis la planche, palmiers nains, parasols, arche turquoise, banc | 75 200 | 4,7 Mo | 24,5 × 14 m |
| Escalier paysager : 9 marches, jardinière avec haie, agaves, clôture beige inclinée, arbre, massifs fleuris, banc | 17 800 | 1,4 Mo | 18,5 × 6 m |
| Mur méditerranéen fortifié : merlons arrondis sur 3 hauteurs, tour-porte crénelée à arc en plein cintre ouvert, portail sous toit de tuiles, coffret, trappe, enduit écaillé, bougainvillée | 41 700 | 3,0 Mo | 32 m |
| Grillage vert RAL 6005 : soubassement béton, barreaux à tête recourbée tous les 11 cm, poteaux sur platines boulonnées, prairie | 26 900 | 1,8 Mo | 30 m |
| Pont en ruine : 12 arches de 7 m, piles à avant-becs des deux côtés, archivoltes, pilastres, cordon, parapets, voûtes, culées, enrochements | 18 300 | 1,2 Mo | 112 × 8 m |

- **Corrections en route :**
  - lettrage biseauté (298 000 triangles, ramenés à 0 biseau) ;
  - arc peint sur un mur plein, devenu une vraie ouverture avec intrados ;
  - merlons et anneau d'arc noirs (faces à l'envers, pièces superposées) ;
  - palmes en grands triangles, remplacées par de fines folioles.
- **Contrôles :** `comparaisons/six_planches_20261111/planche_finale.jpg` et une vue par élément.
- **Pas encore fait :** placement dans la ville et niveaux de détail.


## 2026-11-11 — Refinement Codex des trois bâtiments terminés par Claude.

Reprise des GLB terminés par Claude, sans écraser ses sources ; sauvegardes et SHA-256 dans render-backups/trois_batiments_refinement_20261111/before/. Sorties GLB et Blend dans assets/models_touche_claude/<clé>_refine/.
- Hôtel : nuances de vitrage, couronnements et attaches de balcons, portail doré, nettoyage de la plaque arabe issue de la référence, deux couronnes de petits palmiers en folioles.
- GO DEEP. : six ouvertures réelles alignées entre les montants des H, isolant nettoyé, diagonales en profil I et assemblages boulonnés, grilles arrière. Silhouette et lettrage de Claude conservés.
- Immeuble courbe : lame continue resserrée, pied raccordé en peau continue sans cloisons internes, UV des perforations continus dans l’arrondi et du toit corrigés, traverses de vitrage, attaches, haie et deux palmiers détaillés. Perforations alpha MASK conservées.
- hotel_balcons_reference : 79534 → 101094 triangles ; 5160212 → 6529016 octets de GLB.
- go_deep_chantier : 27228 → 28272 triangles ; 1822516 → 1919244 octets de GLB.
- immeuble_courbe_contemporain : 52914 → 90566 triangles ; 3797468 → 6151720 octets de GLB.
Contrôles : trois réimports validés (ouvertures par rayons, textures embarquées ≤2048 px, coordonnées et bounds, aucune extension obligatoire, sources intactes), sept vues après et deux avant par modèle ; comparaison des caméras, UV et compteurs ; texture RGBA perforée exportée identique pixel par pixel. Premières passes et corrections conservées. Une perte de textures provoquée par le re-pack des images déjà embarquées dans Blender 5 a été corrigée avant livraison.
Pipeline : tools/touche_claude/trois_planches_refinement_20261111/README.md. Comparaisons : comparaisons/trois_batiments_refinement_20261111/planche_finale.jpg et README.md. Chaque sortie contient NOTES.md et validation.json. Total GLB 10,78 → 14,60 Mo ; 159676 → 219932 triangles. Pas de LOD ajouté ni de mesure FPS ; pas de placement ou de code du jeu modifié pour cette passe.

## 2026-11-11 — Bâtiment GO SLOW et mur végétal (corniche Val d'Anfa → mall, ~500 m)
Demande de l'utilisateur sur ma vue de haut `comparaisons/vue_haut_valdanfa_mall_20261111/06_corniche_0504m` annotée (capture 2026-11-11_14-45) : vert = mur végétal, bleu = le bâtiment GO DEEP (dernière version de Codex) renommé GO SLOW.
- Traits : `tools/go_slow/traits.py` (recalage SIFT, échelle 1) → `traits.json`.
- `tools/go_slow/build.py` : `go_deep_chantier_refine.glb` réimporté, lettres GO DEEP. remplacées par GO SLOW. (même police, même taille 19,5 × 3,65 m, même saillie), angle de la tour noire sur l'angle du trait bleu, façade côté rue le long du trait → `assets/go_slow/go_slow.glb`. Mur végétal de la Cascade (fonction `mur()` de `tools/cafe_vagues/build.py`, 4,4 m, panneau végétal côté rue) sur le trait vert, 71 m, du bâtiment aux toits rouges jusqu'à la tour → `assets/go_slow/mur_vegetal.glb`. `zone.json` : emprise vidée (replace, clearProps, noTrees).
- `src/main.js` : `GO_SLOW` dans les monuments, `assets/go_slow/zone.json` dans replaceZoneFiles. Pas encore dans Godot.
- Contrôle : `comparaisons/go_slow_20261111/`.

## 2026-11-11 — Hôtel, immeuble courbe, mur méditerranéen affiné, clôture végétalisée (sud-ouest du rond-point Val d'Anfa)
Demande de l'utilisateur sur deux de mes vues de haut annotées (captures 14-50 sur `01_rond_point_val_anfa`, 14-51 sur `02_corniche_0000m` de `comparaisons/vue_haut_valdanfa_mall_20261111/`) : rouge = l'hôtel (dernière version Codex), vert = la clôture de la planche « clôture modulaire » avec ses plantes, jaune = le mur méditerranéen « à affiner, pas bien généré », bleu = l'immeuble blanc (immeuble courbe, dernière version) ; supprimer les bâtiments de la carte qui croisent tout ça.
- `tools/hotel_cloture/traits.py` (SIFT, plus long chemin du squelette) → `traits.json` ; `plan.py` → `plan.json` (emprises, tracés, bâtiments croisés lus dans les tuiles : 4 retirés).
- `textures.py` : enduit à la chaux vieilli 6 × 3 m (coulures, bas sali, écaillures prises sur la planche), pierre ocre en blocs, béton de clôture, grillage en losanges (alpha), tuile olive.
- `build.py` → `assets/hotel_cloture/` :
  - `hotel.glb` : `hotel_balcons_reference_refine` étiré sur l'emprise (40 × 22 m : ×1,56 en longueur, ×1,18 en profondeur et hauteur), façade vers la corniche.
  - `immeuble.glb` : `immeuble_courbe_contemporain_refine`, bloc blanc contre l'immeuble blanc existant, lame courbe au sud-ouest.
  - `mur.glb` : mur méditerranéen refait en générateur le long du tracé (158 m) : soubassement, enduit vieilli, bandeau et merlons arrondis (trois tailles), piliers d'angle ; côté corniche la tour-porte crénelée (13 claveaux et piédroits en blocs de pierre ocre, porte en retrait avec pentures), le mur au coffret électrique, le portail charretier sous un toit de tuiles canal en relief, le haut mur à la bougainvillée (Ixora en fleurs de la corniche) ; arbustes de la corniche derrière.
  - `cloture.glb` : clôture de la planche (muret béton 1,00 m + chaperon, panneau grillagé 0,80 m en cadre acier à trois carreaux, poteaux 0,30 × 0,30 à chapeau, travées ≤ 3 m) sur ~150 m ; derrière, deux rangs d'Ixora de la corniche en grand.
  - `palmiers.props.json` (19 palmiers dattiers de la corniche), `zone.json` (bâtiments croisés, emprises, terrain du mur, enclos de la clôture).
- `src/main.js` : `HOTEL_CLOTURE`, zone et props ajoutés. Pas encore dans Godot. Contrôle : `comparaisons/hotel_cloture_20261111/planche.jpg`.

## 2026-11-11 — Étude de deux vidéos « une IA fait GTA 6 » (pour améliorer le jeu ; passage à Unreal annoncé)
Demande de l'utilisateur : étude approfondie de deux vidéos YouTube (personnage, trottoirs, gazon, voitures, son…). Il a annoncé en cours de route le passage prochain sous Unreal Engine.
- Rapport : `comparaisons/etude_videos_ia_gta_20261111/ETUDE.md`. Planches toutes les 2 s, séquences à 5 images/s des mouvements (personnage, voitures), détails du sol et du gazon, texte du prompt de la vidéo, spectrogramme du son.
- Conclusions : le jeu Unreal « Petit Soleil » (vidéo 2) sert de référence (motion matching, accroupi et glissade, ragdoll, gazon en brins avec vent, caméra poursuite qui traîne, tuning, néons et sol mouillé la nuit). Le son des vidéos est inutilisable (voix et musique seulement). Plan de migration sous Unreal en 8 étapes : on garde les assets, les chaînes Blender, roads.json et les réglages ; on remplace les systèmes three.js.

## 2026-11-11 — Bâtiments flous : textures refaites (16 bâtiments)
Demande de l'utilisateur : « fais tout, surtout les bâtiments flous ».
- Inventaire de netteté (`tools/affiner_flous/inventaire.py`, résultats `inventaire.json` / `inventaire_monuments.json`) : densité de texels au monde (px/m, matrices de Godot appliquées) × détail réel des images. Les plus flous : les scans Hi3D allégés (6–17 px/m), les modèles « affinés » de Codex dont le corps est une texture de 512–768 px (7–16 px/m) et quatre monuments scannés en 2048.
- Causes : 1) les versions allégées (`~/mygame/tools/rebuild_from_scan.py`) avaient des atlas remplis à 7–32 % seulement (milliers de petits îlots) ; 2) `~/mygame/tools/sync.sh` réduit les textures des modèles Godot à 2048 dans le jeu (mémoire) ; 3) petites textures d'origine.
- **Recuisson** (`tools/affiner_flous/recuire.py`, lot `lot_recuit.sh`) : même géométrie et mêmes noeuds, nouvelles UV (îlots à densité égale, rangement concave serré : couverture 36–60 %), couleur et relief recuits en 4096 depuis le scan Hi3D d'origine en 8192 (Cycles OptiX, ~1 min 30 par bâtiment), marge de cuisson 48 px (pas de coutures sombres de loin), puis défloutage Real-ESRGAN (`defloute.py` : ½ → ×4 → 4096). Faits : moderne, vétuste, urbain mixte, rangée, oiseaux, mixte méditerranéen, café d'angle (Aria). Le Bloc Urbain Moyen-Oriental n'a pas pu l'être (ses murs refaits n'existent pas dans le scan) : laissé tel quel.
- **Agrandissement** (`tools/affiner_flous/agrandir_glb.py`, octets de géométrie inchangés) : textures couleur ≤ 1024 px → Real-ESRGAN ×4 (normales en bicubique) pour Pershing, Azur, Bab Atlas, McDo (Godot) ; couleur 2048 → 4096 défloutée (`--couleur-seule`) pour corner_building, hôtel Melliber, préfecture Anfa, immeuble Regraga ; toutes les textures du centre du rein. Bellevue et l'immeuble orange sont en aplats : aucun gain, laissés tels quels.
- `~/mygame/tools/sync.sh` : les deux scans Hi3D bruts dont l'atlas est déjà bien rempli (urbain mixte résidentiel-commercial, bâtiments côtiers abandonnés, 8192 à la source) passent dans la liste 4096 (HQ).
- Gain mesuré dans le jeu (px/m) : Pershing 9 → 26, Azur 16 → 42, Bab Atlas 13 → 43, McDo 11 → 21, café d'angle 7 → 16, moderne 6 → 14, vétuste 9 → 18, côtiers 12 → 24, urbain mixte rés.-com. 15 → 31.
- Sauvegardes : `~/mygame/originals/flous_avant_recuit_20261111/` (modèles Godot, sync.sh, sauvegarde scene_quality du café d'angle retirée pour que `pad_atlases.py` ne remette pas l'ancien atlas) et `assets/old/flous_20261111/` (monuments). Synchro Godot → jeu faite (collisions, KTX2), versions de loin refaites (`lods_perimes.py --refaire`).
- Planches avant/après : `comparaisons/batiments_flous_20261111/`.

## 2026-11-12 — Passage sur le nouvel ordinateur Windows
Demande de l'utilisateur : tout installer et adapter sur le nouveau PC (`MIGRATION_WINDOWS.md`).
- Machine : Windows 11, RTX 3070 8 Go, 32 Go de RAM, i7-9700K. Jeu dans `C:\dev\game`, Godot dans `C:\dev\mygame` (clones GitHub, LFS complet).
- Installés : Git + LFS, Node.js 26 LTS, Python 3.11 (numpy, pillow, opencv, scipy, scikit-image, shapely, torch CUDA), Blender 5.0.1 (5.0.0 n'est plus distribué), Godot 4.7.2, KTX-Software 4.3.2 (+ runtime Visual C++). `npm install` fait (Electron 33.4.11 extrait à la main : son installeur échoue en silence sous Node 26).
- Outils : `tools/chemins.py` regroupe les chemins (jeu, projet Godot, Blender, Godot, toktx, polices), réglables par variables d'environnement (`CITY_GAME`, `CITY_MYGAME`, `BLENDER`, `GODOT`, `TOKTX`). Adaptés : `glb_to_ktx2.py`, `lighten_kit.py` ; côté Godot `sync_to_game.gd`, `maj_depuis_jeu.py`, `visible_faces.py`, `remove_back_facade.py`, `glue_to_wall.py`, `cut_hidden_side.py`. Nouveaux `~/mygame/tools/sync.ps1`, `play.ps1` et `play.cmd` (double-clic) à la place de `sync.sh` / `play.sh` (gardés pour Linux). Les scripts ponctuels (`run_*_v2.sh`, `prepare.py` des bâtiments finis) gardent leurs chemins Linux : à corriger au cas par cas.
- Copies KTX2 (`*.k.glb`, hors git) refaites avec `tools/ktx2_build.py --jobs 3`.
- Mémoire de Claude recopiée depuis `docs/memoire_claude/` (+ note `pc-windows.md`).- Projet Godot : premier import fait (Godot 4.7.2 en ligne de commande, aucune erreur). Les 15 textures des fresques (`murals/mural_*_*.jpg`) n'étaient pas dans git et Godot ne les ré-extrayait pas des .glb : extraites des .glb et ajoutées au dépôt Godot.
- L'utilisateur confirme : tout le jeu passe sous Unreal Engine (Unreal pas encore installé ; plan dans `comparaisons/etude_videos_ia_gta_20261111/ETUDE.md`).

## 2026-11-12 (nuit) — Passage à Unreal : export de la ville, projet Casa, import
Demande de l'utilisateur : « fais le » (export de la ville pour Unreal), puis Unreal 5.8 installé : « exporte tout et fais les changements prévus », seul jusqu'à 9 h.
- **Export depuis le jeu** (`tools/unreal/`, notice `LISEZMOI.md`) : `export_ville.mjs` lance le jeu caché (Electron + protocole DevTools, `jeu_cdp.mjs`) et lui fait construire chaque tuile et chaque repère comme en jeu (zones remplacées, découpes, façades retexturées, matrices Godot), puis écrit `export_unreal/` (hors git, ~2 Go, ~9 min) : 303 tuiles en glb centrés sur leur origine, 15 repères modifiés par le jeu exportés tels qu'affichés, 237 repères posés depuis leur glb d'origine (matrice), 69 modèles répétés et 2,79 millions d'instances (mobilier, arbres), 207 matériaux décrits dans une table (images d'origine ou 151 PNG extraits, relus sur la carte graphique quand le jeu les avait libérés), cubes d'étalonnage. Crochet ajouté dans `src/props.js` (`__exportStreetProps`), `GLTFExporter` dans `scripts/vendor.cjs`.
- Contrôle sans Unreal : `apercu_blender.py` reconstruit l'export dans Blender (mosquée, corniche d'Aïn Diab : `comparaisons/export_unreal_20261112/`).
- **Projet Unreal `C:\dev\Casa`** (UE 5.8.4) : fait à partir du modèle Third Person (Blueprint) + Python, Editor Scripting, Chaos Vehicles, Water, PCG, Pose Search.
- **Import** (`import_ville.py`, lancé dans l'éditeur : `UnrealEditor.exe Casa.uproject -ExecCmds="py …"`) : étalonnage mesuré (Unreal = 100 × (x, z, y) du jeu), textures (sRGB / Masks / normales selon l'usage), matériau maître `M_Casa_Maitre` (couleur × texture, ORM, normale, UV du jeu) + une instance par matériau de la table, tuiles et repères en Nanite, instances en HISM par case de 500 m, niveau World Partition `/Game/Maps/Casa` (ciel, soleil, nuages, brume, départ du joueur). Quartier de la mosquée validé en image (`comparaisons/unreal_20261112/mosquee_3.png`), puis toute la ville lancée.
- **Personnage** (`personnage.py`) : morocco.glb importé, rigs IK générés, retargeter Manny → morocco, Animation Blueprint du modèle retargeté (21 assets), `BP_Casa_Joueur` (morocco + cet AnimBP) devient le pion du mode de jeu. Contrôle d'image : `perso_jog2.png` (le retarget reste à juger en jeu, l'éditeur n'anime pas hors du mode jeu).
- `capture.py` : capture d'écran automatique d'une vue (coordonnées du jeu) dans l'éditeur.
- **Suite (matin)** : toute la ville importée dans `/Game/Maps/Casa` : 303 tuiles (sans Nanite : sol et bâtiments simples, import 3 fois plus rapide), 15 repères traités + 237 repères depuis leur glb (182 modèles, Nanite), mer (`ambiance.py` : plan à -0,35 m, `M_Casa_Mer`). Contrôle : `comparaisons/unreal_20261112/corniche_aindiab.png`.
  - Corrigé en route : `set_material` par emplacement reconstruisait maillage + champ de distance à chaque appel (3 min par tuile) → matériaux posés en une fois ; le nettoyage des acteurs se faisait dans le niveau de démarrage (doublons) → niveau chargé d'abord.
  - **Pas encore fait** : les instances (2,79 millions d'arbres et mobiliers) : l'import a saturé la mémoire (éditeur à 22 Go). À relancer seules, avec de grandes cases : `CASA_ZONE=tout CASA_CELLULE=2000 CASA_VIDER_INSTANCES=1 CASA_ETAPES=instances` (voir `tools/unreal/LISEZMOI.md`), éditeur seul ouvert.
  - **Voiture** : S600 (et 5 autres voitures légères) mises en maillage à squelette (`voiture_squelette.py`, roues à part, `export_unreal/voitures/`), import `voiture.py`, voiture C++ Chaos Vehicles `tools/unreal/cpp/Source` (réglages de car.js, F pour monter/descendre, caméra qui traîne). Les Build Tools Visual Studio 2022 n'ont pas pu s'installer (Windows demandait une autorisation UAC) : relancer l'installation, puis `brancher_cpp.ps1`.
  - Projet `C:\dev\Casa` pas encore dans git (plusieurs Go : prévoir LFS).

## 2026-11-12 (09 h) — Unreal : C++ de la voiture compilé
- Visual Studio 2022 Build Tools installé (C++ + SDK 10.0.22621) ; `tools/unreal/brancher_cpp.ps1` compile le module Casa (ACasaVoiture, CasaControleur, CasaModeJeu) et met CasaModeJeu par défaut.
- Corrections : `GetRefSkeleton` pris sur l'asset (`GetSkeletalMeshAsset()`) en 5.8 ; la copie de `Source` ne crée plus de `Source\Source` ; collision des corps de roues coupée en C++ (Python n'expose pas les corps du Physics Asset).
- `voiture.py` lancé : SK_S600, PA_S600, SM_S600_wheel_* dans /Game/Casa/Voitures/S600.

## 2026-11-12 (10–11 h) — Unreal : jeu testé de bout en bout, voiture, personnage, matériaux
- **Lancement** : `tools/unreal/lancer_jeu.ps1` (sans ombres virtuelles Nanite : elles faisaient planter la carte graphique, DXGI_ERROR_DEVICE_HUNG).
- **Touches** : le contrôleur C++ ajoute les Input Mapping Context du modèle (IMC_Default, IMC_MouseLook) — le personnage ne bougeait pas. Maj pour courir (7,5 m/s), marche 3 m/s comme le jeu.
- **Collision** : `collision_ville.py` passe tuiles et repères en « complexe comme simple » (le personnage tombait dans le vide).
- **Voiture** : SK_S600 avait perdu son Physics Asset (lien réparé, voiture.py le repose) ; la boîte de collision de l'import faisait 2,5 m de haut (roues en l'air) → refaite au chargement en C++ sur les bornes de la caisse ; position des roues prise dans l'espace du composant. La S600 roule (70 km/h en 2 s).
- **Personnage** : l'AnimBP du modèle (squelette de Manny) laissait morocco en pose de référence (maillot étiré en pointe entre les jambes) → `UCasaAnimPersonnage` (C++) mélange Idle/Walk/Run/Jump propres de morocco.glb selon la vitesse, comme embeddedCharacter.js. `anims_morocco.py` a aussi consolidé les animations retargetées sur celles de morocco.
- **Matériaux** : 4 977 emplacements de tuiles/repères traités étaient sur le damier par défaut (liens coupés en recréant les MI) → `reappliquer_materiaux.py`.
- **Essais automatiques** : `-CasaTest` (marche, monte dans la S600, roule, captures + positions/état du véhicule dans le journal), `-CasaTour=tour.txt` (une capture par repère, `points_tour.py`, planches `planches_tour.py`). Images : comparaisons/unreal_essais_20261112, comparaisons/unreal_tour_20261112.

## 2026-11-12 (soir) — Unreal : palmiers/arbres/mobilier, roues, mer, transparents
- **Objets répétés** (2,8 M : arbres de rue, palmiers, lampadaires, poubelles, bancs, panneaux, feux, abribus) : `instances_bin.py` → `C:\dev\Casa\Donnees\instances.bin` (134 Mo) ; `ACasaInstances` (C++) les pose à l'exécution par cases de 500 m autour de la vue (distance par sorte : arbres 600 m, lampadaires 400 m, petits objets 150–200 m). 69 modèles importés (étape `modeles` d'import_ville.py).
- **Roues** de la S600 : voiture_squelette.py rapetissait chaque roue exportée après la première → la roue avant gauche sert pour les quatre (tournée de 180° à droite).
- **Mer** : masquée par `assets/map/shore.png` du jeu (plus de mer sous la ville ni dans les trémies).
- **Transparents sur Nanite** (verre, feuillage en cartes, drapeaux : cartes grises) : `nanite_transparents.py` retire Nanite de 53 meshes.
- **Clavier** : Z/Q en plus (AZERTY).
- Reste : systèmes du jeu construits au chargement et pas exportés (bâtiments détaillés, terre-pleins plantés `median`, garde-corps, école, gazon en brins) ; façades des immeubles des tuiles (atlas).
- **Systèmes du jeu exportés** (`export_ville.mjs --systemes`, crochet `globalThis.__exportables` dans main.js) → `export_unreal_systemes/` : 572 bâtiments détaillés (médina, stations), terre-pleins plantés (688 pièces : palmiers, agaves, lampadaires + pelouse/bordures en corps fixe), école (KitLayout), 19 534 éléments de garde-corps. Importés (textures, matériaux, modèles, corps du terre-plein), instances fusionnées dans instances.bin (2,81 M), bâtiments/école/garde-corps avec collision.
- `appliquer_table` d'import_ville ne tient pas juste après un import : toujours lancer `reappliquer_materiaux.py` (avec CASA_EXPORT de chaque export) après une étape d'import.
- **Façades** : les « taches grises et blanches » du tour étaient le damier affiché pendant la compilation des shaders (attente de 3 s par vue) ; avec 30 s (`-CasaTourAttente=30`), façades v3 / générées correctes (comparaisons/unreal_controle_20261112/facades). Au premier passage dans un quartier, quelques secondes de damier restent normales tant que les shaders compilent (cache DDC ensuite).

## 2026-11-12 (soir, suite) — Unreal : essais de conduite, touches du jeu, circulation, piétons
- **Essais de conduite** (`-CasaConduite=export_unreal/conduite.txt`, `parcours_conduite.py`, `ACasaEssaiConduite`) : 7 parcours de ~1,5 km dans les quartiers modélisés, sur la voie de droite ; journal [conduite] (trou / chute / blocage) + captures (comparaisons/unreal_conduite_20261112). Résultat : aucun trou sous la chaussée ; chutes dans la fente au bout des terre-pleins (trou de la tuile plus grand que la pelouse) ; Megarama : routes du réseau sous la place/parking (bordures, plateforme à 7 m) ; voiture retournée.
- **Corrections** : plancher de sécurité invisible 40 cm sous toute la terre ferme (`sol_bin.py` → Donnees/sol.bin, `ACasaSol`, sauf trémies/creux) ; voiture remise sur ses roues après 2 s sur le toit ; 43 tronçons fermés par le jeu (closedRoads, relevés en jeu → export_unreal/routes_fermees.json) exclus.
- **Touches du jeu** (`CasaReglages`) : J mode d'image, K rendu GTA IV / classique (post-traitement Unreal d'après graphics.js LOOK / LOOK_GTA4), L couleurs, G graphismes, O résolution, N son, H aide, F1 images/s, F3 performance, E/F voiture. Pas encore : M carte, P police, armes, klaxon, clignotants.
- **Circulation** (`ACasaCirculation`, d'après traffic.js) : 35 voitures autour du joueur sur Donnees/routes.bin (`routes_bin.py`), voie de droite, IDM, choix aux carrefours, 14 garées ; modèles du jeu (`voitures_trafic.py`, LOD0 seulement). Pas encore : feux, priorités.
- **Piétons** (`ACasaPietons`, d'après crowd.js) : 70 autour du joueur sur les trottoirs (bord de chaussée + 2 m), mannequins Manny/Quinn avec leur AnimBP (à remplacer par des habitants).

## 2026-11-12 — Unreal : la même lumière que le jeu three.js
- Nouvel acteur `ACasaLumiere` (tools/unreal/cpp/Source/Casa/CasaLumiere.*), posé au démarrage :
  - soleil de 15 h (l'heure fixe du jeu) : 39,6° de haut au sud-ouest, couleur (1 ; 0,92 ; 0,85), 5 lux = `sunPower` 5
    (mêmes unités que three.js 0.160 : diffus = albedo × E / π) ;
  - ciel du jeu : `overcastSky.js` recopié en HLSL (`M_Casa_Ciel` : dégradé, disque et halo du soleil, nuages qui
    défilent) sur une sphère qui suit la caméra ; atmosphère, nuages volumétriques et brume d'Unreal retirés ;
  - lumière ambiante : SkyLight sur `T_Casa_CielEnv` (ciel × 1,1 × envLight 0,55 + lumière d'hémisphère 0,5,
    calculée par `tools/unreal/lumiere_donnees.py`) ;
  - rendu final `M_Casa_Rendu` à la place du tonemapper d'Unreal : brume linéaire 150 → 1400 m, ACES de three.js
    (exposition 1,06 / 0,6), sRGB, étalonnage du jeu (ombres froides / lumières chaudes, contraste 1,15,
    saturation 1,18, vignette, grain), table de couleurs de la touche L (la vraie, `lut_mosquee.bin`), adaptation de
    l'œil du rendu GTA IV (×(0,09 / luminance)^0,35 entre 0,8 et 1,5).
- Réglages sans recompiler dans `C:\dev\Casa\Donnees\lumiere.ini` (copie : tools/unreal/lumiere.ini) : Heure, Soleil,
  Ambiance (1,12 après comparaison), Exposition, BrumeProche/Loin, CleOeil 0,21 (étalonnée sur la luminance adaptée
  mesurée dans le jeu : 0,19).
- Comparaison au même point de vue (rond-point, vue haute et vue de rue) :
  `comparaisons/unreal_lumiere_20261112/comparaison_haut.jpg` et `comparaison_rue.jpg` (haut : jeu, bas : Unreal).
  Ciel, soleil, ombres, couleurs à quelques % près. Reste différent : les fenêtres (pièces éclairées du jeu, verre bleu
  dans Unreal) et la mer, qui sont des matériaux.
- Police : pas ajoutée (demande de l'utilisateur).

## 2026-11-12 — Unreal : entrée et sortie de voiture animées, avec la portière
Demande : « ajoute l'entrée/sortie du véhicule en l'améliorant avec les vidéos » (étude du 11 novembre,
« Petit Soleil » : « Press E to drive » près de la voiture, on y court, entrée rapide, sortie accroupi à la portière).
- Portière conducteur de la S600 découpée comme la porte temporaire du jeu (`src/vehicleDoor.js`, mêmes 6 plans de
  coupe, charnière à l'avant) : `voiture_squelette.py --porte` → `export_unreal/voitures/s600_porte.glb` (origine sur la
  charnière, infos dans s600.json), importée par `voiture.py` (`SM_S600_porte`). `ACasaVoiture::Porte` + `OuvrirPorte`
  (0 → 64°, comme le jeu) ; `bArret` serre les freins pendant la sortie.
- `ACasaControleur` : « F : conduire » affiché à moins de 6 m ; F (ou E) : on court jusqu'à la portière (marche les
  3 derniers mètres), ouverture 0,45 s en se tournant vers la voiture, on s'assoit 0,7 s, fermeture 0,35 s pendant que la
  caméra passe en douceur derrière la voiture (plus court que l'entrée du jeu three.js, 3,65 s). Sortie : la voiture
  s'arrête, ouverture 0,35 s, on sort accroupi et on se relève 0,8 s tourné vers l'extérieur, fermeture 0,4 s ; côté
  passager si la place manque côté conducteur (« Pas de place pour descendre » sinon). F pendant la course annule.
- Essai automatique (`-CasaTest`) refait : entrée et sortie filmées à caméra fixe toutes les 0,3 s.
  `comparaisons/unreal_entree_20261112/entree.jpg`, `entree_sortie_zoom.jpg`, `porte_blender.jpg`.
- Reste : pas d'animation assise ni d'enjambement (le personnage glisse dans sa pose) ; pas de portière côté passager ;
  seule la S600 a une portière (les voitures de la circulation ne se prennent pas encore).

## 2026-11-12 (soir) — Unreal : lumière d'avant gardée (touche U), terre-pleins des boulevards refaits
Demande : « sauvegarde les lumières précédentes pour comparer ; change le gazon du boulevard Moulay Youssef et ses
palmiers (gazon plus naturel, palmiers de la corniche d'Aïn Diab faits par Codex) ; pareil sur les boulevards du même
modèle » ; puis « les trottoirs doivent finir avec un arc et le gazon avoir la même forme ».
- **Touche U** : lumière du jeu ↔ lumière d'Unreal d'avant (soleil d'origine du niveau, atmosphère, nuages volumétriques,
  brume, tonemapper et étalonnage d'avant). `ACasaLumiere` garde l'état d'origine du niveau au démarrage au lieu de le
  détruire ; le choix est retenu (GameUserSettings [Casa] LumiereJeu). Comparaison :
  `comparaisons/unreal_lumiere_20261112/trois_lumieres.jpg` (jeu three.js / lumière du jeu / Unreal d'avant).
- **Palmiers** (`tools/unreal/boulevards.py`, appelé par instances_bin.py) : les palmiers des Canaries des terre-pleins
  (median_palm_*, boulevard Sidi Mohammed Ben Abdellah et celui de la mosquée) et les Washingtonia du boulevard Moulay
  Youssef (moulay_youssef_palms.props.json) — 135 en tout — deviennent les palmiers de la corniche d'Aïn Diab
  (`corniche_pack_tall.glb`, 25 m pour les grands, 19 m pour les autres, comme cornicheVegetation.js).
- **Gazon** (`tools/unreal/gazon_boulevards.py`) : `M_Casa_Gazon`, l'herbe du jeu (grass.jpg) en coordonnées du monde à
  deux échelles, grandes taches d'herbe plus fraîche / plus sèche, moins saturée ; double face (les faces de la pelouse
  regardent vers le bas : un matériau à une face la rendait invisible, on voyait le ciel par le trou de la route).
  Touffes d'herbe en 3D (les touffes du jeu grass_patch_0..3, `M_Casa_Brins`) : 16 900 touffes de 28 cm sur tous les
  terre-pleins, affichées à moins de 45 m.
- **Bouts en arc** (`terre_plein_bouts.py` puis `terre_plein_arrondi.py`, import `terre_plein_import.py`) : le corps des
  terre-pleins est refait comme dans median.js, mais chaque bout est prolongé jusqu'au bout du pavé des tuiles qui
  dépassait (0,5 à 2,5 m, mesuré dans les tuiles) puis fermé par un arc (flèche ≤ 1,5 m) ; le gazon suit l'arc
  concentrique 22 cm en retrait. `comparaisons/unreal_boulevards_20261112/bouts_en_arc.jpg`, `avant_apres_youssef.jpg`.
- Reste : trois bouts où le pavé continue sur plus de 4 m (il rejoint un autre trottoir) ne sont pas prolongés ; les
  touffes ne vont pas encore dans les prolongements.

## 2026-11-12 (nuit) — Unreal : l'entrée / sortie de voiture du jeu three.js recopiée
Demande : « l'entrée sortie était mieux avant » → réponse de l'utilisateur : celle du jeu three.js.
- `UCasaAnimPersonnage` : pose d'entrée (`FCasaPoseEntree`, d'après `src/vehicleEntryPose.js`) : pose de repos, hanches à
  leur cible, buste penché (hanches/dos/torse/cou/tête, mêmes fractions), tête baissée sous le bord du toit, jambes et
  bras par IK à deux os (genoux vers l'avant, coudes en arrière, pôles du jeu), pieds tournés, mains au repos ; fondu
  de 0,16 s depuis la marche. Module AnimationCore ajouté.
- `ACasaControleur` : étapes et courbes de `src/vehicleEntry.js` : approche en marchant (≤ 2,6 m/s, par le coin si on
  est de l'autre côté), ouverture 1,50 s (main gauche sur la poignée qui suit la portière, pas des pieds), entrée
  1,50 s (dehors en se baissant, jambe droite puis gauche par-dessus le seuil, assis, main droite au cadre puis au
  volant, main gauche à la tirette), fermeture 0,65 s ; sortie : freinage (refusée au-dessus de 5 m/s), 0,80 + 1,55 +
  0,65 s (pied du dehors d'abord, redressement après le toit, main sur la poignée pour refermer), côté passager si la
  place manque. Repère et dimensions de la S600 comme `vehicleEntryLayout` (portière découpée du même endroit).
- Essai `-CasaTest` : `comparaisons/unreal_entree_20261112/jeu_essai1_zoom.jpg` (entrée), `jeu_sortie.jpg` (sortie).

## 2026-11-12 — Codex : étude de reprise de la migration Unreal
- Lecture de l'historique et des mémoires Claude, du pipeline d'export/import, des sources actives Casa et des journaux/captures existants.
- Rapport : reports/ETUDE_REPRISE_UNREAL_20261112.md. Migration déjà jouable ; priorité proposée : collisions/déplacements, entrée-sortie S600, stabilité GPU, sauvegarde du projet et validation d'une build autonome.
- Constat concret : PNJ bloqué en boucle dans le dernier Jeu.log consulté. Donnees et chargements dynamiques à vérifier pour le packaging. Police non ajoutée, conformément au choix documenté.
- Aucun changement de gameplay, aucun nouveau benchmark ni lancement d'Unreal pendant cette étude.

## 2026-11-12 (nuit) — Unreal : la mer (eau du plugin Water), image plus claire, palmiers de Moulay Youssef corrigés
Demande : « y a pas la mer, il faut la faire (un modèle d'Unreal s'il y en a), la couleur du jeu est un peu sombre, les
anciens palmiers sur le boulevard Moulay Youssef n'ont pas été supprimés ».
- **Mer** : l'ancien plan de `ambiance.py` ne faisait que 400 m de côté (plan d'1 m × 400, pas 40 km) : il n'y avait
  presque pas de mer. Nouveau maillage `tools/unreal/mer_maillage.py` : contour du rivage du jeu (assets/map/shore.png,
  courbe de niveau à 0,5 m, îlots compris, sans les trémies), triangulé, à -0,35 m, prolongé de 25 km au large côté
  nord et ouest. Matériau : l'eau du plugin Water d'Unreal (`Water_Material_CustomMesh`, instance `MI_Casa_Mer`) :
  turquoise sur les hauts-fonds, bleu au large, vaguelettes, reflets. Import `mer_import.py` ; posé par `ACasaMer`
  (C++), qui retire l'ancien plan. `comparaisons/unreal_mer_20261112/v2.jpg`.
- **Image plus claire** : exposition 1,06 → 1,24 (`lumiere.ini`).
- **Palmiers** : les nouveaux palmiers de la corniche sont en trois morceaux (pied, tronc courbé, couronne) ; chaque
  morceau était tourné au hasard, la couronne se retrouvait à côté de son tronc et faisait comme un autre palmier.
  Un seul angle par palmier (`boulevards.py`). `comparaisons/unreal_boulevards_20261112/palmiers_avant_apres.jpg`.

## 2026-11-13 — Codex : stabilisation de Casa et exécutable Windows
- Sauvegardes indépendantes sur D:\Casa-backups (avant-stabilisation-20261112 et stabilisation-20261112), inventaire et empreintes des fichiers critiques vérifiés.
- Piétons : côté du trottoir conservé au demi-tour, raccordement des rues, apparitions plus prudentes, anticipation des obstacles et RVO ; reprises sans téléportation visible, remplacement des personnages piégés seulement loin/hors vue. Arrêt des sondes dès que tout droit est libre.
- Approche de la voiture annulée si bloquée ; trafic déplacé avec sweep et curseur de route retenu en cas de collision.
- Plancher : les grandes bornes de trémie excluaient une rue voisine. sol_bin.py utilise les vraies découpes ; 656 bandes et trois tests Python passent, y compris l'ouverture des souterrains.
- Lectures binaires bornées et données externes incluses au packaging ; deux tests Unreal passent (lecteur, récompense de livraison unique).
- Son S600 : deux boucles essence existantes importées. T : première livraison de quartier, 50 DH après arrivée en S600 à l'arrêt, progression locale. Pas de police ajoutée.
- Build Windows créée : C:\dev\Casa-builds\Windows (~2,82 Gio), Jouer.cmd et raccourci Bureau « Jouer Casa - Unreal » ; licences/sons joints. Projet actif recompilé aussi.
- Vérifications dans le vrai exécutable : entrée/sortie terminée ; six parcours dans trois zones aller/retour, zéro trou/chute/blocage ; aucune erreur critique. Ce ne sont pas un trajet continu ni une validation de toute la ville.
- Profil stationnaire avec vie urbaine, 1280x720 natif et réglages réduits, après chauffe : 64,42 FPS moyens, p95 16,527 ms, p99 17,796 ms ; ~2 397 Mio de RAM. Une capture PNG est incluse dans le test. Les piétons et le trafic restent des systèmes provisoires à améliorer.
- Rapport détaillé : reports/STABILISATION_UNREAL_20261112.md ; preuves : comparaisons/unreal_stabilisation_20261112/. Aucun push réalisé par cette intervention.

## 2026-11-13 — Unreal : couleurs moins sombres
- « les couleurs sont toujours sombres » : ombres presque noires. Donnees/lumiere.ini : Ambiance 1,12 -> 1,9 (lumière du ciel, remonte les ombres), Exposition 1,24 -> 1,32. Copié dans tools/unreal/lumiere.ini et dans la version portable (Casa-builds). Luminosité moyenne de la rue 123 -> ~155, ombres (10 %) 6 -> ~29.
- Avant / après : comparaisons/unreal_couleurs_20261113/avant_apres.jpg.
- Vidéo « Character Movement Options | ALS vs GASP » (Beardgames) téléchargée et découpée : comparaisons/video_mouvements_20261113/planche_*.jpg.

## 2026-11-13 ? Codex : circulation, feux et pietons Unreal
- Feux synchronises avec les lentilles visibles, approche stable dans les courbes, reservations/priorites des carrefours, controle de sortie libre, raccords de voies courbes et acceleration progressive.
- Voitures : placement initial sans balayage depuis l'origine, hauteur selon le bas du modele et boite de carrosserie ; remplacement des voitures bloquees uniquement hors vue.
- Pietons : progression reelle sans recul du curseur, detours conserves, trottoir suivant choisi selon la continuite et attente avant de traverser une voie occupee.
- Anciens composants de decor charges dans les cellules desactives quand ACasaInstances les remplace : suppression des doubles collisions et anciens feux superposes (123 composants dans la zone testee).
- Cinq tests Unreal passent. Executable final : 161 entrees aux carrefours dont 35 a feux, aucun franchissement interdit ni reservation manquante sur le test de 90 s ; 70 pietons, 142 raccordements, trois reprises. Entree/sortie S600 terminee. Controle visuel des feux effectue.
- Profil natif 1280x720 reduit : 83,93 FPS moyens, p95 13,781 ms ; mesure locale, pas une validation de toute la ville. Contacts ponctuels et remplacements hors vue persistent et sont comptes dans le rapport.
- Build actualisee dans C:/dev/Casa-builds/Windows ; ancienne conservee dans Windows-stabilisation-20261113. Sauvegardes D:/Casa-backups/avant-circulation-20261113 et circulation-20261113. Eclairage plus clair conserve.
- Rapport : reports/CIRCULATION_UNREAL_20261113.md ; preuves : comparaisons/unreal_circulation_20261113/. Aucun push, aucune police ajoutee.

## 2026-11-13 — Unreal : mouvements du joueur de GASP (vidéo « ALS vs GASP »)
- Vidéo étudiée (comparaisons/video_mouvements_20261113) : ALS contre GASP (Game Animation Sample d'Epic). Choix : GASP, téléchargé par l'utilisateur dans C:\dev\GameAnimationSample (5.8).
- tools/unreal/gasp_installer.py : contenu de GASP copié dans Casa (Blueprints, Characters, Input... aucun fichier commun), 19 plugins ajoutés (PoseSearch, MotionWarping, Chooser, Mover, IKRig...), canaux de collision (Traversable bloquant partout : toute la ville est franchissable), tags.
- tools/unreal/gasp_morocco.py : retargeter RTG_UEFN_Morocco (mannequin UEFN de GASP -> morocco, 11 chaînes) et BP_Casa_JoueurGASP (enfant de SandboxCharacter_CMC : motion matching, enjambement / escalade, caméra GASP).
- C++ : UCasaAnimPersonnage recopie la pose du mannequin par le nœud RetargetPoseFromMesh (le mannequin GASP est animé mais caché, morocco lui est attaché) ; la pose d'entrée / sortie de voiture s'applique toujours par-dessus. ACasaModeJeu prend BP_Casa_JoueurGASP au début de la partie (-CasaAncienPerso : l'ancien personnage). Le contrôleur ne force plus les vitesses avec GASP.
- Touches GASP : Maj sprint, Ctrl marche, Espace saut / franchissement, C accroupi, E interagir (banc…), clic droit viser, R ragdoll. Z/Q (AZERTY) restent ajoutés par le contrôleur.
- Essai automatique : course, entrée, conduite, sortie OK (comparaisons/gasp_20261113/essai2_*.jpg). Premier lancement après l'ajout des plugins : matériaux gris le temps de compiler les shaders.
- Correctif : le jeu plantait à l'apparition des piétons (plugin MovieSceneAnimMixer de GASP, assertion « Subsystem » sur ABP_Unarmed). Plugin désactivé dans Casa.uproject (gasp_installer.py) ; GASP anime toujours le joueur, piétons revenus (comparaisons/gasp_20261113/sans_mixer.jpg). ABP recompilés : tools/unreal/gasp_recompiler_abp.py.
- Correctif : la souris ne tournait pas la caméra avec le personnage GASP. Les contextes de touches du modèle Third Person (IMC_Default, IMC_MouseLook) consommaient la souris et ZQSD avant ceux de GASP ; avec GASP, le contrôleur les retire et met IMC_Sandbox (la voiture lit clavier et souris directement).

## 2026-11-13 — Entrée / sortie de voiture comme la vidéo « Animated Enter & Exit System » (en cours)
- Vidéo (Houman Creates, UE 5.7, Motion Warping) découpée : comparaisons/video_voiture_20261113/planche_*.jpg. Animations : Vehicle_HeroCar_Enter_C / Exit / Loop de City Sample (squelette Manny, courbes CarDriverDoorLeftHand, SteeringWheel…HandIKAlpha). Choix utilisateur : télécharger City Sample ; en attente du projet créé par le lanceur.
- City Sample créé par l'utilisateur dans C:\dev\CitySample (107 Go). tools/unreal/city_sample_extraire.py (dans City Sample) liste les assets utiles + dépendances (4 312 paquets : animations Interacts, Gameplay/Driving, fenêtres, sons de voiture, ambiance, effets de voiture, 13 voitures) ; city_sample_copier.py les recopie dans Casa aux mêmes chemins sans rien écraser (0 conflit) et ajoute 7 plugins (ContextualAnimation, Metasound, AudioModulation, Soundscape, MotoSynth, AnimToTexture, Niagara).
- 1 et 2. Entrée / sortie : tools/unreal/city_sample_retarget.py retargete Vehicle_HeroCar_Enter_C / Exit / Loop / Enter_C_Passenger et Bench_* (squelette SK_Base) sur morocco (RTG_CSBase_Morocco, root motion coupé) et écrit CasaAnimsCS.h (trajectoire de la racine et angle de la portière d'Epic, 30 images/s). C++ CasaEntreeCS.cpp : on marche (GASP) jusqu'au point où l'animation passe à 1,5 m de la voiture, puis l'animation d'Epic est ancrée sur le siège de la S600, l'écart de départ est résorbé en 0,6 s, la portière suit celle d'Epic (44°) ; au volant, un conducteur morocco assis (Vehicle_HeroCar_Loop) reste visible dans la voiture ; sortie par l'animation d'Epic côté conducteur. Côté passager (joueur à droite de la voiture) : entrée par la droite en glissant jusqu'au volant (la S600 n'a pas de portière passager découpée). -CasaAncienneEntree : ancienne entrée par IK. Captures : comparaisons/city_sample_20261113/essai7*.jpg.
- Corrigé au passage : le corps morocco restait visible quand on montait en voiture ; hanches du conducteur à 50 cm du sol (à 61 cm la tête dépassait du toit).
- 3. Fenêtres avec intérieurs : tools/unreal/city_sample_fenetres.py met MI_Casa_Fenetre (enfant de M_Window de City Sample : pièces capturées en parallaxe, stores, lumières ; réglée pour le jour : Exposure -3,6, lumière 5200 K) sur 208 vitres de 82 repères (glass / verre / vitr / window) ; vitrages photographiques gardés ; originaux dans export_unreal/fenetres_avant.json, CASA_FENETRES_ANNULER=1 pour revenir. Captures : comparaisons/city_sample_20261113/fenetres/apres2.jpg.
- 4. Bancs : CasaBanc.cpp, E près d'un banc de la ville (instances SM_I_1wb9wup, rayon 2 m) -> Bench_Enter_C / L / R selon le côté, Bench_Loop, E ou une touche de déplacement -> Bench_Exit ; invite « E : s'asseoir ». Essai : -CasaTestBanc (comparaisons/city_sample_20261113/banc2.jpg).
- 5. Sons : CasaSonsVoiture (composant ajouté à la S600 par le contrôleur) : dérapage (départ + boucle), frein à main, pédale de frein, passages de vitesse, retour de flamme rare au lâcher d'accélérateur, bosses / suspension, chocs ; portières à l'entrée / sortie. CasaAmbiance : voitures, bus, mobylettes, camion, klaxons, sirène lointaine, dérapages lointains (15–60 m autour de l'oreille), conversations à pied, fond de vent.
- 6. Effets : fumée des pneus quand on glisse ou patine (NS_TireSmoke_Skid), fumée du capot après plusieurs gros chocs (NS_CarHood_Smoke), feux stop et de recul (lumières à l'arrière). Les 13 voitures d'Epic sont copiées dans Casa (/Game/Vehicle) mais pas encore jouables (leurs Blueprints dépendent du code C++ de City Sample).
- Corrigé (« mal orienté, mal placé, caméra très proche à l'entrée / sortie ») : caméra propre à l'entrée / sortie (derrière le personnage, côté portière, ~4 m, glisse doucement, se rapproche s'il y a un mur) au lieu de la caméra du pion qui passait dans la voiture et se collait au toit ; on marche vers la portière (GASP courait) ; l'écart d'orientation au départ est résorbé en 0,5 s ; plus d'entrée par la droite (la S600 n'a pas de portière passager qui s'ouvre : on fait le tour). Essais avec la caméra du jeu depuis trois côtés : -CasaTestCamJeu -CasaTestDepart=x,y (comparaisons/city_sample_20261113/camjeu2_*.jpg, camjeu3_droite.jpg).

## 2026-11-13 — Générateur de bâtiments casablancais (point 8 de la liste City Sample) — première version
- Méthode d'Epic (City Sample) sans Houdini : les règles de bâtiment d'Epic sont des JSON lisibles (Content/Building/HDA/Bldg/BDF/*.bdf : modules par niveau, dimensions, grammaire de façade « C|W1*|(W1-P1)|E1|…|C », suite des niveaux, couronnement). tools/generateur/generateur_casa.py les applique en Python.
- Emprises : nos immeubles-boîtes (maillages map_5osm_buildings des tuiles de la ville), lus dans les glb (composantes connexes, toit = emprise, hauteur) — couloir de 140 m autour du boulevard Mohammed V (axe OSM) : 130 immeubles.
- Bord du boulevard (44 immeubles) : étages en pièces Art déco « Chicago » de City Sample (kit CH/A copié dans Casa par city_sample_extraire / copier avec CASA_CS_DOSSIERS=Building/CH/A ; pierre blanchie : tools/generateur/art_deco_blanc.py), posées module par module selon la grammaire CHA (angles saillants / rentrants, murs et piliers répartis sur chaque façade, 4 à 8 niveaux, couronnement) : 16 493 modules ; rez-de-chaussée de 5 m en boutiques / cafés / rideaux du kit marocain (v3).
- Ailleurs dans le couloir (86 immeubles) : volumes habillés des bandes marocaines (maroc_arcs, mixte_arcs, coursives, cafe_beige…), rez-de-chaussée du kit, acrotère, toit.
- Rien n'est retiré des tuiles : les façades générées sont posées devant les murs des boîtes (80 cm pour l'Art déco : la boîte sert de cœur opaque derrière les fenêtres ; 6 cm sinon), toits au-dessus. Défaire = supprimer C:\dev\Casa\Donnees\genere_mohammed_v.json.
- Unreal : tools/generateur/genere_import.py importe genere.glb (/Game/Casa/Genere/SM_Genere_mohammed_v) et copie genere.json dans Donnees ; ACasaGenere (C++, lancé par le contrôleur) pose le maillage (avec collision) et un HISM par module d'Epic.
- Captures : comparaisons/generateur_20261113/boulevard_rue.jpg, boulevard_haut.png, plan_modules.png.

## 2026-11-13 — Corrections voiture / circulation (retours de l'utilisateur)
- « Bandes qui apparaissent » à l'entrée / sortie : la caméra d'entrée gardait son format 16/9 (bandes noires sur les côtés) -> contrainte de format coupée, champ 80°.
- Feux arrière de la S600 : halo rouge au sol trop large -> lumières de 45 cm de portée, collées au feu.
- Circulation : les S600 du trafic roulaient en marche arrière (leur maillage a l'avant en -Y, les autres modèles en +Y) -> lacet +90° pour s600 dans CasaCirculation.cpp.
- Entrée : on court vers la voiture de loin et on marche les 4 derniers mètres ; approche abandonnée après 15 s au lieu de 8 (en marchant, faire le tour de la voiture dépassait 8 s : « on ne peut pas entrer »). Essais avec la caméra du jeu depuis l'avant-droite, l'arrière et l'avant (comparaisons/city_sample_20261113/camjeu4_*.jpg).
- Le travail en cours de Codex (circulation, piétons, essais de conduite, livraison, validation, lancer_jeu.ps1…) est inclus dans ce commit à la demande de l'utilisateur (Codex arrêté depuis 00:51).

## 2026-11-13 — Piétons MetaHuman de City Sample, circulation plus fluide
- Piétons : tools/unreal/pietons_cuire.py (dans City Sample) fait tirer 48 personnages par le code d'Epic (BP_CrowdCharacter : corps 3 corpulences, tête MetaHuman, haut, bas, chaussures, cheveux) et « cuit » leurs matériaux dynamiques en instances enregistrées (/Game/Crowd/Cuits) ; liste -> Donnees/pietons.json ; city_sample_extraire.py (CASA_CS_PAQUETS) + copier les recopient dans Casa (1 599 assets) avec les animations de marche / attente (Crowd/Character/Anims/Loco). C++ CasaFoule : habille les ACasaPieton (pièces en pose recopiée du squelette de base, cheveux en cartes), UCasaAnimPieton mélange attente et marche du jeu de ce corps (FTN/FTO/FTU/MTN/MTO/MTU), cadence calée sur la vitesse. Captures : comparaisons/pietons_20261113/metahumans.jpg.
- Coût : 57,6 images/s sans piétons, 33,1 avec 40 MetaHumans ; optimisé (30 piétons, rien au-delà de 80 m, cheveux à moins de 20 m, pas de cils, mise à jour d'animation espacée) : 43,2 images/s. -CasaPietons=N pour régler. Premier lancement très long (textures 8K à préparer, une fois).
- Circulation : le décor fixe n'arrête plus les voitures (12 770 contacts qui les figeaient -> 1) ; lacet lissé dans les virages (la voiture pivotait d'un coup à chaque sommet de la route).

## 2026-11-13 — S600 réglée comme la vidéo « Chaos Vehicle Tuning » (Houman Creates, partie 8)
- Vidéo découpée : comparaisons/video_3_20261113/planche_*.jpg ; valeurs relevées sur l'éditeur (560 SEL) : 1830 kg, couple 420 N m, 5200 tr/min au plus, ralenti 700, courbe de couple 0 -> 0,15 / 700 -> 0,35 / 1000 -> 0,5 / 2000 -> 0,8 / 3000 -> 0,95 / 3500 -> 1 / 4200 -> 0,85 / 5000 -> 0,45, montée 3800, descente 1700, rapports 3,87 / 2,25 / 1,44 / 1,0 / 0,82, marche arrière 2,86, 0,4 s par passage. Appliqué à ACasaVoiture (pont final non montré : 3,27).
- Compteur comme la vidéo (vitesse km/h, rapport, régime) en haut de l'écran en voiture, touche V pour le cacher ; journal [compteur] chaque seconde. Essai : 1re jusqu'à ~45 km/h et 3500-3800 tr/min, 2e à ~3000 tr/min, 56 km/h en ~5 s.
- « Le jeu beugue trop » : chaque apparition de piéton chargeait un MetaHuman en plein jeu (34 « Waiting for skinned assets », blocages jusqu'à 17,7 s). Les 16 premiers piétons (femmes et hommes en alternance) sont maintenant préchargés au démarrage (+21 s de chargement, une fois) et seuls eux apparaissent : images de plus de 100 ms 27 -> 3, p99 84 -> 30 ms, médiane 13 ms (CasaValidation, 1600x900). -CasaVariantesPietons=N pour en charger plus. Retour aux anciens piétons : -CasaAnciensPietons (raccourci « Jouer Casa (anciens piétons) » sur le Bureau).

## 2026-11-13 — Conducteur assis et portière détectée (retour de l'utilisateur avec capture)
- Conducteur vu en roulant : tourné de 90° (face à la portière passager) et la tête au-dessus du toit. La boucle « Vehicle_HeroCar_Loop » retargetée ne gardait pas l'orientation de fin d'entrée -> le conducteur est figé sur la dernière image de l'entrée (Enter_C, la pose déjà vue correcte juste avant) ; composant toujours animé (AlwaysTickPoseAndRefreshBones) et pose remise à chaque image si Unreal recrée l'instance d'animation.
- Portière : au lieu de plans de coupe approximatifs, tools/unreal/voiture_squelette.py --porte détecte la vraie portière conducteur sur le modèle détaillé (assets/cars/mercedes_s600.glb, îlots de maillage dans la zone de porte : silhouette latérale + profondeur), puis reprend exactement ces faces dans la S600 légère (cadre de vitre compris, pas de bout de toit ni de montant) ; charnière = bord avant de la peau extérieure (87,3 / -90,7 / 56,3 cm). Ancienne méthode : --porte-plans. Analyse des îlots : tools/unreal/porte_ilots.py.
- Captures : comparaisons/city_sample_20261113/porte/ (ouverture pendant l'entrée) et conducteur_*.jpg.

## 2026-11-13 — Sons de la voiture (vidéo « Vehicle Sound System ») et base de voitures modulaire (vidéo « Modular Vehicle System »)
- Vidéos (Houman Creates, parties 9 et 11) découpées : comparaisons/video_sons_20261113/, comparaisons/video_modulaire_20261113/.
- Sons : contact mis quand on prend le volant (démarreur City Sample selon la voiture : Sedan, SportsCar, Hatchback…), le moteur « prend » ~0,9 s après ; contact coupé à la sortie (son de coupure, le moteur s'éteint en 0,6 s). Boucles moteur ralenti / charge mélangées selon le régime (comme le Map Range de la vidéo) et accordées sur le régime ; crissement en boucle tant qu'on tient le frein à main en roulant, hauteur selon la vitesse. Banques sport et diesel importées dans Unreal (tools/unreal/import_sons.py).
- Base modulaire : une seule voiture C++ (ACasaVoiture, l'équivalent du BP_Base_Chaos_Vehicle de la vidéo) et une fiche par modèle (Donnees/voitures/<nom>.json, faite par tools/unreal/voitures_fiches.py depuis voitures_fiches.json + les mesures de voiture_squelette.py) : maillage, physique, roue (rayon mesuré), portière + charnière, siège du conducteur, dimensions, feux, caméra, masse, couple, régime, rapports, traction, banque moteur, sons de contact. L'entrée City Sample, le conducteur assis, les feux et la fumée lisent la fiche.
- Cinq voitures : S600, Tesla Model S, Ferrari FF, Lamborghini Gallardo, Aventador (voiture_squelette.py généralisé : LOD retirés, portière NOMMÉE du modèle détaillé — detach_door_L_… — recalée par les roues, + sa vitre ; S600 : détection par îlots comme avant ; aucune face qui dépasse la portière en longueur). Contrôle : comparaisons/voitures_modulaires_20261113/portes_v3.jpg. voiture.py : CASA_VOITURE=<nom>.
- On peut prendre n'importe quelle voiture de la circulation qui a sa fiche (F / E à côté) : elle sort de la circulation et devient une voiture conduisible du même modèle. -CasaVoiture=<nom> : voiture de départ.

## 2026-11-13 — Voitures : limites réglées (taxis, ailette Lamborghini, peinture, portes en ciseaux)
- Taxis conduisibles : petit taxi (Logan, diesel, porte détectée par la boîte de ses îlots `porte_boite`) et grand taxi (Lodgy, modèle d'un seul tenant : contour de portière tracé sur la vue de côté `porte_contour`). Fiches dans tools/unreal/voitures_fiches.json (toit sans l'enseigne). Les taxis de la circulation se prennent aussi.
- Ailette d'entrée d'air des Lamborghini : elle ne part plus avec la portière (`porte_limite` : contour hors duquel rien ne suit la portière ; Gallardo : `porte_sans_cloisons`, plaques perpendiculaires à l'arrière de la portière).
- Peinture : LA cause du gris taché était que les matériaux des caisses (maillage à squelette) n'étaient pas marqués « utilisés avec un maillage à squelette » → matériau gris par défaut en jeu. tools/unreal/peinture.py les marque et crée M_Casa_Peinture (couleur en paramètre) ; CasaPeindre (C++) remplace la body_paint par une instance dynamique colorée. Chaque fiche a ses couleurs (Aventador orange, Gallardo jaune, Ferrari rouge…), la circulation tire une couleur par voiture (palette de Casablanca) et la voiture prise garde sa couleur. Le grand taxi garde sa texture (damier, logo).
- Aventador : portes en ciseaux (fiche `"ouverture": "ciseaux"`, la portière monte de 72°).
- voitures_cote.py : la vue de côté tourne la voiture par le centre des boîtes des roues (origines à 0 sur les taxis) ; voiture_squelette.py aussi.
- Essais en jeu : Aventador (ciseaux, orange), petit taxi, grand taxi, Tesla rouge prise dans la circulation. Images : comparaisons/voitures_modulaires_20261113/ (portes_taxis_v1.jpg, ailette_avant_apres.jpg, essai_*.jpg, aventador_ciseaux.png).

## 2026-11-13 — Circulation : les roues tournent

- Les voitures de la circulation étaient d'un seul bloc, roues comprises : leurs roues ne tournaient pas.
- `tools/unreal/voitures_trafic.py` importe désormais chaque carrosserie sans roues (`SM_<nom>`) et les quatre roues à part (`SM_<nom>_wheelfl/fr/rl/rr`, ramenées à l'origine pour tourner sur leur axe). Les centres et le rayon vont dans `C:\dev\Casa\Donnees\trafic_roues.json`. Relancer avec `CASA_REFAIRE=1`, puis `peinture.py`.
- `ACasaCirculation` attache les quatre roues à chaque voiture et les fait tourner selon la distance parcourue (angle = distance / rayon). La rotation n'est mise à jour qu'à moins de 150 m du joueur.
- Lenteur : le jeu était lancé depuis l'éditeur (`-Editeur`), plus lent que la version autonome, qui datait d'avant les voitures modulaires. Version autonome reconstruite (`construire_windows.ps1`) : C: était plein (1 Go), CitySample déplacé sur D:\dev\CitySample (scripts mis à jour) ; `-IgnoreCookErrors` (2 ABP d'exemple GASP exigent MovieSceneAnimMixer, désactivé exprès) ; le script copie maintenant `C:\dev\Casa\Donnees` à côté du jeu (fiches des voitures, roues, piétons manquaient dans la version autonome).
- Images : `comparaisons/roues_trafic_20261113/`.

## 2026-11-13 — Circulation : conduite plus fluide

- Les voitures de la circulation conduisaient par à-coups et prenaient des virages bizarres. Trois causes dans `CasaCirculation.cpp` :
  - les rues sont des lignes brisées : chaque angle était pris d'un coup et le décalage de voie sautait à chaque sommet → tronçons rééchantillonnés tous les 2 m et lissés au chargement (extrémités fixes) ;
  - la voiture pivotait sur son centre avec un retard (lacet lissé) et semblait glisser → le cap suit maintenant la corde essieu arrière → essieu avant sur le trajet (1,4 m devant et derrière), à travers les virages ;
  - chaque carrefour était pris à 18 km/h, même tout droit → vitesse de virage selon le rayon (accélération latérale 2,8 m/s², entre 4 et 15 m/s), freinage plus doux à l'approche.
- `Point()` cherche le segment par dichotomie (plus de points après lissage).
- Images : `comparaisons/conduite_trafic_20261113/`. Version autonome reconstruite.

## 2026-11-13 — Intérieurs des fenêtres désactivés

- À la demande de l'utilisateur, l'effet City Sample des pièces visibles derrière les vitres est retiré (85 bâtiments, `CASA_FENETRES_ANNULER=1`). Noté dans A_FAIRE.txt pour plus tard.
- Captures vues d'en haut, de Val d'Anfa au mall (6 vues échelonnées sur 3 km, à ~250 m de haut) : `comparaisons/val_anfa_mall_20261113/` (planche_2_5.jpg pour les vues 2 à 5). Tour : export_unreal/tour_val_anfa_mall.txt.

## 2026-11-14 — Murs de Val d'Anfa (tracés de l'utilisateur)

- Comparaison jeu three.js / Unreal sur les mêmes vues (Val d'Anfa → mall) : `tools/unreal/vues_jeu_tour.mjs`, images `comparaisons/val_anfa_mall_20261113/cote_a_cote/`. Écart principal : les arbres semés sur les pelouses des parcs (`src/vegetation.js`, autour du joueur) ne sont pas dans l'export Unreal → noté dans A_FAIRE.txt.
- Clôture de l'hôtel (`tools/hotel_cloture`, tracé rouge/vert de l'utilisateur) : mur à 2,5 m (muret 1,25 m + panneau), végétation ~6 m derrière (petits arbres tree_0 et buissons, posés comme instances Unreal : `_vegetation_cloture.json`) — l'Ixora agrandi ×7 ne donnait que de grandes feuilles éparses.
- Mur méditerranéen : bougainvillée sur toutes les travées (sauf tour-porte et portail), feuillage magenta (texture recolorée) ; les deux bouts entrent de 0,3 m dans la façade de l'hôtel (écarts de 0,5 et 1,5 m avant).
- Nouveau : mur blanc à gradins un peu vieux (`tools/mur_foret` : traits.py SIFT + projection du tracé rouge, plan.py, build.py → `assets/mur_foret/mur_blanc.glb`, 279 m, travées 2,2–2,9 m) et forêt de petits arbres derrière (456 arbres + 460 buissons dans `instances.bin` via `tools/unreal/foret_mur_blanc.py`). Pas encore dans le jeu three.js.
- Unreal : `tools/mur_foret/import_unreal.py` (éditeur) réimporte les repères au même chemin, vide d'abord leurs anciens matériaux, pose le mur blanc ; puis `nanite_transparents.py` (Nanite ne dessine pas les feuilles translucides : c'est pour ça qu'aucune plante du mur n'apparaissait).
- Images : `comparaisons/murs_valanfa_20261114/` (rue/, med5/).

## 2026-11-14 — Vues verticales Val d'Anfa → mall

- 24 captures caméra droit vers le sol (400 m de haut, 8 colonnes × 3 rangs, ~3,9 km × 1,2 km), droite de l'image = vers le mall : `comparaisons/val_anfa_mall_haut_20261114/` (`mosaique.jpg` assemblée, `planche_*.jpg`).
- Outils : `tools/unreal/tour_vue_haut.py` (points → `export_unreal/tour_val_anfa_mall_haut.txt`, lancé avec `-CasaTour=… -CasaTourAttente=15`), `tools/unreal/mosaique_vue_haut.py`.
- Une vue d'ensemble à 2 km est inutilisable (brouillard) : retirée.

## 2026-11-14 — Mise à jour Codex (voitures) + corrections murs / voitures enfoncées

- Version autonome reconstruite avec les changements de Codex (roues par position, asphalte/trottoir, boîtes du trafic, direction lissée) : `construire_windows.ps1` (le « code 1 » final vient de robocopy, pas d'erreur). Essai `-CasaTest` passé ; un plantage mémoire à la fermeture du jeu (après « Game engine shut down », `MallocBinnedCommon`) vu une fois, sans effet en jeu — à surveiller.
- **Voitures enfoncées dans l'asphalte** (circulation, surtout garées) : elles étaient posées sur le bas de la carrosserie alors que les roues séparées descendent plus bas (S600 ~21 cm). `CasaCirculation` : `FRouesModele::Bas` = point le plus bas carrosserie + roues, utilisé à l'apparition, au suivi du sol et quand le joueur prend la voiture.
- **Mur blanc + forêt** (`tools/mur_foret/plan.py`) : mur 1,9–2,45 m (avant 2,2–2,9), arbres plus petits (tree_0 ×0,42–0,58, avant 0,55–0,78), clairières (densité modulée par un bruit lisse) : 334 arbres / 576 buissons.
- **Mur méditerranéen** : bougainvillée moins rose — bractées pourpre-magenta plus sombres en taches sur le feuillage vert, et une plante sur deux environ reste l'Ixora vert (planche du mur fortifié).
- **Clôture de l'hôtel** : le grillage alpha (fil de 4 px) n'apparaissait pas dans Unreal → panneau perforé opaque sombre (`tools/hotel_cloture/panneau_perfore.py`), cadres plus épais, muret 1,38 / panneau jusqu'à 2,4 / poteaux 2,5 m (proportions de la planche, hauteur 2,5 m gardée) ; derrière, une haie pleine de deux rangs de buissons (3 et 4,7 m du mur) au lieu de troncs d'arbres.
- Étape `zone` de `hotel_cloture/build.py` en panne sous Windows (shapely absent de Blender) — inutile ici (emprises inchangées).
- Images : `comparaisons/murs_valanfa_20261114/corrige/` et `corrige2/` (clôture finale).

## 2026-11-14 — Mur végétalisé, mur blanc prolongé, 8 escaliers de la corniche (traits rouge / jaune / bleu de l'utilisateur)

- Calage : la capture annotée de l'utilisateur est la vue verticale `r1_c01` (SIFT, 694 points) → traits en coordonnées du jeu (`tools/corniche_escaliers/calage.json`, `traits_px.json`) ; `controle.py` les redessine sur la vue.
- **Jaune** : le mur blanc à gradins (`tools/mur_foret/plan.py`) est prolongé dans son axe de 9,56 m jusqu'à la façade du complexe à terrasses (emprise : `tools/corniche_escaliers/emprise.py`), 0,3 m dedans.
- **Rouge — mur végétalisé** (`tools/mur_vegetalise` : plan.py, textures.py, batiments.py, build.py, vue.py ; planche `reference.png`) : 289 m autour de l'îlot, les deux bouts collés à la façade est du complexe, angles en arcs (rayons 5,9–7 m), coupé dans les deux immeubles de la carte qu'il traversait (il s'arrête dans leurs façades). Enduit à la chaux écaillé (salissures au pied), chaperon fin, piliers de pierre beige, portail de fer forgé noir à barreaux irréguliers côté boulevard, fenêtre grillagée avec appui de pierre, coffret électrique, interphone, retrait couvert de lierre ; au-dessus, bougainvillée pourpre, lantana jaune et orange, feuillage vert (Ixora teinté) ; derrière, haies, petits arbres et palmiers (instances Unreal, jamais dans l'emprise d'un bâtiment — sinon ils finissent sur les toits).
- **Bleu — escaliers vers la plage** (`tools/corniche_escaliers/build.py`, planche `planche_escalier.png`, affiné depuis le modèle du 2026-11-11) : la promenade (0,17 m) est plus basse que la dune (1–1,6 m) → chaque escalier part de la ligne de la haie (la haie `tree_11` et ses ixoras `tree_9` retirés sur 20 m) et monte au niveau du sable relevé sur place (5–7 marches de ~16 cm, giron 34 cm, nez sombres), palier de 6 m ; à gauche massif surélevé avec arbre et arbustes fleuris, banc de béton devant ; à droite jardinière de béton vieilli avec haie taillée dessus, gravier et agaves au pied ; clôture beige inclinée à l'arrière, ouverte au droit des marches. 8 escaliers (u = 124 (rectangle bleu), 500, 875, 1225, 1600, 1950, 2225, 2700 m), au milieu entre deux bancs, loin des pergolas et carrefours, là où il y a vraiment du sable (relevé dans les dunes).
- Unreal : `tools/unreal/foret_mur_blanc.py` lit aussi `mur_vegetalise/instances.json` et `corniche_escaliers/instances.json` (poses à hauteur et lacet absolus, retraits par polygone) ; `tools/mur_foret/import_unreal.py` prend la liste `CASA_IMPORT_URLS` et pose les nouveaux acteurs une fois. La haie haute `tree_11` commence ~0,55 m au-dessus de son origine (compensé sur les jardinières).
- Le rose de la capture (la clôture de l'hôtel) n'était pas mentionné : inchangé. Pas encore dans le jeu three.js.
- Images : `comparaisons/mur_vegetalise_20261114/`, `comparaisons/corniche_escaliers_20261114/`.
- Corrections (l'utilisateur : plantes qui volent, escaliers à fermer, bâtiments de l'îlot à supprimer) :
  - les 6 bâtiments de la carte dans l'îlot (ou traversés par le mur) sont retirés de la tuile `export_unreal/tuiles/tile_-5_-2.glb` (triangles rendus dégénérés : `tools/mur_vegetalise/vider_ilot.py`, original en `.bak-20261114`) ; le mur fait de nouveau tout le tour ;
  - clôture inclinée aussi en travers du haut des marches ; haie de la jardinière modélisée dans l'escalier ;
  - les haies tree_10 / tree_11 **ajoutées** par nos plans apparaissaient à plus de 10 m de haut dans Unreal (les données disaient 0,2 m ; les haies d'origine sont au sol ; cause non trouvée) → toutes modélisées à part, parallèles au mur le plus proche (`tools/unreal/haies_glb.py` → `assets/{mur_foret,hotel_cloture,mur_vegetalise}/haies.glb`) ; les instances ne servent plus qu'aux arbres, palmiers, ixoras ;
  - réimporter un glb laissait l'acteur du niveau sans maillage (escaliers invisibles) → `import_unreal.py` supprime l'acteur et en pose un neuf ; réimporter une tuile perdait ses matériaux → `tools/unreal/reparer_tuile.py`.
- Plantes à placer à la main dans l'éditeur : `tools/unreal/creer_plantes_bp.py` → `/Game/Casa/Plantes/BP_Palmier_Dattier, BP_Palmier_Corniche, BP_Palmier_B, BP_Arbre, BP_Buisson_Fleuri, BP_Haie_Basse, BP_Haie_Haute, BP_Agave`.
- Images finales : `comparaisons/mur_vegetalise_20261114/jeu6/`.

## 2026-11-14 — Mur végétalisé du GO SLOW (arbres posés par l'utilisateur dans l'éditeur)

- L'utilisateur a posé 8 `BP_Arbre` comme repères (`tools/unreal/lire_plantes_posees.py` → `plantes_posees.json`) : mur du GO SLOW au GO SLOW, le 2e arbre = le portail ; puis « le mur doit suivre la forme du trottoir ».
- `tools/mur_vegetalise/trottoir.py` : bord de l'îlot libre entre chaussées / trottoirs / piste du pourtour (tuiles d'origine `.bak-20261114`, rues intérieures exclues, encoches refermées), à 0,3 m ; côté GO SLOW (pas de trottoir) tracé droit par les arbres 6 → 7 → 8 ; les deux bouts entrent dans le GO SLOW. 1 521 m.
- `plan.py` / `build.py` / `batiments.py` acceptent `MUR_SITE=go_slow` (sorties `*_go_slow`) ; sections « sobres » (moins de plantes) hors des 45 m fleuris après le portail ; 356 plantes, 1 790 haies modélisées (`haies_glb.py`), 299 arbres + 66 palmiers en instances.
- Enclos vidé : `tools/mur_vegetalise/vider_tuiles.py` (tous les enclos, depuis les originaux : bâtiments + pour le GO SLOW chaussées, chemins, marquages, trottoirs), instances retirées dans l'enclos (`retirer` `'*'`), routes 11263 / 11266 / 11674 fermées (`routes_fermees.json` → `routes_bin.py`). Les 8 arbres repères supprimés du niveau (`CASA_SUPPRIMER`).
- Éditeur : `tools/unreal/charger_quartier.py` (à coller dans « Cmd » : `py C:/dev/game/tools/unreal/charger_quartier.py`) charge la corniche du GO SLOW au mall et y pose la caméra.
- Reste à comprendre : depuis certains points de vue, une rangée lointaine d'origine de la corniche (palmiers + haies) apparaît très haut dans le ciel (vue `003_gs_retour`) ; peut-être les HLOD du World Partition (couches `Casa_HLODLayer_*`) construits sur d'anciens acteurs. Images : `comparaisons/mur_go_slow_20261114/`.

## 2026-11-15 — Pont vers la maison sur l'eau, grand grillage + forêt, plus de blocs de haie, asphalte three.js

- **Pont** (`tools/pont_maison` : textures.py, plan.py, build.py ; planche `reference.png`) affiné depuis le « pont en ruine » : pierre de taille propre (assises de 0,5 m, chaux fondue, pas de pixels ni d'éboulis), dans l'axe de la jetée de la carte, du bord de la promenade (u ≈ 2554, juste après la pergola) à la maison sur l'eau : entrée à piliers + portail en fer, rampe 1:12 au-dessus de la plage, 15 arches de 8,2 m, escalier vers la plateforme de la maison (quai de pierre, dallage, parapet ; même pierre). L'ancienne jetée de la tuile est retirée sous le pont et autour de la plateforme (`vider_tuiles.py`, site « pont »).
- **Grillage vert** (`tools/grillage_foret` : plan.py, build.py) le long des 22 arbres posés par l'utilisateur (4,45 km, 73,5 ha) : soubassement béton, barreaux recourbés vers l'extérieur, poteaux 60×60 (d'après `grillage_vert_paysager`), 7 morceaux. Forêt en bande de 1 à 21 m derrière (4 667 petits arbres, 3 892 buissons fleuris), intérieur entièrement vidé (bâtiments, routes, marquages, trottoirs, mobilier ; 62 routes fermées).
- **Plus de blocs de haie** (l'utilisateur : « le truc carreau ») : `haies.glb` retirés du niveau ; les haies tree_10/11 de nos plans deviennent des buissons fleuris tree_9 (`foret_mur_blanc.py`) ; jardinières des escaliers : buissons au lieu de blocs.
- **Asphalte** (`tools/unreal/asphalte.py`, `asphalte_reglages.py`) : nouveau maître `M_Casa_Asphalte` pour l'instance des rues `M_102865n` — photo repliée sur sa bande centrale (V 0,3–0,7, comme `retexture.js`), normale/rugosité de détail ×8×4, grain/huile/plaques de fonte dans le monde (comme `surfaceFx.js` streetWorld). Normale de détail à 0,15 (à 0,8 : losanges clairs/sombres, les UV des tuiles changent d'orientation entre triangles), teinte grise froide.
- Repères de l'utilisateur (22 arbres + buisson) supprimés du niveau. Images : `comparaisons/pont_maison_20261115/`, `comparaisons/pont_grillage_20261115/`.
- Toujours ouvert : rangées de plantes qui apparaissent en l'air au loin (corniche, buissons) — à traiter ensuite.

- 2026-11-15 : build Windows complète avec les mises à jour véhicules de Codex (IK, portes, volant, feux) + pont, grillage/forêt, asphalte ; jeu lancé (C:\dev\Casa-builds\Windows\Casa.exe).

- 2026-11-15 : murs invisibles corrigés. Les meshes réimportés (tuiles, murs, grillage, pont, escaliers) avaient une collision par défaut : passés en collision exacte (tools/unreal/collision_ville.py). 98 grands repères Nanite avaient une collision prise sur le repli simplifié : repli complet (tools/unreal/collision_nanite.py). Le béton du grillage partait de travers (point() de tools/grillage_foret/build.py, searchsorted side=right). Réglages appliqués aussi à chaque import (import_unreal.py, collision_exacte). Le robot de conduite relève chaque choc ([choc], CasaEssaiConduite). Résultats dans comparaisons/murs_invisibles_20261115.

- 2026-11-15 (soir) : grillage recalé derrière les trottoirs (plan.py : chaussées/trottoirs des tuiles d origine soustraits ; 4 routes rouvertes), forêt plus dense (rang avant 1,7 m de petits arbres touffus + buissons). Mur du GO SLOW +0,7 m sans végétation. Mur de Gusto refait d après la photo (build.py -- mur_grille : muret 0,75 m + grille grise, arbres élancés + buissons, _vegetation_mur.json). Les tuiles réimportées n étaient plus affichées ni solides (acteurs sans maillage, 4 doublons par tuile) : tools/unreal/reposer_tuiles.py, et import_unreal.py replace désormais les acteurs. Conduite finale : 0 trou, 0 chute, grillage jamais touché.

- 2026-11-15 : mur invisible au café Aria : collision Nanite à repli complet étendue à TOUS les repères (Reperes + ReperesTraites, 71 de plus ; le café est un mesh de 1 m agrandi x33, d où un repli très grossier). tools/unreal/collision_nanite.py.

- 2026-11-15 (nuit) : Camaro 1970 Pro Touring (Codex, resultats_codex/camaro_1970_3mo, gardée telle quelle) = voiture principale. tools/camaro/nommer_roues.py (pièces des roues -> WheelFL..RR) -> voiture_squelette.py --porte -> voiture.py (CASA_VOITURE=camaro_1970) ; fiche voitures_fiches.json (V8 610 Nm, 6 rapports, propulsion) ; banque son copiée de la Ferrari FF ; CasaModeJeu.cpp : la S600 posée dans le niveau est remplacée par la Camaro (-CasaVoiture=<nom> pour une autre). Complexe café + villa balnéaire v3 (tools/complexe_balneaire/modeliser_v3.py, d après la v2 de Codex) : villa posée au sol derrière le café, fenêtres plus grandes et à l endroit sur le dos, soubassement + haie 1 m, massifs fournis ; 1,85 M -> 274 k triangles, palmiers à part (palmiers.json) ; assets/complexe_balneaire/complexe.glb, rendus comparaisons/complexe_balneaire_20261115. Pas encore placé.

- 2026-11-16 : flou de mouvement coupé (roues floues ; CasaReglages.cpp). Mur du GO SLOW à 3,6 m partout, sans gradins. Mur de Gusto : deux rangs serrés de grands arbres touffus (11-14 m) + petits arbres au pied. Grillage : routes qui entrent dans l enclos ou y aboutissent fermées et leur chaussée effacée (64 tronçons, vider_tuiles chaussee_effacee), tracé jamais sur un trottoir restant (contrôle tools/grillage_foret/verif_trottoir.py : 0,8 m sur 4,5 km), forêt sans buissons à fleurs, arbres plus petits. Portails des murs végétalisés : tôle pleine derrière les barreaux.

- 2026-11-16 (nuit) : asphalte en coordonnées du monde (UV + normale espace monde : relief sans losanges), grandes variations, rapiéçages, teinte plus sombre (asphalte.py, asphalte_reglages.py). Vidéo Gorka Games « GTA in UE5 » (comparaisons/etude_video_20261116/ETUDE.md) -> points 4-7 : fond sonore de circulation selon les voitures proches (CasaAmbiance), klaxon H et passants qui fuient (klaxon, voiture qui fonce ou frôle ; CasaPietons/CasaControleur), joueur GASP sans strafe + caméra proche (tools/unreal/gasp_libre.py), brouillard volumétrique léger + contraste 1,08 en mode jeu (CasaLumiere). 931 acteurs en double supprimés du niveau (tools/unreal/dedoublonner.py ; tuiles x4). construire_windows.ps1 ferme Casa.exe avant la build (un jeu ouvert empêchait la copie du .ucas).

- 2026-11-16 (matin) : mur méditerranéen remis ; le mur « collé à Gusto, rond-point de l hôtel Suisse » = la clôture -> style photo (muret + grille + buissons denses sans tronc, intérieur vidé des palmiers). Long mur du GO SLOW : plantes et hauteurs d origine rendues (+ tôle derrière le portail). Petit mur collé au GO SLOW (tools/go_slow, GO_SLOW_MUR_SEUL=1) : 5,2 m, sans panneau végétal. Grillage : boulevards rouverts (on n efface que les rues dedans ou les bouts < 60 m), forêt en couronnes de tree_0 sans tronc (foret_mur_blanc arbres_sans_tronc). Marquages lissés de Codex (10 nov) greffés : tools/marquages_lisses/extraire.py -> 82 GLB, anciens masqués (tools/unreal/marquages_lisses.py, M_Casa_Invisible). Cause des doublons trouvée : import_ville.py rejouait tout son import quand un autre script l importait (corrigé, __main__) ; 4 tuiles du centre réabîmées réimportées, 628 copies retirées.

- 2026-11-16 (midi) : mur de Codex collé au GO SLOW remis (motif végétal 4,4 m) ; long mur du GO SLOW : tronçon le long de la corniche (GO SLOW -> portail, 648 m) uni 3,2 m sans plantes ni arbres, portail fleuri + tôle comme le 14 nov ; haies du mur méditerranéen reposées (version du 14 nov) ; longs murs/grillage/escaliers sans Nanite (affichage grossier en jeu : plantes absentes, portail en triangles ; tools/unreal/murs_sans_nanite.py, import_unreal le fait aussi) ; grillage : ouverture 6 m (crans gommés), 0 m sur trottoir ; marquages lissés retirés, anciens remis (tools/unreal/marquages_retour.py). Arrondi des angles aigus (tools/marquages_arrondis/arrondir.py) prêt, calcul arrêté faute de mémoire.

- 2026-11-16 (après-midi) : grillage : un trottoir à cheval sur le grillage n est plus effacé (seulement s il est entièrement dans l enclos ; vider_tuiles), le grillage repose dessus au lieu d être au bord de la chaussée ; esplanades/pistes (map_5osm_areas) intérieures effacées.

- 2026-11-16 (soir) : grillage : bouts de trottoir des rues effacées (arrondis de carrefour, 3 m) effacés aussi -> plus de crans aux débouchés ; vider_tuiles : règles par zone (trottoirs d enclos : seulement entiers dedans). Pack de voitures de Codex dans le trafic : BMW M8, Mercedes A45, Honda Civic, Ford Fusion, Mercedes CLS55, Lada, Alfa Romeo SZ, Camaro (tools/trafic_pack/preparer.py : avant d après les clignotants, roues trouvées par coins ; voitures_trafic.py CASA_PACK=1 ; CasaCirculation Defs). Logan et Avatr écartées (roues non trouvées / trop lourde).

## 2026-11-16 (après-midi) — lignes de route : seulement les angles aigus arrondis ; voitures City Sample ; tram reporté
- `tools/marquages_arrondis/arrondir.py` corrigé : traits séparés par les sommets communs du maillage (deux lignes qui se croisent
  restent deux traits) ; axe d'un trait = les deux moitiés du bord de même longueur qui se suivent au plus près (un V aigu était
  mal coupé) ; « anneau » dont les bouts se touchent traité comme un trait ouvert. Résultat : 204 tuiles, **915 traits arrondis**
  (au lieu de 23 806 : seuls les vrais coins aigus changent), 81 GLB dans `assets/marquages_arrondis`, importés et posés
  (import_unreal, CASA_IMPORT_URLS), anciens marquages masqués (`CASA_MARQ=assets/marquages_arrondis marquages_lisses.py`,
  correction : `load_asset` au lieu de `does_asset_exist` au démarrage du commandlet). Contrôles : comparaisons/routes_20261116/
  (v_zoom3.png, tuile_large.png, echantillon_arrondis.png).
- Voitures City Sample du trafic : l'étiquette de cuisson PAL_CitySample n'était pas prise en compte ; les 65 maillages sont copiés
  dans `/Game/Casa/Trafic/CitySample/<véhicule>/` (dossier toujours cuit, `tools/unreal/copier_city_sample.py`, 593 Mo) et
  `CasaCirculation.cpp` les charge de là. Vérifié en jeu : chargés (7 véhicules sans version « No_Wheel » gardent leurs roues fixes).
- Tram (lignes T1–T4) : absent d'Unreal ; noté dans A_FAIRE.txt, reporté à la demande de l'utilisateur.

## 2026-11-16 (soir) — complexe balnéaire posé près du West L.A ; piétons cuits
- Zone tracée en rouge par l'utilisateur sur la vue de dessus (comparaisons/cafe_west_20261116/000_zone_haut.png) :
  `tools/complexe_place/zone.py` (pixels -> jeu), `plan.py` (zone vidée sans l'avenue, tronçon 17586 fermé, complexe façade
  vers l'avenue, centré le long d'elle, sol -0,02), `poser.py` (Blender : complexe.glb -> complexe_place.glb en coordonnées
  du jeu), `plan_vue.py` (plans de contrôle plan_zone/plan_vide/plan_apres.png).
- Tuile tile_-3_-1 vidée (4 bâtiments, route en U, chemins ; vider_tuiles.py + ../complexe_place/plan.json), réimportée,
  reparer_tuile + marquages arrondis remasqués ; instances (arbres, lampadaires…) retirées dans la zone
  (foret_mur_blanc.py AUTRES + complexe_place/instances.json) ; routes_fermees.json clé complexe_20261116.
- Piétons : les MetaHumans de City Sample (/Game/Crowd) n'étaient pas cuits (piétons sans corps dans la version autonome) :
  DefaultGame.ini reçoit les 40 dossiers utilisés par Donnees/pietons.json (maillages, visages, cheveux, liaisons, Cuits,
  Anims/Loco) ; la règle AssetManagerSettings du matin (inutile) est retirée.
- Palmiers du complexe (assets/complexe_balneaire/palmiers.json, 16) posés en instances tree_8 (complexe_place/instances.json
  'poses', échelle = hauteur/12). Correction foret_mur_blanc.py : les 'poses' de tree_8 ne prenaient que la 1re des 7 pièces du
  palmier (couronne qui flottait) ; toutes les pièces maintenant. Captures : comparaisons/cafe_west_20261116/00x_complexe_*.png.

## 2026-11-19 — clôtures des villas de Codex affinées (vide du portail, deux planches de l'utilisateur)
- Vide à côté des portails : les murs latéraux de l'alcôve d'entrée perdaient des triangles au découpage (un « triangle » et un
  trou sur le jardin). `tools/clotures_villas/modeliser.py` refait les 50 `SM_ClotureJardin_Entree_NN` avec des murs latéraux
  pleins (du bord du portail au bout du mur, chaperon), rapport dans entrees_rapport.json.
- Deux styles d'après les planches (selon la parité du modèle de villa) : impair = mur sable continu sans piliers, jasmin
  retombant fleuri blanc (FleursRetombee / FleursCouronne), crotons rouges/orange/jaunes (CrotonA/B/C) et plantes à feuilles
  en pointe (Agave) dans la jardinière ; pair = MurBas 1,40 m + PilierChapeau, HaieTaillee au-dessus, mêmes plantations.
- `importer_unreal.py` (commandlet) : import dans /Game/Casa/Modeles, matériaux dans /Game/Casa/ClotureVillasAffinage
  (MI_Croton*, M_FeuilleAgave2, M_FleurJasmin), LOD végétation. `plan.py` réécrit Donnees/instances.bin à partir de la
  sauvegarde de Codex (tools/clotures_villas/sauvegarde/instances.bin), raccords de portail gardés.
- Captures : comparaisons/clotures_villas_20261119/ (tour.txt). Attention : les scripts de Codex réécrivent aussi instances.bin
  (relancer plan.py après eux).
- (suite 2026-11-19) Bande de briques rouges au pied du mur végétalisé (SM_ClotureJardin_MurBrique, 0-0,32 m, matériau
  Brique_rouge_brun du West L.A) et 1795 pins de Norfolk (SM_ClotureJardin_PinNorfolk, assets/plants/pin_norfolk.glb, 10-13 m,
  sorte tree_villa_pin) derrière le mur côté rue d'environ 2/3 des villas végétalisées. Captures : passe3/.
- (suite 2026-11-19) Option `-CasaDepart=x,y[,lacet]` (cm, CasaControleur.cpp) : le joueur part de ce point, posé au sol.
  Ex. devant une villa végétalisée : `Casa.exe -CasaDepart=-324300,219180,107`.

## 2026-11-19 (soir) — quartier des villas comme la photo de la rue d'Anfa et le rendu de la villa côtière
- Lumière (Donnees/lumiere.ini) : Heure 16,5 -> 12,5 (soleil de midi), Saturation 1,0 -> 1,15 ; ancien fichier dans
  tools/clotures_villas/sauvegarde/lumiere.ini.bak.
- Palmiers des jardins (tree_villa_palmiers, 198 388, palmier fin tree_18) -> palmiers des Canaries
  (SM_ClotureJardin_PalmierCanaries, assets/plants/palmier_canaries_grand.glb), mêmes positions et hauteurs.
- Arbres de rue à moins de 6 m des parcelles (tree_0 / tree_1) -> 16 720 grands palmiers fins (pièces tree_18, 15-19 m,
  sorte tree_villa_rue).
- Trottoirs en briques : tools/clotures_villas/trottoirs.py découpe le nœud « sidewalks » des tuiles à moins de 8 m des
  parcelles (127 maillages de 500 m, ~870 000 m², 1,5 cm au-dessus), matériau M_PavesBriques (r_terre_cuite teinté).
- Murs de clôture : plus de rose / bleu / vert (palettes des villas) ; enduit -> M_EnduitIvoireChaud (mur_Ivoire teinté),
  stuc -> stuc_blanc, imposés sur Mur, MurBas, Pilier(Chapeau), Entree_NN, Balustrade_NN (importer_unreal.py, FORCE).
- Chaîne : modeliser.py -> trottoirs.py -> importer_unreal.py (CASA_SEULS=...) -> plan.py -> construire_windows.ps1.
  Captures : comparaisons/villas_photo_20261119/.
- (suite) Briques posées sur le haut du trottoir (hauteur max. des sommets à 1,2 m, plus de bande grise côté chaussée),
  murs en M_EnduitSableClair (sable clair), haies des jardins (tree_villa_haies) x1,4 en hauteur et x1,25 en épaisseur
  (plan.py). Captures : comparaisons/villas_photo_20261119/passe3/.
- (suite) Murets bas à piliers partout (MurBas + PilierChapeau sur toutes les villas), verdure côté rue abaissée sur le muret
  (Couronne / Retombee -0,52 m, Retombee aussi sur 60 % du style pair), fleurs moitié jasmin blanc, moitié bougainvillée
  (FleursRetombeeRose / FleursCouronneRose, M_FleurBougainvillee), palmiers des Canaries éclaircis (M_PalmeClaire masqué,
  M_TroncPalmierClair), 99 168 BuissonDore (MI_FeuilleDoree) au pied d'un palmier sur deux, massifs des jardins x1,3.
  Captures : comparaisons/villas_photo_20261119/passe4/.
- (suite) Style à piliers : une retombée par segment de muret côté rue (85 %, 70 % bougainvillée), troncs des palmiers
  des Canaries éclaircis (M_TroncPalmierClair2). Captures : comparaisons/villas_photo_20261119/passe5/.
- (suite) Plus de fleurs (FleursCouronne*/FleursRetombee* retirées, demande de l'utilisateur) : verdure verte plus haute à la
  place (Couronne x2,0-2,6 en hauteur sur le muret, HaieTaillee x1,6-2,0). Données seules : instances.bin copié dans
  Casa-builds sans recompiler. Captures : comparaisons/villas_photo_20261119/passe6/.

## 2026-11-20 — Villas manquantes dans les 35 zones tracées (Claude)
- Constat : les 1 516 villas posées par Codex dans les zones tracées (villas_tracees_2026-11-19T20-44-56-173Z.geojson) n'étaient que dans sa copie du jeu (resultats_codex/villas_zones_rouges_20261119/jeu_windows), pas dans C:\dev\Casa-builds. Et il ne posait des villas que sur les emprises OpenStreetMap : ~430 000 m² restaient vides (zone 35 : 213 000 m²).
- tools/villas_zones_vides/combler.py : découpe chaque vide en lots ~24 x 28 m, une maison du catalogue par lot → +759 villas (2 275 dans les zones, 10 105 au total). Puis chaîne Codex relancée : amenager.py, recaler_portails.py (1 806 portails côté rue), adapter_claude.py (mes murets/verdure), import Unreal des 38 jardins, tools/villas_zones_vides/installer.py (implantation + fusionner_claude.py).
- DefaultGame.ini : VillasZonesRouges et VillasAjoutsAnfa ajoutés aux dossiers toujours cuits (sinon construire_windows.ps1 oubliait les jardins de Codex).
- Plans avant/après : comparaisons/villas_zones_trous_20261120/. Sauvegarde de l'état Codex : villas_zones_rouges_20261119/sauvegarde/avant_combler_claude_20261120.

## 2026-11-20 — Tête du conducteur sous le toit des voitures de sport (Claude)
- Aventador, Gallardo, Camaro : le toit n'était qu'à ~0,80 m au-dessus des hanches assises (S600 : 1,01 m), la tête dépassait.
- Nouveau réglage de fiche `inclinaison_siege` (degrés) : le conducteur est incliné vers l'arrière autour des hanches
  (CasaEntreeCS.cpp ConducteurCS + fin de l'animation d'entrée, CasaVoiture.h/.cpp, voitures_fiches.py).
  Aventador hanches 0,18 / 12°, Gallardo 0,19 / 12°, Camaro 0,22 / 10°, Ferrari FF 0,38 / 6°. Abaisser seulement faisait
  sortir une chaussure sous la caisse ; l'inclinaison remonte les pieds.
- Build sans recompiler l'éditeur (-EditeurCompile -ReutiliserCuisson) : un éditeur Unreal de Codex (CollecteVegetation)
  avait Live Coding actif. Captures : comparaisons/tete_voitures_sport_20261120/.

## 2026-11-20 — Constructions remises sous les villas des zones tracées (Claude)
- Constat (utilisateur) : en posant les villas, des bâtiments/murs déjà en place avaient disparu. Codex (villas_zones_rouges_20261119) avait retiré 12 acteurs du niveau : immeuble d'angle courbe, murs végétaux (cascade, place enterrée Anfa, mur végétalisé), hôtel Val d'Anfa (immeuble, clôture, haies), restaurant Gusto, showroom BYD, villas Louvers et Haris, immeuble classique.
- Les 12 acteurs sont remis dans C:\dev\Casa\Content\__ExternalActors__ (copiés depuis sa sauvegarde/acteurs). tools/villas_zones_vides/constructions.py donne leur emprise ; combler.py retire les villas qui les recouvraient (46) et ne pose plus rien dessus → 2 244 villas dans les zones. Les villas ne remplacent donc plus que des bâtiments génériques (OSM).
- installer.py remet les instances d'origine de la ville sous ces emprises (3 436 : arbres, lampadaires, bancs...) et reprend l'orientation des maisons après recaler_portails.py (recaler_portails.py tolère maintenant les villas retirées).
- Chaîne relancée (amenager, recaler_portails, adapter_claude, import Unreal des jardins, installer) puis construction complète. Plan de contrôle : comparaisons/villas_zones_trous_20261120/constructions_remises_plan.png.
- Construction : la 1re cuisson a échoué faute de place sur C: (Zen « Insufficient Storage », le jeu plantait au chargement). Place libérée : C:\dev\Casa\Saved\StagedBuilds supprimé (régénéré), deux anciennes copies du jeu de Codex (resultats_codex/personnage_casastreets_optimise_20261118 et visage_personnage_reference_20261118 /jeu_windows) déplacées dans D:\archives_codex_jeu_windows. Reconstruction OK, captures en jeu : comparaisons/villas_zones_trous_20261120/constructions_remises/.

## 2026-11-20 — Sons moteur : markeasting/engine-audio + engine-sim (Claude)
- markeasting/engine-audio (MIT, https://github.com/markeasting/engine-audio) : vrais enregistrements gaz / pied levé Ferrari 458 et « procar ». tools/sons_moteur/markeasting.py → assets/audio/markeasting (sources, boucles S_me_*, CREDITS, licence). Origine première des fichiers non précisée par l'auteur (noms type banque FMOD de jeu de course).
- engine-sim (Ange Yaghi, MIT) : son synthétisé. Recompilé dans D:\telechargements_sons\engine-sim-src (bin/engine-sim-casa.exe) avec un pilote automatique (variables ES_AUTO_*) : banc qui tient chaque régime 6 s (3 s pleins gaz, 3 s pied levé) et écrit le son du synthétiseur en WAV ; boost::filesystem remplacé par std::filesystem. tools/sons_moteur/engine_sim_auto.py (V8 GM LS, V10 Lexus LFA, V12 Ferrari 412 T2), engine_sim_banques.py → assets/audio/engine_sim (boucles S_es_* tous les 500 tr/min, régime vérifié à 0,1 % près).
- Attribution (C:\dev\Casa\Donnees\audio\banks.json, sauvegardes .bak-20261120-*) : ferrari_ff = 458 (markeasting) ; lamborghini_gallardo = LFA V10 ; aventador et s600 = V12 412 T2 ; camaro_1970 = V8 LS. Les boucles procar restent disponibles. Taxis, Tesla : inchangés.
- CasaMoteurAudio.cpp : option de banque pitch_cents_per_rpm (hauteur comme la démo markeasting) et volume par boucle. Import Unreal : tools/sons_moteur/importer_unreal.py (CASA_SONS=markeasting,engine_sim). Démos d'écoute : tools/sons_moteur/demo_banques.py → comparaisons/sons_moteurs_20261120/<voiture>.wav.

## 2026-11-20 — Circulation, piétons, tram (Claude)
- Voitures : tools/unreal/routes_bin.py perdait le sens « b -> a » (1 056 tronçons de doubles chaussées parcourus à contresens). Corrigé (tronçon retourné à l'export) + vrais sens uniques et ronds-points OpenStreetMap reportés sur le réseau (tools/circulation/sens_osm.py -> export_unreal/sens_osm.json, ~9 700 tronçons de plus ; 1 720 concordent avec l'ancienne déduction, 19 divergent). Les sens uniques qui enfermeraient les voitures (215) sont rendus à double sens. 11 645 sens uniques au total. CasaCirculation.cpp : virage serré accepté plutôt que de rester planté, voiture bloquée en impasse remplacée hors champ.
- Piétons : nouveau réseau des trottoirs tools/pietons/reseau_pietons.py -> Donnees/pietons_reseau.bin (maillages « sidewalks » des tuiles rastérisés à 0,5 m : 126 192 lignes de marche au milieu des trottoirs, 78 468 coins, 261 106 traversées droites de 14 m au plus). CasaPietons.cpp : marche sur ces lignes, traverse seulement aux passages (attend que la voie soit libre), fuit le long du trottoir. Ancien mode (axe + largeur/2 + 2 m) gardé en secours si le fichier manque. Plans de contrôle : comparaisons/circulation_pietons_tram_20261120/reseau_pietons_*.png.
- Tram (CasaTram.cpp) : voies et lignes lissées (Chaikin, arrêts reprojetés), rames de lignes différentes en tronc commun qui se suivent au lieu de se traverser, plus de saut de 95 m au retournement de T1 à Lissasfa (reprise sur le chemin retour à l'endroit de la rame), garde du mode test.
- Construction Windows OK, essai en jeu : réseau chargé, aucune erreur. Sauvegardes : tools/clotures_villas/sauvegarde/*.bak-20261120-*, Donnees/routes.bin.bak-20261120.

## 2026-11-20 — Tram : détails des quais repris de l'ancien jeu (Claude)
- Comparaison src/tram.js / CasaTram.cpp : tout le fonctionnement était repris ; il manquait des détails des quais. Ajoutés dans CasaTram.cpp : panneau vert de station sous l'auvent (nom des deux côtés + pastilles aux couleurs des lignes), garde-corps au fond du quai (avec collision), deux valideurs, distributeur gris à écran orange, paroi de l'abri en tôle perforée (plan debout + texture à trous comme src/tram.js), poteaux de caténaire du côté opposé à l'autre voie.
- Matériaux créés par tools/unreal/tram_materiaux.py (/Game/Casa/Tram : M_tram_vert, M_ligne_T1..T4, M_tram_gris, M_tram_ecran, T_tram_ecran). Test -CasaTestTram réussi ; captures : comparaisons/circulation_pietons_tram_20261120/tram/.
- Panneau vert plus lumineux : inclus dans la construction du 20/11 au soir (passe villas ci-dessous), pas encore revu en capture.

## 2026-11-20 (soir) — Villas ramenées vers la planche de référence (villa côtière), après la végétation Fab de Codex (Claude)
- Végétation : Codex (resultats_codex/remplacement_vegetation_fab_20261120) avait remplacé les palmes de tous les palmiers
  (NextSpring), les haies/couronnes des clôtures et les haies des jardins (lierre Quixel). Remis d'après sa sauvegarde :
  mes palmiers des Canaries, pins de Norfolk, toutes les pièces SM_ClotureJardin_*, palmiers de ville (tree_18, dattiers,
  palmiers des terre-pleins) et haies des jardins (39 assets). Gardés : ses arbres de rue (aulnes) et yuccas.
  Versions de Codex copiées dans tools/villas_reference/sauvegarde_codex_fab/.
- Couleurs des maisons : seulement blanc cassé / ivoire / beige clair. tools/villas_reference/unreal_villas.py et
  unreal_villas2.py réimportent les textures mur_*/stuc_* des palettes Sauge, Gris bleuté, Bleu brume, Terracotta, Pierre
  (-> blanc cassé / ivoire) et Sable, Ocre clair, Rose poudre (-> beige clair = 55 % ivoire + 45 % sable).
- Toits de tuiles (modèles 31-35, 1 001 villas) -> modèles à toit plat de même emprise (tools/villas_reference/sans_tuiles.py).
- Clôtures comme la planche : muret sable à piliers surmonté d'une haie taillée (88 261 couronnes touffues -> HaieTaillee),
  retombées de lierre (305 851) et bande de briques (211 584) retirées (tools/villas_reference/haies_taillees.py) ;
  enduit des murets M_EnduitSableClair plus sable (texture ivoire x 1,12/0,86/0,55).
- Jardins des 2 244 villas des zones tracées : couronne de palmiers des Canaries le long de la clôture, buissons dorés,
  pins de Norfolk côté rue (+22 195 palmiers, 757 pins, 11 037 buissons ; tools/villas_reference/jardins_zones.py).
  sans_tuiles, haies_taillees et jardins_zones sont rappelés en fin de tools/villas_zones_vides/installer.py.
- Trottoirs des villas : texture du scan de Codex (resultats_codex/ground_bricks_02_scan.glb, 67 Mo, atlas 8192 px) ->
  vue de dessus dans Blender (tools/trottoir_villas/vue_dessus.py) -> bloc 4 x 4 carreaux répétable, feuilles effacées,
  1024 px couleur + normale (tools/trottoir_villas/texture.py) ; M_PavesBriques refait (carreaux de 40 cm).
- Assets lourds de Codex retirés de C: (déplacés dans D:rchives_casa_supprimes_20261120) : /Game/Casa/VillasCatalogue50
  (480 Mo), VillasMediterraneennesFideles (84 Mo, 8K), VillasCotieresCatalogue50/Modeles (50 villas complètes), assets Fab
  devenus inutilisés (palmes, lierre, herbe, jeune aulne) ; sources Fab/Quixel du dossier de Codex (11 Go) déplacées, sa
  copie du jeu (9,2 Go) supprimée. Aucune référence restante vérifiée avant déplacement. C: 12 -> 31 Go libres.
- Construction 1 (palmiers, couleurs, toits, trottoir) réussie, captures : comparaisons/villas_reference_20261120/captures/.
  Construction 2 (beige clair, enduit sable, haies taillées, jardins des zones) réussie, captures :
  comparaisons/villas_reference_20261120/passe2/.

## 2026-11-20 (nuit) — Murs des villas plus hauts, bac planté, pavage dans l'axe de la rue, normales lisses (Claude)
- Demande (capture validée comparaisons/villas_photo_20261119/passe6/005_m04_haut.png) : tools/villas_reference/murs_hauts.py
  sur instances.bin : MurBas / PilierChapeau x1,35 en hauteur (haut 1,89 -> 2,48 m, comme les entrées), haies taillées +0,59 m,
  retombées de verdure remises (305 851), bac planté au pied des murs côté rue sans bordure (107 057 bordures blanches à 1,35 m
  + ~107 000 crotons / agaves / buissons dorés), palmiers de rue des villas recentrés sur leur carreau (16 335, décalés de
  53-87 cm : ils avaient repris la position des anciens arbres dont le tronc n'est pas à l'origine du modèle).
- Trottoirs : tools/clotures_villas/trottoirs.py oriente les UV selon le tronçon de route le plus proche (motif parallèle à la
  rue) et couvre aussi les villas des zones tracées (149 maillages, 1,1 km²) ; réimportés (importer_unreal.py, CASA_SEULS).
- Étude du tuto « How To Make Any Low-Poly Mesh Look Smooth » (comparaisons/etude_video_Br-z0hE2HXk/ETUDE.md) : Reset Hard
  Normals. Appliqué par tools/villas_reference/normales_glb.py aux GLB sources (crotons, agave, buisson doré : normales moyennées
  + orientées vers l'extérieur de la touffe ; palmier des Canaries et pin de Norfolk : tronc seulement), réimportés.
  (Geometry Script n'est pas activé dans le projet : normales_lisses.py non utilisé.) Originaux : sauvegarde_normales/.
- Constat : les maisons blanches paraissent vert-bleu à l'ombre (lumière du ciel), leurs textures sont bien blanc cassé.
- Captures : comparaisons/villas_reference_20261120/passe3 (murs, trottoirs) et passe4 (normales lisses). Construction 4 faite
  avec -SansCompilation : CasaControleur.cpp (modifié par Codex à 23 h 28, ACasaEssaiLocomotion) ne compilait pas, non touché.

## 2026-11-21 — Clôtures à grille et murs blancs des jardins recouverts, haies partout (Claude)
- Balustrades blanches à grille (SM_ClotureJardin_Balustrade_NN, 6 597, panneau de 3,4 m près du portail) -> muret, piliers,
  haie taillée (tools/villas_reference/murs_hauts.py).
- Murs des maillages de jardin de Codex (villas_fideles_catalogue_20261119/amenagements, fusionnés dans
  VillasCotieresVille/Parcelles : murs blancs de m02, murets à grille noire de m04, souvent ~0,8 m devant les murets du kit) :
  tools/villas_reference/murs_jardins.py en extrait le tracé (faces du dessus des matériaux mur_* et chaperon au-dessus de
  0,6 m, dédoublonnées), garde ceux côté rue à moins de 7 m de la chaussée et pas déjà sous un muret (45 cm)
  -> murs_jardins.json (129 725 tronçons) ; murs_hauts.py y pose un muret épais (0,6 m, englobe le mur d'origine), haie
  taillée, retombées (70 %), bac planté côté rue, et ne met plus de bac derrière (133 475 évités).
- Haie taillée ajoutée sur tout muret côté rue qui n'en avait pas (65 940).
- Données seules (instances.bin copié dans Casa-builds). Captures : comparaisons/villas_reference_20261120/passe5, passe6.

## 2026-11-21 — Haies bombées, couleurs des plantes, invisible retiré, fenêtres des maisons (Claude)
- Haies au-dessus des murets : SM_ClotureJardin_HaieBombee (tools/villas_reference/haie_bombee.py : feuillage de
  haie_haute.glb déformé en touffe arrondie, dessus bosselé, bouts arrondis, normales vers l'extérieur) à la place des haies
  taillées au carré (243 163, x1,12 en longueur pour que les touffes se chevauchent) ; matériaux MI_HaieBombee_0..2 éclaircis.
- Couleurs (tools/villas_reference/villas_couleurs.py, d'après la couleur moyenne mesurée des textures) : palmes des
  Canaries M_PalmeClaire désaturées de 35 % (vert olive au lieu de vert pomme), crotons et buisson doré moins saturés.
- Ce qu'on ne voit pas, retiré (murs_hauts.py) : kit coincé entre un mur de jardin et le muret de derrière (750 318
  instances) et massifs bas des jardins tree_villa_buissons cachés par les murs de 2,5 m (1 023 491 instances).
- Maisons : tools/villas_reference/maisons_fenetres.py reprend l'extraction des maisons de Codex (preparer_maisons.py /
  generer.py) avec des fenêtres de ~1,05 m au lieu des fentes de 0,42 m et une menuiserie bois sombre (cadre, montant,
  traverse) ; sorties tools/villas_reference/maisons/ ; réimport dans SM_Maison_NN par importer_maisons.py.
- (suite) 1er import des maisons : gris uniforme en jeu (passe7), l'export « PLACEHOLDER » perd les noms de matériaux (Codex
  les remettait avec annoter_materiaux.py). tools/villas_reference/annoter_maisons.py les remet (dont ct_menuiserie ->
  ct_bois_2), réimport OK, reconstruit (relancé à la demande de l'utilisateur), captures passe8.

## 2026-11-21 — Haies des murets d'après les modèles de l'utilisateur, lierre retombant, murs blancs / blanc cassé
- Haie bombée v2 (tools/villas_reference/haie_vigne/modeles.py) : feuilles du buisson resultats_codex/bush (1).glb
  (129 000 tri) ; formes de feuilles réparties uniformément sur 7 touffes qui se chevauchent, feuilles cachées retirées,
  trois verts (clair en haut), fond vert sombre ; 7 700 tri (ancienne : 9 600). Ancienne gardée : HaieBombee_v1.glb.
- Lierre retombant côté rue (LierreA / LierreB) à la place des retombées : vignes realistic_vine_plants et vine_branch
  décimées dans Blender (decimer_vignes.py : vrilles retirées, 1 600 tri par vigne, texture 4096 jpg -> 512 png), deux
  rideaux par instance sur 1,8 m (3 200 tri, comme l'ancienne retombée), 204 512 instances.
- Murs de clôture : un tiers beige, un tiers blanc, un tiers blanc cassé, même couleur pour toute la villa (parcelle la plus
  proche) ; variantes SM_ClotureJardin_{MurBas,PilierChapeau,Mur,Entree_NN}_{Blanc,BlancCasse} et matériaux
  M_EnduitBlanc / M_EnduitBlancCasse / M_Role_* par haie_vigne/unreal_materiaux.py ; tirage dans murs_hauts.py.
- importer_unreal.py (clôtures) : rôle inconnu -> matériau ClotureVillasAffinage/M_Role_<rôle>.
- Sauvegarde instances.bin.bak-20261121-lierre ; aperçus comparaisons/haies_murs_20261121/.
- (suite) Compilation C++ en échec dans CasaReglages.cpp (code d'OpenCode en cours, non touché) -> build -SansCompilation :
  BUILD SUCCESSFUL mais cook de 12 h et 1 857 paquets refusés par Zen « Insufficient Storage » (C: plein, 6 Go libres) :
  foule (Crowd), trafic, véhicules City Sample probablement absents du paquet ; clôtures non touchées. Captures passe9.
- (suite, accord de l'utilisateur) bordure_promenade_hassan_ii_20261120 et affinage_deplacement_joueur_20261120 (Codex)
  déplacés vers D:\archives_codex_20261121 (nettete_1080p_20261121 laissé : Codex y écrivait encore) -> C: 53 Go libres.
  Haie : rangée de 5 petites touffes basses (plus d'encoches au ras du muret), 8 000 tri ; réimport, build -SansCompilation
  après le cook d'OpenCode : BUILD SUCCESSFUL en 7 min sans erreur de stockage (paquet complet), captures passe10.
- (suite) Relancé avec compilation : C++ à jour (CasaReglages.cpp corrigé par OpenCode), BUILD SUCCESSFUL en 8 min ; le code 1 du script vient des erreurs habituelles du cook (Bad MeshDescription sur 5 SM_Parcelle, ABP Sandbox), sans effet.

## 2026-11-21 — Diagnostic du travail d'OpenCode et corrections
- Collision des heurts : canal objet dédié « Heurt » (ECC_GameTraceChannel4, DefaultEngine.ini) pour les zones de
  heurt (CasaVoiture ZoneHeurtPietons, CasaCirculation Heurt) ; profil Pawn remis d'origine + chevauchement « Heurt »
  seulement (avant : tous les Pawn chevauchaient tout WorldDynamic = personnages qui traversaient les objets mobiles).
  lancer_jeu.ps1 ne réinjecte plus le profil dans l'Engine.ini utilisateur ; bloc injecté retiré du build portable.
- Lut=False après chaque archivage : défaut bLut=false dans CasaReglages.h / CasaLumiere.h -> true.
- CasaReglages::AppliquerQualite : r.CustomDepth / r.Shadow.Virtual.Enable / r.ShadowQuality imposés seulement s'ils
  diffèrent (réécrire r.CustomDepth ré-enregistrait tous les composants : ensure PSOPrecache + pic ~430 ms).
- construire_windows.ps1 finit par exit 0 (le code 1 de robocopy faisait croire à un échec).
- Miroirs tools/unreal/cpp/Source/Casa et tools/unreal/projet (DefaultEngine/DefaultGame.ini, Casa.uproject, plugin
  content-only Traffic) resynchronisés sur C:\dev\Casa (ils avaient plusieurs jours de retard).
- .gitignore : resultats_codex/, resultats_opencode/, backup_lod_*/, sauvegardes de maillages.
- Test en jeu (comparaisons/verif_opencode_20261121) : marche, voiture, conduite 40 m/s, sortie, heurts détectés sur le
  nouveau canal, 49 véhicules / 30 piétons, 0 contact, 0 erreur fatale ; à l'arrêt 68-91 i/s, p99 ~22 ms. Les images
  de 200 ms pendant l'essai de conduite viennent des captures de -CasaTestCamJeu (même nombre), et existaient déjà avec
  l'exécutable d'avant les optimisations (84 contre 69).

## 2026-11-21 — Complexe balnéaire reposé dans la zone rouge de la carte interactive (en attente d'import Unreal)
- Zone : capture annotée (resultats_codex/carte-casa-annotee.png) recalée sur les tuiles de la carte par SIFT (2,56 px/m),
  trait fermé jusqu'au pied des villas, parcelles retirées : ~3 470 m² (tools/complexe_balneaire_2/zone.py).
- L'ancien complexe (posé le 16/11, X -2591..-2535, Y 326..385) n'existe plus (asset et outils disparus) ; son acteur
  SM_complexe_balneaire_complexe_place sera supprimé à l'import (CASA_SUPPRIMER).
- plan.py : bâtiment Codex v2 façade (café + terrasse) vers l'avenue, parallèle (2,1°), centre Y 330 ; jardin = pelouse
  surélevée + bordure pierre sur le reste (1 896 m²) ; piscine retirée à la demande de l'utilisateur.
- construire.py (Blender) : v2 allégé 2 001 594 -> 325 569 tri (rotin, feuilles de haies, mobilier décimés, palmiers
  retirés) -> assets/complexe_balneaire/batiment.glb ; jardin.glb (324 tri, gazon villa_tropicale, calcaire du modèle).
- instances.py (appelé à la fin de murs_hauts.py) : zone vidée (5 palmiers tree_8), 34 palmiers dattiers tree_8
  (16 du modèle + 18 du jardin), 74 haies bombées côté villas ; sauvegarde instances.bin.bak-20261121-complexe.
- Reste : import Unreal (Unreal de l'utilisateur ouvert : attendre sa fermeture), build, vue de dessus.

## 2026-11-21 — Promenade Hassan II d'après les images de l'utilisateur (préparé ; partie Unreal en attente)
- Localisation : la capture retouchée (resultats_codex/c11abccf-….png) recalée sur la carte interactive (SIFT) : X -724..27.
- Niveau : dallage / pelouses / piste 0,30 / 0,33 / 0,345 -> 0,21 / 0,24 / 0,255 (trottoir du boulevard à 0,20) ;
  bordure kit_bordure_promenade à 7 cm. tools/promenade_hassan2/maj_plan.py (repart de promenade.json.avant_20261121).
- Terre + pergolas : tache de terre de l'image (478 m², terre.json) en sol soil.jpg dans build_promenade.py (matériau
  prom_terre), deux pergolas dessus (12 au total).
- Palmiers seuls le long du boulevard : 48 ficus (tree_0) à < 40 m du bord -> palmiers tree_1 (instances.py).
- Garde-corps de la photo (muret beige 0,40 m, montants sombres inclinés, main courante + 2 lisses) : garde_corps.py ->
  SM_GardeCorps_Corniche, 756 modules de 2 m le long de la ligne de railings.json de la promenade (13 513 pièces de
  l'ancien retirées). instances.py est rejoué à la fin de murs_hauts.py.
- Marquage : chaussees.py (coupes du boulevard, 2 sens de 9-11 m, 7 carrefours), marquages.py (3 voies par sens,
  pointillés 3/5 m, rives ; double ligne au milieu de la partie large ; 6 passages zébra + plateau rouge 8 cm + zébra,
  dont x -470 vu sur l'image) -> assets/promenade_hassan2/marquages.glb, plateaux.glb (briques rouges, quadrillage
  blanc) ; ancien marquage retiré dans l'emprise (retirer_marquage.py : m_-1_-1, m_-1_0, tile_-1_0 -> m_prom_-1_0 +
  masque ; sauvegardes dans sauvegarde_marquages/).
- El Hank : clôture de la station (barreaux + haie) -> mur enduit + chaperon + panneau végétal 2,8 m, portail gardé
  (tools/build_elhank_station.py, ancien glb/script dans tools/promenade_hassan2/*.avant_20261121).
- Correction : la bordure de la promenade de Codex (kit_bordure_promenade, 671) avait été perdue par murs_hauts.py
  (repart d'une sauvegarde plus ancienne) ; remise, et murs_hauts.py garde désormais ce groupe.
- Partie Unreal + build + captures : tools/promenade_hassan2/tout_unreal.ps1 (Unreal fermé).
- (suite) Partie Unreal faite (tools/promenade_hassan2/journal/) : matériaux + réimport sur place SM_promenade (emplacement
  prom_terre) et SM_elhank_station (st_enduit/chaperon/vegetal), SM_GardeCorps_Corniche importé, repères posés
  (complexe_balneaire batiment + jardin, promenade_hassan2 marquages + plateaux, marquages_arrondis m_-1_-1 / m_-1_0 /
  m_prom_-1_0), marquages_lisses.py (tile_-1_0 masquée). tout_unreal.ps1 s'est arrêté à l'étape 4 (erreur PowerShell
  de conversion), relancée à la main. Build OK, captures comparaisons/promenade_20261121/apres (planche_0..2.jpg).
- (suite, 2e passe d'après les remarques de l'utilisateur) garde-corps retourné (penché à l'envers) ; tache de terre
  retirée (pergolas gardées) ; bande de ~1 m entre les deux sens (sol pavé des tuiles visible = « traces de trottoir ») ->
  asphalte (terre_plein.glb) ; promenade redessinée sur x >= -724 d'après l'image retouchée (depuis_image.py : pelouses
  en bandes droites, piste presque droite, bande de palmiers le long de la route ; zones grises = ombre, ignorées) ;
  dallage beige rosé (M_Prom_Pave = paving.jpg x 1,0/0,80/0,72, le prom_pave importé est un Material non réglable).
- Complexe : façade (café) tournée vers la grande route de la plage (seule position qui tient : presque nord-sud,
  façade à l'ouest, 11 m du bord) ; villa reposée au sol derrière le café (+4,6 m, -7,4 m) comme ma v3 du 15/11 (perdue) ;
  trottoir du modèle et descente d'eau retirés. Fenêtres non agrandies (percées dans le mur du modèle).
- Builds : un arrêté par le système (mémoire basse, un Casa.exe tournait), relancé à la demande ; captures apres3.
  Bande d'asphalte trop sombre en jeu : texture éclaircie (0,72/0,75/0,80), à réimporter au prochain passage.

## 2026-11-21 — El Hank : rochers du rivage et marquage des routes (images de l'utilisateur)
- Capture de la carte (resultats_codex/carte-casa-annotee (3).png) recalée par SIFT : X -2650..-1013, Y -984..-173.
- Rochers : tools/el_hank/rochers.py (Blender) allège altered_volcanic_rocks_spain (2,8 M -> 6 284 tri, 4 matériaux) et
  riverside_rocks (200 000 -> 2 500 tri), textures 1024 à part ; unreal_rochers.py -> /Game/Casa/Modeles/SM_Rocher_Bloc /
  SM_Rocher_Dalle (matériaux refaits, teinte 0,62/0,56/0,52, LOD, sans collision). rivage.py relève le rivage (2,5 km) ;
  instances.py pose 1 910 rochers en deux rangées côté mer (sorte tree_rochers_elhank), rejoué à la fin de murs_hauts.py.
- Routes : tools/el_hank/routes.py (chaussées des tuiles rastérisées, squelette, largeurs) : voies en pointillés, rives,
  double ligne au milieu des chaussées >= 14 m, 8 passages zébra + plateau rouge aux grands carrefours (un tous les 60 m
  au plus) -> assets/el_hank/{marquages,plateaux}.glb (exporteur tools/promenade_hassan2/blender_marquages.py avec
  CASA_MARQ_SRC/OUT). Ancien marquage retiré : retirer_marquage.py de la promenade traite maintenant les deux zones.
- Build OK, captures comparaisons/el_hank_20261121/ (apres, rochers/vues). Bande d'asphalte de la promenade réimportée.
- (suite 21-22/11) Grand terrain d'El Hank : scan ground_vegetation.glb (137 000 tri, texture 24 Mo) non posé tel quel ;
  vue de dessus (sol_dessus.py, scan tourné de 45°) -> texture répétable 1024 px couleur + normale (sol_texture.py,
  2,4 m) ; surface terrain.py (intérieur de la boucle, hors parking, 86 600 m², 416 tri) à 0,22 m (les trottoirs des
  tuiles couvrent le terrain à 0,20) -> assets/el_hank/terrain.glb ; M_SolElHank (unreal_sol.py : deux échelles
  mélangées, normale). Teinte essayée : 0,82/0,70/0,58 presque blanc, 0,42/0,36/0,30 orangé, 0,36/0,34/0,32 encore
  beige chaud en capture (étalonnage chaud du rendu GTA 6) ; « trop beige » (utilisateur) -> 0,23/0,24/0,27 : gris-brun
  en capture (vues4).

## 2026-11-22 — Côte devant Anfa Place (photo de l'utilisateur 43dd7a92-….png)
- Capture de la carte recalée (SIFT) : X -3410..-2267, Y 165..731 (Anfa Place, à l'ouest du complexe balnéaire).
- « Rectangle bleu clair » = trou sans eau ni sol : tools/unreal/mer_maillage.py retirait la mer sur tout le cadre englobant
  des repères creusés ; la fosse d'Anfa Place (460 x 440 m) débordait sur la mer. On ne retire plus que l'emprise de leurs
  parties sous le sol (sommets < -0,5 m, + 8 m). Mer réimportée (mer_import.py), vérifié en jeu.
- Plage élargie de 45 m devant le mall (tools/anfa_cote/plage.py : rivage = contour de shore.png, biseaux de 120 m,
  sable hank_point/sand.jpg en pente 0,30 -> -0,45 m ; mer retirée dessous via plage.json « retirer_mer »).
- 207 rochers (blocs / dalles d'El Hank) en groupes au bord de l'eau (tools/anfa_cote/instances.py, fin de murs_hauts.py).
- Marquage : tools/el_hank/routes.py rendu réutilisable (CASA_ROUTES_ZONE / CASA_ROUTES_SORTIE, emprises déjà refaites
  exclues) -> 94 tronçons, 10 passages à plateau rouge ; ancien marquage retiré (m_-2_0, 8 267 triangles).
- Import Unreal fait et sauvé ; la reconstruction a été arrêtée par le système (mémoire basse, un Casa.exe tournait). Reconstruction relancée le 22/11 au soir (réussie, 28 min) ; le jeu ouvert bloquait la copie, recopiée de StagedBuilds après fermeture. Captures : comparaisons/anfa_cote_20261122/apres (plage élargie visible, sable ajouté plus clair que la plage existante).

## 2026-11-22 — Mercedes 190E (fin du travail de Codex) et bus Casabus

- **Mercedes 190E 2.5-16 Evo II** (commencée par Codex, voiture de départ : CasaModeJeu.cpp `mercedes_190e_evo2`, lancer_jeu.ps1) :
  la version importée à 22h20 avait la caisse tournée de 90° (rotations des nœuds du modèle d'origine gardées) ; refaite
  depuis la bonne passe de Codex (`resultats_codex/mercedes_190e_principale/normalise.glb`), recalée sol à z = 0
  (`normalise_sol0.glb`), `voiture_squelette.py --porte`, fiche régénérée, dossier Unreal supprimé puis réimporté
  (l'ancien Physics Asset restait). Banque de son ajoutée dans `Donnees/audio/banks.json` (4 cylindres essence du
  petit taxi, 900–7 200 tr/min ; sauvegarde `banks_avant.json`). Export cassé gardé dans `…/export_casse_2220`.
- **Bus Casabus** (`resultats_codex/city_bus_-_rigged__-5236.glb` + photo `7A4WDG3JXJFMRGS3WKGCWCVEWQ.avif`) :
  `tools/bus_casa/` — `carte_uv.py` (texel -> position 3D), `livree.py` (avant jaune sous les vitres, arrière,
  bandeau et toit anthracite, grand « C » blanc, arc blanc, « casabus », carré « CA » ; vitres gardées),
  `preparer.py` (pose de repos, portes en verre sombre, roues WheelFL.., avant +X, sol 0 ; `assets/cars/casabus.glb`),
  squelette sans portière découpée (mesures écrites à la main dans `export_unreal/voitures/casabus.json`), fiche
  `casabus` (11,5 t, 1 600 N·m, 90 km/h, siège conducteur surélevé), banque diesel du grand taxi (600–2 400 tr/min).
  Véhicule jouable : `-CasaVoiture=casabus`. `usage_squelette.py` : drapeau « maillage à squelette » des matériaux.
  Aperçus : `comparaisons/bus_casa_20261122/`.
## 2026-11-22 (nuit) — Étude : 4 secteurs autour d'Anfa Place / El Hank (routes + villas manquantes), pas encore appliquée
- Captures du jeu de l'utilisateur recalées sur la carte : A El Hank nord (X -3136..-1994, Y -327..239), B rond-point ouest
  (-3842..-2892, 726..1203), C arrière d'Anfa Place (-3276..-2329, 528..999), D Anfa Place (-3410..-2267, 165..731).
- `tools/anfa_villas/etude.py` : terrains vides (ni voirie, ni bâti, ni gazon/toit de villa visible sur la carte, ni acteur,
  ni zone refaite, ni mer) -> `vides.json` + `comparaisons/anfa_villas_20261122/vides_plan.png` (56 vides numérotés).
  Les plans de parcelles de Codex ne servent pas : ils contiennent d'anciennes passes absentes du jeu.
- Tri d'après les images de référence : villas en A (vides 3–17, ~30), D (19–24, 27–31, ~40), C (32–48, 51, ~146) ;
  pas de villas sur la lande et le terrain de foot (A 1–2), la résidence d'Anfa Place au bord de la plage (D 18, 25, 26),
  les friches et entrepôts de B (49–56).
## 2026-11-23 — Anfa Place / El Hank : marquage des secteurs A, B, C et 82 villas ajoutées (Claude)
- **Correction de l'étude du 22/11** : la carte interactive n'affiche qu'une partie des maisons du jeu (vérifié en jeu :
  le « vide » 43 est entièrement bâti). `tools/anfa_villas/etude.py` tient maintenant compte des maisons réelles
  (`Donnees/villas_cotieres_implantation.json`, emprise du modèle + 7 m) -> 42 vides (ancienne version :
  `vides_carte_seule.json`). Retenus : A 4, 7, 8 ; D 11–14, 16, 18–21 ; C 23–32, 35–37 (lande, bande côtière,
  résidence d'Anfa Place et friches de B laissées).
- **Villas** : `tools/anfa_villas/combler.py` -> 82 villas (A 9, D 42, C 31), lots ~24 x 28 m, ajoutées à la fin du plan
  de Codex (`villas_zones_rouges_20261119`), + 2 tuiles dans `selection.pkl`, masque élargi aux nouveaux lots.
  Chaîne : amenager.py, recaler_portails.py (option `CASA_PREFIXE`, contrôle : 0 villa existante modifiée),
  adapter_claude.py, importer_complement.py (38 jardins), `tools/villas_zones_vides/installer.py` (10 156 maisons).
  Sauvegarde : `villas_zones_rouges_20261119/sauvegarde/avant_anfa_20261123` (+ instances.bin et implantation du jeu).
- **Marquage** : `tools/el_hank/routes.py` (+ `CASA_ROUTES_DEJA`) par secteur -> `tools/anfa_routes/{A,B,C}` ->
  `assets/anfa_routes/{A,B,C}/{marquages,plateaux}.glb` (blender_marquages.py) ; ancien marquage retiré
  (retirer_marquage.py lit aussi `tools/anfa_routes/*/zone_marquage.json`) ; import Unreal (mot-clé `anfa_routes/`).
## 2026-11-23 — « Points presque gratuits », vagues, trottoirs en briques, allées du parc, restes de trottoir (Claude)
- **Restes de trottoir sur la route** : `tools/trottoirs/restes.py` (morceaux de trottoir à 80 % sur une chaussée, petits
  ou fins ; les terre-pleins centraux sont gardés) -> 2 restes, tous deux sur la promenade (tile_-1_0 : traînée de 8 m2
  et éclat de bordure) ; `neutraliser.py` (triangles dégénérés, sauvegarde .bak-20261123) ; tuile réimportée.
- **Trottoirs en briques** : M_Trottoir_Briques (briques 20 x 10 cm en coordonnées du monde, jaunes ; une case de 120 m
  sur 5 en damier rouge / blanc) ; le matériau des trottoirs des tuiles M_8i8j9i en devient l'enfant (sans réimport).
- **Écume / vagues** : `tools/presque_gratuit/ecume.py` -> ruban d'écume le long de tout le rivage (64 km, 35 m vers le
  large) avec lignes de vagues qui avancent vers la côte (M_Ecume) ; **gerbes** contre le mur de la promenade Hassan II :
  126 plans verticaux (atlas animé 4 x 4, phase par gerbe, M_Gerbe).
- **Piscines** : `piscines.py` (fin de murs_hauts.py) -> 2 626 piscines (SM_Piscine_A 9 x 4,5 m / B 7 x 3,5 m, une villa
  sur trois tirée, place libre de la parcelle), plantes du jardin retirées dans le bassin (9 631).
- **Friches brunes** du secteur B (35 500 m2, M_SolFriche) et **allées du parc en feuille** d'El Hank (boucle, nervure
  centrale, deux boucles intérieures, placette ; 2 170 m2, M_Allee) : `sols.py`.
- Textures procédurales : `textures.py`. Unreal : import des repères (mot-clé `presque_gratuit/`) puis
  `unreal_tout.py`. Parkings et terrains de sport : pas de données dans ce secteur, à tracer par l'utilisateur.
- Sauvegarde : `Donnees/instances.bin.bak-20261123-piscines`.- **Correction (même jour, photo de l'utilisateur `resultats_codex/2048.webp`)** : le jaune / rouge et blanc, c'est la
  **bordure**. `unreal_bordures.py` : M_Trottoir_Briques = dalles de pierre grise mouchetée 40 x 40 cm (T_Dalles) ;
  M_Bordure (parent de M_ihuu3v, bordures des tuiles) = peinture jaune usée sur béton, crasse ; une case de 120 m sur 5
  en bandes rouges et blanches d'1 m. Outils Unreal communs : `unreal_outils.py`.- **Arbres de la zone Anfa Place / El Hank** (secteurs A–D + El Hank) : `tools/presque_gratuit/arbres_zone.py` (fin de
  murs_hauts.py) -> ~800 arbres retirés (arbres de rue feuillus, ficus) + 152 pins de Norfolk ; 1 403 palmiers (royaux,
  Washingtonia, corniche, dattiers) remplacés à la même place par des palmiers des Canaries (9–13 m). Haies, ixoras et
  grilles d'arbres gardés. Sauvegarde `Donnees/instances.bin.bak-20261123-arbres`.
## 2026-11-23 — El Hank : murs de végétation (Cabestan), bâtiments bas (Cascade), porte pleine de la station (Claude)
- Tracés de l'utilisateur sur la carte (`resultats_codex/elhank_trace_20261123.png`) : `tools/el_hank_mur/traces.py`
  (rouge : ligne côté mer + boucle ; vert : grille -> 14 cases entre le mur et la mer), `plan.py` (voirie des tuiles à
  0,25 m ; murs poussés à 0,3 m derrière les trottoirs ; la boucle suit le terrain aux palmiers hors voirie, 3 800 m2,
  sans traverser la route d'accès ni le parking), `build.py` (modules du Cabestan : lierre, palmiers éventails,
  bambous, ravenalas ; 2 portails côté mer, 1 côté grande route ; 13 bâtiments blancs 3,4–4,4 m à bande vitrée) ->
  `assets/el_hank_mur/{murs,batiments}.glb` (murs : 108 000 faces), repères Unreal (mot-clé `el_hank_mur/`).
- Mur à motif végétal de la station d'El Hank : la porte à barreaux (on voyait à travers) remplacée par deux vantaux pleins
  en bronze sombre (portail du Cabestan) sur toute la hauteur, traverses et lames en relief, traverse haute entre les
  piliers (`tools/build_elhank_station.py`, ancien en `.avant_20261123`) ; réimport `tools/el_hank_mur/unreal_station.py`.
- Constat : le jeu installé montrait des trottoirs en briques roses / blanches partout (première version des briques
  cuite par un build intermédiaire) ; remplacées par les dalles grises à la prochaine construction.
## 2026-11-23 (suite) — Bordures seules, mur jusqu'à la Cascade, arbres sur la chaussée, caméra en voiture (Claude)
- Trottoirs : l'utilisateur ne voulait que la **bordure** peinte. M_8i8j9i (dalles des trottoirs) rendu à son parent
  d'origine M_Casa_Maitre (`tools/presque_gratuit/trottoir_retour.py`) ; M_Bordure : jaune plus passé, plus d'usure et
  de crasse (peinture ancienne, photo `resultats_codex/2048.webp`), rouge / blanc par endroits.
- Mur de végétation côté mer prolongé de 60 m jusqu'à l'angle de la façade de la Cascade (`plan.py`), 4 bâtiments bas
  de plus derrière ce prolongement (17 en tout) ; murs 117 000 faces.
- `arbres_zone.py` : arbres / palmiers posés sur une chaussée retirés autour d'El Hank (41). Attention : à ne rejouer
  que depuis la chaîne (relancé seul, il avait retiré les palmiers des Canaries ; rétabli depuis `.bak-20261123-arbres`).
- Caméra en voiture (CasaVoiture.cpp/.h, copie dans tools/unreal/cpp) : la vue tournée à la souris reste 2,5 s, puis revient
  doucement derrière, seulement si la voiture roule à plus de 10 km/h (avant : retour immédiat et rapide).
## 2026-11-23 — Pierres de bordure peintes, BMW M5 F90 voiture principale (Claude)
- **Bordures** (« ajoute les briques sur les bords du trottoir ») : M_Bordure part maintenant de la vraie pierre de bordure
  des tuiles (curb_grey.jpg + normale, UV de la bordure : 3 pierres par répétition, joints en creux) ; peinture jaune
  passée et usée par-dessus (relief des joints gardé), bandes rouges / blanches alignées sur les pierres (une sur deux),
  dans une case de 120 m sur 5 (`tools/presque_gratuit/unreal_bordures.py`).
- **BMW M5 F90** (`resultats_codex/2018_bmw_m5_f90.glb`) : `tools/bmw_m5/preparer.py` (repris de Codex ; roues
  reconnues par leur matériau pneu / jante / disque, empattement 2,982 m, sol à 0), squelette + portière, fiche
  `bmw_m5_f90` (1 855 kg, 750 N·m, 8 rapports, intégrale, 250 km/h), banque de son V8 (gm_ls_v8, 750–7 200 tr/min),
  import Unreal. Voiture de départ : CasaModeJeu.cpp et lancer_jeu.ps1 (`-CasaVoiture` pour en choisir une autre).- Bordure réglée sur la 2e photo de l'utilisateur (Capture 2026-11-23 033441) : peinture jaune pâle et délavée, ~60 % couverte par larges plaques, béton plus clair, joints plus discrets, moins de crasse.

## 2026-11-23 — Bordures plus épaisses, terre-plein du boulevard Moulay Youssef (Claude)
- **Dessus de bordure** : dans les tuiles, la bordure n'était que sa face verticale (0,02 -> 0,20 m), d'où l'impression de
  minceur. `tools/trottoirs/bordures_larges.py` ajoute partout son dessus : bande de 25 cm à 0,204 m côté trottoir le
  long de l'arête haute (arêtes chaînées, simplifiées à 2 cm ; UV u repris de la face -> joints alignés), même matériau
  M_ihuu3v (pierre peinte) -> 84 fichiers `assets/bordures_larges/b_i_j.glb` (1,67 M triangles, 72 Mo), repères Unreal
  (mot-clé `bordures_larges/`), matériaux : `tools/trottoirs/unreal_materiaux.py`.
- **Boulevard Moulay Youssef** : le terre-plein (assets/median/moulay_youssef.json, ~5 m) est plus étroit que l'espace laissé
  entre les chaussées des tuiles (~9 m) ; les bandes vides de chaque côté (sol gris) faisaient un second trottoir.
  `tools/trottoirs/moulay_youssef.py` les comble : gazon M_Casa_Gazon à 0,226 m (1 190 m2) + faces de bordure
  peintes le long des chaussées (3,2 km) -> `assets/moulay_youssef/gazon_bandes.glb`.- Les dessus de bordure et les bandes de gazon n'ont plus AUCUNE collision (`tools/trottoirs/sans_collision.py`) : avec la collision de l'import, la voiture de départ (BMW comme 190E) reposait de travers, roues gauches en l'air.

## 2026-11-23 — Routes et trottoirs d'après route_avenue_lite.glb, bordure jaune seule, Moulay Youssef, voiture qui flottait (Claude)
- `tools/route_avenue/` : vue de dessus du modèle (280 px/m), textures répétables T_Avenue_Asphalte (3 m) et
  T_Avenue_Trottoir (0,75 m) + normales ; M_Route_Avenue / M_Trottoir_Avenue (deux échelles mélangées) deviennent parents
  de M_102865n (chaussées des tuiles, ancien parent M_Casa_Asphalte) et M_8i8j9i (trottoirs et sol des tuiles, ancien
  M_Casa_Maitre). NB : M_8i8j9i sert aussi au sol nu des tuiles (d'où les « briques partout » du premier essai).
- Bordure : jaune du modèle (0,654 / 0,295 / 0,002 linéaire), plus de rouge / blanc, peinture plus couvrante.
- Moulay Youssef : bandes de gazon relevées à 0,245 m pour couvrir la bordure blanche du terre-plein (0,24 m) qui
  restait visible au-dessus.
- Voiture qui flottait au départ (BMW comme 190E, jour de quelques cm sous les pneus, vue au ras du sol) : les marquages
  posés en repères avaient une collision exacte, les roues reposaient sur les lignes / la bande d'asphalte de la
  promenade. Plus de collision sur tous les SM_*marquages* (`tools/trottoirs/sans_collision.py`) ; plateaux gardés.- **Cause réelle de la voiture qui flottait** (diagnostic `-CasaDiagRoues` ajouté à CasaVoiture.cpp : rayon sous chaque roue
  10 s après l'apparition) : les 4 roues touchaient un objet à 0,246 m (route à 0,046) = la boîte de collision que l'import
  avait faite aux bandes de gazon de Moulay Youssef (le terre-plein commence au départ, près de la mosquée), utilisée
  parce que j'avais mis CTF_USE_SIMPLE_AS_COMPLEX. EditorStaticMeshLibrary.remove_collisions (obsolète) ne retirait rien.
  `sans_collision.py` vide maintenant `agg_geom` (1 boîte retirée par maillage) : dessus de bordure, bandes de gazon,
  marquages (sauf plateaux), gerbes et écume. Asphalte éclairci (x 1,45).- (suite) Asphalte d'avant remis (M_102865n -> M_Casa_Asphalte, `tools/route_avenue/retour_asphalte.py`). Bordures « en
  briques » comme le modèle : M_Bordure dessine des blocs de 60 cm (5 par unité de texture : u = 1 pour 3 m), joints sombres
  de ~1,5 cm, teinte un peu différente par bloc, jaune seul. Relief de 4 cm du dessus de bordure essayé puis abandonné
  (x3 triangles, 211 Mo) : `bordures_larges.py` FACES = False.
## 2026-11-23 — Carte interactive de Codex : annotations refaites, recapture des zones travaillées (Claude)
- Trottoirs : retour à la version précédente (M_8i8j9i -> M_Casa_Maitre, `tools/route_avenue/retour_trottoir.py`).
- `resultats_codex/carte_interactive_casa/carte.html` (ancienne : `carte.html.avant_claude_20261123`) : affichage de Codex
  inchangé ; annotations refaites : outils main levée, ligne et zone clic par clic, rectangle, cercle, flèche, repère,
  texte ; catégories avec couleurs (route, trottoir, mur végétal, bâtiment, villas, arbres, plage, à supprimer, autre) ;
  outil Sélection (déplacer la forme, glisser un sommet, Alt+clic retire un sommet), modification de couleur / trait /
  catégorie, liste des annotations (note éditable, masquer, supprimer, aller à) ; mesures en direct (m, m2) ;
  annuler / rétablir (Ctrl+Z / Ctrl+Y), Suppr, raccourcis clavier, Espace ou clic droit pour déplacer ; quadrillage 100 m (G) ;
  « X, Y » pour aller à des coordonnées ; export JSON v2 (mètres du jeu, contour et mesure de chaque forme), « Copier pour
  Claude », import v1 / v2, PNG avec coordonnées. Les annotations v1 du navigateur sont reprises.
- `capturer_zones.py` : recapture seulement des zones (Anfa Place / El Hank, El Hank, promenade Hassan II, bd Moulay
  Youssef), même grille ; plus cohérent : 4 s d'attente par tuile (au lieu de 0,35 s : villas et instances chargées) et
  exposition fixe (r.EyeAdaptationQuality 0) ; remplace les tuiles de la version courante et refait l'aperçu.
  Lancé après la fin de l'actualisation complète de Codex (en cours à 12h25).- (suite, même jour) **Calques du jeu** (`calques.py`, injectés dans carte.html : le serveur de Codex ne sert que la page et
  les images) : routes (71 330 tronçons, grands axes, sens uniques), villas réelles (10 156, emprise orientée, modèle,
  cellule), arbres et palmiers hors jardins (403 103, compressés par case de 250 m), bâtiments posés (repères), tuiles,
  zones retravaillées, murs végétaux ; cases à cocher, index spatial de 250 m (page 5,8 Mo de calques, chargés en ~0,2 s).
  Relancer `python calques.py` après une reconstruction du jeu.
- **Outil Info (I)** : clic -> villa (modèle, cellule, cap, dimensions), bâtiment posé, route (largeur, sens unique), arbre ou
  palmier, zone retravaillée, tuile, annotations ; « Créer une tâche ici », « Copier ».
- **Tâches** : chaque annotation a un numéro (#n, affiché sur la carte) et un statut (à faire / fait / à revoir) ; filtre par
  statut ; « Copier les tâches » (texte lisible + JSON des tâches non faites) ; import `casa-statuts-v1`
  ({statuts: {num: {statut, reponse}}}) pour que je renvoie l'avancement, la réponse s'affiche sous la tâche.
- Vue dans l'adresse (`#calques=…&x=…&y=…&z=…&info=x,y`) ; double-clic sur les coordonnées copie le lien de la vue.
- Essai automatique : `tester_carte.mjs` (Brave sans fenêtre piloté par DevTools) : aucune erreur, captures dans
  `comparaisons/trottoirs_20261123/test_carte`. Recapture des zones faite (34 tuiles, version v_7c449bcd7d1faa).## 2026-11-23 (soir) — Retouches d'après les tracés de la carte interactive (55 annotations) (Claude)
- Tracés simplifiés : `tools/retouches_20261123/annotations.py` ; vues de contrôle (carte + tracés + données du jeu) :
  `apercu.py` -> `comparaisons/retouches_20261123/`.
- **Trottoirs au milieu de la route (zones jaunes 19, 41, 42, 43)** : `terre_pleins_lib.py`, `retirer_terre_pleins.py`
  (morceaux de trottoir entourés de chaussée, et partie dans la zone des terre-pleins centraux ; dessus + faces de bordure
  dégénérés dans tile_-4_-1, tile_-3_-1, tile_-2_0, sauvegardes `.bak-20261123b` ; l'îlot piéton de la zone 43 et le
  rond-point gardés) ; asphalte sous les trous (`chaussee_glb.py` -> `assets/retouches_20261123/chaussee.glb`,
  M_102865n, hauteur de la route sommet par sommet) ; dessus de bordure refaits (b_-2_-1, b_-1_0) ; 27 plantes posées
  sur ces trottoirs retirées.
- **Marquage** (`tools/el_hank/routes.py`, ancienne version `.avant_20261123b`) : dos d'âne et zébras d'une bordure à
  l'autre (largeur mesurée sur la chaussée à l'endroit du plateau, terre-plein de moins de 7 m traversé) ;
  `CASA_ROUTES_PLUS` (chaussée ajoutée), `CASA_ROUTES_LIBRE` (zone 19 rendue au marquage d'El Hank). Les 5 secteurs
  rejoués (El Hank, anfa_cote, Anfa A, B, C ; emprises identiques, sauvegardes dans
  `tools/retouches_20261123/sauvegarde_marquage`). Promenade (`marquages.py`, ancienne `.avant_20261123b`) : passage 16
  déplacé sur le trait 17 (x -576), double ligne de la zone 43 redressée (médiane glissante sur 51 coupes de la chaussée
  large), rien en zone 19. GLB refaits (blender_marquages.py).
- **Mur végétal** : boucle autour du parc aux palmiers d'après le tracé rouge 4 (le mur suivait les allées et coupait le
  parc : le « rectangle vert au milieu » est supprimé) — `tools/el_hank_mur/plan.py` (ancien `.avant_20261123b`), murs
  refaits (111 000 faces). Tracé 21 : la bande végétale `assets/cabestan_strip.glb` retirée sur 4 m autour du tracé
  (`couper_strip.py`, 14 900 triangles, sauvegarde `.avant_20261123b`) ; la façade du restaurant Cabestan n'est pas touchée.
- **Clôtures des villas** : les 607 villas « AjoutsAnfa » de Codex (`villas_manquantes_anfa_20261119`) avaient maison et
  jardin en jeu, mais ni portail, ni muret, ni palmier (instances jamais versées). `clotures_ajouts_anfa.py` : pour les
  558 encore en jeu, murets x1,35 (blanc / blanc cassé / beige), piliers, haie bombée dessus, lierre côté rue, 521
  portails, massifs, palmiers du jardin et couronne de palmiers des Canaries le long de la clôture (4 068).
- **Rochers** : `zones_rochers.py` (zones vides : sable d'El Hank sud 82 000 m2 et terrain vague devant la Cascade 15 000 m2,
  hors chemins, voirie et repères ; sol de la pointe d'El Hank jusqu'à 7 m relevé), `rochers.py` : 149 rochers supprimés
  (bleu 20), les 1 968 autres (El Hank, Anfa) -> SM_Rocher_Concarneau ; 1 963 plaques SM_Rocher_Plage13 (beach_rocks13
  allégé à 3 000 tri) en nappes « fluides » (champ de bruit lissé, plaques dans le sens du flux, plus petites sur les
  bords). Modèles : `preparer_rochers.py`, Unreal `unreal_rochers.py`.
- Chaîne : `tools/retouches_20261123/instances.py` appelé à la fin de `murs_hauts.py` ; sauvegarde
  `Donnees/instances.bin.bak-20261123-retouches`. Unreal : `import_unreal.py` (mots-clés `retouches_20261123/`,
  `assets/cabestan_strip.glb`), puis `unreal_retouches.py` (asphalte, bordures, collisions, Nanite).
- (suite) Reconstruction faite (8 min) ; captures en jeu : `comparaisons/retouches_20261123/jeu/` (planches 0-2).
## 2026-11-23 (soir) — Nouveau joueur d'après le zip de l'utilisateur (en cours, Claude)
- Source : `resultats_codex/personnage_maroc_20261123/source` (zip 32dc32cd-…, 2 M triangles, squelette Mixamo 52 os,
  pose de repos en T, 1,90 m) ; référence : `reference/planche.png`.
- `tools/personnage_maroc/preparer.py` : épaules dégonflées (deltoïde rapproché de l'axe du bras, x0,84 au centre, haut
  de l'épaule -1,5 cm), décimation à 60 000 triangles, données de la tête ; `visage.py` : portrait de face de la planche
  projeté sur la texture (calé par les yeux et la bouche, échelle 1,93), crâne rasé (teinte du front), monture des
  lunettes au noir ; `assembler.py` -> `travail/joueur.glb` (textures 2048) ; rendus `rendu.py` / `rendu_ortho.py`
  -> `comparaisons/personnage_maroc_20261123/`.
- Arrêté : disque C: plein (0 Mo libre). Reste : import Unreal (squelette différent de morocco : IK rig, retargeters
  GASP / City Sample, chemins dans CasaControleur.cpp / CasaAnimPersonnage.cpp), reconstruction.
- (suite) Place libérée (accord de l'utilisateur) : Saved/StagedBuilds, Saved/Crashes, vieux journaux, sauvegardes
  instances.bin inutilisées (complexe, elhank, promenade, piscines), modèle « shaded » extrait -> 11 Go libres.
- Visage : fondu du front sur 170 px, crâne à la teinte du front. Unreal (`tools/personnage_maroc/unreal_joueur2.py`) :
  /Game/Casa/Personnage/Joueur2 (joueur, IK_Joueur2), RTG_UEFN_Joueur2 (GASP), RTG_CSBase_Joueur2 + AnimsCS/*_Joueur2
  (voiture, banc), RTG_Morocco_Joueur2 + moroccoIdle/Walk/Run/Jump_Joueur2 (`unreal_doigts.py` : doigts sans source).
- C++ (CasaAnimPersonnage, CasaBanc, CasaControleur, CasaEntreeCS, CasaSonsVoiture ; anciens en `.avant_joueur2`) :
  chemins du joueur -> Joueur2, os « Chest » -> « Spine2 ».
- (suite) Reconstruction faite ; essai `-CasaTestLocomotion` : PASS (regard ±45°, marche 6,9 m, course 7 m/s, saut et
  réception) ; captures `comparaisons/personnage_maroc_20261123/jeu/` (après la course la caméra finit contre un mur :
  trajet de l'essai, pas le personnage).

## 2026-11-23 (nuit) — Retour à l'ancien joueur (morocco) et cause du lag (Claude)
- C++ : les 5 fichiers `.avant_joueur2` remis (CasaAnimPersonnage, CasaBanc, CasaControleur, CasaEntreeCS, CasaSonsVoiture),
  dans `C:\dev\Casa\Source\Casa` et `tools/unreal/cpp` ; reconstruction à faire (disque plein). Les assets Joueur2 restent.
- Lag : la partie de 20 h 19 tournait à 29 images/s (60-70 le matin), carte graphique à 98 %. Cause : le serveur de la carte
  interactive de Codex (`resultats_codex/carte_interactive_casa/serveur.py`, pythonw depuis le 21/11) relance sans fin
  une capture de toute la ville (copie du jeu de 11 Go + Casa.exe hors écran, 2560x1440, distance x4, ~20 min) : la copie
  remplit le disque, l'écriture échoue (« No space left on device »), la signature n'est jamais mise à jour, et il recommence.
  Il tourne en même temps que le jeu (GPU partagé) et laisse le disque plein (972 Mo libres). Les rochers ne sont pas en cause
  (~4 000 instances sur 6 millions). En attente de l'accord de l'utilisateur pour arrêter ce serveur (processus de Codex).
- Avec l'accord de l'utilisateur : serveur de la carte (pythonw) et son Casa.exe caché arrêtés, dossiers `calcul_*` supprimés
  (14 Go libres), reconstruction lancée avec l'ancien joueur. Ne relancer `serveur.py` qu'après avoir corrigé sa boucle
  (copie complète du jeu à chaque essai, réessai sans fin si l'écriture échoue).
- Reconstruction réussie (8 min 15 s) : le jeu est de nouveau avec morocco.
- Carte interactive corrigée (`resultats_codex/carte_interactive_casa`, anciens fichiers en `.avant_claude_20261123b`) :
  `capturer.py` ne lance pas de capture si le jeu (Casa.exe) tourne et arrête la sienne dès que le jeu est lancé ;
  copie du paquet en liens physiques (8,9 Go recopiés, 0 octet pris) ; refus de démarrer sous 6 Go libres ; capture en
  priorité basse ; contrôle que le paquet n'a pas changé pendant la capture. `serveur.py` : après un échec, nouvel essai
  dans 10 min, 30 min puis 1 h, abandon après 3 échecs pour la même version du jeu. Serveur relancé (`--silencieux`).
- Fenêtre de terminal toutes les quelques secondes (tasklist) : lancée sans fenêtre (CREATE_NO_WINDOW), serveur relancé.

## 2026-11-23 (nuit) — Rochers du rivage : Nordic Beach Rock Formation (Megascans, Fab) à la place de Concarneau (Claude)
- Source de l'utilisateur : `assets/rochers_plage/source/nordic_beach_rock_raw.glb` (279 Mo, 2 M triangles, textures 8K).
- `tools/rochers_plage/alleger.py ... nordic_beach_rock_lite.glb 5000 2048 --weld` : 5 000 triangles, textures 2K, 15,8 Mo ;
  contrôle `comparaisons/rocher_nordic_20261123/comparaison.jpg` (source / allégé, quasi identiques).
- `preparer_rochers.py` (CASA_ROCHERS=Nordic ; rôle « n » pour la carte de relief) -> `modeles/Nordic.glb`, `Nordic_c.jpg`,
  `Nordic_n.png` ; `unreal_rochers.py` (CASA_ROCHERS, relief branché sur Normal) -> SM_Rocher_Nordic, sans Nanite, sans
  collision, 3 LOD. Anciennes versions en `.avant_nordic`.
- `rochers.py` : les blocs du rivage deviennent SM_Rocher_Nordic (même place et cap, même longueur, hauteur x0,75..1,0,
  enfoncés de 15 %) ; `vers_nordic()` a converti sur place les 1 968 rochers Concarneau d'instances.bin (sauvegarde
  `instances.bin.bak-20261123-nordic`). Les plaques de plage (beach_rocks13) ne changent pas.
- Reconstruction réussie (7 min) ; captures en jeu : `comparaisons/rocher_nordic_20261123/jeu/planche.jpg` (rivage d'El Hank et d'Anfa).
- Carte interactive : plus de mise à jour automatique (demande de l'utilisateur). Bouton « Mettre à jour la carte » dans
  `carte.html` (à côté de la date) -> POST /actualiser de `serveur.py`, qui lance `capturer.refresh()` une fois ; l'état
  affiche « mise à jour disponible » quand le jeu a été reconstruit depuis. Anciennes versions en `.avant_bouton_20261123`.
- Bouton invisible chez l'utilisateur (page ouverte en file:// ou ancienne page en cache) : bouton toujours affiché, appels à http://127.0.0.1:18763 en file:// (en-têtes CORS côté serveur), carte.html servie sans cache. Vérifié dans Brave sans fenêtre (tester_carte.mjs).

## 2026-11-23 (nuit) — Aïn Diab : parking de Megarama comme dans Godot, lignes de la corniche refaites (Claude)
- L'utilisateur (3 vues aériennes de référence, « t'as trop modifié sur la partie Aïn Diab, la porte du parking à côté de
  Megarama ainsi que son mur, les routes de ligne je veux que tu perfectionnes » ; réponses : images = guide pour les
  lignes, mur/porte « comme dans Godot », lignes sur toute la corniche).
- Parking : dans Unreal c'était le repère traité 071_parking (Nanite) : piliers en pointes blanches, portail sans grille,
  pas de bougainvilliers, bordures des bandes peintes en jaune (matériau commun des bordures). Remplacé par
  `assets/parking_megarama/parking.glb` (le modèle de Godot) importé avec ses matériaux, sans Nanite
  (`tools/mur_foret/import_unreal.py` : mots-clés `parking_megarama`) ; acteur SM_071_parking supprimé.
- Lignes : celles de la corniche (build_route.py, validées le 08/11) s'affichaient pâles. `tools/ain_diab_lignes/` :
  `preparer.py` (chaussée de la corniche, couloir à sens unique), `tools/el_hank/routes.py` (nouvelle option
  CASA_ROUTES_UNIQUE : voies de 3,9 m en pointillés, pas de double ligne ; ancien fichier `.avant_ain_diab`),
  `assembler.py` (lignes de la corniche reprises des repères route_0..3, 1,5 cm plus haut + passages zébrés et plateaux
  rouges dans le couloir ±16 m : 15 passages), `blender_marquages.py` -> `assets/ain_diab_lignes/{marquages,plateaux}.glb`,
  import, `unreal_apres.py` (anciennes lignes des routes 073..076 masquées, marquage sans collision).
  Contrôles : `comparaisons/ain_diab_20261123/`.
- Reconstruction réussie (7 min) ; captures après : `comparaisons/ain_diab_20261123/apres/` (planche_parking, planche_lignes_0/1) : mur bleu-blanc, portail à grille et bougainvilliers revenus ; lignes blanches nettes et passages rouge et blanc sur la corniche.
## 2026-11-24 — Grand chantier (21 tâches de la carte + Morocco Mall), lot A : Aïn Diab #11 à #18 (Claude)
- Tâches de la carte interactive (version v_6e6077422dc0d1) simplifiées : `comparaisons/grand_chantier_20261124/annotations.json`
  (consignes 1 à 14, ordre des lots A, B, C, D, E ; beachrock = beach-rocks13). Outils : `tools/grand_chantier/vue.py`
  (vue de dessus des tuiles de la carte + tracés), `sonde.py` (maillages présents dans un tracé : tuiles, repères traités,
  repères du manifeste), `glb_outils.py` (triangles rendus dégénérés, sauvegarde `.avant_20261124`).
- **#17 « we CASA blanca »** : `tools/build_rond_point_megarama.py` (ancienne version `.avant_20261124`) : lettres x1,6
  (13 m), le long du trait de l'utilisateur, côté est de la pelouse, lisibles depuis la route ; palmiers inchangés.
- **#18** : les 4 bornes de Megarama (mg_column, 0,8 m) au bord nord du rond-point retirées de `assets/godot/megarama.glb`
  (`megarama_bornes.py`).
- **#13 #14** : terre-pleins des entrées du rond-point de Megarama retirés (`terre_pleins.py A 13 14`, tile_-4_-1), asphalte
  dessous (`chaussee_glb.py A` -> `assets/grand_chantier/chaussee_A.glb`), marquage posé dessus retiré (anfa_routes B/C,
  marquages arrondis).
- **#12 #15** (réponse : « terre-plein + palmiers ») : pavé plat de chemin piéton OSM posé sur la chaussée retiré
  (`CASA_CHEMINS=1 terre_pleins.py A2 12 15`, tile_-3_-1 / -4_-1) et vides de la chaussée comblés (`fermer_routes.py A3`) ->
  `chaussee_A2.glb`, `chaussee_A3.glb` ; terre-plein central neuf (`terre_plein_neuf.py 12 15` : axe de la chaussée lissé,
  2,4 m, bordure 18 cm, dessus/bordure des trottoirs des tuiles) -> `assets/grand_chantier/terre_plein_{12,15}.glb`.
- **#11 #12 palmiers longs** : 3 sur l'îlot du rond-point #11, 14 sur le terre-plein #12 (`palmiers_A.py` ->
  `palmiers_A.json`) ; palmier de la corniche tree_18 (25 m), sorte `tree_grand_chantier` ; `instances_gc.py` (appelé à la
  fin de `tools/retouches_20261123/instances.py`, ancienne version `.avant_20261124`) : palmiers + plantes retirées de la
  chaussée rendue et des terre-pleins neufs (63) ; sauvegarde `Donnees/instances.bin.bak-20261124-grand-chantier`.
- **#16** : la chaussée de la corniche (repères 073/074) passait à plat sur la promenade et sur le trottoir sud : bordure
  ajoutée des deux côtés (25 cm, +15 cm), ouverte aux rues qui débouchent (`bordure_16.py` -> `assets/grand_chantier/bordure_16.glb`).
- Unreal : `tools/mur_foret/import_unreal.py` (ancienne `.avant_20261124`) : mot-clé `grand_chantier/`, et un repère du
  manifeste réimporté est reposé à ses matrices (megarama, rond-point) ; à lancer avec l'éditeur complet
  (`UnrealEditor.exe ... -ExecCmds="py ..."`, le commandlet ne pose pas d'acteur) ; puis `tools/grand_chantier/unreal_apres.py`
  (matériaux des SM_grand_chantier_*, reparer_tuile, marquages lissés et arrondis, réglages habituels).
- #10 (jardin « comme sur la carte ») : en attente d'une image de référence.
- (lot A, suite) #12/#15 : le damier vu sur la chaussée était le terrain des tuiles, au même niveau que la route en pente
  et que l'asphalte de comblement (scintillement) : sommets du terrain sous la chaussée des tracés abaissés de 35 cm
  (`terrain_sous_route.py 12 15`, `glb_outils.abaisser`) ; vides restants comblés (`fermer_routes.py A3` ->
  `chaussee_A3.glb`) ; enseigne #17 tournée de 180° (lisible depuis la route). Outils de contrôle : `point.py` (tout ce
  qui recouvre un point), `planche.py`.
## 2026-11-24 — Grand chantier, lot B : El Hank #3 à #9 (Claude)
- **#3** : `tools/build_elhank_station.py` (ancien `.avant_20261124`) : angle du mur ramené sur le trait de l'utilisateur
  (le mur ne passe plus sur le trottoir), portail à barreaux de la version Godot remis (vantaux pleins du 23/11 retirés) ;
  réimport `tools/grand_chantier/unreal_station.py` (matériaux d'origine des emplacements revenus, st_bars).
- **#4** : rues résidentielles / de service, chemins et places piétonnes (avec trottoirs et marquage) retirés dans le
  rectangle, boulevard et rond-point gardés (`routes_4.py`, tile_-2_0) ; les 66 rochers Nordic posés là retirés.
- **#6 #7 #8 #9** (« c'est juste de la terre, remplace-la par le beachrock, collé, sans espace ») : nappe jointive de
  SM_Rocher_Plage13 (beach_rocks13) : dalle sombre de hank_courts (#7/#8, 96 000 m2, parking exclu), sable et terre de la
  pointe dans le tracé #6 (69 000 m2, phare / sémaphore / pistes / rochers du bord exclus), sol rouge #9 (15 000 m2) :
  9 583 plaques en quinconce (x3,6 au cœur, x1,6 au bord, aplaties) ; anciennes nappes retirées.
- **#5** : 318 rochers Concarneau tous les 4,2 m le long du tracé (1 335 m, toute la côte de la pointe), long côté dans
  le sens du tracé ; Nordic retirés à moins de 7 m.
- Chaîne : `couverture_B.py` -> `rochers_B.npz`, `rochers_B_vider.json` ; `instances_gc.py` (sortes
  `tree_rochers_plage_gc`, `tree_rochers_concarneau_gc`, 2 546 rochers retirés).
## 2026-11-24 — Grand chantier, lots C (début) et D (grillage) (Claude)
- **#1 #2** : les deux îlots triangulaires du carrefour (x -578 / -614, y 70 ; dessus de trottoir des tuiles,
  `ilots_1_2.json`) : gazon (M_Casa_Gazon, îlot - 0,35 m) et clôture basse de pelouse de l'utilisateur
  (`assets/grand_chantier/source/russian_city_fence.glb`, mise à 2 m x 0,5 m, peinte en vert), panneaux ajustés aux côtés
  (`ilots_1_2_geo.py`, `ilots_1_2.py` Blender -> `assets/grand_chantier/ilots_1_2.glb`).
- **#19 #20 #21** : le grillage de la forêt (corniche ouest) ondulait ; tracé remplacé par les traits de l'utilisateur
  (`grillage_19_21.py`, `tools/grillage_foret/plan.json`, ancien `.avant_20261124`), grillage refait
  (`tools/grillage_foret/build.py`, anciens glb `.avant_20261124`) ; arbres de la forêt restés hors de l'enceinte ou sur le
  nouveau tracé retirés (`instances_gc.py`).
- Restent : point 1 (trottoirs homogènes : sol de la mosquée / sol rose des villas, emprises à préciser), #10 (jardin :
  référence à fournir), point 13 (lignes de la corniche ouest d'après les captures), point 14 (Morocco Mall).
- (lot A, suite 2) #12/#15 : asphalte de recouvrement sur tout l'intérieur des tracés hors trottoirs/terre-pleins
  (`asphalte_12_15.py` -> `assets/grand_chantier/chaussee_A4.glb`, 6 mm au-dessus de la chaussée, grille de 1,5 m) ;
  `chaussee_A2` / `A3` retirés du niveau. Aspect inchangé vu de haut (damier clair) : à revoir avec l'utilisateur.
- Contrôles : `comparaisons/grand_chantier_20261124/controle/` (planche_A, planche_A5, planche_B1, planche_CD).
## 2026-11-24 — Grand chantier, lot E (Morocco Mall) et point 13 (lignes de la corniche ouest) (Claude)
- **Morocco Mall** d'après l'image satellite de l'utilisateur (`comparaisons/grand_chantier_20261124/lotE/satellite.png`) :
  calage sur la carte (rond-point au nord, 0,63 m par pixel, sans rotation), contours relevés à la main
  (`tools/morocco_mall/plan.py` -> `plan.json`) ; `textures.py` (toit = image satellite recadrée, façade crème à panneaux
  et affiches, façade vitrée, verrière) ; `build.py` (Blender) : bâtiment en lentille de 20 m (≈470 x 110 m), façade crème
  côté boulevard, vitrée côté mer, acrotère, verrière nord, coupole ovale argentée, coupoles vitrées, sphère argentée
  (IMAX), lagune côté mer, chapiteau blanc au sud-ouest -> `assets/morocco_mall/mall.glb` ; l'ancien
  SM_godot_aksal_mall_3d_v2 retiré du niveau ; 68 instances sous l'emprise retirées (`instances_gc.py`).
- **Lignes de la corniche ouest** (x -7 100 à -4 262) : `tools/el_hank/routes.py` sur un nouveau secteur
  (`tools/corniche_ouest/`, secteurs déjà faits exclus) : 420 tronçons, 511 carrefours, 26 plateaux ->
  `assets/corniche_ouest/{marquages,plateaux}.glb` ; ancien marquage retiré dans l'emprise
  (`tools/promenade_hassan2/retirer_marquage.py`, ancien `.avant_20261124` ; couche `m_prom_-6_-3`).
## 2026-11-24 — Sol de la mosquée jusqu'aux tracés #22 / #23 (Claude)
- « Le sol de la mosquée doit aller jusqu'à 22 et 23, sinon tu t'arrêtes au trottoir » : `tools/grand_chantier/sol_mosquee.py`
  -> `assets/grand_chantier/sol_mosquee.glb` (M_9exyim, le dallage beige des tuiles, UV m/16, 1,2 cm au-dessus) :
  sol gris (terrain, places et chemins piétons, M_8i8j9i) relié à l'esplanade jusqu'aux trottoirs des rues (trottoirs non
  couverts) ; le long de la mer entre l'esplanade et les traits #22 (est) / #23 (ouest), trottoirs compris ; jamais sur la
  chaussée, la végétation, la promenade ; rien à l'est de #22 ni dans l'îlot d'immeubles (x > 300) : 22 600 m2.
  Contrôle : `comparaisons/grand_chantier_20261124/controle_mosquee/`. (Sol rose devant les villas : pas encore tracé.)
- (suite, « va jusqu'à la fin du trottoir ») : les trottoirs qui bordent ce sol, côté esplanade (à moins de 6 m), sont aussi
  couverts jusqu'à la bordure (calque à la hauteur du dessus du trottoir) ; ancienne version `sol_mosquee.py.v1`. 25 900 m2.
## 2026-11-24 (midi) — Retours de l'utilisateur : villas, #12/#15, beachrock, #10, Morocco Mall, façades (Claude)
- **Dallage rose des villas** (« pas bien fait ; le gris doit être du gazon, les autres à refaire », réponse : partout) :
  `tools/clotures_villas/trottoirs.py` (ancien `.avant_20261124`) : trottoir rose sur toute sa largeur jusqu'à 20 m des
  parcelles (avant : coupé à 8 m, d'où les morceaux gris), chemins piétons gris devant les villas en rose, sol nu gris entre
  parcelle et trottoir -> gazon (M_Casa_Gazon, `importer_unreal.py` FORCE 'gazon') ; + villas AjoutsAnfa (607) : 153
  maillages, 1,63 km2 de rose, 0,71 km2 de gazon. Groupe d'instances kit_trottoir_villa refait par `instances_gc.py`.
- **Fosses d'arbres vides** (« mettre des palmiers sur les carreaux », palmiers seulement) : `fosses_vides.py` : 385 fosses à
  moins de 20 m d'une villa, sans arbre à 1,5 m -> grand palmier fin (tree_18, 19 m).
- **#12 #15 Anfa Place** (« c'est éclaté, avant c'était mieux, il y avait juste le damier gris ») : terre-plein, asphalte
  de comblement et terrain abaissé retirés (tuiles remises depuis `.avant_20261124`, #13/#14 refaits) ; seuls les chemins
  piétons et morceaux de trottoir posés sur la chaussée dans les tracés sont remplacés par de l'asphalte, même emprise, à
  hauteur de la route (`chemins_en_asphalte.py` -> `chaussee_A5.glb`) ; palmiers de #12 sur le trottoir sud.
  Fichiers de la 1re version dans `tools/grand_chantier/annule_12_15/`.
- **Morocco Mall** : retour au modèle précédent (SM_godot_aksal_mall_3d_v2 reposé par `reposer_reperes.py`, nouveau
  mall retiré du niveau, instances sous l'emprise rendues) ; `tools/morocco_mall/` gardé pour plus tard.
- **Beachrock** (« le modèle apparaît en haut, ça laisse de l'espace ») : plaques d'épaisseur fixe 0,30 m enfoncées de
  0,20 m, recouvrement plus fort (pas 0,58) : 14 440 plaques (`couverture_B.py`, ancienne `.v1`). Si encore troué :
  forest_ground03.glb.
- **#10** : 22 palmiers des Canaries (ceux du bosquet de Megarama) sur les pelouses du jardin (`jardin_10.py`).
- **Façades (modèle agentic_0003 de l'utilisateur)** : `tools/facades_rue/build.py` : image de référence projetée sur les
  faces côté rue (calage mesuré sur les silhouettes), côtés en enduit -> `assets/facades_rue/facades_rue.glb` (pas encore
  posé en ville). Comparaison : `comparaisons/facades_rue_20261124/planche_apres.jpg`. Real-ESRGAN indisponible (torch).
## 2026-11-24 (après-midi) — Hanout dans la rangée de façades, immeuble « Café Bouarfa » noir, tram (Claude)
- **Hanout** (`assets/hanout/hanout.glb`, 5/11) placé au rez-de-chaussée de l'immeuble 07 de la rangée de façades
  (`tools/facades_rue/build.py`) : mis à la taille du renfoncement du rideau (x 14,95..21,6, 4,65 m), façade au nu,
  auvent sur le trottoir, faces de la photo derrière lui retirées. Contrôle : `comparaisons/facades_rue_20261124/zoom_hanout.png`.
- **Immeuble « Café Bouarfa »** (SM_godot_mixte_med_light, x -470, y 50) noir en jeu : ses deux emplacements de matériau
  étaient vides (aucun matériau importé) ; réimporté avec ses matériaux (`import_unreal.py`, assets/godot/mixte_med_light.glb).
- **Tram** (« pas de nom de station, il manque beaucoup de choses ») : CasaTram.cpp et tram.json inchangés depuis le 20/11
  (215 quais nommés, tout chargé) ; mais les matériaux /Game/Casa/Tram n'avaient pas l'usage « instanced static meshes »
  -> dans le jeu construit, panneau vert, pastilles des lignes, écran du distributeur, etc. dessinés avec le matériau par
  défaut (noirs). `tools/unreal/tram_usages.py` coche l'usage sur tous. Captures : `comparaisons/tram_20261124/`.
## 2026-11-24 (après-midi) — Trottoirs « sans sens » au milieu des routes retirés dans toute la ville (Claude, en cours)
- Règle validée par l'utilisateur : on garde les îlots de ronds-points (circularité >= 0,75) et les terre-pleins longs
  (>= 40 m, 1,2..12 m de large) ; on retire tout autre morceau de trottoir entouré de chaussée (>= 70 % de sa couronne).
- `tools/ilots_ville/recenser.py` (303 tuiles, 14 min) -> `ilots.json` : 2 232 absurdes (157 600 m2), 2 177 terre-pleins
  longs, 3 ronds-points ; `retirer.py` : 2 195 îlots retirés dans 242 tuiles (91 757 triangles, sauvegardes
  `.avant_ilots_20261124`), asphalte dessous à la hauteur de la chaussée -> `assets/ilots_ville/asphalte_*.glb` (79) ;
  îlots #1/#2 du grand chantier gardés.
- Objets posés sur ces îlots retirés (`instances_gc.py`, 13 866 pièces : arbres, fosses, panneaux, poubelles, bancs...) ;
  les feux (utilisés par CasaCirculation pour les carrefours à feux) sont déplacés sur le trottoir le plus proche
  (`feux.py` -> `feux_deplaces.json`, 584 feux).
- Réimport des 242 tuiles + asphalte par lots de 40 (`tools/ilots_ville/run.ps1`), réglages, dédoublonnage, construction.
- Pack Fab « MetaRoad : CitySample Pack » (gratuit) en cours de téléchargement par l'utilisateur ; ses matériaux de
  chaussée / trottoir / bordure serviront à habiller les routes une fois dans le projet.
- Premier lancement arrêté par manque de mémoire : en fait disque C plein (2,6 Go libres). Avec l'accord de l'utilisateur,
  supprimés : `C:\dev\Casa\Saved\StagedBuilds` (9 Go, recréé à la construction), 21 anciennes versions `v_*` de la carte
  interactive Codex (gardée v_6e6077422dc0d1, la plus récente), `C:\dev\Casa-validation` (15 Go, copie du 12/11) -> 37 Go libres.
  Serveur de carte Codex laissé tournant.
- Pack téléchargé copié dans le projet : `C:\dev\Casa\Content\UnrealDrive_CitySample` (252 assets : MI_Asphalt, MI_Sidewalks,
  MI_Concrete, textures bordure/trottoir/fissures, bornes, cônes). Réimport relancé par lots de 20 tuiles.
- Deuxième lancement coupé par Claude Code (mémoire basse) après 5 lots (100/321) ; reprise au lot 100 (`CASA_DEBUT=100`, run.ps1 accepte maintenant un lot de départ).
- Troisième coupure après les lots 100-160 (180/321) ; reprise au lot 180.

## 2026-11-24 (soir) — Quartier rose modélisé d'après la planche de l'utilisateur (Claude)
- Planche copiée en `assets/quartier_rose/source/reference.png`. `tools/quartier_rose/prep.py` : élévation du milieu de la planche
  découpée en 13 immeubles (12 px = 1 m, 106 m de rue, 10,5 à 16,8 m de haut), couleur d'enduit de chacun -> `plan.json`,
  texture `assets/quartier_rose/facades.jpg` (x4 Lanczos + netteté).
- `tools/quartier_rose/build.py` (Blender) -> `assets/quartier_rose/quartier_rose.glb` (3,4 Mo) : façades photo, côtés/arrière
  enduit, toits plats avec acrotère, édicules, climatiseurs, paraboles, citernes, 4 stores bordeaux en relief, trottoirs pavés
  + bordures, chaussée 9,2 m avec axe en tirets, 16 ficus (6 devant les arbres de la photo, 10 en face).
- Rendus de contrôle : `tools/quartier_rose/rendu.py` -> `comparaisons/quartier_rose_20261124/`. Pas encore placé dans la ville.
- Affinage (« affine le plus que ça ») : texture nettoyée (arbres, troncs et ciel peints bouchés, `fenetres.py`), 47 fenêtres
  creusées de 18 cm (détection par étages + 14 relevées à la main) avec appuis, encorbellement 0,8 m des deux immeubles roses,
  bandeau au haut du RDC, couvertines, 5 lampadaires.
- Modèle de l'utilisateur `moroccan_street_block__stylized_tier_i.glb` (108 Mo, 1,43 M triangles) copié en
  `assets/quartier_rose/source/street_block.glb`, allégé par `tools/rochers_plage/alleger.py` (120 000 triangles, textures 2K)
  -> `assets/quartier_rose/bloc_rue_lite.glb` (17 Mo) ; posé au bout de la rangée (x 106..128, façade vers la rue, ≈ 12 m de haut),
  arrière prolongé d'un volume enduit ocre ; rue prolongée à 131 m, 20 ficus. Modèle complet 19 Mo. Rendus `rendu2_*`, `planche_v2.jpg`.
- Îlots : réimport terminé (321/321), réglages, dédoublonnage, construction OK. Captures : les 79 bouche-trous d'asphalte
  sortaient BLANCS (SM_ilots_ville_* hors du filtre de unreal_apres.py, matériau par défaut de l'import). Corrigé :
  filtre étendu (`SM_ilots_ville_`) + `tools/ilots_ville/unreal_materiaux_asphalte.py` (M_102865n sur les 79), reconstruction.
- 2e passe (captures planche2) : îlots en anneau (712) -> leurs trous laissaient voir le terrain : `tools/ilots_ville/combler.py`
  les couvre d'asphalte (72 maillages `assets/ilots_ville/trous_*.glb`) et nettoie les marquages en jeu autour des îlots retirés
  (`assets/marquages_lisses` + `marquages_arrondis`, 81 911 triangles, 148 fichiers, sauvegardes .avant_ilots_20261124 ;
  composante à > 30 % près de l'îlot retirée entière, sinon coupée sur l'îlot). Contrôle : `marquages_avant_apres.png`.
- Pack MetaRoad : ses matériaux maîtres dépendent des UV de voies du plugin -> on garde nos matériaux et on leur donne des
  textures composées du pack (`tools/metaroad/composer.py` -> `assets/metaroad/*.png`, textures ordinaires non virtuelles) :
  asphalte en bande (grain du pack 6x3, fissures légères, bords et traces de roues), asphalte uni des bouche-trous
  (nouveau M_MR_Plaque), grandes dalles de trottoir (~46 cm). `tools/metaroad/appliquer.py` (M_102865n, M_8i8j9i ;
  anciennes valeurs dans `sauvegarde_materiaux.json`, retour arrière : `restaurer.py`). Bordures inchangées.
- `tools/ilots_ville/run2.ps1` : import trous + marquages par lots de 20, apres2.py, construction, captures
  (`comparaisons/ilots_ville_20261124/planche3.jpg`, `comparaisons/metaroad_20261124/planche.jpg`).

## 2026-11-24 (soir) — Château d'eau et salle de sport (modèles Hi3D de l'utilisateur) allégés (Claude)
- Château d'eau (« graffiti de gouttes ») : source copiée en `assets/chateau_eau/source/`, allégée par
  `tools/rochers_plage/alleger.py` (1,99 M -> 60 000 triangles, textures 2K, 61 -> 9,8 Mo). `tools/chateau_eau/porte.py` :
  baie ouverte du socle (trouvée par lancers de rayons) fermée par une porte métallique à deux battants du bleu des gouttes
  (cadre, nervures, grille d'aération, poignées, seuil) ; échelle réelle (baie 2,3 m -> tour 6,7 x 6,7 x 9,9 m), base au sol
  -> `assets/chateau_eau/chateau_eau.glb`. Rendus `comparaisons/chateau_eau_20261124/`.
- Salle de sport marocaine : végétation du modèle repérée (`tools/salle_sport/extraire.py` + `vegetation.py` : morceaux verts,
  troncs, revers des palmes, arbustes au sol ; clôture blanche, portillons et lits de pelouse gardés ; contrôle en rouge
  `masque.jpg`), retirée (`nettoyer.py`, 1,24 M faces), allégée (150 000 triangles, couleur 4K), puis remplacée par nos
  plantes (`planter.py`) : 6 date_palm aux places et hauteurs d'origine (~9 m), 43 ixoras dans les massifs ; échelle x 40
  (24,7 x 40 x 14,4 m) -> `assets/salle_sport/salle_sport.glb` (27 Mo). Rendus `comparaisons/salle_sport_20261124/final.jpg`.
  Pas encore placés dans la ville.
- (soir, 2e réglage, l'utilisateur : « oui fais-le [rustines] », « je ne vois pas les bordures de trottoir » + photo de bordure
  haute en granit et caniveau pavé, « je vois des trottoirs (lignes) jaunes au milieu de la route ») :
  - les « lignes jaunes » étaient les deux bords (dessus de bordure peints, assets/bordures_larges) d'un vrai trottoir étroit,
    devenu invisible parce que la texture de dalles MetaRoad était trop sombre (même valeur que l'asphalte vu d'en haut) ;
  - textures recomposées (`composer.py`) : bitume plus sombre (0,075 lin.), trottoir gris clair à joints marqués (0,27),
    granit clair moucheté (T_MR_Granit_C), caniveau pavé (T_MR_Caniveau_C) ;
  - bordure M_ihuu3v (face verticale des tuiles + dessus de 25 cm bordures_larges) : M_Bordure peint -> M_Casa_Maitre + granit
    (`tools/metaroad/appliquer2.py`, ancien état `sauvegarde_bordure.json`) ;
  - caniveau pavé de 30 cm côté chaussée le long de tous les bords de trottoir tournés vers une route
    (`tools/metaroad/bordures.py` -> `assets/bordures_mr/*.glb`, 84 fichiers, 7 861 km, M_MR_Caniveau, sans collision) ;
  - rustines sombres de l'asphalte retirées (`tools/unreal/asphalte.py`, sauvegarde .avant_20261124 ; M_MR_Plaque rattaché) ;
  - dessus de bordure le long des îlots retirés supprimés (`tools/ilots_ville/bordures_ilots.py`, 17 fichiers) ;
  - chaîne : `tools/metaroad/run3.ps1` (captures `comparaisons/metaroad_20261124/planche2.jpg`).

## 2026-11-24 (nuit) — Immeubles résidentiels v6 : les 6 modèles d'OpenCode refaits (Claude)
- Constat : les « affinés » d'OpenCode (`resultas_opencode/*_refined.glb`) masquaient la photo sous des volets / vitres /
  cadres en couleurs unies mal calés, d'où le rendu « éclaté ». Gardés tels quels (rien supprimé).
- Méthode (`tools/immeubles_residence_v6/`) : on repart des GLB d'origine (`assets/buildings/immeuble_residence_*.glb`,
  photo de la planche en façade) et on ajoute le relief du modèle de base de l'utilisateur
  (`agentic_0003_pack_glb_model (2).glb`, copié en `assets/immeubles_residence_v6/source/base_agentic.glb`) SANS masquer
  la photo : toute pièce creusée ou ajoutée reçoit la même photo projetée (UV recalées sur la face avant) :
  - ouvertures mesurées par OpenCode (`mesures_opencode.json`, extraites de refine_v5.py) creusées (fenêtres 18 cm, volets
    fermés 12 cm, portes 22 cm, rideaux 25 cm, ventelles 8 cm) ; encadrements (7 x 3 cm), appuis (saillie 8 cm) ;
  - corniches d'étage en saillie de 20 cm aux corniches DÉTECTÉES sur la photo (`corniches.json` ; celles d'OpenCode
    étaient décalées), couvertine du toit ;
  - normales des volumes remises vers l'extérieur (tournées vers l'intérieur dans les GLB d'origine) ;
  - photos nettoyées du fond blanc de la planche (`textures.py` : espace vers le voisin coupé, miroir depuis les bords,
    taches de blanc pur reconstruites ; murs blancs peints intacts).
- Sorties : `assets/immeubles_residence_v6/immeuble_residence_{bbc,6e85,14f6,974a,9fd5,atlas}.glb`.
  Rendus : `comparaisons/immeubles_residence_20261124/planche_v6.jpg`. Pas encore placés dans la ville.
- v7 (l'utilisateur : « affine encore, la forme des garages est bizarre, de vraies fenêtres avec la même texture, le toit doit
  ressembler au modèle 3D donné ») : `tools/immeubles_residence_v6/affiner_v7.py` -> `assets/immeubles_residence_v7/`
  (0,7-0,8 Mo chacun). Vocabulaire du modèle de base, toujours texturé par la photo projetée :
  - fenêtres creusées de 30 cm (fond sombre), montants, appui et linteau saillants de 25 cm ; volets fermés = deux battants
    à cadre + lames inclinées 35° ; vitrées = châssis, vitre (même photo, matériau brillant), petits bois ; ouvertes = vitre
    + battants à lames contre le tableau ;
  - garages : rideau à 5 cm en retrait avec nervures, glissières, caisson (le creux de 25 cm à tableaux étirés supprimé) ;
  - portes : vantail à cadre et traverses, seuil en pierre, linteau ; ventelles encadrées ;
  - corniches : dalle saillante 30 cm + sous-face 22 cm ;
  - toit : terrasse 1,10 m sous le haut de façade (le haut de la photo fait acrotère), faces intérieures, couvertine en
    pierre (bandes sans recouvrement : plus de carrés noirs aux angles), cage d'escalier + porte, parabole, antenne prises
    dans base_agentic.glb ; anciens accessoires de toit (local, parapet, parabole, garde-corps, appuis rouille) retirés.
  Rendus : `comparaisons/immeubles_residence_20261124/planche_v7.jpg` (face, 3/4, rapproché, toit).

## 2026-11-25 (nuit) — Quartier rose v7 + zone #24 reconstruite en rangées (Claude)
- Quartier rose v7 (`tools/quartier_rose/build_v7.py`, « fais la même chose qu'aux bâtiments ») : rez-de-chaussée relevé sur
  la planche (26 portes / rideaux / garages / vitrines, plan.json 'rdc'), fenêtres creusées de 30 cm avec montants, appui,
  linteau, volets à lames si la baie est brune sur la photo sinon vitre brillante + petits bois ; tout texturé par la photo.
  -> `assets/quartier_rose/quartier_rose_v7.glb` + 13 modules `assets/quartier_rose/modules/rose_XX.glb`.
- 3 nouveaux modèles de l'utilisateur (moroccan_mixed_facade, moroccan_urban_apartment, stylized_house, ~100 Mo chacun)
  allégés (60 000 triangles, textures 2K/1K) -> `assets/zone24/{facade_mixte,appartement_urbain,maison}_lite.glb` (~7 Mo).
- Zone #24 (tracée d'après la capture de l'utilisateur, 1,284 m/px -> `comparaisons/zone24_20261125/zone24.json`, 24 ha) ;
  choix de l'utilisateur : bâtiments seulement retirés, rangées le long des rues, pignons roses comme moroccan_urban_apartment :
  - `tools/zone24/modules.py` : 36 modules normalisés (6 v7 + variantes teintées rose/ocre, 13 rose, façades de rue, bloc de
    rue, 3 nouveaux) ; pignons et arrières en enduit rose (`assets/zone24/enduit_rose.png`, couleur du pignon de
    l'appartement) ; contrôle `modules_planche.jpg` ;
  - `tools/zone24/implanter.py` : 38 îlots, 732 immeubles en rangées (façade à 0,3 m du trottoir, largeur ajustée, profondeur
    selon l'îlot, hauteur x 0,85..1,25, palette par îlot) -> `assets/zone24/placements.json`, plan `plan_rangees.png` ;
  - `tools/zone24/retirer.py` : bâtiments des tuiles -1_-1 / -2_-1 et des blocs centre_buildings_0/3, zerktouni_buildings_0
    retirés dans la zone (33 814 triangles, sauvegardes .avant_zone24 ; cafes_0 sans index non traité, ~155 triangles) ;
  - `tools/zone24/manifeste.py` : 732 repères ajoutés au manifeste (sauvegarde .avant_zone24) ; instances_gc.py retire
    arbres et objets sous les nouvelles emprises ; chaîne `tools/zone24/run.ps1` (captures `comparaisons/zone24_20261125/`).
- (suite, l'utilisateur : « fais ça » + #25..#28 tracés sur la carte) :
  - annotations lues directement dans le stockage de la carte (Brave) : `tools/carte/lire_annotations_brave.py` (lecteur
    LevelDB + snappy, lecture seule) -> `comparaisons/annotations_carte_20261125.json` ;
  - zone #24 refaite sur le tracé EXACT (mon tracé d'après la capture débordait sur l'encoche et autour : ~2 ha de bâtiments
    retirés à tort hors zone, restaurés en repartant des sauvegardes) ; retrait = #24 + #25..#27 + château d'eau ;
  - `implanter.py` : angles fermés (les rangées vont jusqu'au coin, la suivante s'arrête contre l'immeuble d'angle),
    réutilisable pour d'autres quartiers (`python implanter.py zone.json dossier`) -> 741 immeubles (`plan_rangees_v2.png`) ;
  - station Shell affinée (`tools/station_shell/textures.py` + `affiner.py`, modèle agentic_0003 (3) + planche de référence) :
    couleurs franches, grand bandeau jaune + boudin rouge, enseignes à coquille, totem de prix, bandeau « Shell SELECT »,
    intérieur de boutique, downlights, V-Power, piste en béton taché -> `assets/station_shell/station_shell.glb` ;
  - enceinte (`tools/enceinte_25_28/build.py`) : #26 terrain synthétique tracé + buts + grillage vert 4,5 m, mur ancien de 5 m
    entre terrain et station, parking marqué de la station -> `assets/enceinte_25_28/enceinte.glb` ; `placer.py` : repères
    station (tournée vers le boulevard), salle de sport (#25), château d'eau (#28) ; instances retirées dans l'enceinte ;
  - chaîne `tools/zone24/run2.ps1` (captures `comparaisons/zone24_20261125/jeu2`).
- Zone #24 v3 (l'utilisateur : « affine plus, immeubles mal posés, pas d'espace entre les immeubles, pas de rose sur les
  immeubles, un modèle très petit pas supprimé, façades vers les routes, ne pas voir le dos des immeubles sur les routes ;
  à gauche / droite des immeubles des briques roses et traces de ciment comme moroccan_urban_apartment (1) ») :
  - texture `assets/zone24/briques_ciment.png` (5,76 x 3,35 m) tirée du pignon de ce modèle (vue orthogonale en albédo,
    grille poteaux/poutres détectée, poutre en ciment refaite pour un raccord parfait) : pignons + arrières de tous les modules
    (toutes les faces sur les modèles allégés : plus de traînées blanches) ; enduit rose et variantes teintées roses retirés,
    variantes « ocre » et « claire » ; modules rose_10..12 (2 à 4,3 m) retirés ;
  - immeubles d'ANGLE : variantes `_angle_g` / `_angle_d` (façade photo sur le côté exposé) des 6 immeubles et des modules
    roses (sauf 01/02 à étages en avancée), posées en début / fin de rangée quand le côté donne sur une rue (84 angles) ;
  - `implanter.py` : bords d'îlot plus droits (simplification 2,5 m, bords >= 8 m), fin de rangée remplie par le module le
    mieux ajusté (x 0,85..1,3), pas de 0,5 m contre l'angle, rangées dos à dos (profondeur <= moitié de l'îlot si l'autre côté
    est une rue, 15 m au plus), îlots étroits : immeubles peu profonds -> 669 immeubles, ~10 espaces résiduels (< 1 % de façade) ;
  - `retirer.py` : primitives sans index (bloc de cafés) retirées aussi ; acteurs obsolètes supprimés à l'import ;
  - chaîne `tools/zone24/run3.ps1` (captures `jeu3`).
- Dernier affinage (l'utilisateur : « des immeubles parfaits, aussi la station Shell », 5 planches complètes des immeubles,
  « les côtés des immeubles comme cette dernière image ») :
  - planches copiées en `assets/immeubles_residence_v6/planches/{9fd5,atlas,974a,bbc,14f6}.png` ;
    `tools/immeubles_residence_v6/cotes.py` découpe les vues de côté et d'arrière (mur seul, bord « façade » repéré par les
    corniches qui dépassent) -> `assets/immeubles_residence_v6/cotes/*.jpg` ;
  - `tools/zone24/modules.py` : briques remplacées par ces murs en ENDUIT USÉ (une image par mur, façade côté rue) ; les 6
    immeubles ont leurs propres côtés / arrière, les autres modules un tirage parmi ceux des planches (sans les soubassements
    rosés de 974a) ; anciennes fenêtres plates des pignons, bandeaux et frises d'origine retirés (formes et lignes sombres) ;
  - station : bandeau jaune ~0,8 m + boudin rouge plus épais, numéros 8 / 6 / 4 sur les pompes, grille de 21 dalles
    lumineuses sous l'auvent, coquille à l'angle de la boutique ;
  - chaîne `tools/zone24/run4.ps1` (captures `jeu4`).
  - Fait (2026-11-25 ~04:40) : 60 fichiers réimportés, réglages des tuiles, instances (298 objets retirés sous les immeubles,
    20 dans l'enceinte), construction OK, captures `comparaisons/zone24_20261125/jeu4` (`planche_jeu4_a/b.jpg`). À reprendre :
    2 caméras de rue du tour (rue0, rue2) tombent dans des immeubles depuis le nouveau plan, vue de dessus surexposée.
- v5 (l'utilisateur : « affine plus : de vraies portes, de vraies fenêtres ; des murs élastiqués ; des portes pas au niveau
  de la terre ») :
  - `tools/menuiseries/menuiseries.py` : bibliothèque de MENUISERIES MODÉLISÉES (vrais matériaux, couleur relevée sur la photo) :
    fenêtres (dormant, vitre brillante, petits bois, volets à lames fermés ou rabattus, grilles, appui + linteau en pierre),
    portes bois à panneaux moulurés / métal à traverses et rivets (1 ou 2 vantaux, poignée, seuil), rideaux ondulés avec
    caisson et glissières, vitrines, ventelles ;
  - immeubles v8 (`tools/immeubles_residence_v6/affiner_v8.py` -> `assets/immeubles_residence_v8/`) : menuiseries modélisées
    dans les baies, tableaux peints (plus d'étirement de la photo) ; quartier rose v8 (`tools/quartier_rose/build_v8.py`) ;
  - murs élastiqués : largeur x 0,92..1,08 au plus (fin de rangée par module OU paire de modules ajustés), plus
    d'étirement vertical, côtés répétés selon les proportions de leur image, modules préférés selon la profondeur de l'îlot
    (murs latéraux comprimés 81 -> 38) ; modèles allégés flous (maison, façade mixte) retirés ;
  - portes au niveau du trottoir : chaque module descendu de la hauteur de son soubassement (0,45..0,55 m sur les 6
    immeubles, 'sol' dans modules.json) ; caméras de rue à 6 m devant les façades ;
  - 705 immeubles ; chaîne `tools/zone24/run5.ps1` (captures `jeu5`).
- v6 (l'utilisateur : « ce modèle c'est la base (agentic_0003_pack_glb_model (2).glb), il lui manque que la texture » ; exemple
  de quartier `9dc6d798-….zip` : immeubles collés en continu, ne dépassant pas le trottoir ; liste numérotée
  `comparaisons/zone24_20261125/liste_immeubles.jpg` ; « à garder 1 2 3 4 5 6 7 9 10 13 17 19 20 21 (il faut fermer ces
  côtés) » ; « si on découpe un morceau, il doit avoir la largeur du modèle de base » = 8,2 m, rien n'est découpé pour l'instant) :
  - gardés : les 6 immeubles v8 (bbc, 6e85, 14f6, 974a, 9fd5, atlas), rose_00 / 02 / 03 / 06, rangée de façades (entière),
    appartement urbain, maison, façade mixte ; retirés : rose_01 / 04 / 05 / 07 / 08 / 09, bloc de rue ;
  - `tools/zone24/base_agentic.py` : modèle de base texturé sur sa propre géométrie (UV en mètres, 1 tuile = 4 m), enduits
    sans couture tirés des planches (`assets/zone24/base_agentic/enduit_*.jpg`) ; 3 variantes beige / blanc / ocre (volets
    bruns, vert-de-gris, rouge brun) -> `assets/zone24/base_agentic/base_*.glb`, ajoutées au catalogue avec variantes d'angle ;
  - maison et façade mixte : côtés fermés par une enveloppe en gradins (bandes de 1 m à partir de 0,4 x la profondeur,
    hauteur = 95e centile de l'arrière) en enduit, toit plat ; `modules.py` : `CASA_MODULES_OUT` (sortie ailleurs), 'avance'
    (saillie des corniches / balcons) dans modules.json ;
  - `implanter.py` : façade reculée de 0,3 m + la saillie du module (rien sur le trottoir), emprise jamais au-delà de l'îlot
    (sinon profondeur réduite ou décalage), profondeur jamais sous x 0,7 (sinon module le moins profond), appartement urbain
    (29 m de profondeur) une fois au plus par îlot assez profond, `CASA_MODULES` pour essayer un autre catalogue ;
  - `manifeste.py` : une vue de rue par sorte d'immeuble ; `supprimer_liste.py` : acteurs des modules plus posés ;
  - 742 immeubles (largeur x 0,89..1,15, hauteur jamais étirée) ; anciens modules gardés en `assets/zone24/modules_v5` ;
    chaîne `tools/zone24/run6.ps1` (captures `jeu6`).
  - Fait (2026-11-25 ~18:20) : run5 arrêté après ses imports (v5 dépassée), run6 : 51 modules réimportés sans erreur,
    25 étiquettes d'acteurs de modules retirés supprimées, réglages des tuiles, instances (290 objets retirés sous les
    immeubles, 20 dans l'enceinte), construction OK, captures `comparaisons/zone24_20261125/jeu6`. À reprendre : caméra rue0
    sous l'auvent du modèle de base ; sur rue3, mur latéral nu d'un immeuble d'angle visible depuis la rue.
- v7 (l'utilisateur, captures en jeu : « on y est presque » ; une rue droite « trop bien faite : quand on a des rues continues
  sans virages elle doit être comme ça » ; deux immeubles d'angle v7 « aussi trop bien faits » ; 3 bâtiments « bizarres » à
  supprimer ; « corrige ce faux bâche » ; couleur pas uniforme à droite / gauche de quelques bâtiments ; un immeuble « trop
  avancé, il faut laisser de l'espace pour les piétons » ; « essaye de gérer les coins, tu peux générer des immeubles qui ont
  la même forme du coin » ; immeubles continus et collés) :
  - les 3 bâtiments bizarres n'étaient pas des modules de la liste mais d'anciennes INSTANCES « batiment » (121 dans la zone,
    restées entre et devant les rangées) : `instances_gc.py` les retire dans toute la zone #24 ;
  - bâche : `tools/quartier_rose/build_v8.py` modélise les stores (coffre, toile bombée en lés `toile_store.jpg` couleur
    relevée sur la planche, lambrequin festonné à liseré crème, joues, bras, barre de charge) ; la bâche peinte à plat est
    repeinte en enduit ; objets `store_<i>` exportés avec leur immeuble ;
  - `tools/quartier_rose/nettoyer_arbres.py` : taches floues des arbres effacés de la planche (rose n°6...) repeintes en
    enduit (couleur du mur clair par convolution normalisée, bandeaux gardés, grain d'enduit des planches) ; sauvegarde
    `facades.avant_arbres.jpg` ;
  - côtés du modèle de base : plus de côtés de planche (seuls certains triangles les prenaient : coupure en diagonale) ;
  - `implanter.py` : façades calées sur le VRAI bord du trottoir (le contour simplifié débordait jusqu'à 2,5 m) ; rues droites
    (bord >= 30 m) en immeubles v7 seulement (+ rares grands) ; les coins sont réservés puis remplis par un immeuble d'angle
    qui prend exactement la place laissée entre les deux rangées (plus de trous) -> `assets/zone24/coins.json` ;
  - `tools/zone24/coins.py` : IMMEUBLES D'ANGLE sur mesure sur l'emprise exacte du coin (pan coupé / arrondi compris) : murs
    épais percés, fenêtres modélisées (menuiseries), portes-fenêtres à balcon, boutiques à rideaux et portes au
    rez-de-chaussée, soubassement, corniches raccordées aux angles, acrotère, cage d'escalier / citerne ; enduits des planches
    (beige / blanc / ocre) ; 6 GLB par secteur `assets/zone24/coins/coins_XX.glb` (repères translatés, coins_ancres.json) ;
  - `manifeste.py` : repères des coins + vues `rue_droite`, `coin0`, `coin1` ; chaîne `tools/zone24/run7.ps1` (jeu7).
  - Fait (2026-11-25 ~20:15) : 555 immeubles en rangées + 228 immeubles d'angle (6 GLB, ~2,4 M triangles), 34 fichiers
    importés sans erreur, 85 acteurs d'anciens modules supprimés, instances : 307 objets retirés sous les immeubles et
    100 bâtiments instanciés retirés dans la zone, construction OK, captures `comparaisons/zone24_20261125/jeu7`
    (`007_rue_droite`, `008_coin0`, `009_coin1`).
- v8 (l'utilisateur, capture d'un immeuble d'angle : « les nouveaux immeubles n'ont pas la texture, je veux qu'ils aient
  exactement la même texture ; réduis un peu le nombre de portes de magasin ; le bas de l'immeuble n'est pas bien fait ;
  y a toujours ces bâtiments, supprime-les et remplace-les ») :
  - `tools/zone24/sources_facades.py` : données des 6 façades v8 (photo nettoyée calée en mètres, ouvertures avec couleur
    relevée, corniches, couleur du mur) -> `tools/zone24/sources_facades.json` ;
  - `tools/zone24/coins.py` réécrit : chaque façade sur rue d'un immeuble d'angle = travées d'UNE façade v8 enchaînées
    (coupées seulement entre deux baies, façade répétée en boucle si besoin, largeur x 0,90..1,10, 0,84..1,16 pour éviter
    un mur aveugle), même photo / menuiseries / corniches que v8, teintes ocre / claire ; la façade source est celle qui
    couvre le mieux toutes les rues du coin ; pénalité par rideau de boutique au-delà du premier ; murs mitoyens en côté
    de planche ; bas de façade = soubassement de la photo au niveau du trottoir ; 3 GLB par secteur ; v1 procédurale
    remplacée ; contour des coins simplifié à 0,9 m (arrondis en quelques pans : 504 façades photo, 24 petits murs) ;
  - bâtiments restants : 109 anciens bâtiments instanciés juste au nord-ouest de la zone (visibles depuis ses rues) ->
    `tools/zone24/extension_nord.py` + `appliquer_extension.py` : 6 îlots ajoutés (`zone24.json` : 'ajout', 'vider'
    élargi, 'exclure_poly' = immeubles de `corniche_row.glb` gardés), bâtiments OSM des tuiles vidés, nouveaux immeubles
    posés ; sauvegarde `zone24.avant_extension.json` ;
  - `supprimer_liste.py` : acteurs des anciens fichiers de coins aussi ; chaîne `tools/zone24/run8.ps1` (jeu8).
  - Fait (2026-11-25 ~22:00) : run8 OK (37 fichiers, 199 bâtiments instanciés retirés dont ceux du nord-ouest, captures
    `jeu8`) ; vu en capture : bas de la photo 6e85 = reflet en miroir du nettoyage (0,40 m) -> `fz_sol` (sol réel) dans
    `sources_facades.json`, modules v7_6e85 posés 0,40 m plus bas ('sol' 0,85), portes / rideaux des immeubles d'angle
    prolongés jusqu'au trottoir.
- Zones #29 et #30 (l'utilisateur, capture de la carte : « quand t'auras fini je veux que tu fasses la même chose pour la
  zone 29 et 30 » ; « s'il n'y a plus d'espace supprime ce qui ne sert à rien et continue, je serai absent ») :
  - tracés lus sur la carte (`comparaisons/annotations_carte_20261125.json`) -> `comparaisons/zone29_20261125/zone29.json`
    ('pts' = #29, 'ajout' = #30, 'vider' = les deux, 'exclure_poly' = dôme contemporain gardé) ; dedans : seulement des
    bâtiments OSM de la tuile 0_-1, aucune instance « batiment » ;
  - outils rendus multi-quartiers : `tools/zone24/zones.json` (liste des zones), `retirer.py` (union des zones, ne
    réimporte que les fichiers changés), `manifeste.py` (`CASA_ZONE=zone24,zone29` : modules partagés posés pour toutes
    les zones, immeubles d'angle par zone), `supprimer_liste.py`, `instances_gc.py` (emprises et bâtiments instanciés de
    toutes les zones) ;
  - `implanter.py` : îlot de moins de 13 m de large = une seule rangée sur toute la largeur (ruelles parallèles) ;
  - essai : 588 immeubles en rangées + 255 immeubles d'angle (`comparaisons/zone29_20261125/plan_rangees_v2.png`) ;
    chaîne `tools/zone24/run29.ps1` (refait aussi la zone #24 ; captures `zone29_20261125/jeu1`, `zone24_20261125/jeu9`).
  - 1re passe de run29 arrêtée à l'import : la variable `CASA_ZONE` de la chaîne était aussi lue par
    `tools/unreal/import_ville.py` (cadre « x0,z0,x1,z1 ») -> renommée `CASA_QUARTIERS` (`manifeste.py`, `run29.ps1`),
    reprise à l'import par `tools/zone24/run29b.ps1`.
  - Fait (2026-11-25 23:17) : run29b OK (37 fichiers, 25 objets posés retirés sous les immeubles de #29/#30, 211 bâtiments
    instanciés retirés pour #24), captures `comparaisons/zone29_20261125/jeu1` et `comparaisons/zone24_20261125/jeu9`.
- Corrections après jeu1 / jeu9 (2026-11-26, l'utilisateur absent) :
  - morceau de mur gris en biais devant un immeuble d'angle (#24, `jeu9/009_coin1`) = ancien bâtiment OSM de la tuile à
    cheval sur la limite de la zone, retiré triangle par triangle -> `retirer.py` retire / garde les bâtiments EN ENTIER
    (composantes connexes, sommets soudés à 2 cm ; retiré si au moins 40 % de son emprise est dans la zone) : 109
    bâtiments coupés avant, 0 après (3 tuiles à réimporter) ;
  - appartement urbain : panneaux mauves de l'atlas recolorés en enduit beige-ocre (`tools/zone24/recolorer_mauve.py`,
    2 % des pixels, sauvegarde `appartement_urbain.glb.avant_mauve`) ;
  - tour de captures (`manifeste.py`) : caméras de rue et d'angle au point le plus dégagé devant la façade (milieu de la
    rue) au lieu de 6 m / 13 m fixes (dans les ruelles de #29/#30 la caméra tombait dans l'immeuble d'en face) ; vues
    `ruelle`, `ruelle_b`, `ruelles_haut` ajoutées pour les îlots étroits de #29/#30 ;
  - chaîne `tools/zone24/run30.ps1` (captures `zone29_20261125/jeu2`, `zone24_20261125/jeu10`).
  - Fait (2026-11-26 ~00:50) : run30 OK (captures `zone29_20261125/jeu2`, `zone24_20261125/jeu10`).
- Modules mal calés (2026-11-26, trouvé en vérifiant pourquoi la caméra « au milieu de la rue » tombait contre une façade) :
  - les 9 modules `base_*` (131 poses dans #24 + #29/#30) avaient leur façade à z = +4,5 m : l'immeuble avançait de
    4,5 m sur le trottoir / la chaussée (et `modules.json` annonçait 5,12 m de profondeur pour 9,6 m réels) ;
    l'appartement urbain était 6 m en retrait de la rue avec une largeur annoncée de 29,7 m pour 20,4 m (trous) ;
  - `tools/zone24/glb_monde.py` : lecture des GLB avec les transformations complètes des nœuds (le lecteur des
    resultats_codex n'applique ni rotation ni échelle : mesures fausses sur les modèles d'IA) ;
  - `tools/zone24/recaler_modules.py` : nœuds racines décalés (façade en z = 0), `modules.json` corrigé (sauvegardes
    `.avant_recalage`) ;
  - `implanter.py` : îlot étroit (< 13 m) entre deux rues = rangées DOS À DOS (façade sur chaque rue, plus d'arrière sur
    une ruelle), façades v7 seulement, profondeur réduite jusqu'à x 0,3 (`SZ_MIN_ETROIT`) ; modèles d'IA et grands
    immeubles jamais écrasés ; résultat : #24 698 immeubles, #29/#30 560 (dont 548 v7), aucun ne sort de son emprise ;
  - chaîne `tools/zone24/run31.ps1` (immeubles d'angle refaits, réimport, captures `zone29_20261125/jeu3`,
    `zone24_20261125/jeu11`).
- Zerktouni (2026-11-26, l'utilisateur, 11 planches d'immeubles : « génère ces modèles et mets-les dans un dossier
  zerktouni, je veux avoir les mêmes résultats que l'image référence ») :
  - planches copiées en `assets/zerktouni/planches/<cle>.png` (deco_angle, loggias_grilles, tour_brutaliste, barre_creme,
    ocre_mitoyen, blanc_angle, deux_tours, blanc_cheminees, boutiques_courbe, bureaux_vitrines, angle_cafe) ;
  - outil commun `tools/zerktouni/` : `grille.py` (extraits mesurables), fiche par immeuble `fiches/<cle>.py`, `prep.py`
    (retouches des palmiers / plantes devant la façade, textures redressées), `batir.py` (Blender : murs à façade photo,
    reliefs en champ de hauteur avec la même photo projetée, dalles et balcons courbes, garde-corps modélisés, auvents,
    toit et objets), `vue.py` + `comparer.py` (planche référence | modèle) ; méthode décrite dans `tools/zerktouni/BRIEF.md` ;
  - premier immeuble `assets/zerktouni/deco_angle.glb` (Art déco d'angle, 2 662 faces), comparaison
    `assets/zerktouni/rendus/deco_angle_comparaison.jpg` ; les 10 autres en cours (3 agents en parallèle).
- Bourgonne (2026-11-26, l'utilisateur, 10 planches : « génère aussi ces bâtiments et mets-les dans un dossier
  bourgonne ») : planches copiées en `assets/bourgonne/planches/<cle>.png` (courbe_beige, barre_blanche, creme_angle,
  longue_rose, balustres, oriels, blanc_courbe, clinique_badr, abtal, blanc_arrondi) ; même méthode et mêmes outils que
  Zerktouni (`tools/zerktouni/`, qui trouvent seuls le dossier de la planche), sorties dans `assets/bourgonne/` ; confiés
  aux 3 agents à la suite de leurs immeubles Zerktouni.
  - Fait (2026-11-26 ~02:45, agent C) : `assets/zerktouni/` blanc_cheminees (1 407 faces), boutiques_courbe (508),
    bureaux_vitrines (264), angle_cafe (6 961 : angle arrondi à balcons courbes, pylône télécom en treillis, enseigne
    bleue, café et auvents festonnés) ; `assets/bourgonne/` abtal (1 872 : balcons arrondis alu / inox, enseigne ABTAL
    gardée) et blanc_arrondi (1 123 : loggias en creux, garde-corps en verre, aile arrière à lames rouges) ; comparaisons
    dans `assets/<dossier>/rendus/<cle>_comparaison.jpg`. Points faibles : arrières / flancs aveugles en enduit répété
    (planches sans vue arrière), aile arrière de blanc_arrondi unie.
  - Fait (2026-11-26 ~02:55, agent B) : `assets/zerktouni/` ocre_mitoyen (1 994 faces : pignon brun aveugle, maison
    blanche accolée, rebord vert), blanc_angle (4 329 : oriel vitré, balcons courbes, soubassement dégradé), deux_tours
    (4 724 : tours de 12 et 8 niveaux, loggias, auvents) ; `assets/bourgonne/` longue_rose (7 464 : avant = petit pignon
    avec la tour d'angle, grande façade de 56 m sur le côté droit, 40 balcons), balustres (795 : balcons à balustres,
    acrotère, linge peint), oriels (762 : cadres en relief, pergola, oriel d'angle), clinique_badr (1 302 : 26 lames
    bleues, demi-cylindre vitré, enseignes, hublot, rotonde). Points faibles : arrières répétés, toits unis quand la
    planche n'a pas de vue du toit.
  - Fait (2026-11-26 ~03:00, agent A) : `assets/zerktouni/` loggias_grilles (3 082 faces : clôture 3D muret + grille verte
    + portail + haies), tour_brutaliste (3 246 : tour de ~55 m, loggias creusées entre lames, portail jaune / violet, aile
    blanche), barre_creme (1 453 : balcons filants à nez arrondi, 2 cages en saillie, toit en croupe bas) ;
    `assets/bourgonne/` courbe_beige (3 112 : façade concave en 9 tranches redressées, encadrements en saillie, tour
    d'angle), barre_blanche (4 912 : barre de 80 m, travée répétée 10 fois, tête à pan coupé — répétition visible),
    creme_angle (7 828 : piles de balcons arrondis à garde-corps verts, granit noir), blanc_courbe (3 408 : oriel vitré,
    balcons arrondis, vitrines). Les 11 Zerktouni et les 10 Bourgonne sont faits ; aucun n'est encore placé en ville.
- Affinage Zerktouni / Bourgonne (2026-11-26, l'utilisateur : « c'est déjà pas mal ; maintenant je veux que les fenêtres
  soient de vraies fenêtres, le derrière de quelques bâtiments est bizarre, je veux que ce soit comme l'image de
  référence » + blanc_courbe montré comme modèle mal fait) :
  - `tools/zerktouni/ouvertures.py` : détection des fenêtres sur les textures redressées (écart de couleur Lab + rayures
    des volets, rectangles filtrés en mètres, rangées alignées ; état vitré / volet roulant par découpe haut / bas des
    couleurs) -> `<tex>.ouv.json` + image de contrôle `<tex>_ouv.jpg` ;
  - `batir.py` : `OUVERTURES` (auto + exclure / ajouter / zmin...) : baie creusée de 30 cm dans le relief (tableaux en
    enduit peint), menuiseries modélisées de `tools/menuiseries` (dormant, vitrage brillant, petits bois, appui et linteau
    en pierre, volets) + volet roulant à lames ; plans parcourus à rebours pris en charge ;
  - `vue.py` / `comparer.py` : vues trois-quarts gauche et arrière gauche, `HEROS = 'g'` dans la fiche ;
  - deco_angle refait avec 73 vraies fenêtres (avant, côtés, arrière) ; `BRIEF.md` : passe d'affinage (fenêtres, arrières
    et côtés d'après les vraies vues de la planche avec leurs volumes, défauts visibles) ; les 3 agents reprennent leurs
    immeubles.
  - Fait (2026-11-26 ~03:40) : run31 OK (modules recalés réimportés, îlots étroits dos à dos, captures
    `zone29_20261125/jeu3`, `zone24_20261125/jeu11`). Agents d'affinage arrêtés par la limite d'utilisation, repris après.
  - Affinage agent A fait (2026-11-26 ~04:00) : blanc_courbe refait (balcons en demi-ellipses lisses, oriel en vrai
    volume avec 10 fenêtres, arrière en gradins d'après l'élévation de côté), barre_blanche (deux travées alternées, arrière
    d'après la vue arrière, raccourcie à 58 m), courbe_beige, creme_angle, loggias_grilles, tour_brutaliste, barre_creme :
    vraies fenêtres sur les faces visibles, arrières recopiés remplacés.
  - Affinage agent C fait (2026-11-26 ~04:05) : blanc_cheminees, boutiques_courbe, bureaux_vitrines, angle_cafe (arrière
    d'après la vraie vue avec annexe basse et cage d'escalier), abtal, blanc_arrondi : vraies fenêtres (menuiseries
    complètes sur les faces principales, fenêtres « légères » dans la fiche sur les faces peu vues pour rester sous 25 000
    faces), arrières refaits ; détection automatique souvent fausse -> fenêtres surtout données à la main.
  - Affinage agent B fait (2026-11-26 ~04:15) : ocre_mitoyen (arrière d'après la vue arrière avec cage d'escalier en
    saillie, 88 fenêtres), blanc_angle (33 fenêtres à petits bois, gradins du côté gauche), deux_tours (128 fenêtres),
    longue_rose (95 fenêtres par grande façade), balustres, oriels, clinique_badr (arrières en murs mitoyens propres à
    petites fenêtres au lieu du côté recopié).
  - Bilan : 21 immeubles à vraies fenêtres. Triangles : de 3 726 (boutiques_courbe) à 88 338 (longue_rose) ; au-dessus de
    25 000 : longue_rose 88 k, deux_tours 49 k, creme_angle 45 k, ocre_mitoyen 40 k, deco_angle 36 k, barre_blanche 36 k,
    courbe_beige 33 k, tour_brutaliste 28 k (à alléger avec des fenêtres « légères » sur les faces peu vues si besoin).
    Pas encore placés dans la ville. Ordinateur mis en veille à la fin (demande de l'utilisateur).
- Algorithme de la 1re version des immeubles d'après planche écrit dans `tools/zerktouni/ALGORITHME_V1.md` (2026-11-26, demande de l'utilisateur).
- 2e passe d'affinage Zerktouni / Bourgonne (2026-11-26, l'utilisateur : « c'est pas mal ; t'as raté quelques trucs,
  surtout les immeubles de Bourgogne : des fenêtres placées qui ne correspondent pas aux vraies fenêtres, et des
  courbes ratées ») : `batir.py` écrit les fenêtres réellement posées (`textures/<cle>/_fenetres_posees.json`) ;
  `tools/zerktouni/controle_fenetres.py` les dessine sur la photo de chaque façade (rouge = posée sur du mur nu) ;
  `BRIEF.md` : chaque fenêtre = une vraie fenêtre de la photo, courbes en vrais arcs, < 25 000 triangles par glb ;
  les 3 agents reprennent leurs immeubles (Bourgonne en premier).
  - 2e passe agent C faite : blanc_arrondi (baies relevées une à une, bouts de loggias en vraies courbes, 20 k triangles),
    abtal (fenêtres remesurées, balcons et dalle-auvent à 14 segments), angle_cafe (angle arrondi à 15 segments avec
    portes-fenêtres et sourcils, état des 68 fenêtres relevé), boutiques_courbe, blanc_cheminees, bureaux_vitrines (volets
    d'après la photo) ; tous < 25 000 triangles. Écarts : volets fermés en modèle allégé (photo au fond de la baie) ;
    bureaux_vitrines garde 132 fenêtres légères sur côtés / arrière montrés par la planche (budget).
  - 2e passe agent A faite : courbe_beige (10 fenêtres de la tour d'angle, 40 de la façade courbe vérifiées), barre_blanche
    (fenêtres mesurées une à une, balcons de la tête qui tournent en arc), creme_angle (balcons d'angle en arcs, garde-corps
    vert foncé, 44 k -> 25 k triangles ; plan gardé rectangulaire : la planche montre un angle à 90° vu en perspective),
    blanc_courbe (oriel en quart d'ellipse avec vitrage courbe), tour_brutaliste, barre_creme, loggias_grilles ; tous
    < 25 000 triangles. Arrière de creme_angle (fenêtres en désordre, sans soubassement noir) renvoyé à l'agent.
  - 2e passe agent B faite : longue_rose (95 fenêtres vérifiées une à une, tour corrigée d'un étage, 88 k -> 23 k
    triangles), balustres (balcons à balustres refaits : dalle à larmier, piles, panneaux entiers), oriels (oriel d'angle et
    oriel arrondi en vrais volumes), clinique_badr (rotonde à 3 anneaux, pilastre arrondi, volume arrière bas), ocre_mitoyen
    (travée arrière propre, 40 k -> 19 k), blanc_angle, deux_tours (bouts arrondis des 24 loggias en congés de 12 segments,
    49 k -> 22 k). Menuiseries complètes sur les façades principales, « fenêtres simples » aux vraies positions ailleurs.
    Bilan : les 21 immeubles < 25 000 triangles.
- Carte interactive HD (2026-11-26, l'utilisateur : « je veux de vraies captures pour la map interactive, une meilleure
  qualité d'image, la plupart des endroits ne sont pas homogènes ; seulement Bourgogne, Zerktouni et Médina ») :
  - cause : la carte de Codex est prise de 220 m avec 132° de champ (immeubles qui penchent différemment d'une tuile à
    l'autre, bords assombris, 0,39 m/pixel) ;
  - `tools/carte_hd/capture.py` : caméra à 600 m, téléobjectif (vue quasi verticale), tuiles de 250 x 140,6 m capturées en
    2560 x 1440 et recadrées (1920 x 1080 = 0,13 m/pixel), exposition automatique coupée (luminosité égale partout ;
    essai : au-delà de ~800 m le jeu ne dessine plus les ombres), zone x -1800..2350, y -250..2750 = 17 x 22 = 374 tuiles
    (11 min) ;
  - `tools/carte_hd/publier.py` : calque HD posé PAR-DESSUS la carte générale (inchangée) dans
    `resultats_codex/carte_interactive_casa` (dossier v_<empreinte>, carte.html sauvegardée en
    `carte.html.avant_hd_20261126`) : tuiles HD dès qu'on zoome, zoom max 8 px/m, raccourcis Bourgogne / Zerktouni / Médina
    (HD) dans « Aller à un lieu » ; serveur de Codex pas redémarré ; vérifié dans Brave sans fenêtre (aucune erreur).
- Carte interactive HD de toute la ville (2026-11-26, l'utilisateur : « fais la même chose pour toute la ville ») :
  `tools/carte_hd/ville.py` : grille alignée sur la carte générale (84 x 123 tuiles de 250 x 140,6 m), seules les 7 695
  tuiles à moins de ~150 m d'une route (`occupation.npy`) ; capture par lots de 300 (disque : 12 Go libres ; PNG converti en
  JPEG puis supprimé ; ~0,3 Mo par tuile), reprise possible ; publication dans `v_0c17e0000000ad` (remplace le calque HD des
  3 quartiers), tuiles chargées par http (pas de .image.js). ~4 h de capture (26 lots de ~10 min).
- Bourgonne +4 (2026-11-26, l'utilisateur : « génère-moi des modèles de ces bâtiments et ajoute-les au dossier
  bourgonne ») : planches `assets/bourgonne/planches/{maison_arcades,angle_bandeaux,torbellinos,fresque_lapin}.png`
  (maison historique à arcades, immeuble d'angle à bandeaux bruns et café, immeuble ocre « Café TORBELLINOS »,
  immeuble blanc à panneaux orange et pignon à fresque) ; construits avec le kit `tools/zerktouni` et les deux passes
  d'affinage (agent C), pendant la capture HD de la ville.
  - Fait (2026-11-26) : maison_arcades (2 143 triangles : 2 x 3 arcades en vrai creux de 2 m sur la rue et le bout, arcs à
    12 segments, 4 fenêtres cintrées à cadre rouge et barreaux), angle_bandeaux (18 272 : angle arrondi, bandeaux bruns en
    saillie, volets bois, café, 2 parasols et 4 tables modélisés), torbellinos (9 546 : enseigne Café TORBELLINOS, acrotère
    ajouré, édicule et parabole), fresque_lapin (11 664 : pignon à fresque redressé, 13 panneaux orange en saillie, auvent
    OCEAN VIEW, jardinière) ; arrières plus pauvres là où la planche ne les montre pas.
  - Affinage des 4 (2026-11-26) : maison_arcades (arrière en enduit usé avec 2 baies cintrées, toit-terrasse en chape sale,
    fond des galeries en enduit ocre avec portes / fenêtres sombres, 16 médaillons en relief ; 3 259 triangles),
    angle_bandeaux (16 chaises, volets complets sur le flanc droit et l'arrière ; 24 860), torbellinos (4 volets
    coulissants à moitié ouverts, édicule réglé ; 10 026), fresque_lapin (palmes effacées, façade accentuée — accent appliqué
    après prep.py sur textures/fresque_lapin/avant.jpg, à refaire si on relance prep —, petits balcons pleins du flanc, balcon
    filant arrière ; 11 650).
- Retouches Bourgogne (2026-11-26, 18 annotations de l'utilisateur, `comparaisons/annotations_carte_20261126.json`,
  image `comparaisons/bourgogne_annotations_20261126.jpg`) — EN COURS (limite d'utilisation atteinte) :
  - repérage : #2 = 2 modules zone24 + salle_sport + château d'eau ; #3 = station_shell / enceinte ; #5, #6, #8, #18 = modules
    et immeubles d'angle zone24 ; #10, #12..#17 = bâtiments OSM de la tuile -1_-1 (`comparaisons/bourgogne_existants_20261126.json`) ;
  - `tools/bourgogne_retouches/placer.py` (fait, à revoir) : repères abtal #5, fresque_lapin #10, 6 variantes torbellinos /
    angle_bandeaux #12..#17, maison_arcades #18, salle de sport allongée (x 1,19), château d'eau x 1,3 ->
    `assets/bourgogne_retouches/reperes.json`, `emprises.json`, `comparaisons/bourgogne_20261126/bourgogne.json` (vidage),
    plan `comparaisons/bourgogne_20261126/plan_placements.jpg` (maison_arcades mal posée dans #18 : à corriger) ;
  - agent en cours : clôture métal #1, enceinte #3 (gazon, mur type GO SLOW 6 m), ruines #6, mur briques #7, jardins #8 #11,
    mur ancien #18, variantes de couleur (scripts dans tools/bourgogne_retouches) ;
  - RESTE : retirer le bout de station sous #3, filtrer les modules / coins zone24 (#2 #5 #6 #8 #18), immeubles #9, zone
    « bourgogne » dans zones.json + retirer.py (vider_routes) + manifeste.py (reperes.json), chaîne Unreal APRÈS la capture HD.
  - (suite, 2026-11-26 soir) : `tools/bourgogne_retouches/filtrer_zone24.py` : 13 immeubles en rangée et 8 immeubles
    d'angle de la zone #24 retirés sous #2 #5 #6 #8 #9 #18 (sauvegardes `placements.json.avant_bourgogne`,
    `coins.json.avant_bourgogne` ; relancer implanter.py les remettrait) ; immeubles d'angle refaits (coins.py) ;
    `placer.py` : + 3 immeubles v7 en #9 (façade vers le jardin #8), vidage #3 et #6, emprises (#1 #2 #3 #8 #9 #11 #18) ;
    zone « bourgogne » ajoutée à `tools/zone24/zones.json` (sauvegarde .avant_bourgogne) ; `manifeste.py` lit
    `assets/<zone>/reperes.json` (repères posés + matrices modifiées) ; `retirer.py` retire aussi les routes / trottoirs des
    tuiles dans 'vider_routes' (#18) -> tuile -1_-1 ; chaîne `tools/bourgogne_retouches/run.ps1` (attend la fin de la capture
    HD), captures `comparaisons/bourgogne_20261126/jeu1`. La circulation passe encore par l'ancienne route #18 (routes.bin).
  - Éléments fabriqués (agent, `tools/bourgogne_retouches/*.py` -> `assets/bourgogne_retouches/`) : clôture métal galvanisé
    2,4 m #1 avec portail sur le boulevard ; enceinte refaite (gazon photo des autres terrains, mur style GO SLOW 6 m avec
    bougainvillée ; sauvegardes .avant_20261126) ; ruines #6 (3 immeubles éventrés, briques_ciment, gravats) ; mur de
    briques 14 m #7 ; jardins #8 et #11 (pelouse, allées, haie taillée du McDo d'Aïn Diab, palmiers) ; enclos #18 (mur et
    porte découpés dans la photo de l'utilisateur, porte au nord côté rue ; maison à arcades tournée vers le nord) ;
    variantes de couleur `assets/bourgonne/variantes/`. Chaîne `run.ps1` lancée (attend la fin de la capture HD).

## 2026-11-26 (soir) — Bâtiment de bureaux minimaliste (modèle Hi3D de l'utilisateur) allégé (Claude)
- Source `Pictures/Hi3D_Modèle 3D de Bâtiment de Bureaux Commerciaux Minimaliste_allparts_20261126_202018.glb` copiée en
  `assets/bureaux_minimaliste/source/bureaux_minimaliste_source.glb` (1 955 570 triangles, 50,3 Mo, 2 textures 8192).
- `tools/rochers_plage/alleger.py` (--weld, textures 2048) : 150 000 triangles (21,2 Mo, 0,04 % de pixels changés) et
  80 000 triangles (13,6 Mo, 0,12 %) ; retenu 80 000 -> `assets/bureaux_minimaliste/bureaux_minimaliste.glb`.
  Limite : légères traînées d'ombre sur le toit plat vu d'en haut (facettes de décimation ; présentes aussi à 150 000) ;
  transfert des normales de la source essayé (bm_80000_n.glb) : pire (2,55 %), écarté. gltfpack non essayé (refusé par
  le mode automatique). Rendus `comparaisons/bureaux_minimaliste_20261126/`. Pas encore placé dans la ville.
- (suite, l'utilisateur : « allégé encore plus en gardant le rendu visuel ») : 40 000 (5,7 Mo) et 25 000 (4 Mo) essayés,
  écartés (triangle parasite près des lames, lames abîmées) ; à la place, version 80 000 triangles avec sommets soudés
  (l'export à plat triplait les sommets) + ombrage lissé par angle 30° + carte métal/rugosité JPEG 1024 : 13,6 -> 6,2 Mo,
  même écart à la source (0,12 %) -> `assets/bureaux_minimaliste/bureaux_minimaliste.glb` (bornes identiques à la source).
  Script `tools/bureaux_minimaliste/souder.py` (soudure 1e-6 + shade_smooth_by_angle). Rendus `comparaison_4.jpg`, `comparaison_soude.jpg`.
- (suite) Bâtiment de bureaux minimaliste ajouté au dossier Zerktouni : `tools/bureaux_minimaliste/normaliser.py` le met aux
  conventions du kit (mètres, hauteur 29 m -> 40,8 x 29 x 32,2 m ; façade blanche à 9 travées en z = 0 vers +z, façade
  vitrée courbe à l'arrière ; base y = 0) -> `assets/zerktouni/bureaux_minimaliste.glb` (6,3 Mo, 80 000 triangles).
  Référence `assets/zerktouni/planches/bureaux_minimaliste.png` (rendu de la source), rendus `assets/zerktouni/rendus/bureaux_minimaliste_*.png`.
  Sources dans `assets/zerktouni/sources/` (scan d'origine + allégé brut) ; fichiers d'essai et dossier `assets/bureaux_minimaliste`
  supprimés (accord de l'utilisateur).
- Photo de l'utilisateur (rangée de 4 immeubles dont un en chantier, enseigne « emai ») : pas encore faite (aucune des 25
  planches ne correspond) -> copiée en `assets/zerktouni/planches/rangee_chantier.png`, modèle `rangee_chantier` en cours.
- Fait (2026-11-26 ~21:05) : `assets/zerktouni/rangee_chantier.glb` (fiche `tools/zerktouni/fiches/rangee_chantier.py`,
  chaîne prep -> batir -> controle_fenetres -> vue -> comparer). Un seul GLB pour la rangée : 56,7 x 30 x 14 m (x = 0 au
  bout des balcons de gauche, façade en z = 0, base y = 0), une échelle pour toute la photo (35 px/m, sol propre à chaque
  immeuble : la rue descend), largeurs de la photo : immeuble 1 R+5 (10,5 m de mur + balcons débordants, 20,1 m),
  immeuble 2 R+7 (16 m, 27,1 m, angle gauche arrondi en vrai arc R 1,45 m + nez de dalle et garde-corps courbes, caissons
  blancs en relief, loggias grises creusées 1,3 m, auvents), immeuble 3 R+7 (13,7 m, 28,5 m, bandeaux, balcons pleins de
  gauche, bouts arrondis des encadrements de baies en demi-cercles, retrait de 1 m à droite), chantier R+7 (15,8 m, 28,8 m) :
  ossature VIDE (dalles + poutres de rive photo, poteaux, poteaux intérieurs), cloisons et mur arrière en briques creuses
  (texture générée, côté intérieur ombré), flanc droit briqueté à 4 niveaux, étais, palettes et sacs (photo), attentes
  d'armatures, mât de monte-charge en treillis 30 m + cabine, tour d'échafaudage, plate-forme de 16,7 m (plancher photo,
  garde-corps, treillis, pancarte du promoteur), palissade de tôle à graffitis (photo devant), panneau du promoteur.
  Fenêtres relevées à la main sur la photo (la détection automatique en trouvait moins de la moitié) : 96 en façade
  (menuiseries complètes pour les 56 baies vitrées, légères pour les volets roulants / baies étroites), contrôle
  `rendus/rangee_chantier_fenetres_b{1,2,3}.jpg`. Pignons en enduit de la photo, arrières sobres (fenêtres légères
  par étage, cage d'escalier, porte de service), toits plats avec édicules, réservoirs, paraboles, antennes.
  29 800 triangles, 2,7 Mo. Rendus `assets/zerktouni/rendus/rangee_chantier_*` (dont gros plans `_gros_*`).
  Reste : vitrages de l'angle courbe = photo (pas de menuiserie sur l'arc), pignons en tuile répétée, intérieur du chantier
  plus clair que sur la photo de face, panneau du promoteur aussi peint sur le RDC du retrait de l'immeuble 3. Pas placé.
- (suite) L'utilisateur : « on a déjà fait ça, c'est Codex » -> modèle de Codex retrouvé : `assets/all_new_models/ilot_residentiel_chantier_v2_3/`
  (12/11, même photo, GLB 12 Mo). `rangee_chantier` est donc un doublon (gardé en attendant sa décision). Liste des
  bâtiments écrite dans `assets/LISTE_BATIMENTS_ZERKTOUNI_BOURGONNE.md`.
- (suite) Listes illustrées : `assets/LISTE_ZERKTOUNI.jpg`, `assets/LISTE_BOURGONNE.jpg` (référence + rendu trois-quarts + nom de chaque bâtiment).
- Fait (2026-11-26 ~22:00) : `assets/zerktouni/angle_loggias_rouges.glb` d'après la planche `assets/zerktouni/planches/angle_loggias_rouges.png`
  (fiche `tools/zerktouni/fiches/angle_loggias_rouges.py`, chaîne prep -> ouvertures -> batir -> controle_fenetres -> vue -> comparer).
  Grand immeuble d'angle en 3 corps sur un îlot à angle obtus (120°) : façade de la tour en y = 0 (z = 0 dans le GLB),
  x = 0 au bout de l'aile blanche, base au sol ; emprise 74 x 37 m, tour 23,4 m (28,5 m au mât).
  Aile blanche (31 m, R+4, 16,6 m, tournée de 25°) : palmiers retirés en recomposant la façade par répétition de sa partie
  propre (5 travées) ; vitrines en retrait entre piliers, auvents. Tour (21 m de façade, R+6 + couronne, 20 m de profondeur) :
  pan étroit à fenêtres, loggias rouges de la travée 1 sur un VRAI ARC (R 8,6 m, 8 segments : fond de loggia, nez de
  dalle et garde-corps courbes), travée de fenêtres (menuiseries complètes), loggias rectangulaires de la travée 2,
  piliers de marbre au RDC, côté droit et pignon à petites fenêtres d'après la vue de côté, mât télécom en treillis
  triangulaire (3 antennes-panneaux, haubans), édicules, terrasse rouge. Aile beige (31 m, R+4, 17,4 m, tournée de 35°) :
  palmiers retirés (étage du haut recopié par bandes, troncs), colonne de loggias au bout, cheminées, édicule de
  briques, garde-corps du toit. 205 fenêtres aux positions de la photo (détection + corrections ; légères hors tour),
  0 sur mur nu au contrôle (`rendus/angle_loggias_rouges_fenetres_*.jpg`) ; arrières des ailes (non montrés) : mur nu
  + 56 fenêtres légères. 27 900 triangles, 2,7 Mo. Rendus `assets/zerktouni/rendus/angle_loggias_rouges_*` (dont gros plans `_proche_*`).
  Reste : vues de la planche contradictoires (angles des ailes et profondeur de la tour estimés), arrière de la tour =
  pignon répété, loggias de l'arc sans menuiseries (photo), paraboles / climatiseurs peints. Pas placé.
- (21h55) Chaîne Bourgogne (`tools/bourgogne_retouches/run.ps1`) restée bloquée depuis 19h04 : l'attente « PUBLIÉ » ne trouvait jamais le mot (accent lu dans le mauvais encodage par PowerShell 5.1) -> motif 'PUBLI|ARR', relancée à 21h53 (manifeste + 49 imports en cours). `assets/LISTE_ZERKTOUNI.jpg` régénérée avec angle_loggias_rouges (n°14).
- (22h30) **Bourgogne 2 : annotations #19..#35 de l'utilisateur** (au nord de Bourgogne, le long du grand boulevard ;
  `comparaisons/annotations_carte_20261126b.json`). Même méthode que les retouches Bourgogne (`tools/bourgogne2/`) :
  `placer.py` -> `assets/bourgogne2/reperes.json` (zone « bourgogne2 », ajoutée à `tools/zone24/zones.json`, sauvegarde
  `.avant_bourgogne2`), `emprises.json`, `comparaisons/bourgogne2_20261126/bourgogne2.json` (`vider`, `couper`) ; contrôle
  `comparaisons/bourgogne2_20261126/placement.jpg` (façade = trait épais, angle du modèle = rond jaune).
  #19 mur d'enceinte blanc à portail (`mur_19.py` -> `assets/bourgogne2/mur_19.glb`) : portail bleu du lycée Chaouki
  (nœud `lycee_gate`, SANS l'entrée à enseigne : rien d'écrit), 14 m de muret à grilles bleues de chaque côté, mur plein
  blanc 2,4 m, retours jusqu'au bâtiment gardé derrière. #20 boutiques_courbe x 4 ; #21 `assets/zerktouni/rangee_sans_chantier.glb`
  x 2 (x 0,92 ; `rangee_sans_chantier.py` : rangee_chantier coupée en x4 = 40,9 m, pignon pg3d de l'immeuble 3 + bande
  manquante) ; #22 petite maison blanche ancienne de la corniche (`villa_corniche/maison_opera.glb`, nouveau repère) ;
  #23 balustres (angle au sud) ; #24 bureaux_minimaliste à l'échelle 1 (façade sur la rue nord, déborde de l'annotation
  vers l'ouest et le sud) ; #25 boutiques_courbe x 4 après lui ; #26 barre_creme ; #27 angle_cafe (façade sur la rue
  nord, angle arrondi sur le boulevard) ; #28 + #29 bureaux_vitrines x 3 ; #30 blanc_cheminees + blanc_angle (angle au
  nord) ; #31 deux_tours ; #32 + #33 boutiques_courbe x 3 + ocre_mitoyen ; #35 blanc_angle dupliqué tout autour de
  l'îlot (15 copies, immeuble d'angle à chaque coin de rue) ; #34 2 blanc_angle sur le boulevard (copie EN MIROIR au
  coin nord-ouest : `miroir.py` -> `assets/bourgogne2/blanc_angle_miroir.glb`) + 1 sur la rue nord + 1 sur la rue sud.
  Consigne de l'utilisateur respectée : l'angle de chaque modèle d'angle tombe sur le coin de rue (rotation d'abord, miroir
  sinon). `tools/zone24/retirer.py` (sauvegarde `.avant_bourgogne2`) : blocs zerktouni_buildings_1 / centre_buildings_4 /
  cafes_1 ajoutés ; champ `couper` (bout d'un bâtiment gardé sous un immeuble posé retiré triangle par triangle, seulement
  s'il n'est pas plus haut que lui). Aucun immeuble de la zone #24/#29 sous ces annotations. Chaîne Unreal
  `tools/bourgogne2/run.ps1` (attend FINI de la chaîne Bourgogne ; captures `comparaisons/bourgogne2_20261126/jeu1`, 9 vues).
- (22h25) Chaîne Bourgogne 2 lancée détachée (`tools/bourgogne2/run.ps1`, log `run.log`) : elle attend FINI de la chaîne Bourgogne (en cours, import lot 0 fait à 22h12 ; « 0 supprimés » normal : ces acteurs avaient déjà été retirés par run31).
- (23h15) Reprise après la fin de la session précédente, qui avait tué les captures Bourgogne (5/10) et la chaîne Bourgogne 2 en
  attente. `tools/bourgogne2/reprise.ps1` (lancé via Win32_Process.Create pour survivre à la session ; log `reprise.log`) :
  captures Bourgogne, FINI, puis chaîne Bourgogne 2. Compilation de la chaîne Bourgogne : 8 min seulement (cuisson déjà
  incrémentale) ; le temps part dans l'import.
- Import Unreal (`tools/mur_foret/import_unreal.py`) : empreintes SHA-1 par .glb (`tools/mur_foret/import_empreintes.json`) ;
  un fichier identique au dernier import réussi n'est plus reconverti (asset rechargé, acteurs reposés). `CASA_IMPORT_FORCER=1`
  pour tout refaire. Cache pré-rempli avec les 49 modèles de la chaîne Bourgogne.
- (23h40) Import Unreal accéléré, d'après les journaux du lot 2 de Bourgogne (27 min) : la conversion Interchange ne prend que
  ~22 s par modèle ; le reste (~80 s) venait de `tout_charger()` appelé dès le 1er modèle : les suppressions/renommages
  suivants se faisaient avec les 2492 acteurs World Partition en mémoire. Nouvelle version (`import_unreal.nouveau.py`, mise en
  place automatiquement par `tools/mur_foret/mise_en_place.ps1` dès la fin des imports de Bourgogne 2 ; ancienne gardée en
  `import_unreal.avant_deux_temps.py`) : 1) tous les imports ville déchargée, 2) un seul chargement, acteurs reposés.
  Empreintes (`tools/mur_foret/empreintes.py`) = .glb + positions du manifeste : modèle inchangé => ni import ni repose ;
  `python tools/mur_foret/empreintes.py url1,url2` filtre une liste AVANT d'ouvrir l'éditeur (à utiliser dans les chaînes).

## 2026-11-27 — Bourgogne 3 : annotations 1..10 de l'utilisateur (Claude)
- Annotations `comparaisons/annotations_carte_20261127.json` (image `comparaisons/bourgogne3_20261127/annotations.jpg`), même
  méthode que Bourgogne / Bourgogne 2 : zone « bourgogne3 » ajoutée à `tools/zone24/zones.json` (sauvegarde `.avant_bourgogne3`),
  `tools/bourgogne3/placer.py` -> `assets/bourgogne3/reperes.json`, `emprises.json`, `comparaisons/bourgogne3_20261127/bourgogne3.json`
  (`vider`, `couper`, `vider_routes`) ; contrôle `comparaisons/bourgogne3_20261127/placement.jpg` (`vue_placement.py`).
- #1 + #9 + #10 (« remplace le bâtiment par angle loggias rouges, duplique-le, je veux qu'il occupe toute cette partie ») :
  tous les bâtiments de l'îlot retirés (îlot entier = bord des trottoirs de la tuile -1_-1, coins de 124°, 66°, 93°, 77°).
  `angle_loggias_rouges` est fait pour un angle de 120° : `tools/bourgogne3/decouper_alr.py` le découpe en ses 3 corps
  (`alr_tour.glb` : tour aux loggias rouges sur l'arc ; `alr_aile_blanche.glb`, `alr_aile_beige.glb` ; `alr_aile_blanche_courte.glb`
  15,5 m), coupe par plans (UV gardées), bouts d'ailes fermés par le pignon de l'autre bout en miroir. Une TOUR sur chacun des
  4 coins de rue (son arc tombe sur le trait #10 au coin nord-ouest), pan étroit sur la rue « entrante », coin avant droit sur la
  rue « sortante » ; entre deux tours : aile beige puis (demi-aile) puis aile blanche, x 0,92..1,03 ; au coin aigu sud (66°)
  le côté de la tour longe la rue sur 20 m, l'aile commence après. 4 tours + 9 ailes, aucun trou sur le pourtour.
- #2 #3 : flancs nord et sud de l'immeuble abtal d'hier vidés (fenêtres, baies, garde-corps, climatiseurs) et repeints en enduit
  rouge usé (`tools/bourgogne3/abtal_rouge.py` -> `assets/bourgogne3/abtal_rouge.glb`, texture générée `tex/enduit_rouge_use.jpg`,
  `tools/bourgogne3/textures.py`) ; même matrice ; l'original n'est pas modifié.
- #4 (« t'as pas supprimé la route ») : l'impasse (reste de l'ancienne route #18) retirée des tuiles ('vider_routes' : chaussée
  + trottoirs, raccords sous la grande rue) et fermée à la circulation : tronçon 26053 de roads.json ajouté à
  `export_unreal/routes_fermees.json` (`tools/bourgogne3/fermer_route.py`, lancé par run.ps1, sauvegardes `.avant_bourgogne3` et
  `routes.bin.bak-20261127-bourgogne3`). Réseau des piétons (`pietons_reseau.bin`) pas recalculé.
- #5 : immeuble vitré bleu (zb_-3_2_glass) retiré -> école R+1 blanche à bandeau brun, fenêtres régulières, entrée sous auvent
  (`tools/bourgogne3/ecole.py` -> `ecole_5.glb`) ; mur d'enceinte blanc plein 3 m, pilastres, portail vert à deux battants à la
  place du portail bleu (`mur_5.glb`, chemin du mur #19 prolongé jusqu'à l'école) ; 3 palmiers (palm_tree_tall) dans la cour.
  mur_19 retiré de `assets/bourgogne2/reperes.json`.
- #6 : la clôture métal grillagée d'hier remplacée par la palissade de tôle à graffitis de la rangée chantier de Codex
  (texture `ilot_..._palissade.jpg`), 3 m, même tracé, poteaux et jambes de force côté terrain, portail à deux battants sur le
  boulevard, texte lisible depuis la rue (`tools/bourgogne3/palissade.py` -> `palissade_6.glb`) ; cloture_metal et abtal retirés
  de `assets/bourgogne_retouches/reperes.json` (`tools/bourgogne3/partages.py`, sauvegardes `.avant_bourgogne3`).
- #7 #8 : bâtiments zb_-2_1_deco / zb_-2_1_white retirés -> rangée de CODEX (`ilot_residentiel_chantier_v2_3`) sans le chantier
  ni socle (`tools/bourgogne3/rangee_codex.py` : `codex_rangee.glb` immeubles 1-2-3, `codex_rangee_12.glb`, `codex_rangee_1.glb`).
  Les deux coins de rue sont tenus par l'immeuble 1 (son côté gauche est une vraie façade) : rangée ouest (1-2, x 0,92) avec
  l'immeuble 1 au coin nord-ouest, rangée nord (1-2-3, x 0,95) avec l'immeuble 1 au coin nord-est, immeuble 1 seul sur la rue
  est (x 1,12). Rotation seule, aucun miroir (enseigne « emai » lisible). Le petit pan coupé du tracé #8 au coin nord-est est
  remplacé par un angle droit.
- Rendus de contrôle `comparaisons/bourgogne3_20261127/` : abtal_rouge_d/g, ecole_mur, palissade, codex_rangee_sans_chantier,
  ilot_1_9_10_sud_ouest / nord_est et codex_7_8_nord_ouest / nord_est (`tools/bourgogne3/vue_reperes.py` : repères à leurs matrices).
- Chaîne Unreal `tools/bourgogne3/run.ps1` (PAS lancée) : attend seulement qu'aucun Casa / UnrealEditor ne tourne, retirer.py,
  fermer_route.py, manifeste (CASA_QUARTIERS=bourgogne3), liste filtrée par `tools/mur_foret/empreintes.py`, lots de 15 (aucun
  si la liste est vide), acteurs remplacés supprimés (`supprimer.txt` : SM_bourgonne_abtal, SM_bourgogne_retouches_cloture_metal,
  SM_bourgogne2_mur_19), unreal_apres (tuile -1_-1), instances, construction, captures `jeu1` (tour.csv, 13 vues), FINI.
  ATTENTION : relancer `tools/bourgogne_retouches/placer.py` ou `tools/bourgogne2/placer.py` remettrait abtal / clôture / mur_19
  (refaire `python tools/bourgogne3/partages.py`). Rangée Codex lourde (codex_rangee 117 000 faces, 10 Mo).
- (01h40) **Retrait par bâtiments entiers** (l'utilisateur : « quand tu supprimes des immeubles tu laisses des toits qui
  flottent et des parties du bâtiment »). Cause : `tools/zone24/retirer.py` décidait morceau par morceau d'UN nœud ; dans
  les blocs zerktouni (un nœud par matériau white/cream/beige/glass/deco, étages à partir de 4,2 m posés sur un socle à
  part) le socle partait et les étages / toits restaient. `tools/zone24/batiments_entiers.py` : morceaux de tous les nœuds
  regroupés en bâtiments (emprise du plus petit à 60 % sur l'autre ; petits morceaux < 40 m² rattachés au voisin à 1,5 m) ;
  règle d'avant par morceau, puis si un morceau part tout le bâtiment part. Branché dans retirer.py (tuiles, blocs, et
  blocs sans index ; `couper` inchangé) ; ancienne version `retirer.py.avant_entiers`. Diagnostics `diag_entiers.py`,
  `diag_entiers2.py` : morceaux gardés au-dessus d'un morceau retiré 520 -> 0, triangles gardés sous les immeubles posés
  1101 -> 205. Carte `comparaisons/bourgogne3_20261127/retrait_entiers.jpg` (rouge = retiré en plus). Chaîne
  `tools/zone24/run_entiers.ps1` (après FINI de Bourgogne 3 ; captures `comparaisons/bourgogne2_20261126/jeu2`).
- Mesure du nouvel import (Bourgogne 3) : 15 modèles importés en ~5 min (avant : ~25 min pour un lot de 15).

- 2026-11-27 02h45 : la chaîne run_entiers.ps1 n'a rien importé (retirer.py relancé réécrivait une liste vide, les .glb étant déjà à jour) : captures jeu2 = ancien état. Relance tools/zone24/run_entiers2.ps1 avec les 5 fichiers en dur (tuile -1_-1, zerktouni 0/1, cafes 0/1), log run_entiers2.log, captures dans comparaisons/bourgogne2_20261126/jeu2. Bourgogne 3 fini (13/13 captures, planche jeu1/planche.jpg).

## 2026-11-27 (nuit) — Bordures jaunes / noires, rouges / blanches aux ronds-points ; trottoir du modèle ; asphalte d'avant (Claude)
- Correction des toits flottants : chaîne relancée (`tools/zone24/run_entiers2.ps1`), 5 fichiers réimportés, compilé à 02h58,
  sans captures (l'utilisateur : « pas la peine de capture »).
- Demande : « je veux exactement ce trottoir après allègement [road__avenue__street.glb], en jaune, et sur les ronds-points en
  rouge et blanc ; l'asphalte de la même couleur que l'asphalte d'avant, avec quelques imperfections » ; « ne change pas la
  texture rose des trottoirs des villas mais change les bordures ».
- Modèle copié en `assets/trottoir_ref/source.glb` (Sketchfab, CC-BY 4.0, ahmagh2e) ; allègement = seules les parties utiles
  de son atlas, en petites textures (`tools/trottoir_jaune/textures.py` -> `assets/trottoir_jaune/`) : bordure peinte du
  modèle (jaune 214,147,0 / noir, période 1,29 m) et sa version rouge / blanc ; béton gris du trottoir recousu en carré de 3 m ;
  asphalte = grain MetaRoad à la couleur moyenne de l'ancien (`assets/textures/road/asphalt.jpg` x teinte : 0,105 lin.,
  gris neutre, au lieu de 0,075 brun) + reprises, fissures colmatées, taches d'huile, arrachements ; caniveau = asphalte.
- Ronds-points (roads.json n'en a pas) : boucles de bordure presque rondes entourées de chaussée
  (`ronds_points.py`, `filtrer_ronds.py`) : 566 ; masque monde `T_Bordure_Masque` (disque îlot + 16 m).
- Unreal (`unreal_trottoir.py`, matériaux seulement, pas de réimport) : textures MetaRoad remplacées aux mêmes noms (retour :
  réimporter `assets/metaroad/*.png`), nouveau maître `M_Casa_Bordure` (bandes le long de la bordure, masque des
  ronds-points), M_ihuu3v (face des bordures des tuiles + dessus `bordures_larges`) rattaché (ancien état
  `tools/trottoir_jaune/sauvegarde_bordure.json`). M_PavesBriques (trottoirs roses des villas) non touché.
  Chaîne `tools/trottoir_jaune/run.ps1` (+ construction), sans captures.

## 2026-11-27 (matin) — Vraies bordures jaunes ; les anciens dessus de bordure étaient décalés de 0,5 à 10 km (Claude)
- L'utilisateur (capture) : « je ne sais pas pourquoi tu supprimes les bordures de trottoir... le trottoir doit être tout en
  jaune, pas jaune et noir ». Au bord du trottoir on ne voyait que la face des tuiles (18 cm, fine vue d'en haut) et la
  bande sombre du caniveau.
- Cause : `tools/trottoirs/bordures_larges.py` (2026-11-23) ajoutait l'origine de la tuile à des sommets BRUTS déjà dans le
  monde : les 84 `SM_bordures_larges_*` étaient posés à côté (de l'origine de la tuile, 0,5..10 km) — sans doute les
  « lignes jaunes au milieu de la route » du 24.
- `tools/trottoir_jaune/bordures_jaunes.py` -> `assets/bordures_jaunes/j_*.glb` (84, 4,9 M triangles, Nanite, sans
  collision) : profil de la bordure du modèle (face 1,5 cm devant celle des tuiles, chanfrein, dessus 16 cm à +1,2 cm),
  M_ihuu3v. Placement vérifié (1,5 cm / 16 cm de la face des tuiles).
- Bordure jaune unie (T_Bordure_JN_C) ; rouge / blanc gardé aux ronds-points.
- Supprimés en jeu (CASA_SUPPRIMER, `tools/trottoir_jaune/supprimer.txt`) : les 84 `SM_bordures_larges_*` et les 84
  caniveaux `SM_bordures_mr_*` (le modèle n'a pas de caniveau). NE PLUS réimporter `assets/bordures_larges/` ni
  `assets/bordures_mr/` (ils sont dans TOUJOURS_POSER d'import_unreal.py). `bordures_jaunes/` ajouté à TOUJOURS_POSER.
- Chaîne `tools/trottoir_jaune/run2.ps1` (import par lots, `apres.py`, construction), sans captures.
- 10h45 : contrôle `comparaisons/bordures_jaunes_20261127/jeu1/planche.jpg` : bordures jaunes visibles partout, rouge / blanc
  au rond-point. L'utilisateur : « le trottoir n'a pas la même texture que le GLB, les imperfections » : texture refaite
  (plus de flou soustrait qui effaçait les taches ; luminosité 0,27 lin. = 2,57 x l'asphalte comme dans le modèle, au lieu
  de 0,13 presque couleur de route), `run3.ps1` : réimport, construction, captures jeu2.
- 11h05, l'utilisateur (capture devant l'esplanade de la mosquée) : « le trottoir est toujours lisse et le rouge et blanc est
  bizarre ». Bandes : u des tuiles irrégulier dans les courbes (bandes fines / longues) -> `bordures_jaunes.py` prend la
  longueur propre de chaque bordure (m / 3). Trottoir : fissures fines, taches, chewing-gums, reprise claire dans la texture,
  NormalScale 0,8 -> 1,6. Le sol beige de la capture = dallage de l'esplanade de la mosquée (M_9exyim, demandé le 24
  jusqu'à la bordure) : laissé, question posée. Chaîne `run4.ps1` (réimport 84 bordures, construction, captures jeu3).
- Algorithme des immeubles d'après planche, version 2 : `tools/zerktouni/ALGORITHME_V2.md` (demande de l'utilisateur,
  2026-11-27) : V1 + vraies fenêtres (ouvertures.py, OUVERTURES, contrôle obligatoire), arrière / côtés d'après les vraies
  vues, courbes en arcs, budget de 25 000 triangles, mise en place (angles par corps découpés, rangées, repères), retrait par
  bâtiments entiers, chaîne Unreal à empreintes.
- 12h10, l'utilisateur (capture de la bordure de SON modèle, éclats entourés) : « le trottoir est toujours lisse, y a pas
  ça ». Dans le modèle le relief vient de la carte de normales (éclats allongés le long de la bordure, surtout sur l'arête)
  + coulures sombres en pied. `tools/trottoir_jaune/bordure_relief.py` : T_Bordure_JN_C / RB_C (2 périodes = 2,58 m :
  éclats -> béton gris, lèvre de peinture, usure, coulures) + T_Bordure_N (normales tirées de la hauteur) ;
  `unreal_bordure_relief.py` : M_Casa_Bordure refait avec la carte de normales. `run5.ps1` (construction, captures jeu4
  avec 2 vues rapprochées).

## 2026-11-27 (après-midi) — 20 nouveaux immeubles d'après planches, dossier bourgonne (Claude)
- L'utilisateur : « génère tous ces modèles » (17 images, 3 doublons) « et ajoute-les au dossier bourgonne ».
  Planches dans `assets/bourgonne/planches/` (aperçu `comparaisons/bourgonne_planches_20261127.jpg`) :
  residence_beige_angle, boulevard_jaune, mixte_bleu, bandes_granit, moderniste_bas, tour_ronde_blanche, ocre_paraboles,
  blanc_vitre, blanc_antenne, mitoyen_moucharabieh, angle_blanc_beige, beige_climatiseurs ; les deux planches de 4 immeubles
  découpées (quarts agrandis x1,9) : rangee_pastel, zzaim_chawarma, blanc_palmiers, pluriel (« Bâtiments 11-14 » A),
  aizzaim, creme_balcons, saham, quatre_couleurs (« Bâtiments 11-14 » B).
- Méthode : `tools/zerktouni/ALGORITHME_V2.md` (vraies fenêtres contrôlées, arrière d'après les vues, courbes, < 25 000
  triangles), 4 agents en parallèle (5 immeubles chacun). Pas encore placés dans la ville.
- (suite) Lots A, B, C faits (planches de comparaison `comparaisons/bourgonne_lot_{A,B,C}_20261127.jpg`). L'utilisateur :
  « après la génération fais un affinage et mets l'ordi en veille » : passe d'affinage lancée par lot (défauts listés par
  chaque agent + revue des comparaisons), puis mise en veille.
- Affinage lot B fait : beige_climatiseurs (flanc droit d'après sa vue, aile gauche redressée, 24 632 tri.), mixte_bleu
  (bandeaux photo, loggias à moucharabieh en arc à l'angle, 7 593), mitoyen_moucharabieh (bandeaux / loggias blancs recalés
  de 0,5 m, flanc droit enduit net + 8 fenêtres, 17 330), zzaim_chawarma (balcons en caissons séparés, flanc gauche d'après
  la vue héros, 13 128), creme_balcons (piliers du RDC en relief, 13 732).
- Affinage lot A fait : residence_beige_angle (bout droit arrondi, garde-corps 3D des loggias ; R+6 / 57 m confirmés sur la
  planche, 24 892 tri.), tour_ronde_blanche (fenêtres cintrées, doubles garde-corps supprimés, toit, 23 346),
  boulevard_jaune (fer forgé du zoom de la planche en découpe sur les balcons arrondis, flanc gauche à menuiseries
  complètes, 24 243), rangee_pastel (hauteurs des corps d'après la perspective, 17 364), aizzaim (loggias, 13 402).
- Affinage lot D fait : moderniste_bas (vitrines photo + menuiseries, acrotère SO, enduit écaillé, 4 610 tri.), blanc_vitre
  (moitié droite en avancée de 0,3 m, arrière 7 x 7 travées, 19 642), blanc_antenne (loggias, aile arrière 22,5 m, 18 514),
  pluriel (raccords palmiers fondus, arrière sans répétition, 35 menuiseries, 19 610), quatre_couleurs (retouches sous les
  arbres, pignon photo, 19 966). ATTENTION : pluriel et quatre_couleurs retouchent leurs textures dans la fiche : après
  chaque prep.py, lancer `python tools/zerktouni/fiches/<cle>.py`, sinon les arbres reviennent.
- Affinage lot C fait : bandes_granit (gradin du flanc gauche, toit propre, 14 843 tri.), ocre_paraboles (bow-windows à
  pans biais, flanc gauche net à menuiseries complètes, 23 044), angle_blanc_beige (79 fenêtres et 33 loggias de la rue B
  relevées une à une, redans du flanc, 24 347), blanc_palmiers (angle courbe, pilastres, balcons, 22 413), saham (terrasses
  en gradins, 5 balcons arrondis, 22 666). Les 20 immeubles sont affinés : `assets/bourgonne/<cle>.glb`, comparaisons
  `assets/bourgonne/rendus/<cle>_comparaison.jpg`, planche d'ensemble `comparaisons/bourgonne_20_immeubles_20261127.jpg`.
  Pas encore placés dans la ville. Ordinateur mis en veille à la fin (demande de l'utilisateur).
- Carte interactive (soir, l'utilisateur : « lance la mise à jour de la carte ») : `tools/carte_hd/maj_20261127.ps1`
  (log `maj_20261127.log`) : recapture HD complète de la ville (ancien calque gardé en `hd_avant_20261127`), publication,
  mise à jour de la carte générale (capturer.refresh), serveur relancé.
  -> remplacé (l'utilisateur : « juste les quartiers modifiés ces derniers jours ») : capture complète arrêtée avant le 1er
  lot, ancien calque remis ; `tools/carte_hd/maj_quartiers.py` : 59 tuiles HD sur zone24, zone29, Bourgogne 1/2/3
  (`tuiles_20261127.json`) recapturées (2 min) et publiées ; carte générale non refaite ; serveur relancé.
- Catalogue des 49 immeubles (Z01-Z15 Zerktouni, B01-B34 Bourgonne : rendu 3D, planche, dimensions, triangles, déjà placé ou
  non) pour que l'utilisateur choisisse où les placer : page https://claude.ai/artifact/Qgxcf78PxJ7jZYn6VMk9u1, copie locale
  `comparaisons/catalogue_immeubles_20261127/` (catalogue.html + data.json + img/). L'utilisateur : « t'as raté plusieurs
  bâtiments, on va lancer un affinement après ».

## 2026-11-27 (soir) — Bourgogne 4 : tracés 1..10 de l'utilisateur, placement préparé (Claude) — chaîne Unreal PAS lancée
- Tracés `comparaisons/annotations_carte_20261127b.json` (image `comparaisons/bourgogne4_20261127/annotations.jpg`, zooms
  `annotations_ouest/est/3_4/10.jpg`). Zone « bourgogne4 » ajoutée à `tools/zone24/zones.json` (sauvegarde `.avant_bourgogne4`,
  `tools/bourgogne4/partages.py`). Tracé 8 non traité (pas dans la demande ; il recouvre la rangée Z13 de Bourgogne 2 #21 et
  codex_rangee_12 de Bourgogne 3).
- Méthode générale (`tools/bourgogne4/`) : `ilots.py` (îlots réels = zones libres entre chaussées / trottoirs des tuiles
  `.avant_zone24` -> `ilots.json`), `geom.py` (côtés droits ajustés, bords ondulés / décrochements fusionnés avec la droite au
  point le plus rentré, pans coupés courts retirés), `placer.py` : chaque tracé possède des morceaux de côtés (6 m dans l'îlot,
  à 9 m du tracé fermé ; tracés ouverts 1, 2, 10 : à 13 m de la ligne) ; jamais sur les emprises de bourgogne / 2 / 3 ;
  COINS : modèle d'angle d'abord ('d' = flanc droit en façade au bout du côté qui arrive, 'g' = angle gauche au début du côté
  qui part), reculé par pas de 0,25 m dans l'îlot (coins aigus), refusé si sa façade entre dans un immeuble déjà posé ;
  RANGÉES : chaînes de côtés dans les courbes, modèles alternés sans deux identiques côte à côte, une échelle x 0,85..1,15 par
  rangée, profondeur limitée par la largeur de l'îlot, bouts libres allongés / raccourcis de 6 m au plus ; immeubles dont la
  façade entre de plus de 4 m dans un autre, ou qui débordent de plus de 5 m² sur le trottoir : retirés (4).
- Posé (131 repères, 41 glb) : #1 et #2 creme_balcons + quatre_couleurs alternés (creme_balcons au coin, son flanc à balcons
  sur la rue transversale), couleurs variées ; #3 beige_climatiseurs : coin sud-est = son angle gauche (aile, balcons
  arrondis, côté gauche), coin nord-est (78°) = son flanc droit -> rue est = exactement 2 immeubles ; `beige_court.py` ->
  `assets/bourgogne4/beige_court.glb` (coupé à 25 m, flanc droit d'origine recopié) pour les côtés trop courts ; côté ouest
  (placette) laissé libre ; #4 zzaim_chawarma au coin sud-ouest de l'îlot de #3 (arc sur l'arrondi) ; #6 zzaim au coin
  sud-ouest de l'îlot (façade sur l'avenue), reste de #6 en mélange ; #5 #7 #9 : mélange pluriel / saham / creme_angle /
  blanc_antenne / rangée Z13 sans chantier (`assets/zerktouni/rangee_sans_chantier.glb` de Bourgogne 2) / petite maison de
  Bourgogne 2 #22 (`villa_module.py` -> `assets/bourgogne4/villa_opera.glb` = maison_opera ramenée aux modules, 3 au plus par
  tracé) ; #10 blanc_vitre en L le long de l'avenue et de la rue nord, copies droite / miroir alternées (`blanc_vitre_miroir.glb`,
  tools/bourgogne2/miroir.py), angle aigu de 69° tenu par le flanc droit.
- Couleurs : `couleurs.py` -> `assets/bourgogne4/<cle>_c1..c3.glb` (enduit seul : masque des pixels clairs peu saturés des
  textures de façade + couleurs unies enduit / tableau / béton ; toits, pierre, socles, vitres, enseignes inchangés ; teintes
  ocre / blanc / sable / crème / rose, `couleurs.json`). Originaux bourgonne / zerktouni non modifiés.
- Sorties : `assets/bourgogne4/reperes.json`, `emprises.json` ; `comparaisons/bourgogne4_20261127/bourgogne4.json` (vider =
  tracés fermés + emprises, couper), `placement.jpg` (+ `placement_ouest.jpg`, `placement_10.jpg`), `placement.txt`,
  rendus Blender `rendu_ensemble_sud.png`, `rendu_1_2_3_4_sud_est.png`, `rendu_3_4_sud_ouest.png`, `rendu_10_est.png`
  (`vue_reperes.py`). `python tools/zone24/retirer.py` lancé (162 815 triangles, toutes zones ; touchés par bourgogne4 :
  tuiles -1_-1 / 0_-1, centre_buildings_3, zerktouni_buildings_0, cafes_0), contrôle `retrait.jpg` (`vue_retrait.py`).
- Chaîne `tools/bourgogne4/run.ps1` écrite, PAS lancée (l'utilisateur la lance après avoir vu le placement) : retrait,
  manifeste (bourgogne4), blocs du retrait en dur + repères filtrés par empreintes, lots de 15, unreal_apres (tuiles changées),
  instances, construction, captures `jeu1` (tour.csv, 8 vues).
- Limites : îlots étroits (5 : i32 / i41 / i42, 7 : i53) = immeubles dos à dos qui se recouvrent à l'intérieur (cachés) et
  6 coins sans modèle d'angle ; trous restants : #1 bras sud 18 m avant balustres (aucun modèle ne tient), #2 rue sud 10 m
  entre deux creme_balcons d'angle, quelques bouts de 2 à 9 m ; beaucoup d'immeubles pour Unreal (131 repères, ~48 imports).

## 2026-11-27 — passe d'affinage profond des 20 modèles Bourgonne
- Relecture des 20 comparaisons, des vues arrière / dessus et des contrôles de fenêtres.
- `tools/zerktouni/batir.py` : un matériau ne charge désormais que les textures déclarées dans `TEXTURES` de la fiche active.
  Avant : un ancien `textures/ocre_paraboles/toit.jpg` persistait après suppression de la texture du toit et plaquait une
  photo de façade sur toute la toiture. Les 20 GLB ont été reconstruits avec cette règle.
- `creme_balcons` : suppression de 7 ouvertures 3D posées sur les niches décoratives de la frise d'attique. Contrôle après
  reconstruction : 0 fenêtre signalée sur mur nu ; GLB à 12 780 triangles.
- Fenêtres revues sur les autres alertes : les 2 fenêtres latérales de `blanc_vitre`, les 2 volets de `pluriel` et les
  ouvertures coupées par le bord de la photo de `angle_blanc_beige` correspondent à des détails visibles dans la référence ;
  elles sont conservées malgré le faux positif colorimétrique.
- Rendus et comparaisons régénérés pour les 20 modèles ; planche regroupée dans `comparaisons/bourgonne_20_affines_20261127.jpg`.
- (soir, suite) **Tracé 8** (l'utilisateur : « 8 doit être une petite villa comme la villa qu'on a faite hier à Zerktouni ») :
  2 villa_opera (variantes c1 / c2, x 1,11) sur le boulevard ouest de l'îlot de #1, façade + clôture à 0,3 m du trottoir, dans
  les 27,9 m libres entre codex_rangee_12 (Bourgogne 3) et la rangée Z13 (Bourgogne 2 #21) : aucun repère voisin ne recouvre
  les villas -> rien retiré de leurs reperes.json, rien à supprimer dans Unreal. Section #8 de `tools/bourgogne4/placer.py`
  (vider += tracé 8) ; anciens fichiers `.avant_trace8` ; `retirer.py` relancé (zerktouni_buildings_0 changé) ; contrôle
  `comparaisons/bourgogne4_20261127/placement_8.jpg`. Chaîne `tools/bourgogne4/run2.ps1` lancée détachée (log `run2.log`) :
  import des URLs changées, construction, 2 captures `comparaisons/bourgogne4_20261127/trace8/jeu2`.


## 2026-11-29 — Casa UE 5.8 : Niagara VFX, Minimap, Audio Casablanca, Pluie & Nuit (V4-V6) + MCP Bureau
- **V4 (Niagara GPU Stateless)** : 5 matériaux procéduraux + 6 systèmes Niagara GPU (`/Game/Casa/Effets/`) : étincelles, fumée d'échappement, flamme sportive, poussières dorées, papiers volants, pluie GPU (touche `R`).
- **V5 (Minimap + Audio + Route mouillée)** : minimap radar GTA en bas à gauche (touche `M`), cuisson/chargement async des 14 sons d'ambiance City Sample + vagues Corniche + pluie habitacle, et chaussée mouillée/flaques dynamiques (`MPC_Casa_Meteo.Pluie` dans `M_Casa_Asphalte`).
- **V6 (Nuit & Pluie inspirées de *Sleeping Dogs*)** : lampadaires nocturnes auto-allumés (105 124 + 39 terre-pleins en ambre HDR, 0 lumière dynamique), phares & feux arrière IA automatiques la nuit (`M_Casa_FeuAvant`, `M_Casa_FeuArriere`), spray d'eau des roues arrière sous la pluie (`NS_Casa_SprayPluie`), piétons pressant le pas `+32 %` sous la pluie, et `MPC_Casa_Meteo.Nuit`. Build Windows `Casa.exe` réussi (`BUILD SUCCESSFUL`, 0 Ensure, 0 `FlushAsyncLoading` en jeu). Détails : `gemini_results/sleeping_dogs_upgrades/NOTES.md`.
- **MCP Bureau Windows (`desktop-control`)** : serveur MCP stdio installé dans `tools/mcp_desktop/server.py` et enregistré dans `~/.gemini/config/mcp_config.json` (11 outils écran/souris/clavier/fenêtres compatibles jeux DirectX).

## 2026-11-30 — Catalogue des immeubles mis à jour (Claude)
- L'utilisateur : « on a fait un update des immeubles qu'on a générés ensemble, fais un update de la liste ». Générateur
  réutilisable `tools/zerktouni/catalogue.py <dossier>` (rendus du côté héros, planches, dimensions, triangles, quartiers où
  chaque immeuble est posé, variantes de couleur `_cN`, date du glb). 49 immeubles (Z01-Z15, B01-B34, mêmes numéros),
  25 posés (Bourgogne 4 compris). Nouvelle page https://claude.ai/artifact/8ZVB85F34FsV34Jrn1ohuz (l'ancienne est sur
  l'autre compte Claude) ; copie `comparaisons/catalogue_immeubles_20261127/immeubles.html`.

## 2026-11-30 — Rangement vers la clé USB E: (2 To) + fin du travail d'Antigravity (Claude)
- Clé USB E: (exFAT, 2 To). `tools/rangement/vers_cle_20261130.ps1` (log `.log`) : déplacement (robocopy /MOVE) vers
  `E:\archives_casa_20261130\<C_|D_><chemin>` des archives / sauvegardes / journaux inutilisés : D:\archives_casa_supprimes_20261120,
  archives_codex_20261121, archives_codex_jeu_windows, D:\Casa-backups, Casa_optim_20261121\anciens_archives,
  telechargements_sons ; C:\dev\GameAnimationSample, game\render-backups, old, resultats_opencode, resultas_opencode,
  backup_lod_20261120, Casa\Saved\{Logs,Screenshots,MaterialStats,ShaderDebugInfo,Crashes}. GARDÉS : les .avant_zone24 et
  autres originaux utilisés par retirer.py, Casa-builds, export_unreal, Casa\Content / DerivedDataCache.
- Antigravity (asphalte fissuré + marquages v2, `gemini_results/asphalte_lignes/`) : sa construction de 14h46 terminée par
  `finir_v2.ps1` (attend la fin du cook, 10 captures APRÈS v2 dans `v2/jeu`, validation -CasaTest dans `v2/casatest`).
- 2e lot (l'utilisateur : « ok déplace tout ça ») : `tools/rangement/vers_cle_20261130b.ps1` (après le 1er lot) :
  D:\Casa_optim_20261121\Zen (aucune config ne la cite), C:\dev\mygame (Godot), C:\Users\anass\Downloads, sous-dossiers de
  game\comparaisons sans fichier modifié depuis le 25/11 et non cités par zones.json, puis Casa\Saved\StagedBuilds après la
  construction. Débit de la clé ~9 Mo/s.
- Liste illustrée des anciens immeubles du quartier populaire de Bourgogne (zone #24) : 23 modèles P01-P23
  (`assets/zone24/modules/`, rendus `tools/zone24/rendre_modules.py`), nombre de poses d'après `assets/zone24/placements.json`
  (685 en rangées + 239 d'angle générés `coins.json`), teintes clair / ocre, versions d'angle. Page
  https://claude.ai/artifact/8y5a7QzUkzpqc9ML8hhkhD, copie `comparaisons/quartier_populaire_20261130/`.
- Les deux listes (immeubles + quartier populaire) ont un bouton « Voir en 3D » (l'utilisateur : « je veux pouvoir voir le
  modèle 3D, zoomer et tout ») : visionneuse model-viewer 3.5.0 (tourner, zoomer, déplacer). Les .glb n'étant pas servis
  par les pages, chaque modèle est publié en base64 dans `m3d/<cle>.json` (découpé en parties de 12 Mo au-delà de 15 Mo :
  bloc_rue) et reconverti en blob dans la page.

## 2026-11-30 — Bâtiments indépendants dans l'éditeur Unreal, quartier test Bourgogne / Zerktouni (Claude)
- L'utilisateur : « je veux pouvoir placer / supprimer des trucs sur la map comme sur Godot, que tout soit indépendant pour
  sélectionner bâtiment par bâtiment » ; choix : dans l'éditeur Unreal, d'abord Bourgogne / Zerktouni.
- `tools/independants/decouper.py` : tuiles `tile_-1_-1` (Bourgogne) + `tile_-1_-2` (Zerktouni nord) et les 14 blocs
  d'immeubles (`*_parts`) qui les touchent, état actuel (retraits des zones gardés) -> **1740 bâtiments entiers** (règle
  de `tools/zone24/batiments_entiers.py`, tous nœuds et tous fichiers : murs, toits, étages, zb_*, devantures cafes_*),
  un glb par tuile (`assets/independants/<tuile>/batiments_<tuile>.glb`, 12,5 + 35 Mo, un nœud par bâtiment, pivot au
  centre de la base, mêmes matériaux M_xxx / zb_* / cafe_*), manifeste `assets/independants/batiments.json` (ids
  `BAT_<tuile>_<n>`). 545 736 triangles retirés des tuiles / blocs (sauvegardes `.avant_independants`) ; 8 blocs vidés
  entièrement (acteurs supprimés, empreintes notées). Masques `assets/independants/masques/` branchés dans
  `tools/zone24/retirer.py` (contrôle : retirer.py relancé redonne les mêmes fichiers à l'octet près).
- Unreal : `importer_assets.py` (commandlet) : un StaticMesh par bâtiment dans `/Game/Casa/Batiments/<tuile>/`
  (collision complexe = simple, sans Nanite comme les tuiles), matériaux des blocs `/Game/Casa/Batiments/_Materiaux` ;
  catalogue glissable `/Game/Casa/Catalogue/` (72 : Z01..Z15, B01..B34, P01..P23, importés à part pour ne pas dépendre
  des réimports des repères). `poser_batiments.py` (éditeur) : un acteur par bâtiment, dossier `Batiments/<tuile>`,
  tags `casa` + `casa_id:<id>` ; les 1696 acteurs de repères existants reconnus (`casa_id:<url>@x,y,z`).
- Modifications à la main : `relire_editeur.py` -> `assets/independants/editions.json` (supprimés, déplacés, ajoutés).
  Règle partagée `tools/independants/regles.py` + `import_ville.reposer` : nos scripts ne suppriment que des acteurs
  `casa`, ne reposent pas un supprimé, reposent un déplacé à sa nouvelle place (`import_unreal.py`, `reposer_reperes.py`,
  `reposer_tuiles.py`, `dedoublonner.py` modifiés, sauvegardes `.avant_independants`).
- Pièges : Interchange renomme les matériaux qui portent le nom d'une texture (zb_white1) -> matériaux lus par les
  emplacements du maillage porteur ; renommer un asset coûte ~1,4 s (1166 = 27 min) ; 1er chargement des maillages neufs
  dans l'éditeur avec toute la ville = manque de mémoire (compilation limitée à 2, sauvegarde tous les 150) ; changer les
  tags d'un acteur existant (ou ses emplacements de matériaux) exige `modify()`, sinon rien n'est enregistré (1re
  construction : bâtiments des blocs en WorldGrid, corrigé).
- Test de bout en bout (`test/run_test.ps1`, journaux `tools/independants/journaux/test_verifier_*.txt`) : bâtiment
  supprimé (BAT_tile_-1_-1_0023) pas reposé, bâtiment déplacé + tourné (0037) et immeuble repère déplacé
  (zerktouni/angle_cafe, réimporté forcé) reposés à leur nouvelle place, Z01 du catalogue glissé intact : RÉUSSI ; puis
  remise en état (editions.json vide, ajout enlevé, réimports) : RÉUSSI, relecture finale 0 / 0 / 0.
- Mode d'emploi : `tools/independants/LISEZMOI.md`. Chaîne `tools/independants/run.ps1`, test `test/run_test.ps1`.
- Construction OK (19:27) + 2 captures `comparaisons/independants_20261130/jeu1` (vue haute Bourgogne + rue des tracés 1-2),
  côte à côte avec `bourgogne4_20261127/jeu1` : `compare_*.jpg`. Rien ne manque ni n'est en double ; la rue est
  identique ; différences de toits / bords de carte dues aux changements depuis le 27/11. Contrôle hors Unreal : rendu
  des blocs d'origine et des bâtiments indépendants identique (mêmes toits, mêmes UV).
- Incident : pendant la 1re construction, le rangement vers la clé (lot 2) a déplacé `D:\Casa_optim_20261121\Zen`
  (en cours d'utilisation, code 9) : cuisson en erreur « oplog 404 ». Relancée : cuisson complète (~25 min) réussie.

## 2026-11-30 — Casabus dans la circulation, toutes les voitures conduisibles (Claude)
- **Constat** : la circulation (ACasaCirculation) tirait 30 modèles mais on ne pouvait prendre que ceux qui ont une fiche
  `Donnees/voitures/<nom>.json` (7 : taxis, S600, Tesla, FF, Gallardo, Aventador, + Camaro). Pas conduisibles :
  car_lite, bmw_m8, mercedes_a45, honda_civic, ford_fusion, mercedes_cls55, lada_jigouli, alfa_romeo_sz (pack) et les
  13 véhicules City Sample (`cs:veh…`, dont camions et bus) ; les 30 voitures du parking Megarama étaient figées dans un
  seul maillage (`SM_parking_megarama_voitures`). Le Casabus n'existait que par `-CasaVoiture=casabus`.
- **Chaîne** `tools/voitures_toutes/` (run.ps1 détaché : attend la fin des autres chaînes Unreal, puis chaine.py dans
  l'éditeur, finir.py, compilation, essais) :
  - pack : `voiture_squelette.py --porte --porte-plans` (squelettes_pack.sh) ; City Sample : `cs_exporter.py` (FBX, Nanite
    coupé en mémoire) -> `cs_assembler.py` (Blender : roues WheelFL.., roues fixes retirées de la carrosserie, avant +X,
    contour de portière et siège pour utilitaires / camions / bus) -> squelette ; `voiture.py` pour les 21 ; matériaux
    City Sample d'origine reposés sur la caisse, les roues et la portière ; drapeau « maillage à squelette » des
    matériaux de caisse (peinture.py plante maintenant dans `delete_all_material_expressions`, assertion !IsRooted :
    chaine.py ne refait que ses deux dernières parties) ; `finir.py` : fiches (voitures_fiches.json, +21 entrées ;
    voitures_fiches.py accepte CASA_FICHES_NOMS / CASA_FICHES_SORTIE) et banques de son copiées d'un modèle proche
    (`Donnees/audio/banks.json`, sauvegarde `.avant_bus`). Fiche City Sample : `cs_<véhicule>` (« : » interdit).
  - Casabus en circulation : `bus_trafic.py` (roues recentrées -> `assets/cars/casabus_trafic.glb`),
    `voitures_trafic.py` (+ casabus, CASA_MODELES, rayon lu dans les bornes si le glb n'est pas quantifié ;
    sauvegarde `.avant_bus`).
  - Parking Megarama : `parking_megarama.py` -> `Donnees/parking_fixe.json` (30 places + 4 bâches, même calcul que
    build_parking.py) ; bâche importée `/Game/Casa/Trafic/SM_bachee`.
- **C++** (sauvegardes `.avant_bus`, copie dans tools/unreal/cpp/Source/Casa) : CasaCirculation — casabus ajouté (poids 1,5),
  bus (Casabus et bus City Sample) seulement sur les grands axes et jamais garés ; Prendre mesure la distance au bord de
  la voiture (un bus se prend depuis sa porte), nom de fiche `cs_…`, filtre de modèle ; `Recenser()` écrit dans le
  journal chaque modèle (maillage, fiche, conduisible, nombre en jeu) ; places fixes : le maillage figé du parking est
  masqué (sans collision) quand il se charge, des voitures garées conduisibles sont posées à ses 30 places (une place
  prise ne revient pas), les 4 bâches restent. CasaControleur — `-CasaTestModele=<fiche>` pour l'essai `-CasaTestTrafic`
  (modèle absent de la circulation : posé à la place de la voiture de départ).
- **Vérifié** (`-CasaTest -CasaTestTrafic`, captures et journaux : `comparaisons/voitures_bus_20261130/<modèle>/`,
  planches `planche_*.jpg`) : recensement « 30 modèles chargés, 30 conduisibles » (seule la 190E n'a pas de maillage de
  circulation) ; entrée, conduite et sortie avec casabus, bmw_m8, lada_jigouli, mercedes_a45, alfa_romeo_sz,
  cs_vehCar_vehicle02, cs_vehBus_vehicle10 (pris dans la circulation à 161 m), petit_taxi (le plus proche),
  cs_vehCar_vehicle05/06 ; parking : maillage figé masqué (journal), voitures du parking pas encore vues en capture.
- **Reste** : version portable à reconstruire (construire_windows.ps1) pour y avoir les nouvelles voitures ; portière
  des 21 nouvelles = coupe générique (pas la vraie portière) ; sièges / caméra des camions et bus à régler à l'œil ;
  couleurs : les voitures du pack et City Sample gardent leur peinture d'origine ; la 190E n'est pas dans la circulation.

## 2026-11-30 (nuit) — Entrée en voiture recalée, combat au sol, t-shirt en tissu Chaos (Claude)
- **Entrée décalée (BMW M5 F90, captures de l'utilisateur 214826 / 214834)** : cause = coupe générique de la portière
  (`voiture_squelette.py --porte-plans`, +0,29 L / -0,20 L) 20 cm trop en arrière (morceau de la portière arrière avec
  elle) et siège = « bord arrière de la portière + 10 cm » -> l'animation City Sample, ancrée sur le siège, plaçait le
  joueur au montant central et l'asseyait derrière le montant, trop bas (à peine visible à travers la vitre).
  Corrections : coupe générique +0,37 L / -0,13 L (coupés `porte_arriere: -0.20` : bmw_m8, alfa_romeo_sz), faces prises
  entières sans `bisect_plane` (les faces recoupées laissaient une bande noire trouée derrière la portière ; ancien
  comportement : `porte_recoupe: true`) ; siège des voitures à coupe générique = essieu avant - `siege_empattement` x
  empattement (0,57 ; coupés 0,63), clé dans voitures_fiches.json ; BMW M5 mesurée sur son habitacle : `siege_x -0.08`,
  `hanches 0.55`, `porte_arriere -0.075`. 16 voitures recoupées et réimportées (pack + 7 City Sample, chaîne
  `tools/voitures_toutes/chaine.py` étapes BCDF). Sauvegardes `.avant_entree` (voiture_squelette.py, voitures_fiches.*,
  Donnees/voitures/*.json, export_unreal/voitures/avant_entree_20261130/).
  Piège : voiture.py ne remplaçait pas SK_bmw_m5_f90 (« asset already exists », caisse référencée) -> consolidation
  (`tools/entree_combat_tissu/remplacer_sk*.py`) ; la caisse neuve est `/Game/Casa/Voitures/bmw_m5_f90/_caisse/bmw_m5_f90`
  (clé `caisse_chemin` de la fiche), SK_bmw_m5_f90 n'est plus qu'un redirecteur.
  Vérifié en jeu (`-CasaTest -CasaTestVueVitre`, nouvelle option : 2 vues à travers la vitre conducteur après l'entrée) :
  BMW M5, petit_taxi, s600, bmw_m8, cs_vehCar_vehicle03 (avant / après), `comparaisons/entree_combat_tissu_20261130/`
  (`compare_entree_bmw.jpg`, `compare_vitre_bmw.jpg`, planches `planche_apres_*.jpg`).
- **Combat « il vole, t-shirt déformé »** (V10.1 de Gemini, coups MM_Attack de Manny retargetés) : mesuré
  (`-CasaTestCombat`, nouveau : CasaEssaiCombat.cpp, combo devant le piéton le plus proche, captures, hauteur des pieds)
  : pieds à 1,0-1,4 m du sol pendant les coups, buste étiré (translations des os de Manny). Correction
  (CasaAnimPersonnage.cpp, AppliquerAction) : pour les coups, hanches et jambes = locomotion GASP (pieds au sol), haut
  du corps = rotations seules de l'animation ; aimantation vers la cible 420 -> 160 cm/s (CasaControleur.cpp).
  Après : pieds à 10-11 cm pendant tout le combo (`compare_combat.jpg`). Reste : le 3e coup (lourd) plie encore le buste
  bizarrement (animation de Manny mal retargetée).
- **T-shirt en tissu** : le maillot de morocco.glb est fondu dans le corps (1 maillage, 1 matériau).
  `tools/tissu/separer_tshirt.py` (Blender) : faces du maillot reconnues à la couleur de la texture (4 690 faces),
  recopiées en coque séparée poussée de 0,8 cm (bas +2,2 cm, manches +1,2 cm), matériau « tshirt » ; le corps garde son
  maillot peint dessous -> `assets/characters/morocco/morocco_tissu.glb`. `tools/tissu/unreal_tissu.py` : import sur le
  squelette de morocco (retargeters GASP / City Sample / combat inchangés) -> `/Game/Casa/Personnage/MoroccoTissu/
  morocco_tissu`, tissu Chaos sur la section tshirt par le C++ éditeur `UCasaOutilsTissu::CreerTissu` (ancien système
  Clothing Data ; poids MaxDistance : épaules / col collés, bas du maillot 4 cm, manches 2,5 cm ; coton léger, vent).
  SANS Physics Asset : ses capsules (bien plus grosses que le torse) gonflaient le maillot en ballon. Joueur :
  morocco_tissu + point de vent local (WindDirectionalSource 3 m/s, 8 m, attaché au joueur) ; `-CasaSansTissu` = ancien
  morocco, `-CasaSansVent`. NB : drapeau « used with clothing » posé sur `/InterchangeAssets/gltf/M_Default` (contenu du
  moteur, parent du matériau de morocco). Coût : non mesurable dans l'essai (~150 ms/image dominé par les captures,
  avec et sans tissu) ; 2 696 points simulés.
- C++ copié dans `tools/unreal/cpp/Source/Casa` (CasaControleur, CasaAnimPersonnage, CasaEssaiCombat, CasaOutilsTissu,
  Casa.Build.cs), sauvegardes `.avant_entree` / `.avant_tissu` dans `C:\dev\Casa\Source\Casa`.
- Version portable reconstruite (`construire_windows.ps1 -EditeurCompile`, 10 min 30, BUILD SUCCESSFUL) ; `Casa.exe -CasaTest`
  jusqu'au bout (t=41,4 « fin »), 0 erreur fatale / critique, tissu chargé ; entrée BMW vérifiée dans la portable
  (`comparaisons/entree_combat_tissu_20261130/planche_portable.jpg`).
- Reste : casabus (la caméra fixe de l'essai ne cadre pas sa porte avant : entrée non vérifiée en image) ; 3e coup du
  combo qui plie encore le buste ; coût du tissu à mesurer hors captures ; les sièges des 15 voitures à coupe générique
  suivent une règle moyenne (vérifiés : cs_vehCar_vehicle03, bmw_m8), à régler à l'œil si besoin (`siege_x`).

## 2026-12-01 — Bugs nuit / coucher / buisson / touche T / ombres lilas (étape 1 du plan Sleeping Dogs, Claude)
Les cinq bugs P0 de l'étude `comparaisons/analyse_sleeping_dogs_claude_20261201/RAPPORT.md`. Captures avant / après aux
mêmes points (tour `tools/bugs_nuit/tour.csv`, départ près du café Aria) et aux mêmes heures :
`comparaisons/bugs_nuit_20261201/` (`avant/<hhmm>/`, `apres/<hhmm>/`, planches `planche_1..5_*.jpg`, `touches/`, `casatest/`).
- **Lampadaires colonne « sabre laser »** : `median_lamp` (SM_I_kcidwh, 9 m) n'a qu'un matériau ; CasaInstances.cpp
  l'allumait en entier la nuit. Nouveau matériau `/Game/Casa/Lumiere/M_Casa_LampeTete` (copie de M_Casa_Maitre, émission
  × masque de hauteur locale `saturate((LocalPosition.Z - MasqueZ) / MasqueFondu)`, `tools/bugs_nuit/creer_lampe_tete.py`) ;
  CasaInstances.cpp en fait l'instance dynamique de median_lamp (paramètres recopiés du matériau d'origine,
  MasqueZ = 90,5 % de la hauteur = bas de la tête d'après le profil du maillage). Seule la tête s'allume (planche 1).
  Lampadaires `streetlight` vérifiés : déjà bons (tête = maillage séparé). Feux tricolores inchangés.
- **Coucher 18h15 presque noir** (CasaLumiere.cpp) : soleil rasant + ciel capturé très sombre + exposition plafonnée.
  Nouveau facteur crépuscule (soleil entre 12° et 1°, nul la nuit et à midi) : planchers soleil 2,6 et ambiance 1,6,
  bornes d'exposition par heure (`BornesExposition` : min 0,25 -> -1,5 EV, max 2,8 -> 2,0, biais 0,15 -> 0,35), 2e capture
  du ciel 0,5 s après chaque changement d'heure (le ciel a eu le temps de se mettre à jour). Réglables sans recompiler
  dans `Donnees/lumiere.ini` (CrepSoleil, CrepAmbiance, CrepExpoMin/Max/Biais, CrepHautBas/Haut). Midi inchangé
  (planche 3, écart moyen < 1 % par canal), 17h / 19h / 21h30 vérifiés (planche 2). Nouvelle option `-CasaHeure=18.25`
  (mode Nouvelle lumière à cette heure, rien n'est sauvé) pour les captures.
- **Buisson noir** (casa_050) : ce sont les palmiers et buissons intégrés au bâtiment Godot `vetuste_light` (au départ).
  Matériau unique « rebuilt » : dans sa texture `c_net`, les texels des plantes sont noirs ou olive très sombre
  (albédo ~0,015). `tools/bugs_nuit/eclaircir_feuillage.py` trouve les îlots UV du feuillage (normales hors des axes du
  bâtiment + texels olive / noirs, contrôle par rendu Blender : la fresque et les fenêtres ne bougent pas) et les remonte
  vers un vert plausible ; réimport `tools/bugs_nuit/importer_feuillage.py`. Ancienne texture :
  `Content/Casa/Reperes/_import/SM_godot_vetuste_light/c_net.uasset.avant_bugs`. Même défaut (moins visible, non traité) :
  rangee_light, mixte_med_light, oiseaux_light.
- **Touche T** : T = heure seulement ; la livraison passe sur **Y** (CasaLivraison.cpp, messages « Y : … »), ligne ajoutée
  dans l'aide H (CasaProjectionHUD.cpp). Vérifié en jeu (planche 5) : 3 × T ne touchent plus la livraison, Y prend /
  annule. Y n'était utilisé par aucune touche du C++ (C, B, F, U, R, H, E, Maj+Q/D, Maj+Espace inchangés).
- **Ombres lilas** : le ciel capturé éclaire les ombres en magenta quand le soleil baisse (trottoir à l'ombre à 16h :
  R:G:B linéaire 1,37:1:1,47). Couleur de la SkyLight multipliée par un bleu-gris de luminance 1 (CielTeinteR/G/B
  0,83/1,06/0,87), pleine sous 35° de soleil, nulle au-dessus de 52° (midi inchangé), réduite de 60 % au crépuscule.
  Après : 1,06:1:1,27 (bleu-gris), luminance −6 %.
- Sauvegardes `.avant_bugs` (CasaInstances.cpp/.h, CasaLumiere.cpp/.h, CasaLivraison.cpp, CasaProjectionHUD.cpp) ;
  C++ recopié dans `tools/unreal/cpp/Source/Casa` (la copie avait du retard : 26 fichiers mis à jour).
- Version portable reconstruite (10 min 40, succès) ; `Casa.exe -CasaTest` : code 0, 0 erreur critique, entrée et sortie
  de voiture faites (`comparaisons/bugs_nuit_20261201/casatest/resultat.json`).
- Reste : la nuit elle-même (clair de lune bleu, pas de flaques de lumière) = étape suivante du plan ; quelques taches
  sombres dans les palmes de vetuste_light ; ombres de 16h un peu plus sombres (−6 %) ; l'aide H recouvre le message
  jaune de la livraison (déjà le cas avant).

## 2026-12-01 — Personnage : peau, cheveux, idle, vraie marche, mains au mur (étape « personnage » P2 du plan Sleeping Dogs, Claude)
Points 10 à 15 de `comparaisons/analyse_sleeping_dogs_claude_20261201/RAPPORT.md`. Captures avant / après rapprochées
(même version, `-CasaPersoAvant` = rendu d'avant) : `comparaisons/personnage_20261201/` (`avant_*/`, `apres_*/` :
16h soleil, 16h ombre, nuit 21h30 ; planches `planche_1_visage.jpg`, `planche_2_repos.jpg`, `planche_3_marche_course.jpg`,
`planche_4_mur.jpg`). Outils : `tools/personnage/`.
- **Peau** : nouveau maillage `/Game/Casa/Personnage/MoroccoPeau/morocco_peau` (= morocco_tissu, t-shirt en tissu
  Chaos recréé à l'identique) : `lisser_peau.py` (Blender) lisse la géométrie de la peau et des cheveux (Taubin, 6 passes,
  ~2 mm en moyenne) et recalcule des normales lisses -> facettes du visage / du front très réduites. Masques par couleur
  ET position 3D de chaque texel (`masques.py` : maillage rasterisé dans l'UV, repère du visage tourné de 20°) : peau,
  cheveux, yeux, zones brillantes (front, arête du nez, pommettes, menton), cavités. `textures_peau.py` : couleur de peau
  désaturée (x0,66, valeur x0,84 : beige olive), cavités assombries, normal map de mèches (bruit filé le long des mèches
  depuis le sommet du crâne), pores en tuile. Matériau dédié `/Game/Casa/Personnage/Peau/M_Casa_PeauJoueur`
  (+ `MI_Casa_PeauJoueur`, profil `SP_Casa_Peau`) : Subsurface Profile (dosé par le masque peau, 0 sur vêtements / yeux),
  rugosité peau 0,50 et 0,35 sur les zones brillantes, cheveux 0,45 (reflet), yeux 0,08 (reflet du ciel), spéculaire
  par zone ; jean, chaussures et maillot gardent la rugosité / la couleur d'origine ; la section t-shirt garde le matériau
  d'origine. Chaîne : `unreal_peau.py` (commandlet ; `CASA_PEAU_MAILLAGE=0` = seulement textures + matériau).
  Ancien maillage intact : `MoroccoTissu/morocco_tissu` (sauvegarde fichier `tools/personnage/sauvegardes/*.avant_perso`).
- **Cheveux** : pas de cartes de mèches ; reflet spéculaire filé (normal map de mèches + rugosité 0,45) à la place du
  casque mat, géométrie du casque lissée.
- **Idle** (CasaAnimPersonnage.cpp, `AppliquerPosture`) : superposition procédurale après le retarget GASP -> morocco :
  appui sur une jambe qui change toutes les ~13 s (hanches décalées de 4 cm, bassin basculé de 5°, buste en contre-bascule),
  pieds replantés par IK et resserrés (demi-écart 18-21 cm -> 11-13 cm), pied libre en avant / en dehors, bras le long du
  corps (écart 16-25° -> ~6°, coude déplié à ~14°), variations lentes par bras, respiration, lacet du buste et de la tête.
  En marche l'écart des bras est réduit de 45 % (pose en A résiduelle). Réglages sans recompiler : `Donnees/personnage.ini`.
  Pas d'anim idle d'Epic ajoutée (les M_Relaxed/Neutral_Stand_Idle de GASP passeraient par le même retarget).
- **Allure** (CasaPersonnage.cpp, `AllureGasp`) : l'état `CharacterInputState` du personnage GASP est forcé chaque image :
  Z = marche (2 m/s mesurés, avant : trot 5 m/s), Maj = course (5 m/s), Maj maintenu 1,5 s = sprint (7 m/s). Maj+Espace
  (franchir) et Maj+Q/D en voiture inchangés (lus ailleurs). Aide H : « Z/Q/S/D : Marcher (Maj : Courir, maintenu : Sprint) ».
- **Mains au mur** (`MajMainsMur` + `AppliquerMainsMur`) : en courant / poussant vers un mur (< 95 cm), les deux mains se
  posent à hauteur d'épaule (IK deux os, paume à 5 cm) ; arrêté près d'un mur > 0,6 s, la main droite. Vérifié en image
  (planche 4).
- **Caméra au demi-tour** (`CameraPivot`) : retard de position du bras de caméra (lag 18 -> 4 pendant un pivot rapide,
  retour en 0,9 s). Non vérifié en image (effet en mouvement).
- Options : `-CasaPersoAvant` (tout comme avant), `-CasaSansPosture`, `-CasaSansMainsMur`, `-CasaSansCameraPivot`,
  essai `-CasaTestPerso=<dossier>` [`-CasaTestPersoSoleil` | `-CasaTestPersoOmbre`] (cherche un point au soleil / à
  l'ombre, visage face et 3/4, repos x3 + profil, marche, course, mur ; journal `[perso]` et `[posture]`) ;
  `tools/personnage/essai.ps1`, `captures.ps1`, `planche.py`.
- Piétons (CasaFoule) non touchés : ce sont les têtes / corps City Sample (MI_Additional_Head/Body, matériaux de peau
  déjà prévus pour la peau) ; les mannequins de `-CasaAnciensPietons` n'ont pas de peau.
- Sauvegardes `.avant_perso` : CasaAnimPersonnage.cpp/.h, CasaControleur.cpp/.h, CasaProjectionHUD.cpp ; C++ recopié dans
  `tools/unreal/cpp/Source/Casa` (+ nouveau CasaPersonnage.cpp).
- Version portable reconstruite (`construire_windows.ps1 -EditeurCompile`, ~10 min, succès) ; `Casa.exe -CasaTest` : code 0,
  0 erreur critique / fatale, entrée et sortie de voiture jusqu'à « fin » (t=41,2) ; essai perso dans la portable :
  morocco_peau chargé, 15 captures (`comparaisons/personnage_20261201/portable_apres_16h_soleil/`).
- Reste : visage toujours très bas-poly (silhouette anguleuse, texture IA avec ombres peintes), léger reflet bleuté sur
  les paupières (masque des yeux un peu large), nuit trop sombre pour juger le visage (étape nuit du plan), vraies cartes
  de mèches, idles mocap variés, vitesse bridée en zone piétonne.

## 2026-12-01 — Rues et façades : usure, kit de rez-de-chaussée, vitrines, foule (étape P3 du plan Sleeping Dogs, Claude)
Points 16 à 20 de `comparaisons/analyse_sleeping_dogs_claude_20261201/RAPPORT.md`. Zone test : Bourgogne / Zerktouni
(x -1050..120, z 40..1650 du jeu) + départ (x -220..120, z -260..60). Outils : `tools/rues_facades/`. Images :
`comparaisons/rues_facades_20261201/` (`avant/` = version d'avant, `apres2/` et `sansrue2/` = même version avec / sans
`-CasaSansRue`, 16 h ; planches `planche_v2_*.jpg` ; essais éditeur `debug*/`).
- **Façades sur rue calculées hors du jeu** (`facades.py`) : beaucoup de bâtiments n'ont PAS de collision dans Unreal
  (rayons au jeu : 4300 sur 4400 ne touchaient rien) -> coupes horizontales de la vraie géométrie (tuiles, bâtiments
  indépendants, repères, repères Bourgogne) depuis la ligne des trottoirs (`pietons_reseau.bin`, tous les 3,5 m) ->
  `C:\dev\Casa\Donnees\rue_facades.bin` (2094 pans, ~7800 objets ; ~10 min de calcul, 8 Go de mémoire). `ACasaRue`
  (CasaRue.cpp, lancé par CasaModeJeu) pose autour de la caméra (cases de 50 m, 170 m, oubli à 260 m).
- **Usure** : un décalque `M_Casa_Usure` (DBuffer, masqué par la normale reprojetée : murs seulement, ni sol ni toits ;
  le verre translucide et l'émissif ne sont pas salis) par pan : bande de saleté / humidité au pied du mur (0,3-0,8 m,
  bord irrégulier), coulures sous les appuis (étages de 3,1 m) et sous l'acrotère, patine très légère. Dose : `ForceUsure`.
- **Kit de rez-de-chaussée** (`kit_blender.py`, textures `textures_kit.py`, sans marque ni vrai numéro) : appliques,
  climatiseurs, compteurs, boîtiers, 6 affichettes, 4 plaques de numéro, câbles, tuyaux de descente, coffres + glissières
  de rideau métallique, rideau baissé ; en HISM par case. Règles : seulement sur mur plat (coupes de contrôle) ; sur les
  « boîtes texturées » (tuiles, indépendants : vitrines peintes, invisibles à la géométrie) rien sous 3,4 m sauf les
  affichettes, appliques à 3,75 m, clims à 4,1-4,6 m. Ouvertures en retrait (1,2 à 4,4 m) : boîte de boutique (pack
  99.Miles CC BY) ou rideau baissé ; entrées peu profondes : coffre + glissières.
- **Vitrines** : intérieur « en profondeur » (interior mapping, atlas `assets/interiors/shops_atlas.jpg`) ajouté à
  l'émissif des texels sombres SOUS 3,5 m : `M_Casa_Maitre` (interrupteur statique `Vitrine`, allumé sur les 13 façades de
  boutiques v3) et les 10 matériaux `zb_*1` des blocs indépendants. Pas sur les fenêtres d'étage (refus du 2026-11-13).
- **Foule** (CasaPietons.cpp, CasaFoule.cpp) : zones denses (`ZoneDense` dans rue.ini : 45 piétons au lieu de 30, apparition
  14-70 m mais pas sous les yeux à moins de 40 m), 12-22 % de flâneurs arrêtés 6-22 s, sacs (plastique blanc / noir,
  cabas, sac à dos), tête tournée vers le joueur à pied à moins de 3,5 m, pleine qualité (LOD auto) à moins de 25 m.
- **Café Aria** : non touché (un autre agent refait la terrasse ; ses clients sont des formes cuites dans le scan
  `angle_cafe_light.glb`, essais de retrait dans `tools/rues_facades/aria/` abandonnés, modèle intact). Point 5 = règle
  des 25 m sur les piétons.
- Réglages sans recompiler : `Donnees/rue.ini` (copie `tools/rues_facades/rue.ini`) ; options `-CasaSansRue` (tout comme
  avant), `-CasaSansUsure`, `-CasaSansKitRue`, `-CasaSansOuvertures`, `-CasaSansVitrines`, `-CasaSansFouleRue`.
  Le tour de captures écrit maintenant le temps d'image moyen par point (`[tour] ... ms moy`).
- Sauvegardes `.avant_rue` (C++, DefaultGame.ini, M_Casa_Maitre et ses 13 instances, zb_*1) ; `restaurer.py`.
- **Vérifié en image** (`planche_finale_*.jpg` = version d'avant / après ; `planche_meme_version_*.jpg` = même version sans /
  avec) : bande de saleté et coulures visibles mais légères, compteur + affichette « SOLDES » sur mur plein, appliques
  allumées, vitrines Zerktouni meublées, piéton à sac, tête tournée. Défauts vus : les fenêtres à grilles du soubassement
  de bourgogne_1 et l'arcade sombre du café de zerktouni_1 reçoivent aussi des intérieurs de boutique (texels sombres
  < 3,5 m) ; tuyaux de descente encore posés sur des boîtes texturées (dernier recalcul tué faute de mémoire).
- **Coût** (même version, même tour 16 h, sans / avec, ms par image) : Bourgogne / Zerktouni 12,3-13,3 -> 15,9-16,6
  (≈ 77 -> 62 i/s) ; départ / Aria 17,4-19,1 -> 21,0-23,2. Surtout la foule (45 piétons au lieu de 30, LOD0 < 25 m) :
  baisser `ZoneDense` dans rue.ini sans recompiler. Toute la ville : non fait (calcul ~10 min / 2 km² et 8 Go ; il
  faudra découper par tuiles).
- Version portable reconstruite (par la chaîne terrasse Aria, avec ces changements, succès). `Casa.exe -CasaTest` :
  0 erreur critique mais **sortie de voiture non atteinte** (le personnage reste bloqué à x = -34 m avant la portière) ;
  même résultat avec `-CasaSansRue` et dans le CasaTest de l'agent terrasse, alors que la version de 10 h 48 (avec la
  première version de cette étape) passait : cause non trouvée (aucun asset ni acteur du niveau modifié entre les deux
  hors de cette étape ; terre-plein devenu blanc au même moment dans les captures « aria »). À examiner.

## 2026-12-01 — Terrasse du café Aria : vrais meubles et vrais clients aux mêmes places (Claude)
Demande de l'utilisateur : « change la terrasse du café Aria, juste la terrasse » (chaises, tables, personnes floues fondues
dans le modèle). Outils : `tools/terrasse_aria/`. Captures : `comparaisons/terrasse_aria_20261201/`.
- **Relevé** (`exporter_npz.py`, `raster.py`, `couches.py`, `plan.py`, `plan_final.py` -> `plan.json`, copie dans
  `releve/`) : le café (`assets/godot/angle_cafe_light.glb`, maillage de 1 m agrandi x33,7) est fait d'îlots séparés. Couches
  vues de dessus par hauteur (plateaux 1,08-1,30 m, dossiers 1,28-1,6 m, têtes 1,75-2,45 m) + îlots : 22 tables (rondes,
  grandes, petites, rectangulaires, avec orientation), 60 chaises (couleur relevée sur l'albédo du dossier : noir, rotin,
  blanc, bleu, rouge, jaune), 38 clients (tête -> chaise, face à leur table), 4 parasols ouverts + 2 fermés. Pas de plantes
  ni de déco dans le modèle. Les objets du modèle sont ~1,6x trop grands (assise 0,72 m, plateau 1,2 m) : les nouveaux sont
  à l'échelle réelle aux mêmes centres ; les chaises gardent leur angle autour de leur table et sont ramenées au bord de la
  vraie table. Contrôle : `releve/plan_controle.png`, `planche_3_blender_positions.jpg`.
- **Café sans terrasse floue** (`retirer_terrasse.py`, sauvegarde `angle_cafe_light.glb.avant_terrasse`) : seuls les indices
  du maillage changent (-65 000 triangles, 10 178 îlots) ; façade, enseigne, auvent, poteaux, comptoirs, bornes bleu-blanc
  gardés. Les 272 trous du sol sous les pieds sont refermés (2e primitive, UV du sol voisin). Réimport par la chaîne des
  repères (`mur_foret/import_unreal.py`) ; sauvegarde des anciens .uasset : `tools/terrasse_aria/sauvegardes/`.
- **Mobilier** (`modeles.py`, Blender -> `assets/terrasse_aria/*.glb`, importés en Nanite dans `/Game/Casa/TerrasseAria`
  par `unreal_import.py`) : chaise bistrot à cadre tube et assise/dossier en rotin tressé (6 couleurs), tables marbre cerclé
  d'alu sur pied fonte (ronde Ø70, rectangulaire 120x70), parasols (ouvert Ø2,7 m festonné crème/brun, fermé), services de
  table (théière, verres à thé, tasses et soucoupes, porte-menu, serviettes, cendrier, plateau). Collisions : boîte simple
  pour chaises et tables (on passe entre les tables), maillage exact pour les parasols, aucune pour la déco.
- **Pose en jeu** : `ACasaTerrasse` (CasaTerrasse.cpp, lancé dans CasaModeJeu::StartPlay) lit `Donnees/terrasse_aria.json`
  (`donnees_unreal.py` : positions Unreal, hauteur du sol du café sous chaque objet) : 16 composants d'instances
  (117 objets) + 38 clients City Sample (pièces FCasaFoule, LOD de la foule) assis avec Bench_Loop, phase et vitesse
  variées, capsule qui bloque le joueur, cachés et sans animation au-delà de 150 m. Options `-CasaSansTerrasse`,
  `-CasaTerrasseSansClients`. DefaultGame.ini : `/Game/Casa/TerrasseAria` et `/Game/Crowd/Character/Anims/Interacts` cuits
  (sauvegarde `.avant_terrasse`, comme CasaModeJeu.cpp).
- Vérifié en jeu, 16 h, mêmes points de vue avant/après (tour `tools/terrasse_aria/tour.csv`) : `planche_1_pres_16h.jpg`,
  `planche_2_loin_16h.jpg`.
- **Correction v2 (même jour, après-midi)** : effet vitrine **retiré de `M_Casa_Maitre`** et des 13 instances de tuiles
  (originaux remis depuis `.avant_rue`), gardé seulement sur les 10 `zb_*1` des façades indépendantes et limité à la rangée
  des devantures de leur atlas (v 0,235-0,405) : plus rien sur sol, gazon, tuiles de voirie, soubassements à grilles ni
  arcades. Recalcul des façades : tuyaux de descente 563 -> 228 (plus sur les boîtes texturées). Chaîne :
  `tools/rues_facades/chaine_v2.ps1`. Coût (même version sans / avec) : Bourgogne / Zerktouni 11,7-12,4 -> 14,2-15,4 ms,
  départ / Aria 17,2-18,9 -> 20,8-22,1 ms.
- **CasaTest toujours en échec, cause hors de cette étape** : même résultat avec le maître d'origine remis, avec
  `-CasaSansRue` et dans l'éditeur non cuit (le personnage démarre à y = 0,5 m au lieu de 1,1 m : plus de sol sous le
  départ, il tombe sur le plancher de sécurité et bute sur la bordure à x = -34 m ; le « terre-plein blanc » est le trou vu
  au travers). Le dossier `Content\__ExternalActors__\Maps\Casa\5\2X` a été **vidé à 10 h 53**, pendant la session
  éditeur ouverte par l'utilisateur (10 h 42) : un acteur du niveau (sol / terre-plein du départ) y a été supprimé ; pas
  dans la corbeille ni dans les sauvegardes D:\Casa-backups. À confirmer avec l'utilisateur avant de le reposer.
- Correctifs après les premiers essais : dossiers ajoutés à la cuisson (mobilier absent en version portable) ; drapeau
  « used with instanced static meshes » sur les matériaux du mobilier (`materiaux_usage.py`, sinon gris / damier en jeu) ;
  LOD de la foule gardé pour les clients (en LOD0 les têtes MetaHuman avaient de grandes « oreilles ») ; cadres de chaises
  laqués mats. Version portable reconstruite (succès, 17h16).
- `Casa.exe -CasaTest` (valider_casa.ps1) : entrée faite, sortie non faite — échec qui existe déjà dans la version de
  l'étape rues/façades de 12h01, avant tout changement de la terrasse (`comparaisons/rues_facades_20261201/casatest2`,
  terrasse floue encore visible) : le joueur part à 0,5 m au lieu de 1,1 m et bute sur la bordure du terre-plein (devenu
  blanc) à x = -34 m. Piste : matériaux M_Casa_Maitre + tuiles modifiés à 11h12 (vitrines, sauvegardes .avant_rue). La
  terrasse est à plus de 10 m du trajet. Non corrigé ici (autre étape).
- Reste : le poteau brun penché de l'auvent (partie de l'auvent dans le modèle) est gardé ; les bouchons du sol restent un
  peu visibles de près ; pas de plantes (aucune dans le modèle).
- **Terre-plein reposé (soir, accord de l'utilisateur)** : l'acteur supprimé à 10 h 53 était `SM_sys_median_corps`, le corps
  des terre-pleins de **toute la ville** (repère traité `reperes_traites/sys_median_corps.glb` du manifeste
  `export_unreal_systemes`, seul maillage de `/Game/Casa/ReperesTraites` sans acteur ; l'utilisateur pensait supprimer
  un petit bout de trottoir). Reposé par `tools/rues_facades/reposer_terre_plein.py` (éditeur) avec la chaîne habituelle :
  `import_ville.poser` + `transform_unreal(origine)` via `regles.poser_avec_editions` (editions.json respecté, étiquettes
  `casa` / `casa_id:reperes_traites/sys_median_corps.glb@12.7,0.0,703.7`), maillage existant gardé (version arrondie,
  gazon). Vérifié : départ à y = 1,1 m, terre-plein revenu dans les captures (`apres6/`), version portable reconstruite,
  **`Casa.exe -CasaTest` : code 0, 0 erreur critique, entrée et sortie de voiture faites** (`casatest6/`).
  Coût final de l'étape (même version sans / avec) : Bourgogne / Zerktouni 12,0-12,8 -> 14,6-15,3 ms ; départ / Aria
  17,9-19,2 -> 20,9-23,7 ms. Planches : `planche_finale_v3_*.jpg`.

## 2026-12-01 — La nuit : lune, brume chaude, flaques de lumière, halos, fenêtres allumées, joueur lisible, caniveau mouillé (étape P1 du plan Sleeping Dogs, Claude)
Points 5 à 9 de `comparaisons/analyse_sleeping_dogs_claude_20261201/RAPPORT.md`. Outils : `tools/nuit/`. Images :
`comparaisons/nuit_20261201/` (`avant/` = version portable d'avant, `apres/` = nouvelle, `meme_version_avant/` = nouvelle
avec `-CasaNuitAvant`, `joueur_avant|apres/`, `essais/` = réglages dans l'éditeur ; planches `planche_1..5_*.jpg`, `fps.txt`).
- **Lune, ciel, brume** (CasaLumiere.cpp, nuit du mode Nouvelle lumière seulement) : lune 0,45 -> 0,15, moins bleue
  (0,8/0,86/1), source 2° (ombres douces) ; SkyLight 0,28 -> 0,8 teintée violet léger, hémisphère bas chaud ; brume de
  hauteur chaude (0,10/0,07/0,05, avant bleue), densité 0,003, diffusion volumétrique 0,75 (halos) ; exposition de nuit
  propre (EV -2 à 1,5, avant les bornes de midi). Fini le clair de lune bleu uniforme.
- **Flaques de lumière** : nouvel acteur `ACasaNuit` (CasaNuit.cpp/.h, lancé par CasaModeJeu). `ACasaInstances::TetesLampadaires`
  donne les têtes (105 163 dans la ville) ; les 24 plus proches de la caméra (< 120 m) reçoivent un projecteur sodium sans
  ombre (650 cd, portée 18 m, cône 75°, recyclés toutes les 0,2 s, fondu en bout de liste), les 6 plus proches diffusent
  dans le brouillard volumétrique. Pas de décalques.
- **Halos** : `M_Casa_HaloLampe` (additif, non éclairé) sur `SM_Casa_HaloSphere`, une instance par tête < 450 m.
- **Fenêtres allumées** : post-process `M_Casa_FenetresNuit` (avant le DOF, volume à part). Il allume les texels sombres et
  peu saturés des murs verticaux à plus de 5,5 m du sol du joueur, par cellules du monde de 3,2 x 3,1 m (40 % allumées,
  rectangle de fenêtre dans la cellule), teintes tungstène, blanc chaud, néon froid ou télévision. Pas de pièces en
  parallaxe. Marche sur tous les bâtiments (tuiles, scans, zb_*, générés). Vitrines : `VitrineLumNuit` 2,5 -> 0,7 dans
  rue.ini (trop blanches une fois réparées).
- **Correction** : les 10 matériaux `zb_*1` (vitrines de l'étape rues v2) **ne compilaient pas** (deux variables `v` dans
  le HLSL : « Default Material will be used in game »). Corrigé (`unreal_nuit.py` étape vitrines + `tools/rues_facades/unreal_rue.py`),
  sauvegardes `.avant_nuit`.
- **Joueur** : lumière de contour (froide, derrière / au-dessus vu de la caméra) et d'appoint (chaude, côté caméra) sur le
  canal d'éclairage 1, que le joueur est seul à avoir. Rien en voiture. Piétons non traités.
- **Caniveau** : `M_Casa_Caniveau` (copie de M_Casa_Maitre) ; `M_MR_Caniveau` (bande de caniveau le long des bordures) y
  est rattaché. Plaques humides la nuit (rugosité 0,85 -> 0,40), mouillé sous la pluie (0,07, plus sombre).
  `MPC_Casa_Nuit.Actif` à 0 = identique au maître.
- Options : `-CasaNuitAvant` (toute la nuit d'avant), `-CasaNuitSansLumieres`, `-CasaNuitSansHalos`, `-CasaNuitSansFenetres`,
  `-CasaNuitSansJoueur`, `-CasaPluie` (pluie dès le départ, pour les captures). Réglages sans recompiler :
  `Donnees/nuit.ini` (copie `tools/nuit/nuit.ini`). Sauvegardes `.avant_nuit` (C++, M_MR_Caniveau, zb_*1) ; `tools/nuit/restaurer.ps1`.
- **Vérifié** : midi et 16 h sont identiques (écart moyen 0,5-0,8/255 par pixel, le grain). 19 h, 21 h 30, 23 h et nuit +
  pluie sont dans les planches. Les trois heures de nuit donnent la même image : la nuit ne varie pas avec l'heure, déjà le
  cas avant.
- **Coût** (ms par image, même tour, 1080p) : tour bugs 21 h 30 : 12,08 avant -> 12,01 après (11,59 même version avec
  `-CasaNuitAvant`) ; tour rues 21 h 30 : 18,99 -> 18,36 (18,54). Pluie : +0,15 à +0,36 ms. Le coût est d'environ
  0,4 ms au plus, dans le bruit de mesure.
- Version portable reconstruite (10 min 53, succès). `Casa.exe -CasaTest` : code 0, 0 erreur critique, entrée et sortie de
  voiture faites (`comparaisons/nuit_20261201/casatest/`).
- Reste : bandes blanches sous l'auvent du café Aria (scan sombre à ~5,5 m pris pour des fenêtres) ; taches claires sur
  quelques façades scannées très sombres ; ruelles sans lampadaire encore très sombres ; caniveau peu visible ; pas de
  variation entre 19 h et 23 h ; piétons sans lumière d'appoint ; nuit seulement en mode Nouvelle lumière (U).
- **Correction v2 (soir, validée par l'utilisateur)** : les bandes blanches sous l'auvent du café Aria et les taches claires
  sur les façades scannées très sombres avaient la même cause. Le post-process prenait tout grand pan sombre pour une
  fenêtre. `M_Casa_FenetresNuit` exige maintenant un motif de fenêtre : 4 lectures de la couleur de base à ~1,2 m (gauche,
  droite, haut, bas, écart à l'écran selon la profondeur), dont au moins 3 doivent être 2,5 fois plus claires que le texel.
  Un pan sombre continu n'a pas de bord clair sur les côtés et reste éteint. Pas d'exclusion par acteur.
  **Vérifié à 21 h 30** (`planche_6_fenetres_v2_2130.jpg`, `apres` / `apres2`) :
  - Aria (rue et terrasse) : plus de bandes.
  - Immeuble scanné sombre du « lampadaire proche » : il ne reste que de petits points.
  - Bourgogne et Zerktouni : fenêtres toujours allumées, un peu moins nombreuses.
  Jour inchangé (écart moyen ≤ 0,81/255 à midi et à 16 h). Coût : bugs 12,01 -> 12,04 ms, rues 18,36 -> 18,69 ms. Version
  portable reconstruite ; `Casa.exe -CasaTest` : code 0, entrée et sortie faites (`casatest2/`). Chaîne : `tools/nuit/chaine_v2.ps1`.

## 2026-12-02 — Café Aria : vraie bâche à la place de l'auvent du scan (Claude)
Demande de l'utilisateur : « change les bâches du café Aria avec une vraie bâche ». Outils : `tools/bache_aria/`. Captures :
`comparaisons/bache_aria_20261202/` (avant / après, 16h et 21h30, mêmes points de vue que la terrasse ; planches
`planche_1600_*.jpg`, `planche_2130_*.jpg`).
- **Relevé** (`bache.json`) : bande de toile de 2,1 m en pente entre la ligne de façade (h 6,0 m, sous le bandeau noir et
  l'enseigne) et le bord avant (h 5,36 m), 5 pans (joues latérales de 9,2 m, avants de 9,5 m, centre de 8,6 m). Stores
  baissés où le scan en avait : joues jusqu'à 3,5 m, centre 3,52 m, moitié des pans avant jusqu'à 2,75 m. Lambrequin
  jusqu'à 4,6 m, 4 poteaux (Ø 12 cm, crème), manivelle (le « poteau brun » penché). Couleur relevée sur le scan : gris
  ardoise (sRGB 100, 104, 110). Pas de texte sur la toile (l'enseigne « Aria » est sur la façade, gardée).
- **Café** (`retirer_bache.py`, sauvegarde `angle_cafe_light.glb.avant_bache`) : 691 îlots retirés (-15 400 triangles).
  Le plafond sous l'étage n'est coupé que sous la bande ; façade, enseignes, terrasse et bornes intactes.
- **Bâche** (`modele_bache.py`, Blender -> `assets/bache_aria/bache_aria.glb`, 8 700 triangles) : coffre alu le long de la
  façade, toile tendue avec flèche entre les bras et ondulation, coutures tous les 1,2 m (texture + relief), bras
  articulés, barre de charge, lambrequin festonné (festons de 50 cm), stores avec barre de lestage et câbles, poteaux avec
  platine et chapeau, manivelle et boîtier. Toile mate (rugosité 0,9), deux faces, sans texels sombres. Posée par
  ACasaTerrasse (une instance, groupe SM_bache_aria de `Donnees/terrasse_aria.json`). Collision exacte : on passe sous la
  toile, poteaux et stores bloquent.
- Vérifié : 16h (ombre portée sur la terrasse), 21h30 (rien ne s'allume sur la toile). Version portable reconstruite
  (succès) ; `valider_casa.ps1 -Scenario entree` : entrée et sortie faites, 0 erreur critique
  (`comparaisons/bache_aria_20261202/casatest/resultat.json`).

## 2026-12-02 — Maillot : bords finis proprement (bas, manches, col), ourlet, liserés (Claude)
- L'utilisateur : « affine le maillot, il n'est pas bien fini au bord ». Constat (gros plans Blender + en jeu,
  `comparaisons/maillot_bords_20261202/`) : la coque du t-shirt (separer_tshirt.py) était découpée face par face à la
  couleur de la texture -> bas et bouts de manches en dents de scie (jusqu'à 1,1 cm d'écart entre sommets voisins), éclats
  rouges sur le jean, filet rouge sur le cou, fentes sous les bras (traînées couleur peau de la texture), bord d'épaisseur
  nulle, liseré vert des manches déchiqueté.
- `tools/tissu/refaire_tshirt.py` (Blender) refait la coque depuis le corps de `morocco_peau.glb` (mêmes UV et poids) :
  zone par les os (bassin / colonne / torse / épaules ; bras jusqu'au bout de manche peint) -> plus de fente ; bas et
  bouts de manches coupés par des plans (bas net à 0,974 m) ; encolure gardée à la couleur près du cou puis bord lissé
  (méandres 114 -> 61 cm) ; UV par face (faces peau / jean des côtés et du bas -> rouge voisin ; écusson, numéro intacts) ;
  liseré des manches : 3,2 cm d'un vert uni pris au milieu d'une zone verte de la texture (un texel isolé virait au brun
  en jeu à cause des mips) ; coque à 0,8 cm (bas +2,2 cm, manches +0,4 cm), bande du bas / des manches / du col lissée,
  couture (sillon 1,5 mm à 1,6 cm du bord) ; ourlet : bord roulé + bande retournée vers l'intérieur (1,6 cm, 0,55 cm sous
  la coque) avec mêmes UV / poids -> vraie épaisseur, corps invisible sous le bord. Rapport `tools/tissu/refaire_tshirt_rapport.json`.
  `tools/tissu/finir_bords.py` = premier essai (lissage de l'ancienne coque), abandonné (ouvrait les fentes des côtés).
- Chaîne : `morocco_peau.glb` remplacé (ancien : `morocco_peau.glb.avant_bords`), `tools/personnage/unreal_peau.py`
  (réimport MoroccoPeau/morocco_peau + matériaux peau) ; tissu Chaos recréé (3 215 points) ; manches presque fixes
  (`unreal_tissu.py` : 0,5 cm au lieu de 2,5 : libres, leur bord sortait dentelé en jeu), bas libre 4 cm ;
  `tools/tissu/tissu_seul.py` refait seulement le tissu sans réimport.
- Essai : `-CasaTestPerso=<dossier> -CasaTestMaillot` (CasaPersonnage.cpp, sauvegarde `.avant_bords`) ajoute des gros plans
  face / dos / profil / bas / manche / bas du dos, marche et course plus près, bras levés (mains au mur) de côté et de dos ;
  `tools/tissu/essai_maillot.ps1`, chaînes `chaine_bords*.ps1`. Planches avant / après `planche_1..4_*.jpg` et
  `blender_*.jpg`.
- Vérifié en jeu (`apres3/` contre `avant/`, mêmes caméras, 16 h au soleil) : bas net devant et dans le dos, plus de dents
  ni d'éclats sur le jean, liseré vert des manches uni au bord droit, pas de fente sous les bras, bras levés et
  course sans traversée. Version portable reconstruite après le dernier tissu (02:02, code 0) ; `Casa.exe -CasaTest` :
  code 0, 0 erreur fatale / critique, entrée -> au volant -> sortie -> descendu -> fin ; essai maillot dans la portable :
  morocco_peau + tissu chargés (`portable_apres3/`).
- Reste : petite encoche rouge en haut du liseré d'une manche (bord du liseré peint), trait sombre peint près du col
  (texture d'origine), intérieur de la manche sombre vu d'en dessous.

## 2026-12-02 — Nuit : lag supprimé, obscurité corrigée, dégradé 19 h -> 23 h 30 (Claude)
Demande : « le jeu lague un peu pendant la nuit et fixe le problème d'obscurité ». Mesures :
`comparaisons/nuit_lag_20261202/` (`avant/`, `apres/`). Images : `comparaisons/nuit_20261201/lag_apres/`, planches
`planche_7_obscurite_heures.jpg`, `planche_8_ruelles_2130.jpg`, `planche_9_joueur_lag.jpg`.
- **Mesure fine** : nouvel acteur `ACasaMesure` (CasaMesure.cpp/.h). `-CasaMesure=<fichier>` relève chaque image : durée,
  thread de jeu, thread de rendu, GPU. Bilan : moyenne, médiane, p95, p99, p99,9, max, images > 25 / 33 / 50 ms, les
  15 pires, et un .csv image par image. Trajet à pied : `-CasaMesureMarche=<parcours>` (le joueur suit les points).
  Trajet en voiture : `-CasaConduite`. Script `tools/nuit/mesures.ps1` (2 min à pied + 2 min en voiture, 16 h et
  21 h 30, version portable). Le jeu est limité par le thread de jeu (~21 ms) et non par le GPU (~12 ms).
- **Causes du lag de nuit** (thread de jeu, surtout en voiture) :
  - les halos étaient reconstruits en entier (ClearInstances + AddInstances de milliers de sphères) tous les 25 m ;
  - les 24 projecteurs étaient déplacés et réglés toutes les 0,2 s (mises à jour du rendu même sans changement) ;
  - intensités du joueur et paramètres des fenêtres renvoyés à chaque image.
  **Corrigé** (CasaNuit.cpp) :
  - halos par cases de 200 m construites une fois (au plus 2 par passage), la taille selon la distance passe dans le
    matériau (WPO de M_Casa_HaloLampe) ;
  - affectation stable des projecteurs (chacun garde sa tête), intensités par paliers de 5 %, réglages envoyés
    seulement s'ils changent ;
  - 3 projecteurs volumétriques au lieu de 6.
- **Mesures** (ms par image, avant -> après) :
  | trajet | moyenne | p99 | p99,9 | images > 25 ms |
  |---|---|---|---|---|
  | à pied 21 h 30 | 22,3 -> 21,1 | 33,1 -> 28,3 | 53,4 -> 34,2 | 604 -> 249 |
  | en voiture 21 h 30 | 22,8 -> 19,3 | 36,4 -> 30,2 | 53,3 -> 42,2 | 1365 -> 565 |
  | jour 16 h, à pied | 21,9 -> 21,7 | | | |
  | jour 16 h, en voiture | 20,3 -> 19,6 | | | |
  La nuit est maintenant aussi fluide que le jour. Les pics de ~350 ms en voiture existent aussi de jour : ce sont les
  replacements de la voiture par l'essai de conduite, pas la nuit.
- **Obscurité** (CasaLumiere.cpp + Donnees/nuit.ini) : plancher relevé. Lune 0,15 -> 0,22, ciel 0,8 -> 1,4, rebond chaud
  du sol (hémisphère bas 0,07/0,055/0,04), exposition de nuit EV -3 à 1. Les ruelles de Bourgogne / Zerktouni sans
  lampadaire montrent maintenant sol et façades, en bleu froid face aux flaques sodium. Projecteurs 650 -> 500 cd.
- **Dégradé** : `ACasaLumiere::ProgresNuit` va de 0 à 18 h 36 à 1 à 23 h 30 (le matin, l'inverse entre 4 h 30 et 6 h).
  Toute clé « <clé>19 » de nuit.ini donne la valeur de 19 h : crépuscule bleu (lune 0,9 bleue, ciel 2,5 bleu, brume bleue,
  EV -2). 19 h, 21 h 30 et 23 h sont désormais différents (planche 7).
- Jour inchangé. Les seuls écarts à midi et 16 h viennent de l'auvent du café Aria, remodelé par un autre travail ;
  la lumière est identique.
- Version portable reconstruite. `Casa.exe -CasaTest` : code 0, 0 erreur critique, entrée et sortie de voiture faites
  (`nuit_lag_20261202/casatest`). Sauvegardes `.avant_lag` (CasaNuit.*, CasaLumiere.*, CasaModeJeu.cpp, Casa.Build.cs,
  `tools/nuit/nuit.ini.avant_lag`). Chaînes : `tools/nuit/chaine_lag1.ps1` / `chaine_lag2.ps1`. La seconde attend la fin
  des chaînes `tools\tissu` de l'autre agent et 60 s sans Unreal / UAT : une 1re tentative avait échoué, « AutomationTool
  already running ».

## 2026-12-02 (soir) — Maillot : liserés du col et des manches propres, doublure des manches (Claude)
- Demande : corriger l'encoche rouge en haut du liseré vert d'une manche et le trait sombre près du col.
- **Col** : le « trait sombre peint » était en fait le bord de la coque : les faces du liseré du col ont le poids du COU
  (et une partie a une couleur « ni rouge ni verte ») -> elles étaient exclues, la coque s'arrêtait 2-3 cm sous le col et
  le corps (liseré peint + son bord) dépassait au-dessus, avec la lèvre d'ourlet sombre. `refaire_tshirt.py` garde
  maintenant les faces du cou non couleur peau (jusqu'à 8 cm au-dessus de l'os du cou) et n'exclut près du cou que la
  peau ; encolure lissée par Taubin (sans rétrécir : le Laplacien tirait le bord sous le liseré) ; 1,5 cm du haut du col
  (et la peau proche) d'un vert uni = celui des manches -> col rond net et continu.
- **Manches** : l'encoche venait de faces du torse sous l'aisselle (poids du torse) dans la bande du liseré : faces
  proches de l'axe du bras (8,5 cm) rattachées à la manche avant la coupe du liseré.
- **Texture propre au t-shirt** : `tools/tissu/retoucher_texture.py` (OpenCV, inpainting des pixels verts au-dessus du
  liseré des manches / sombres près du col, zones écrites par refaire_tshirt.py) -> `T_Tshirt_Couleur.png` ;
  `tools/tissu/unreal_tshirt_texture.py` l'importe et pose `MoroccoPeau/MI_Casa_Tshirt` (copie du matériau de morocco,
  BaseColorTexture remplacée) sur la section tshirt. À relancer après chaque `unreal_peau.py` (qui remet le matériau d'origine).
- **Intérieur des manches** : doublure (copie retournée des 6 derniers cm, 2,5 mm à l'intérieur, sommets partagés) ->
  vu d'en dessous on voit du tissu éclairé, plus l'envers sombre.
- Chaîne `tools/tissu/chaine_col*.ps1` (glb -> unreal_peau -> texture t-shirt -> essai -> portable -> Casa.exe -CasaTest).
  Captures `comparaisons/maillot_bords_20261202/planche_5_manche.jpg`, `planche_5_col.jpg` (avant = passe 3).
- Vérifié en jeu (`apres7/` contre `apres3/`, `planche_5_col.jpg`, `planche_5_manche.jpg`) : col vert continu sans trait
  sombre (face et 3/4), liseré de la manche gauche sans encoche (côté et bras levés). Version portable reconstruite
  (22:06, code 0) ; `Casa.exe -CasaTest` : code 0, 0 erreur fatale / critique, entrée -> au volant -> sortie -> descendu -> fin.
- Reste : sur la manche droite, vue de côté par en dessous, une petite plage rouge en haut du liseré (faces du dessous
  de la manche gardées rouges pour ne pas faire déborder le vert sur le flanc) et une petite languette verte sous
  l'aisselle droite (vue Blender) ; le col est maintenant rond (le V peint est couvert par le liseré uni).

## 2026-12-02 (nuit) — Quartier populaire (zone #24) affiné : portes, bandes, paraboles, netteté, linge (Claude)
- Demande (captures 28 à 40) : demi-magasins / demi-portes, portes et rideaux 3D trop neufs qui ne collent pas à la
  vieille texture, bande bizarre sous les portes, bande verticale dupliquée avec une parabole floue, taches floues de
  paraboles, textures floues (roses), et l'exemple à suivre = P20 façades de rue (enduits nets, rideaux, paraboles, linge).
- Repérage : 28 = P03 v7_atlas, 29 = P01 v7_6e85, 30 / 31 = P02 v7_14f6 (rambarde du toit / porte coupée en deux),
  32 = P05 v7_bbc, 33 = P04 v7_974a, 34..39 = P07 rose_00, P10 rose_03, P12 rose_05, P13 rose_06, P14 rose_07, P15 rose_08.
- Causes : les façades v7 ont été prolongées par MIROIR à droite (couture floue, demi-ouvertures), la bande sous les
  portes (au-dessus du socle, z 0,45 -> bas des portes) montrait le bas des portes de la photo écrasé ; les roses
  partagent une bande 5136 x 880 (~55 px/m) dont les rez-de-chaussée sont des taches de retouche ; les « paraboles »
  des roses étaient des demi-sphères de 52 triangles.
- Outils `tools/zone24_affine/` :
  - `analyser.py` (Blender) -> `assets/zone24/affinage/analyse.json` : correspondance (x, z) -> UV de chaque façade,
    composantes des menuiseries ; `ouvertures.py` : ouvertures 3D regroupées et dessinées sur les textures.
  - `facades.py` : retouches en pixels (clones de mur sur la même rangée, enduit propre), bande sous les portes refaite
    en socle, x2 (v7) / découpe par module x3 (roses) + accentuation + grain d'enduit (Real-ESRGAN impossible : torch
    installé à moitié sur ce PC, DLL nvrtc manquante) ; atlas « kit » 2048 x 1024 par module = rideaux / portes / vitrine
    découpés dans la photo nette de P20, vieillis (teinte de la façade, poussière, bas sali, coulures de rouille) +
    une case de matière salie par matériau de menuiserie (+ 3 vitres à rideau intérieur) ; `accessoires.png`
    (8 vêtements, 4 grilles de fer forgé, alpha). Sortie `assets/zone24/affinage/<base>/` + `config.json`.
  - `affiner.py` (Blender) : images remplacées (mêmes noms), UV des roses recalées sur leur découpe, menuiseries sur
    le kit (matériaux gardés, facteur blanc ; portes / rideaux / vitrines du rez-de-chaussée = photos), demi-sphères
    remplacées par de vraies paraboles (mêmes nœuds), toit : 2 à 3 paraboles (~140 tri.), antenne râteau,
    chauffe-eau solaire, fil à linge (placement sur grille libre), façade : linge sous ≤ 3 fenêtres, grilles sur les
    fenêtres basses (plans alpha), P02 : vraie porte d'entrée 3D + parabole de façade 3D. Nouveaux nœuds suffixés `_aff`.
  - `verifier.py` : noms de nœuds / matériaux d'origine présents, boîte des nœuds d'origine identique : 71 / 71 OK.
  - `rendre.py`, `planches.py`, `page.py`.
- 71 glb remplacés dans `assets/zone24/modules/` (sauvegardes `.avant_affinage`) : v7_* (30), rose_* (30),
  appartement_urbain, facade_mixte, base_* (9, équipements du toit seulement). +400 à +600 triangles par module ;
  glb v7 ~1,4 -> 2,5 Mo (façade 2x, atlas kit). maison, bloc_rue (pas de toit trouvé) et facades_rue (l'exemple) inchangés.
- Planches avant / après : `comparaisons/quartier_populaire_affine_20261202/planche_Pxx_<cle>.jpg` (façade,
  trois-quarts, rez-de-chaussée, toit). Page illustrée prête dans `.../page/` (bascule Avant / Après, images et 3D) ;
  le lien https://claude.ai/artifact/8y5a7QzUkzpqc9ML8hhkhD est dans une autre organisation que la session : à
  republier après /login sur ce compte.
- PAS encore dans le jeu (consigne : validation de l'utilisateur d'abord) : à faire ensuite = réimport catalogue
  P01..P23, poses zone 24, bâtiments indépendants (chaîne import_unreal / independants, editions.json), captures,
  version portable, CasaTest.

## 2026-12-03 — Quartier populaire (zone #24) : 2e passe d'affinage (Claude)
- L'utilisateur, sur la page (nouveau lien https://claude.ai/artifact/3ovTxPKKoEfFbYD2jCix1b) : « c pas aussi parfait
  que ça fait une refinement ». Défauts relevés : roses encore molles et taches au rez-de-chaussée (P10), demi-sphères
  blanches sur l'acrotère, linge flottant avec fausse ombre, rideaux métalliques flous / moirés, même vitrine de
  pharmacie partout, toits roses en aplat, poignée flottante P02, pan clair P03, socle uniforme, vitres v7 uniformes.
- Real-ESRGAN : la version autonome officielle (realesrgan-ncnn-vulkan 20220424, GitHub xinntao) est téléchargée dans
  `tools/vendor/realesrgan_ncnn_dl/re.zip`, mais l'exécution d'un exe téléchargé a été refusée par le mode
  automatique de Claude Code (à autoriser par l'utilisateur). À la place : `tools/zone24_affine/nettete_murs.py`
  (roses) = à x3, murs (couleurs dominantes k-means, zones calmes) et bandeaux clairs refaits en enduit net à bords
  francs (couleur de zone x ombrage basse fréquence de la photo x grain), menuiseries et câbles = photo Lanczos accentuée.
  Rez-de-chaussée de P10 refait en enduit ; haut de l'acrotère des roses repeint (paraboles de la photo effacées).
- Kit v2 (`facades.py`, atlas 2048 x 1024 par module) : rideaux métalliques procéduraux nets (caisson, coulisses,
  22 lames régulières, lame finale avec serrure et poignées), 8 vitres de fenêtres (reflet, rideaux, voilage, volets
  roulants mi-baissés), 4 vitrines sombres et variées tirées de `assets/interiors/shops` (téléphonie d, café e,
  vêtements c, boutique j à rideau à moitié fermé) avec reflets et montants alu, cases de matières 64 px ; socle sous les
  portes = carrelage de pierre sali avec marche ; dalle de toit raccordable `affinage/dalle_toit.jpg`.
- `affiner.py` : vitrines / vitres choisies par module (hachage stable), marches 3D devant les portes (`marches_aff`),
  linge sur étendoir de fenêtre (2 potences + 4 fils, vêtements pliés sur les fils en 2 pans ondulés, moins saturés),
  demi-sphères et mâts des roses vidés (nœuds gardés ; matériaux parabole / metal repris par les nouvelles paraboles),
  toits : dalle (chape_terrasse v7 texturée, faces du toit des roses), acrotère avec rebord sur les roses
  (`acrotere_aff`, côtés et arrière), cuves et bacs, parabole de secours sur les petits toits ; P02 : ferrure photo
  effacée (clone) ; P03 : boutique entière (rideau 3D) à la place du demi-magasin.
- Les entrées sont maintenant les originaux (`assets/zone24/affinage/sources/` = copies des `.avant_affinage`).
  71 glb réinstallés dans `assets/zone24/modules/` (sauvegardes `.avant_affinage` gardées + `.avant_affinage2` = passe 1).
  `verifier.py` : 0 échec (mâts vidés exclus de la comparaison d'emprise).
- Planches refaites (`comparaisons/quartier_populaire_affine_20261202/planche_*.jpg`, rendus passe 1 dans `apres1/`),
  page (`.../page/`) : img/, m3d/, planches/, data.json, quartier_populaire.html mis à jour (à republier par le coordinateur).
- Toujours PAS dans le jeu (validation de l'utilisateur d'abord).

## 2026-12-03 (soir) — Immeuble résidentiel urbain (modèle Hi3D de l'utilisateur) allégé, arrière et côtés en mur simple (Claude)
- Source `Pictures/Hi3D_Modèle 3D de Façade d'Immeuble Résidentiel Urbain Réaliste_allparts_20261203_202000.glb` copiée en
  `assets/immeuble_residentiel_urbain/source/source.glb` (rangée de 5 immeubles, 1 960 419 triangles, 51,4 Mo, 2 textures 8192).
- L'utilisateur : « supprimer cette face [arrière, truc bizarre en noir], qu'un mur comme les immeubles du quartier populaire,
  et aussi les murs de côté ».
- `tools/rochers_plage/alleger.py` (--weld) -> 120 000 triangles ; `tools/immeuble_residentiel_urbain/murs.py` : mise en mètres
  (hauteur 27 m -> 35,2 x 20 x 27 m, façade en glTF z = 0 vers +z, base au sol, centré en x), faces arrière (normale vers
  l'arrière, au-delà de 55 % de la profondeur) et de côté (normale latérale, au-delà de 3 m derrière la façade) passées en
  matériau `mur_enduit` (texture `atlas_d` du quartier populaire, `assets/immeuble_residentiel_urbain/murs/`, UV en mètres),
  murs seuls décimés à 30 % (0,08 essayé : pointes et trous, écarté) ; puis textures 4096 / données 2048.
  -> `assets/immeuble_residentiel_urbain/immeuble_residentiel_urbain.glb` : 82 338 triangles, 14,3 Mo.
- Limite : petites facettes de décimation sur la façade (près du linge jaune, comme à 120 000) ; 80 000 au total essayé :
  façade nettement abîmée, écarté. Rendus `comparaisons/immeuble_residentiel_urbain_20261203/` (comparaison.jpg, zoom_facade.jpg).
  Pas encore placé dans la ville.
- (suite, l'utilisateur : « réduire la taille à 5-6 Mo sans perdre le rendu ») : sommets soudés + ombrage lissé à 30°
  (`tools/bureaux_minimaliste/souder.py`, 204 246 -> 108 710 sommets), carte métal/rugosité PNG 2048 (4,2 Mo) -> JPEG 1024
  (0,14 Mo) par `tools/immeuble_residentiel_urbain/repack_textures.py` (réécrit le glb, seules les images changent) ->
  14,3 -> 7,0 Mo, mêmes 82 292 triangles, écart de rendu 0,13 / 255 en moyenne, 0 % de pixels à plus de 20 (face) ;
  version 14 Mo gardée en `source/immeuble_residentiel_urbain_14mo.glb`. Murs décimés à 15 % essayé : pointes, écarté.
  Plus bas (5-6 Mo) = toucher la géométrie de la façade (rendu abîmé à 80 000) ou compresser (Draco / meshopt, non lus
  partout). Rendus `comparaison_7mo.jpg`, `zoom_7mo.jpg`.

## 2026-12-03 (nuit) — Trois autres modèles Hi3D de l'utilisateur allégés « au plus bas possible » (Claude)
- Chaîne réutilisable `tools/immeuble_residentiel_urbain/alleger_scan.sh <dossier_source> <triangles> <hauteur_m> <rendus>` :
  `rochers_plage/alleger.py` (--weld, couleur 4096) -> `normaliser.py` (mètres, façade glTF z = 0 vers +z, base au sol,
  centré) -> `bureaux_minimaliste/souder.py` (lissage 30°) -> `repack_textures.py` (métal/rugosité JPEG 1024) -> rendus.
  Ces trois modèles ont leurs quatre côtés propres : pas de murs remplacés.
- Immeuble résidentiel et commercial (`Pictures/Hi3D_Modèle 3D Réaliste d'Immeuble Résidentiel et Commercial_..._205857.glb`,
  1 947 923 triangles, 51 Mo) : 100 000 / 60 000 / 40 000 essayés ; retenu 60 000 -> `assets/immeuble_residentiel_commercial/
  immeuble_residentiel_commercial.glb` (6,9 Mo, 37,5 x 31,4 x 30 m). 40 000 (5,7 Mo, gardé en `source/l_40000.glb`) : fenêtres
  un peu tordues de près. L'enseigne en saillie « Plural » est brouillée dès 100 000 (planche mince).
- Immeuble résidentiel urbain 2 (`..._210029.glb`, 1 958 793 triangles) : retenu 60 000 -> `assets/immeuble_residentiel_urbain_2/
  immeuble_residentiel_urbain_2.glb` (7,9 Mo, 43,9 x 52,4 x 36 m avec antennes). Limite : dalle du toit striée vue d'en haut
  (aussi à 100 000, 10,3 Mo) ; façades identiques à la source.
- Villa Art déco (`..._210149.glb`) : PAS FAITE. Soudée, la décimation cale à ~195 000 triangles (feuillage + ferronneries,
  ~19 Mo) ; sans soudure elle descend à 60 000 mais déchire le bâti aux coutures UV ; végétation séparée (couleur) puis bâti
  soudé décimé : géométrie détruite. Scripts d'essai `decimer_libre.py`, `decimer_vegetation.py`, `ilots.py`. Pistes :
  recuisson complète (nouvelles UV + couleur recuite depuis le scan, `affiner_flous/recuire.py`) ou remplacer ses plantes
  par les nôtres. pymeshlab (décimation qui garde la texture) : installation refusée par le mode automatique.
- (suite) Villa Art déco faite (l'utilisateur : « ok vas-y ») : `tools/immeuble_residentiel_urbain/decimer_ferronnerie.py`
  (faces sombres de la texture = ferronneries, séparées et décimées à part : 277 000 -> 50 000 ; reste 1,7 M -> 70 000 ;
  décimation SANS soudure puis soudure à 0,002 (unité du scan) pour refermer les fentes ; lissage 30° avant export, sinon
  sommets x3 et UV en miettes), UV neuves, couleur + relief recuits depuis le scan (`affiner_flous/recuire.py`, DEFLOUTE=0,
  4096, 35 s) -> `assets/villa_art_deco/villa_art_deco.glb` : 67 132 triangles, 9,0 Mo, 13,7 x 17,9 x 11,5 m.
  Limite : portail et garde-corps ajourés brouillés de près (dentelle de fer non tenable à ce budget) ; quelques petites
  fentes blanches sous le porche. Rendus `comparaisons/villa_art_deco_20261203/` (comparaison.jpg, zoom.jpg : source / 1er essai / retenu).

## 2026-12-03 (nuit) — Twin Center affiné d'après la photo de l'utilisateur, « ibwi » à la place de « inwi » (Claude)
- Photo des deux tours copiée en `assets/twin_center_affine/reference.png`. `tools/twin_center_affine/textures.py` : face
  avant de chaque tour découpée (x 80-444 / 628-1008, y 117-1434), agrandie x3 + accentuation -> `tour_g.jpg`,
  `tour_d.jpg` (1024 x 4096) ; bandeau violet repeint (violet médian 85/21/98, léger dégradé) et logo « ibwi » redessiné en
  traits arrondis (ı sans point, arches pleines, comme le logo d'origine) ; aperçu `apercu_bandeau.png`.
- `tools/twin_center_affine/tours.py` : dans `assets/twin_center.glb`, faces des deux tours retirées (rectangles mesurés :
  G 27 x 27,9 m à 6°, D 31,4 x 28,5 m à 82,5°) et remplacées par deux prismes habillés de la photo sur leurs 4 faces
  (hauteurs 122,5 / 119,5 m, toit béton), deux mâts d'antennes sur la tour « ibwi ». Socle, marches, enseignes gardés.
  -> `assets/twin_center_affine/twin_center.glb` (15 702 triangles, 2,2 Mo). Original intact. Rendus `tools/twin_center_affine/rendu.py`
  -> `comparaisons/twin_center_20261203/comparaison.jpg`. Pas encore mis dans le jeu (Unreal).
- Limite : la tour gauche est plus élancée que sur la photo (fenêtres étirées d'environ 20 % en hauteur).

## 2026-12-03 (nuit) — Carte interactive : diagnostic + mise à jour par quartier (Claude)
- L'utilisateur : « est-ce qu'elle fait une mise à jour, pourquoi ça a planté avant, pourquoi ça prend beaucoup de temps ;
  quand on veut une mise à jour je sélectionne quel quartier, comme ça on fait pas tout ».
- État trouvé : une mise à jour complète (bouton) tournait (capture 21:32 -> 21:48, 1 148 vues, finie vers 21:55, version
  v_a4923aeb9aad24). Le plantage de 20:31 : « Ran out of memory … fichier de pagination insuffisant » (le jeu charge la ville
  dans un rayon de 3 km pendant que Blender décimait des scans de 2 M triangles), puis 2 relances mortes au démarrage
  (code 3, dernier_crash.xml = assert RHI à l'initialisation, faute de mémoire).
- Pourquoi c'est long : le bouton refait TOUTE la carte générale (1 148 vues de 750 x 422 m + 2e lancement pour les vignettes
  de lieux + réduction et copie base64 de toutes les tuiles, ~30 min) et ne refait PAS le calque HD (7 695 vues de près,
  ~4 h, tools/carte_hd/ville.py), qui gardait donc ses anciennes images.
- Nouveau : `resultats_codex/carte_interactive_casa/maj_zones.py` + `quartiers.json` (13 quartiers avec boîte en m du jeu) :
  seules les tuiles qui touchent les zones choisies sont refaites, sur les DEUX calques (générale : vues de capturer_zones.py,
  exposition fixe, 4 s/tuile, i_j / m_i_j / .image.js + place dans apercu.jpg ; HD : vues de ville.py par lots de 300) ;
  refus de démarrer si jeu ou éditeur Unreal ouverts ou < 8 Go de mémoire libre ; journal `maj_zones.log` ; manifest.js reçoit
  « maj » (la page recharge les images sans cache, paramètre ?maj sur les tuiles). `tools/carte_hd/capture.py` : lancer(...,
  pendant=) pour suivre la progression (sauvegarde .avant_quartiers_20261203).
- `serveur.py` : GET /quartiers (avec estimation), POST /estimer, POST /actualiser {zones, noms, hd} (sans zones ou
  {"tout":true} : ancienne mise à jour complète). `carte.html` : bouton « Mettre à jour la carte… » -> panneau : quartiers à
  cocher (bouton « voir » pour centrer), « la zone affichée à l'écran », « vues de près (HD) », estimation en direct, cadres
  des zones dessinés sur la carte ; « Toute la ville (~30 min) » à part. Sauvegardes `.avant_quartiers_20261203`. Serveur relancé.
- Essai réel : quartier populaire (zone 24) = 6 tuiles générales + 24 HD en 2 min ; page testée dans Brave sans fenêtre
  (`tester_maj.mjs`, aucune erreur ; captures `comparaisons/carte_maj_quartiers_20261203/`).

## 2026-12-03 (nuit) — Rangée de 5 immeubles modernes d'après la photo de l'utilisateur, enseignes renommées (Claude)
- Photo `Pictures/74d50206-…png` copiée en `assets/zerktouni/source_photos/rangee_vitree_origine.png`. Enseignes repeintes
  (`tools/rangee_vitree/enseignes.py`, même fond et style) : Cash Plus -> « Flouss Plus », AXA -> « AMANA », Café Carrion ->
  « Café Atlas » (tasse gardée) -> planche `assets/zerktouni/planches/rangee_vitree.png`.
- Fiche `tools/zerktouni/fiches/rangee_vitree.py` (kit Zerktouni, 27 px/m, sol 1035 px) : 1. blanc R+7 + colonne de verre
  en saillie et attique vitré ; 2. bardage gris (caisson en saillie, loggias en creux) ; 3. pierre beige (corniche, bandeau,
  devantures entre pilastres, baies creusées de 18 cm, photo des vitres et garde-corps gardée) ; 4. gris clair + attique en
  retrait de 1,4 m (terrasse vitrée, dalle-auvent), 4 balcons à garde-corps vitrés ; 5. angle granit : pan coupé à 45°,
  bow-window, couronnement vitré en retrait, dalle-auvent épaisse (EXTRA), enseignes en relief. Vraies fenêtres modélisées
  sur l'immeuble 1 seulement (sur 3-5 elles remplaçaient les reflets de la photo par un verre sombre). Arrières / pignons en
  tuiles de la photo, objets de toit. -> `assets/zerktouni/rangee_vitree.glb` : 5 185 triangles, 1,2 Mo, 52,6 x 16 x 32 m.
  Rendus `assets/zerktouni/rendus/rangee_vitree_comparaison.jpg`, gros plans `rangee_vitree_gros_plans.jpg`
  (`tools/rangee_vitree/gros_plans.py`). Pas encore placé dans la ville.

## 2026-12-03 (nuit) — Kit de façades reconstruites (algorithme Gemini), Twin Center refait, rangée vitrée corrigée (Claude)
- L'utilisateur : « le twin center n'est pas bien fait, corrige ça » ; rangée vitrée : « cette partie est courbée, tu ne
  l'as pas bien faite ; t'as mis la réflexion sur les vitres, il faut qu'elle soit naturelle » ; « avec gemini on a obtenu
  de très bons résultats avec cet algo (gemini_results/hi3d_immeuble_facade/ALGORITHME.md), fais la même chose avec les
  modèles hi3d ».
- `tools/facade_kit/` : `textures.py` (enduit taloché FFT raccordable albedo / normales / ORM, panneaux pierre / bardage /
  Twin Center à agrafes, béton de toit) -> `assets/facade_kit/textures/` ; `kit.py` (module Blender : murs percés à
  fusion gloutonne, fenêtres 3D à tableaux / cadre / meneaux / vrai verre PBR rugosité 0,06 + vernis, boîtes, prismes,
  garde-corps, matériaux image, patine COLOR_0, export glTF sans Draco ni tangentes).
- Twin Center : `tools/twin_center_affine/layout.py` (ouvertures relevées sur la photo : verre bleu sombre, composantes
  connexes ; 57 / 51) + `kit_twin.py` (tours en géométrie propre, pierre blanche à agrafes, fenêtres et murs-rideaux 3D en
  vrai verre, triangles en creux, bandeau « ibwi » en saillie sur 4 faces, antennes ; socle d'origine gardé, restes de
  l'ancienne tour au-dessus de 12 m retirés) -> `assets/twin_center_affine/twin_center.glb` (21 094 triangles pour les tours,
  2,9 Mo). Rendus sous un vrai ciel (`rendu.py`, Nishita + AgX) : `comparaisons/twin_center_20261203/comparaison_kit.jpg`.
- Rangée vitrée : colonne de verre à angle courbe (quart d'ellipse 1,7 x 0,9 m) ; vraies fenêtres (tools/menuiseries, verre
  rugosité 0,04) sur les 4 immeubles à fenêtres + garde-corps devant le bas des baies ; murs-rideaux en vrai verre (colonne
  courbe, attique, loggias, sommet vitré et bow-window de l'angle) avec meneaux réguliers et traverses par niveau, posés
  devant la photo -> plus de reflets peints. Gros plans `comparaisons/rangee_vitree_20261203/v2/`.
- Modèles Hi3D (algorithme Gemini), 1er essai sur l'immeuble résidentiel urbain (rangée de 5) : `tools/facade_kit/orthos.py`
  (vues orthographiques albedo pur, 100 px/m), `analyser.py` (immeubles découpés aux sauts de silhouette / couleur,
  couleur de mur par k-moyennes, ouvertures = non-mur en rectangles, coupe des fenêtres reliées par un appui, bandeaux,
  atlas des ouvertures), `reconstruire.py` (volumes par immeuble, enduit PBR teinté, ouvertures creusées avec l'image nette
  au fond, vrai verre, bandeaux, toits + acrotères, patine), `rendre.py` (rendus sous ciel). Résultat
  `assets/immeuble_residentiel_urbain/kit/reconstruit.glb` (1 182 triangles, 1,1 Mo) ; planche
  `comparaisons/immeuble_residentiel_urbain_20261203/reconstruit/planche_avant_apres.jpg`. Limites : quelques ouvertures
  regroupées laissent voir un rectangle d'image sur l'enduit neuf ; zones mal reconnues (immeuble à loggias, rez-de-chaussée)
  en image à plat ; moins de relief que le scan (balcons, appuis, parabole, linge 3D). En attente de l'avis de l'utilisateur.
- (suite, l'utilisateur : « continue ») Classement automatique en éléments 3D essayé (volets / verre / rideau / porte) :
  erreurs (volets dédoublés, paires de fenêtres), écarté au profit d'une FICHE relevée à la main comme Gemini :
  `tools/facade_kit/grille_m.py` (vue ortho + grille en mètres), `assets/immeuble_residentiel_urbain/kit/fiche.py`
  (6 immeubles : volets persiennes fermés, fenêtres vraies + volets ouverts, vitrages, loggias, rideaux, portes à panneaux,
  bandeaux / appuis / linteaux, pans peints, auvent, climatiseurs, parabole, enseignes et aérations en image nette),
  `tools/facade_kit/construire.py` + éléments du kit (lames, volets_fermes, fenetre_volets, rideau, porte, loggia,
  panneau). -> `assets/immeuble_residentiel_urbain/kit/reconstruit_fiche.glb` : 10 392 triangles, 1,4 Mo, zéro tache de
  scan. Planche `comparaisons/immeuble_residentiel_urbain_20261203/reconstruit/planche_fiche.jpg`. Manque encore : linge,
  taches / patine plus marquée, relief des corniches du scan.
- (suite, l'utilisateur : « l'immeuble résidentiel urbain, laisse-le comme avant ; applique sur le résidentiel et
  commercial, le 2e immeuble urbain et la villa Art déco ») : immeuble résidentiel urbain inchangé (7 Mo, allégé).
  `orthos.py` corrigé (vues de côté tournées de 90° : repère caméra explicite).
  - Villa Art déco : fiche à la main `assets/villa_art_deco/kit/villa.py` (corps 13,3 x 10 m, trois gradins de corniches,
    porche creux à colonnes rondes, balcon arrondi du 1er étage et du sommet à garde-corps en fer, fenêtres à petits bois,
    pignons fenêtrés, arrière lisse, jardin : dallage, murets, piliers à chapeau brique, portail Art déco à barreaux,
    jardinières avec la haie basse du jeu en copies liées) -> `kit/villa_reconstruite.glb` : 4 452 triangles, 2,0 Mo.
    Planche `comparaisons/villa_art_deco_20261203/reconstruit/planche_avant_apres.jpg`. Pas encore installé à la place
    de `assets/villa_art_deco/villa_art_deco.glb` (recuit, 9 Mo) : en attente de l'avis de l'utilisateur.
  - Immeubles « blocs » (résidentiel et commercial, urbain 2) : relevé automatique 4 faces + emprise de la vue de dessus
    (`analyser.py ... --bloc` : grille régulière, rez-de-chaussée en bande nette, grandes zones en loggias par niveau) +
    `tools/facade_kit/bloc.py`. Résultats `kit/reconstruit.glb` (28 585 tri. / 3,4 Mo ; 62 374 tri. / 6,9 Mo) NETTEMENT
    MOINS FIDÈLES que les scans allégés (fenêtres irrégulières, couleurs des bandes perdues sur l'urbain 2, grand pan noir,
    balcons approximatifs) : non retenus ; il faudrait une fiche à la main par face (centaines de fenêtres).
- (suite, l'utilisateur : « pour la villa on laisse la version d'après ; pour les autres immeubles, peux-tu juste remplacer
  les fenêtres ? ») : villa reconstruite installée -> `assets/villa_art_deco/villa_art_deco.glb` (2,1 Mo ; ancienne
  recuite en `source/villa_recuite_9mo.glb`). `tools/facade_kit/fenetres_scan.py` : scan allégé gardé ; devant chaque
  fenêtre vitrée relevée sur les 4 vues orthographiques (analyser.py, type 'verre'), vraie fenêtre (vitrage PBR, dormant,
  meneaux, appui), surface trouvée par lancers de rayons (5 points ; baies sans surface nette -> laissées au scan ; rien
  au-dessus du toit principal). Résidentiel et commercial : 129 fenêtres (69 laissées), 7,3 Mo ; urbain 2 : 188 (11), 8,5 Mo.
  Installés à la place des glb (anciens en `source/<nom>_sans_fenetres.glb`). Planches
  `comparaisons/<nom>_20261203/fenetres/planche_avant_apres.jpg`.
- (suite, l'utilisateur : « le toit a changé, et fais un refine des boutiques en dessous ») : le toit n'avait pas bougé avec
  les fenêtres mais la décimation avait tordu sa texture (traînées) et rendu les devantures floues.
  `tools/facade_kit/reprojeter.py` : vues orthographiques albedo du scan d'origine (2 M triangles) reprojetées à plat sur
  la géométrie allégée, faces visibles seulement (lancer de rayon depuis la vue) : faces vers le haut au-dessus de 3 m ->
  vue de dessus (dallage régulier, acrotères, équipements) ; faces verticales du rez-de-chaussée -> bandes HD dédiées
  (`orthos.py ... <z_rdc>` -> `rdc_<vue>.png` à 150 px/m ; z_rdc 4,6 m / 5,2 m). Installés : résidentiel et commercial
  8,3 Mo, urbain 2 10,2 Mo (versions précédentes en `source/<nom>_avant_toit_net.glb`). Comparaisons
  `comparaisons/<nom>_20261203/fenetres/toit_boutiques_avant_apres.jpg`, `boutiques_avant_apres.jpg`.
- (suite, « oui » au vrai verre des vitrines) : `tools/facade_kit/vitrines.py` (vitrines relevées sur les bandes HD du
  RDC : zones sombres / bleutées >= 0,7 x 1,2 m, sans lames horizontales, pas toute la hauteur du RDC) +
  `vitrines_scan.py` (glace PBR transparente alpha 0,28 / rugosité 0,04 à 2 cm devant la surface trouvée par rayons, cadre
  alu sombre, montants tous les ~2 m). Résidentiel et commercial : 29 vitrines, installé (8,4 Mo ; précédent en
  `source/<nom>_avant_vitrines.glb`) ; planche `comparaisons/immeuble_residentiel_commercial_20261203/fenetres/vitrines_avant_apres.jpg`.
  Urbain 2 non traité : ses boutiques sont presque toutes fermées par des rideaux métalliques (indiscernables à coup sûr des
  vitrines sombres), seule la terrasse du café a de vraies vitres.
- (suite, « ok » au verre de la terrasse du café de l'urbain 2) : 7 vitres relevées à la main (grilles
  `kit/grille_cafe_{avant,droite}.png` -> `kit/vitrines.json`) et posées par `vitrines_scan.py` ; bande nette du RDC portée
  à 7 m (`orthos.py ... 7.0`, reprojection refaite) : l'enseigne « GORMANDISE » au-dessus du café, illisible, est nette.
  Installé (10,6 Mo ; précédent `source/<nom>_avant_vitrines.glb`). Vue `comparaisons/immeuble_residentiel_urbain_2_20261203/fenetres/cafe_avant_apres.jpg`.

## 2026-12-04 — Résidence Zerktouni (tour d'après l'élévation + photo de l'utilisateur) (Claude)
- L'utilisateur : « génère ça ; change les panneaux : un seul panneau uni, Résidence Zerktouni en arabe et en français comme
  sur la photo ; du côté droit, à la place de la publicité, un graffiti que tu génères, en rapport avec le Maroc ».
  Élévation `assets/zerktouni/source_photos/residence_zerktouni_origine.png`, photo réelle `residence_zerktouni_photo.webp`.
- `tools/residence_zerktouni/planche.py` : les 5 enseignes du socle (BMCE, Orange, CIH, Pharmacie, aramex) remplacées par un
  bandeau uni pleine largeur « Résidence Zerktouni | إقامة الزرقطوني » (arabe écrit en formes contextuelles Unicode à la main :
  ni raqm ni arabic_reshaper sur ce PC), cadre rouge d'aramex repeint en pierre ; fresque graffiti générée pour le flanc
  droit (coucher de soleil sur Casablanca, minaret de Hassan II à bandes de zellige, étoile verte sur disque rouge, « CASA »
  en lettres bulles avec coulures, « المغرب », frises de zellige à étoiles, éclaboussures).
- Fiche `tools/zerktouni/fiches/residence_zerktouni.py` (kit Zerktouni, 23,3 px/m) : 8 travées de balcons à parapets pleins
  en saillie, 12 niveaux de fenêtres en vrai verre (menuiseries) derrière, 14 ailettes sombres en saillie dépassant du toit,
  colonnes brique, socle à bandeau en saillie et boutiques en retrait, côtés / arrière en bandes de la façade, fresque
  14 x 34 m sur le flanc droit (EXTRA), terrasses à garde-corps, édicules, antennes.
  -> `assets/zerktouni/residence_zerktouni.glb` (7 186 faces, 3,8 Mo, 44,5 x 20 x 47,6 m). Planche
  `comparaisons/residence_zerktouni_20261204/planche.jpg`. Pas encore placée dans la ville.
- (suite, l'utilisateur : « change le graffiti, fais un truc plus artistique, des deux côtés droite gauche ; l'écriture de
  Résidence Zerktouni est un peu grande, fais-la comme sur la photo » + 2e photo réelle `source_photos/residence_zerktouni_photo2.jpg`) :
  bandeau : plus de panneau ni de filet, lettres capitales sombres espacées en léger relief (ombre portée) posées sur le socle
  blanc, « RÉSIDENCE ZERKTOUNI » + « إقامة الزرقطوني » à droite, plus petites, comme sur la photo.
  `tools/residence_zerktouni/fresques.py` : deux fresques peintes (fonds en taches fondues, coups de pinceau suivant un
  champ d'écoulement, halos de bombe, grain d'enduit) : droite « Atlantique » (rosace de zellige à 16 branches qui éclate
  en fragments, volutes dorées, vagues, « الدار البيضاء »), gauche « Sahara » (soleil à halos, khamsa remplie de zellige avec
  l'œil, dunes, caravane de chameaux, « مرحبا »). Fiche : fresque_g sur le flanc gauche (EXTRA). Modèle 3,9 Mo.
  Planche `comparaisons/residence_zerktouni_20261204/planche_v2.jpg`.

## 2026-12-04 — Institut Français + tour de bureaux blanche (nouveaux bâtiments, pas encore placés)
- Institut Français : assets/institut_francais/kit/institut.py → assets/institut_francais/institut_francais.glb (≈2 000 triangles, 2,8 Mo) ; bloc haut à oculus, textes 3D « INSTITUT FRANÇAIS » + arabe + « 121 » + « EXPOSITION », atrium vitré à poteaux acier, colonnade courbe, haies du jeu. Planche : comparaisons/institut_francais_20261204/planche.jpg.
- Tour de bureaux blanche : assets/bureaux_blancs/kit/bureaux.py → assets/bureaux_blancs/bureaux_blancs.glb (9 418 triangles, 0,95 Mo ; v2 : R+9 plus élancée 20 x 15 m, fenêtres plus hautes, acrotère en pente comme la photo) ; 3 blocs empilés décalés, bardage blanc en modules de 1,4 m (texture panneau_blanc), fenêtres étroites en vrai verre en quinconce régulier, hall vitré transparent avec plantes. Planches : comparaisons/bureaux_blancs_20261204/planche.jpg puis planche_v2.jpg.

## 2026-12-04 — Bd Zerktouni → carrefour Roudani : tracés 4 à 22 de l'utilisateur sur la carte + trottoir gris (Claude)
- Tracés de la carte interactive (annotations collées par l'utilisateur) : `tools/zerktouni_roudani/annotations.json`,
  vues `comparaisons/zerktouni_roudani_20261204/carte/` ; tout le travail dans `tools/zerktouni_roudani/`.
- **Terre-plein du Bd Zerktouni (corniche → carrefour Roudani)** remplacé par la jardinière de la planche de l'utilisateur
  (`Pictures/1be5353a-….png`, photo `FECQSIQUI5DABNCEJLG3RK76XI.avif`) : terre-plein = trottoir des tuiles entre les deux
  chaussées du jeu (`terre_plein.py`, 12 morceaux, ~9 300 m²) ; bordure béton (texture du trottoir gris), paillis brun-rouge,
  touffes d'arbustes en rangs coupées de jours, arbres taillés en boule tous les ~15 m (`geom_jardin.py` + `blender_jardin.py`,
  textures procédurales `textures.py`) -> `assets/zerktouni_roudani/jardins/terre_pleins_zerktouni.glb`.
- **12** : même jardinière avec de grands arbres (`jardin_12.glb`). **4 / 5** : les deux îlots du carrefour (#1 #2 du grand
  chantier) refaits : gazon, arbustes, arbres taillés, garde-corps en métal vert de 1,5 m -> `assets/grand_chantier/ilots_1_2.glb`
  (ancien : `.avant_zerktouni_roudani`). **6 / 7** : croissants de terre-plein retirés de `SM_sys_median_corps` (`croissants.py`).
- **Immeubles** (`placer_zr.py`, contrôle `placement_{nord,centre,sud}.jpg`) : 8 urbain 2 à l'angle ; 9 + 22 résidentiel et
  commercial, flancs et arrière en murs d'enduit (`murs_caches.py` -> `assets/zerktouni_roudani/modeles/commercial_murs.glb`) ;
  10 Empire Hotel de Gemini (plan en V aligné sur les deux rues) ; 11 creme_balcons + creme_angle au coin ; 14 15 16
  blanc_cheminees sur les bras des L (anciens L retirés) ; 17 18 mélange façade Hi3D de Gemini (échelle 60,
  `normaliser_facade.py`), deux_tours, bureaux_vitrines, aizzaim renommé « AL WAHA / الواحة » (`fiches/aizzaim_alwaha.py`) ;
  19 (partie sur le Bd Zerktouni) rangee_chantier ; 20 loggias_grilles. 9 repères de Bourgogne 2/3/4 remplacés retirés
  (`conflits.py`, sauvegardes `.avant_zerktouni_roudani`). Zone `zerktouni_roudani` ajoutée à `tools/zone24/zones.json`.
- Plantations / mobilier des jardinières retirés d'`instances.bin` (`instances_zr.py`, lampadaires / panneaux / feux gardés).
- **Trottoirs** : texture du pack `UE5_Materiau_Trottoir_Gris_2K` à la place de `T_MR_Trottoir_C/_N` (trottoirs ordinaires ;
  villas `M_PavesBriques` et trottoirs à matériau propre non touchés), anciennes dans `assets/trottoir_jaune/avant_trottoir_gris_20261204/`.
- Chaîne Unreal : `tools/zerktouni_roudani/run.ps1` (log `run.log`), captures `comparaisons/zerktouni_roudani_20261204/jeu1/`.
- Non traités : 13 et 21 (pas de consigne).

## 2026-12-04 (midi) — Zerktouni → Roudani : reprise après manques de mémoire (Claude)
- Dans `run.ps1` (nuit), les deux lots d'import et la pose des bâtiments indépendants avaient planté (« fichier de pagination
  insuffisant », Brave ouvert = ~11 Go) : maillages importés mais repères NON posés, anciens immeubles restés -> le build
  de 02:41 n'avait pas les nouveaux immeubles. Brave fermé, puis `run2.ps1` (bâtiments indépendants tuile par tuile :
  tile_-1_-1 568 posés / 6 vidés, tile_-1_-2 1 138 posés / 28 vidés = les 34 attendus) et `run3.ps1` (les 27 URLs de
  `urls_a_importer.txt` en lots de 7, tous reposés et sauvés, réglages d'après import, build, captures).
  Captures `comparaisons/zerktouni_roudani_20261204/jeu2/`. À surveiller : bande vitrée transparente qui traverse le
  blanc_cheminees (tracé 16), hôtel bas collé à une tour existante (tracé 10).

## 2026-12-04 (après-midi) — Carte interactive : « Serveur de la carte arrêté » dans le panneau de mise à jour (Claude)
- Le serveur (`resultats_codex/carte_interactive_casa/serveur.py`) était figé le matin (port ouvert, connexions refusées,
  sans doute pendant le manque de mémoire d'Unreal) -> relancé. Ensuite, page ouverte en fichier (file://) : GET /etat
  passait, mais les POST JSON (/estimer, /actualiser) étaient bloqués par le contrôle CORS du navigateur (réponse
  OPTIONS sans Access-Control-Allow-Headers) -> le panneau affichait « Serveur de la carte arrêté ». Ajout de
  `Access-Control-Allow-Headers: Content-Type` (sauvegarde `serveur.py.avant_cors_20261204`), serveur relancé.

## 2026-12-04 (soir) — Jardinière v2 du Bd Zerktouni (planche « îlot paysager à arbre topiaire ») + jardins #2 / #3 (Claude)
- `tools/zerktouni_roudani/jardiniere_v2/` : `plan.py` (bordure béton + paillis seulement dans `terre_pleins_zerktouni.glb`,
  v1 en `.avant_v2` ; #2 / #3 de l'utilisateur en gazon M_Casa_Gazon dans une bordure basse, emprises d'immeubles retirées ;
  plan de contrôle `comparaisons/jardiniere_zerktouni_20261204/plan.png`), `instances_v2.py` (sorte `tree_zr_jardiniere`
  dans instances.bin, sauvegarde `.bak-20261204-jardiniere-v2`) : 2 835 segments de buis bombé (SM_ClotureJardin_HaieBombee
  aplati à ~0,7 m) en rangs coupés de jours, 157 boules (même buis), 144 arbres topiaires = tige ficus SM_I_kzn2d9 + tête de
  buis taillée large, #3 : 5 arbres de rue tree_0, #2 : groupes de buissons. Jusqu'à #1 (carrefour Roudani) : déjà couvert.
- Astuce rapide : les instances seules = copier instances.bin dans `C:\dev\Casa-builds\Windows\Casa\Donnees` (pas de build).
- Import : l'éditeur complet a manqué de mémoire (Brave ouvert) après avoir sauvé le maillage mais avant les matériaux
  (damier en jeu) -> `reimport_commandlet.py` (commandlet -nullrhi, ville non chargée : peu de mémoire) réimporte les
  matériaux et les rebranche par nom sur le maillage existant (l'acteur posé ne bouge pas). Build `-SansCompilation`.
  Captures `comparaisons/jardiniere_zerktouni_20261204/jeu2/`.

## 2026-12-04 soir — Îlot « le Back » affiné (travail de Codex)
- `tools/ilot_le_back/construire.py` : l'îlot est maintenant un angle de rue à 90°. La façade avant et la partie « le Back » sont dans le même plan. Les immeubles 02, 03 et 04 forment une rangée droite sur la rue de gauche, et le 05 (blanc) continue la façade avant. Les mesures prises sur la photo sont gardées : elles sont calculées sur les plans d'origine, puis reportées. L'immeuble ocre est éclairci en crème et le mur-rideau est plus clair et plus réfléchissant.
- Versions de Codex gardées : `construire.py.codex`, `rendre.py.codex`. Sortie : `assets/ilot_le_back/ilot_le_back.glb` (5 maillages, origine au pied de chaque immeuble). Comparaison : `comparaisons/ilot_le_back/comparaison_affinee.jpg`. Pas encore placé dans la ville.
- Îlot « le Back » placé au repère #16 (angle de l'îlot face au rond-point, X -288 / Y 1470). `tools/ilot_le_back/plan16.py` calcule les îlots réels et le plan. `placer16.py` pose deux GLB exportés par `construire.py` : `ilot_le_back_avant.glb` (01 + 05) sur la rue nord-est et `ilot_le_back_gauche.glb` (02..04) sur la rue sud (les deux rues font 83°).
  - L'angle vif tombait sur la chaussée à cause du pan coupé de l'îlot. L'ensemble est donc reculé de 6 m sur la bissectrice, soit des façades 4 m en retrait du tracé.
  - 5 bâtiments indépendants de la tuile -1_-2 sont retirés (ceux qui sont à 20 % ou plus sous les nouveaux immeubles).
  - Nouvelle zone `ilot_le_back` dans `tools/zone24/zones.json` (sauvegarde `.avant_ilot_le_back`).
  - Chaîne Unreal : `tools/ilot_le_back/run.ps1`. Elle refait aussi les lots 18, 21 et 33 et la tuile -1_-2 de la chaîne Zerktouni ouest, perdus par manque de mémoire vive. Plans et captures : `comparaisons/ilot_le_back_place_20261204/`.
- Retours de l'utilisateur sur le #16 :
  - Les immeubles de gauche (02..04) prennent le même repère que Le Back (`placer16.py` : `Mg = Ma`) et continuent sa façade latérale en ligne droite, sans décrochement.
  - Les murs des voisins, les sous-faces et le noir des boutiques sont texturés en enduit du kit de façade (normales, rugosité). Les corniches sont en pierre, les toits en texture de toit.
  - Le parement de Le Back et la pierre noire ont maintenant une normal map, générée par `parement.py` (`*_normal.jpg`).
  - Les lettres « le Back » ont leur propre matière, avec une couleur aux sommets blanche (glTF multiplie COLOR_0 par la matière).

## 2026-12-04 (nuit) — Sessions tuées : disque C: plein -> rangement vers la clé USB (Claude)
- Cause des plantages (session Claude tuée 3 fois, imports Unreal « Le fichier de pagination est insuffisant ») : C: à
  98 % (11 Go libres), le fichier d'échange (17 Go) ne peut plus grandir. Chaîne `tools/ilot_le_back/run.ps1` : lots 0, 3, 9
  (dont `ilot_le_back_avant.glb`) et indépendants tile_-1_-2 NON importés (mémoire), build fait quand même, captures 0/4.
- La copie du 30/11 sur la clé (`E:\archives_casa_20261130\C_dev`) est vide ; les fichiers supprimés de comparaisons/,
  render-backups/, old/ restent dans git + LFS + GitHub (vérifié).
- `tools/rangement/vers_cle_20261204.ps1` (log `.log`, l'utilisateur : « supprime tout ce qu'on n'utilise pas, mets la
  backup sur la clé ») : StagedBuilds (copie du build), cache pip, Temp > 2 jours effacés ; GameAnimationSample, mygame,
  render-backups, Casa\Saved\{Logs,Crashes,Screenshots,MaterialStats,ShaderDebugInfo,Validation,*.tmp}, comparaisons
  non modifiées depuis le 25/11 -> `E:\archives_casa_20261204` ; .git\lfs\objects copié sur la clé puis `git lfs prune`.
- Clé USB E: : Windows la marque « Full Repair Needed » (exFAT) : E:\ ne se liste plus, robocopy bloqué sans rien écrire
  -> rangement arrêté après StagedBuilds/pip/Temp (C: 7,7 -> 23 Go libres) ; GameAnimationSample et le reste intacts sur C:.
  Probablement la cause de la disparition de `E:\archives_casa_20261130\C_dev`.
- Jeu qui ne démarre plus (« Unable to load plugin 'MetaHumanCoreTech' ») : MetaHumanCoreTech / SDK / Character activés
  dans Casa.uproject à 19 h 42, build de 20 h en -SansCompilation (ancien Casa.exe du 3/12). L'utilisateur garde les
  plugins -> `tools/ilot_le_back/reprise.ps1` : lots 0, 3, 9 (2 essais chacun), indépendants tile_-1_-2, build AVEC
  compilation, captures.
- Reprise faite (22 h 49) : lots 0, 3, 9 importés (lot 0 au 2e essai, manque de mémoire au 1er), indépendants tile_-1_-2
  1 128 posés / 38 vidés, build AVEC compilation réussi (12 min 39 s), le jeu redémarre (plus d'erreur MetaHuman),
  captures 4/4 `comparaisons/ilot_le_back_place_20261204/jeu1/`. Claude Desktop, Antigravity, Steam fermés pendant le
  build (mémoire réservée : 25 Go sans Unreal sur 49 Go de limite). Build 16,2 Go dont 3,7 Go de `instances.bin.bak-*`
  copiés depuis Casa\Donnees (jamais lus) ; StagedBuilds (11,5 Go) recréé par le build -> C: retombé à 11 Go libres.
- Rangement vers D: (`tools/rangement/vers_d_20261204.ps1`, log `.log`) : StagedBuilds + `.bak` du build effacés, 7 vieilles
  copies d'instances.bin (3 plus récentes gardées), GameAnimationSample, mygame, render-backups, Casa\Saved\{Logs,…,*.tmp},
  vieilles comparaisons -> `D:\archives_casa_20261204`. C: 11,2 -> 37,1 Go libres. `construire_windows.ps1` : copie de
  Donnees sans `*.bak*` / `*.avant*`, StagedBuilds effacé après chaque build (build 16,2 -> ~12,5 Go).
- Clé E: réparée par l'utilisateur (`chkdsk E: /f`) : « Healthy », mais 111 Go occupés pour 23 Go visibles. FOUND.000
  (20 .CHK, 15,6 Go) = motif répété f3e57fff + zéros, aucune donnée -> signature de fausse capacité ou de puce défaillante.
  Seul `archives_casa_supprimes_20261120` (515 fichiers, 7,7 Go, lisibles) a survécu -> recopié sur
  `D:\archives_casa_supprimes_20261120` (log `tools/rangement/recup_cle_20261204.log`). Perdus du rangement du 30/11 :
  archives_codex_20261121, game\resultats_opencode, backup_lod_20261120, Téléchargements, journaux/captures Unreal
  (game\old et les comparaisons restent dans git). Toujours sur D: (le déplacement n'avait pas abouti) : Casa-backups,
  Casa_optim\Zen + anciens_archives, archives_codex_jeu_windows, telechargements_sons.
- GitHub (LFS à 100 %) : l'utilisateur veut un dépôt du jeu allégé (gratuit) + un dépôt Unreal (LFS payant). Sauvegarde
  complète de l'ancien dépôt avant tout : `D:\archives_casa_20261204\depot_city-drive\` (`city-drive_complet.bundle`
  190 Mo + `lfs_objects` 20,5 Go, 0 échec). En attente : moyen de paiement + budget Git LFS, création des 2 dépôts privés.
