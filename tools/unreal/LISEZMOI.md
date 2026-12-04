# Passage de la ville sous Unreal Engine (2026-11-12)

## Reprise et stabilisation

Le projet est déjà jouable : les sections historiques ci-dessous décrivent le pipeline, pas une liste de tâches restant toutes à faire.

- Source du C++ : `tools/unreal/cpp/Source` ; projet de travail : `C:\dev\Casa` ; copie isolée de validation : `C:\dev\Casa-validation`.
- Réglages et description du projet conservés dans `tools/unreal/projet` ; assets et données binaires sauvegardés séparément avec `sauvegarder_projet.ps1`.
- `valider_casa.ps1 -Scenario entree` teste marche, montée, conduite et sortie ; `-Scenario conduite -Duree 420` suit six tronçons aller/retour ; `-Scenario stationnaire -Duree 75` mesure les temps d'image. `-Projet` permet de cibler la copie de validation.
- `construire_windows.ps1` produit l'archive Windows dans `C:\dev\Casa-builds`. `-Projet` choisit le projet source ; `-EditeurCompile` réutilise sa DLL d'éditeur déjà compilée.
- `lancer_jeu.ps1` utilise l'exécutable autonome s'il existe, sinon le projet Unreal. Il ne ferme plus les éditeurs ouverts. `-Editeur` force le lancement du projet ; `-Options` ajoute des options de diagnostic.
- Les binaires de `Donnees` sont déclarés en dépendances de runtime ; les dossiers contenant les assets chargés dynamiquement sont inclus au cook. La cible graphique de cette première build Windows est DirectX 12 / SM6.
- `sol_bin.py` utilise les découpes précises des trémies pour garder leurs ouvertures libres sans supprimer le support des rues voisines. Contrôles : `python -m unittest discover -s tools/unreal/tests -v`.
- Son S600 : les boucles essence existantes sont importées par `import_sons.py`. N garde sa fonction couper/remettre le son.
- Première mission : **T** lance ou annule une livraison de quartier ; rejoindre la balise en S600 puis s'arrêter rapporte 50 DH, sauvegardés localement. Pas de police ajoutée.

Les mesures prises pendant un cook ou pendant les captures répétées de `CasaTest` ne doivent pas servir de référence de fluidité du jeu seul.

Étape 2 du plan de `comparaisons/etude_videos_ia_gta_20261111/ETUDE.md` : **importer la ville**.

## 1. Export depuis le jeu (fait sans Unreal)

```
node tools/unreal/export_ville.mjs                       # toute la ville → export_unreal/ (~1 h)
node tools/unreal/export_ville.mjs --zone -400,-700,400,100 --sortie export_unreal_test   # un quartier (mosquée)
```

Le script lance le jeu (Electron caché, `ktx2=0`), le laisse construire chaque tuile et chaque repère **comme en jeu**
(bâtiments de la carte retirés sous les repères et dans les zones remplacées, découpes des trémies, façades
retexturées, matrices posées dans Godot, déplacements de la corniche…), puis écrit :

| fichier | contenu |
|---|---|
| `tuiles/tile_X_Z.glb` | sol, routes, trottoirs, marquages, bâtiments de la carte ; centré sur `origine` (manifeste) |
| `reperes_traites/*.glb` | repères que le jeu modifie (textures refaites, noeuds cachés) : tels qu'affichés |
| `modeles/I_*.glb` | modèles répétés : mobilier, feux, arbres de rue, palmiers posés, InstancedMesh |
| `instances.json` | matrices de chaque modèle répété (coordonnées du jeu) |
| `textures/*.png` | images sans fichier d'origine (façades générées, textures tirées des glb) |
| `etalonnage/cube_*.glb` | trois cubes pour mesurer la conversion d'axes de l'importeur d'Unreal |
| `manifeste.json` | tuiles, repères (glb d'origine + matrice), modèles, **table des matériaux** |

Les glb sont **sans textures** : chaque matériau s'appelle `M_xxxx` et sa description (couleur, rugosité, métal,
cartes de couleur / ORM / normales avec leur fichier, répétition, décalage, sens de l'image, double face,
transparence) est dans `manifeste.json → materiaux`. Les images d'origine (`assets/...`) sont lues sur place.

Coordonnées : celles du jeu (mètres, Y en haut, three.js), matrices 4×4 colonne par colonne.

Contrôle sans Unreal : `blender -b -P tools/unreal/apercu_blender.py -- export_unreal_test rendu.png -120 -250 700`
reconstruit l'export (mêmes règles que l'import Unreal) et en fait un rendu (`comparaisons/export_unreal_20261112/`).

**Pas exportés** (à refaire côté Unreal, ils y ont leurs outils) : la mer animée (Water), le gazon en brins et les
plantes semées, les équipements de toits, bandeaux et reliefs de façades, détails de bordures (PCG), les voitures,
piétons, trams (systèmes du jeu), les effets de shader du jeu (salissures, fenêtres à profondeur). Le creux du sol
d'Anfa Place (`groundWarp`) n'est pas appliqué aux repères posés depuis leur glb.

## 2. Projet Unreal (fait le 2026-11-12 : `C:\dev\Casa`, UE 5.8.4)

Fait à partir du modèle Third Person (Blueprint) copié à la main, avec les plugins Python Editor Script,
Editor Scripting Utilities, Chaos Vehicles, Water, PCG, Pose Search, Chooser. Niveau World Partition `/Game/Maps/Casa`.

## 3. Lancer les scripts dans Unreal

Tous les scripts tournent **dans l'éditeur** (la ligne de commande sans fenêtre ne pose pas d'acteurs) :

```
$env:CASA_ZONE='tout'; $env:CASA_ETAPES='niveau,tuiles,reperes'
& 'C:\Program Files\Epic Games\UE_5.8\Engine\Binaries\Win64\UnrealEditor.exe' C:\dev\Casa\Casa.uproject -ExecCmds="py C:/dev/game/tools/unreal/import_ville.py"
```

(`-ExecutePythonScript` ferme l'éditeur juste après le script : passer par `-ExecCmds="py …"` ; `CASA_QUITTER=1`
ferme l'éditeur à la fin.) Les étapes d'assets seules (textures, matériaux) marchent aussi en ligne de commande :
`UnrealEditor-Cmd.exe Casa.uproject -run=pythonscript -script=…`.

| script | rôle |
|---|---|
| `import_ville.py` | `etalonnage`, `niveau`, `textures`, `materiaux`, `tuiles`, `reperes`, `instances` ; `CASA_ZONE` (`x0,z0,x1,z1` ou `tout`), `CASA_VIDER=1` (retire les acteurs posés), `CASA_VIDER_INSTANCES=1`, `CASA_CELLULE` (m, cases des instances), `CASA_REFAIRE_ETAPES=materiaux,maitre` |
| `ambiance.py` | mer (plan à -0,35 m, `M_Casa_Mer`), ambiance toujours chargée |
| `personnage.py` | morocco.glb, rigs IK, retargeter Manny → morocco, AnimBP retargeté, `BP_Casa_Joueur` |
| `voiture.py` | S600 en Skeletal Mesh + physique + roues (après `voiture_squelette.py` dans Blender) |
| `capture.py` | capture d'une vue (`CASA_VUE="x,z,distance[,hauteur]"`, `CASA_SORTIE`, `CASA_PERSO`) |
| `cpp/Source` + `brancher_cpp.ps1` | voiture C++ `ACasaVoiture` (réglages de car.js), F pour monter/descendre, mode de jeu ; à compiler avec Visual Studio 2022 Build Tools |

Étalonnage mesuré : **Unreal = 100 × (x, z, y) du jeu** (`export_unreal/etalonnage/P_unreal.json`).

Pièges trouvés : en 5.8 `combine_static_meshes_behavior` (pas `combine_static_meshes`), pas d'option « ne pas créer
les matériaux » (on les remplace par la table) ; un paramètre vectoriel arrive en float3 dans un noeud Custom ;
les échantillonneurs des cartes ORM doivent être en Masks avec une texture par défaut linéaire ; les textures se
nomment `T_` + chemin relatif (images du jeu `T_assets_…`, extraites `T_textures_…`).

## 4. Suite du plan

Routes depuis `assets/roads.json` (splines), personnage (Game Animation Sample + morocco.glb), voitures
(Chaos Vehicles avec les réglages de `src/car.js`), mer, végétation, son, lumière : voir ETUDE.md.

## Validation circulation (13 novembre 2026)

Le scenario `circulation` teste le vrai executable avec trafic et pietons, verifie la population, les distances effectivement parcourues et les evenements d'entree aux carrefours (feu et reservation). Exemple :

```powershell
& C:/dev/game/tools/unreal/valider_casa.ps1 -Scenario circulation -Duree 90 -Executable C:/dev/Casa-builds/Windows/Casa.exe -Sortie C:/dev/game/comparaisons/mon_test_circulation
```

La construction Windows conserve la cuisson complete par defaut. `construire_windows.ps1 -ReutiliserCuisson` est reserve aux changements C++ sans aucun changement d'assets, de configuration de cuisson ou de references d'assets ; il reutilise une cuisson existante.

Rapport et limites : `reports/CIRCULATION_UNREAL_20261113.md`. Version precedente gardee dans `C:/dev/Casa-builds/Windows-stabilisation-20261113`.
