# Reprise de City Drive / Casa — étude du 12 novembre 2026

## Conclusion

Casa est déjà un prototype jouable sous Unreal, pas une migration à démarrer. Le prochain jalon doit être une boucle fiable : marcher, rejoindre la S600, monter, parcourir la corniche, se garer et ressortir. La fidélité à Casablanca et aux interactions déjà choisies doit être conservée avant d'ajouter des systèmes.

Étude fondée sur le code, les configurations, les journaux et les images existantes. Aucune nouvelle compilation, partie ou mesure de performances effectuée. Aucun système de jeu modifié. Les anciennes captures ne prouvent pas que chaque défaut est encore présent dans la toute dernière compilation.

## 1. Où se trouve le travail

| Dossier | Rôle constaté |
|---|---|
| `C:\dev\game` | Dépôt Git du prototype Three.js/Electron, assets, scripts Blender, exports Unreal, historique et contrôles visuels. |
| `C:\dev\mygame` | Projet Godot utilisé dans le workflow de placement et de préparation des assets ; source historique, pas destination de la migration. |
| `C:\dev\Casa` | Projet Unreal actif : Casa.uproject, sources C++, Content, Config, données externes et journaux. EngineAssociation = 5.8. |
| `game/tools/unreal/cpp/Source` | Sources C++ versionnées copiées vers Casa par brancher_cpp.ps1. Les fichiers du module Casa comparés étaient identiques au moment de l'étude. |
| `C:\dev\Casa_src`, `Casa_tmp` | Dossiers auxiliaires présents. Leur rôle exact et leur nécessité n'ont pas été validés ; ne pas les supprimer. |

`C:\dev\Casa` n'est pas un dépôt Git. Le suivi des sources dans game ne garantit donc pas à lui seul la sauvegarde du niveau, des Blueprints, des matériaux Unreal et des réglages actifs.

## 2. Ce qu'est le jeu

Jeu urbain à la troisième personne dans Casablanca, avec la mosquée Hassan II, la corniche et des quartiers/repères reconnaissables. L'identité vient du lieu, du personnage marocain, des véhicules, des devantures et de l'ambiance ; pas seulement d'une imitation générique de GTA.

Le prototype Three.js contient déjà conduite, marche, circulation, piétons, carte, missions, police, infractions, armes, dégâts et météo selon son README et ses modules. Cette richesse ne signifie pas que ces systèmes sont tous portés sous Unreal.

Les choix récents de l'utilisateur consignés dans HISTORIQUE.md sont à préserver : comparaison de lumière avec U ; gazon et palmiers des boulevards ; bouts de terre-pleins en arc ; entrée/sortie de voiture reprise du jeu Three.js plutôt que la première version accélérée ; police non ajoutée à la demande de l'utilisateur.

## 3. Ce que Claude a effectivement porté

| Domaine | État vérifié dans les fichiers |
|---|---|
| Ville | Export GLB + manifeste des matériaux + calibration des axes ; import par scripts Python ; carte World Partition. Conversion mesurée : Unreal = 100 × (x,z,y) du jeu. |
| Objets répétés | Gestion C++ HISM par cellules, avec distances par catégorie. Le journal Jeu.log annonce 93 modèles et 2 822 401 placements disponibles, pas simultanément visibles. |
| Matériaux | Table d'export, reconstruction et réapplication ; corrections des transparents incompatibles avec le traitement Nanite choisi. |
| Personnage | Morocco, animations Idle/Walk/Run/Jump mélangées en C++. Le motion matching proposé initialement n'est pas le système actif de locomotion constaté. |
| Voiture du joueur | S600 avec Chaos Vehicles, squelette, roues, physique et réglages issus de car.js. |
| Entrée/sortie | Contrôleur à étapes, portière conducteur et pose procédurale par IK ; dernier commit examiné af6ae980. Les étapes et courbes sont reprises du prototype Three.js. |
| Circulation | Réseau routes.bin, voies, suivi IDM, choix aux intersections et stationnement. Historique : 35 roulantes et 14 garées. Déplacements des voitures par transformation cinématique, distincts de la S600 Chaos. |
| Piétons | Déplacements sur les bords du réseau routier et modèles Manny/Quinn ; historique : cible de 70. |
| Lumière | Soleil/ciel/brume et rendu rapprochés du prototype ; bascule U pour l'ancien éclairage Unreal. |
| Végétation | Mobilier/plantes instanciés, palmiers des boulevards et touffes de gazon ; les derniers arrondis des terre-pleins sont documentés. |
| Vérification | CasaTest, tours de captures et parcours de conduite ; comparaisons enregistrées dans game/comparaisons. |

Les planches comparaison_rue.jpg et jeu_essai1_zoom.jpg ont été regardées : elles montrent la continuité du décor et une séquence d'entrée en voiture. Elles ne constituent pas un test de collision ou de fluidité en direct.

## 4. Défauts et risques à traiter

### Priorité 1 — déplacements et collisions

- Le dernier Jeu.log consulté répète « CasaPieton_7 is stuck and failed to move » contre un HierarchicalInstancedStaticMesh. C'est un blocage concret à reproduire, pas une supposition sur le moteur.
- L'historique de conduite décrit des chutes aux extrémités des terre-pleins et des routes sous la plateforme de Megarama. Des corrections existent : 634 bandes de plancher de sécurité dans le journal et exclusion de tronçons fermés. Il faut retester ces mêmes endroits ; le plancher limite les chutes mais ne prouve pas que la géométrie de collision est correcte.
- La sortie côté passager ne dispose pas encore d'une portière équivalente selon l'historique. L'entrée/sortie doit être vérifiée sur terrain incliné, près d'un mur, interrompue, et des deux côtés.
- Les voitures du trafic sont déplacées sans sweep dans CasaCirculation.cpp. La présence d'un freinage IDM ne garantit pas l'absence de pénétration contre les obstacles ou aux intersections.

### Priorité 2 — rendu stable et performances mesurées

- lancer_jeu.ps1 signale un plantage DXGI_ERROR_DEVICE_HUNG avec les ombres virtuelles et impose des ombres classiques / qualités réduites. DefaultEngine.ini conserve les ombres virtuelles activées : deux chemins de lancement peuvent donc donner des résultats différents.
- Le script de lancement arrête tous les processus UnrealEditor avant de démarrer. Ne pas l'utiliser sans vérifier les travaux non sauvegardés dans un éditeur ouvert.
- CasaInstances charge le fichier d'instances et les meshes de manière synchrone, puis crée jusqu'à 40 composants par passage de 0,25 s. Ce budget compte des composants, pas des instances ni des millisecondes : il ne prouve pas l'absence d'à-coups.
- Pas de nouveau benchmark dans cette étude. Établir temps d'image médian, p95/p99, longues images, mémoire GPU et temps de chargement sur un trajet fixe, à résolution et lumière constantes.

### Priorité 3 — sauvegarde et jeu distribuable

- Les données Donnees/instances.bin, routes.bin, sol.bin et lumiere.ini sont lues depuis ProjectDir à l'exécution. Aucune règle explicite de staging de Donnees n'a été trouvée dans Config/Source : la présence de ces fichiers dans un exécutable livré reste à valider.
- Les chargements de meshes/animations par chemins construits imposent aussi de contrôler leur inclusion au cook. Jouer via UnrealEditor.exe -game n'est pas un test d'une build empaquetée.
- Les lecteurs binaires vérifient peu les tailles et compteurs avant leurs copies mémoire. Prévoir un rejet propre des fichiers tronqués ou incompatibles.
- Les avertissements HLOD observés dans le journal ne prouvent pas une panne en jeu, mais doivent être vérifiés pendant la validation du streaming et du cook.

### Systèmes encore partiels ou à porter

Feux/priorités du trafic, habitants définitifs, carte M, klaxon/clignotants, possibilité de prendre les voitures du trafic, sons moteur et ambiance complets, météo, missions et autres interactions. La police reste hors priorité conformément au dernier choix documenté. Ne pas considérer l'activation d'un plugin Water/PCG/PoseSearch comme la preuve qu'un système complet l'utilise déjà.

## 5. Ordre de reprise proposé

1. Sauvegarder l'état Unreal actif et fixer une source de vérité pour Source, Config, Content et Donnees ; conserver le prototype comme référence.
2. Reproduire le PNJ bloqué et les anciens points de chute sur un parcours court mosquée → corniche → Megarama → retour. Enregistrer captures et résultats.
3. Valider entièrement marche, conduite et entrée/sortie ; traiter les collisions réelles avant les nouveaux détails visuels.
4. Stabiliser un lancement commun, puis mesurer la fluidité sur ce même trajet et comparer les deux éclairages sans changer les autres variables.
5. Produire une build Windows de développement qui démarre hors éditeur avec sa ville, ses fichiers binaires et ses assets dynamiques.
6. Ensuite seulement compléter trafic/piétons, son et une première mission simple. Étendre le contenu quartier par quartier plutôt que multiplier les systèmes simultanément.

Critère du premier jalon : trajet aller-retour réalisable à pied et en S600, sans chute, blocage du joueur, entrée/sortie cassée ou erreur critique ; piétons capables de progresser ; compte rendu des performances et démarrage d'une build autonome.

## 6. Sources locales principales

- game/HISTORIQUE.md, sections Unreal du 12 novembre, notamment les dernières demandes utilisateur.
- game/tools/unreal/LISEZMOI.md : pipeline et conventions ; ses sections « suite » sont partiellement dépassées.
- game/docs/memoire_claude/unreal-migration.md et comparaisons/etude_videos_ia_gta_20261111/ETUDE.md : intention et plan initial, pas état actuel.
- Casa/Casa.uproject, Config/DefaultEngine.ini, Config/DefaultGame.ini, Source/Casa/*.
- game/tools/unreal/brancher_cpp.ps1 et lancer_jeu.ps1.
- Casa/Saved/Logs/Jeu.log, session du 12 novembre à 22:01 UTC.
- game/comparaisons/unreal_lumiere_20261112/comparaison_rue.jpg et unreal_entree_20261112/jeu_essai1_zoom.jpg.
