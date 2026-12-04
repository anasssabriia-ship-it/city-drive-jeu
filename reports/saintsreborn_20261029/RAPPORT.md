# SaintsReborn : inspection et possibilités de réutilisation

Inspection du 29 octobre 2026, pour le jeu Casablanca de ce dépôt.

**Conclusion : les apports les plus utiles sont l’instrumentation des performances,
le cache mémoire borné, les marqueurs de gameplay dans les GLB, la caméra à la
première personne et l’architecture d’un monde multijoueur.** Ils s’intègrent à
notre moteur Three.js/Electron et aux modèles existants par adaptation ciblée.

Le dépôt examiné est `/home/videtics/Documents/videtics/gitlab/SaintsReborn`
(majuscules), commit `6e304ec63c9983227059a3b79e419731761f0be0`, daté du
28 octobre 2026, message « Matchmaking: lobby merge back on ». Son état Git
était propre au début et après les contrôles. Aucune modification de ce dépôt,
du moteur du jeu Casablanca, de sa carte ou de ses GLB pendant cette inspection.
Seuls ce rapport, les scripts/rapports de contrôle et le journal ont été ajoutés.

## 1. Périmètre et nature du projet

Inventaire complet : **333 fichiers, 44 828 104 octets**, hors `.git` ; 159
fichiers de source et 65 710 lignes hors répertoires `third_party` pour les
extensions de programmation recensées. Ces chiffres incluent du code de
provenances différentes et ne signifient pas que chaque ligne a été validée.
Voir [inventory.json](inventory.json).

Lecture détaillée des interfaces et chemins pertinents : démarrage/build,
rendu et instrumentation, cache, réseau et monde partagé, caméra, mods,
outils de carte, export Blender/import GLB, éditeur, serveur gangs, installateur,
licences et limites documentées. Les tests autonomes décrits plus bas ont été
exécutés ; le jeu original et le rendu Direct3D ne l’ont pas été.

SaintsReborn est un port natif de Saints Row Xbox 360 : son build combine les
sources du dépôt, le SDK ReXGlue et du code généré depuis l’exécutable original
du propriétaire du jeu. `project/CMakeLists.txt` exige ce SDK et les sources
générées, absentes du clone. Les hooks manipulent des registres PowerPC et des
adresses mémoire du jeu. Ce n’est donc pas un moteur complet de monde ouvert
que l’on peut substituer à Three.js en copiant quelques dossiers.

Sources : [README](/home/videtics/Documents/videtics/gitlab/SaintsReborn/README.md:7),
[build principal](/home/videtics/Documents/videtics/gitlab/SaintsReborn/project/CMakeLists.txt:12),
[API des mods](/home/videtics/Documents/videtics/gitlab/SaintsReborn/modding/README.md:48).

## 2. Sélection priorisée pour notre jeu

Les priorités ci-dessous tiennent compte du travail déjà présent dans Casablanca.
P0 = utile pour diagnostiquer/traiter les ralentissements ; P1 = amélioration
concrète des outils ou du jeu ; P2 = chantier structurant ; P3 = référence ciblée.

| Priorité | Élément | Ce que l’on reprend | Adaptation | Intérêt concret |
| --- | --- | --- | --- | --- |
| P0 | Moniteur/profiler et essais A/B | Méthode et structure des relevés | JS/Electron et mesures GPU disponibles | Distinguer calcul, attente, chargement et rendu sur un vrai parcours |
| P0 | Cache LRU avec budget et invalidation | Algorithme et invariants | Ressources GLB/textures/collisions de notre jeu | Réduire le travail lors des retours dans un quartier sans laisser croître la RAM |
| P1 | Marqueurs GLB | Convention de métadonnées et outils d’auteur | Noms et types propres à Casablanca | Placer départs, voitures, missions et interactions avec nos modèles |
| P1 | Première personne | Comportement de caméra et réglages | Réécriture Three.js | Visite immersive à pied et vue conducteur |
| P1 | Scène JSON et édition | Données, références d’assets, historique | Schéma propre raccordé aux outils actuels | Des placements éditables et reproductibles avec collisions/options |
| P2 | Monde partagé/co-op | Autorité, snapshots, budgets, intérêt, interpolation | Portage et transport réseau à choisir | Base sérieuse pour un prototype multijoueur |
| P2 | Gangs et invitations | Domaine métier et une partie du JS/SQL | API, identité et écritures concurrentes à corriger | Équipes persistantes et rôles |
| P2 | Manifestes de contenu/mods | Identité, options, ordre, compatibilité | API JS/JSON, sans hooks mémoire | Ajouter des variantes et du contenu sans modifier main.js partout |
| P2 | Livraison d’assets | Hashes, reprise par étapes, préservation utilisateur | Pipeline de fabrication/livraison Electron | Détecter les fichiers incomplets et éviter des reconstructions inutiles |
| P3 | Densités, vagues, textures de secours | Règles de gameplay et petits algorithmes | Ajustements ciblés | Compléter ce qui manque après comparaison avec nos systèmes existants |

Les dix fiches, avec fichiers cibles et critères d’acceptation, sont dans
[candidates.json](candidates.json). **Aucun de ces portages n’est intégré au jeu.**

## 3. Performances : les éléments les plus utiles maintenant

### 3.1 Instrumenter le jeu réel

`perf_monitor.cpp` sépare cadence, durées d’image, temps de présentation,
attentes, activité des threads et mémoire. `profiler.cpp` échantillonne des
fonctions actives. `render_overlap.inc` prévoit un essai alterné on/off ; les
helpers natifs disposent aussi de modes de comparaison avec l’ancienne voie.
Certains helpers sont explicitement désactivés par défaut en attendant validation.

Notre jeu possède déjà `FrameTimings`, `game.profile`, les métriques de workers
et des microbenchmarks. La lacune principale reste la mesure en conditions
graphiques réelles : les optimisations CPU précédentes ne prouvent pas le gain
de FPS du parcours complet.

Reprise proposée : un rapport exportable de parcours avec p50/p95/p99, longues
images, chargements en cours, RAM/ressources, nombre de dessins/triangles et
mesure GPU asynchrone lorsqu’elle est disponible. Séparer un passage à froid,
un retour dans la même zone et les mêmes scènes avec une seule option changée.
Conserver une indication explicite lorsque le GPU ne peut pas être mesuré.

Le profiler Windows et ses suspensions de threads ne se copient pas dans le
navigateur. Les attentes actives et timers natifs de plafonnement FPS ne doivent
pas devenir des boucles bloquantes sur le fil JavaScript. Les pourcentages
historiques notés dans les sources du port ne prédisent pas ceux de Casablanca.

Sources : [moniteur](/home/videtics/Documents/videtics/gitlab/SaintsReborn/project/src/perf_monitor.cpp:119),
[profiler](/home/videtics/Documents/videtics/gitlab/SaintsReborn/project/src/profiler.h:1),
[essais A/B](/home/videtics/Documents/videtics/gitlab/SaintsReborn/project/src/render_overlap.inc:1),
[validation comparative](/home/videtics/Documents/videtics/gitlab/SaintsReborn/project/src/native_cull.inc:19),
[mesures actuelles](/home/videtics/Documents/videtics/gitlab/game/src/frameTimings.js:31).

### 3.2 Cache borné et invalidation correcte

La modification SDK contient un `ReadCache` LRU de plages immuables, limité en
octets, avec statistiques hits/misses. Les identifiants distinguent les fichiers
ouverts et la fermeture invalide leurs entrées ; un échec de cache ne casse pas
la lecture normale. Le démarrage choisit un budget et tient compte de la RAM.

Dans Casablanca, le streaming est surtout limité par distance (900/1 400 m).
Les GLB partagés sont retirés du cache quand leurs derniers utilisateurs sont
libérés. Un retour peut donc nécessiter de relire, analyser et préparer le même
modèle. Le worker rend la construction des BVH non bloquante, mais ne supprime
pas ce travail répété.

À adapter : budget en octets, coût observé de reconstruction, réutilisation des
ressources et invalidation par version/hash. Distinguer les caches de fichiers,
de géométries analysées, de textures GPU et de collisions : garder des octets
en RAM ne supprime pas automatiquement le décodage ou l’upload. Un cache de BVH
préparés est une extension possible, avec clé incluant géométrie, transformations,
options et version de bibliothèque ; il ne se trouve pas prêt à l’emploi ici.

Validation nécessaire : aller-retour entre quartiers, mémoire stabilisée,
compteurs de reconstruction et absence de ressource périmée après remplacement
d’un GLB. Ne pas transférer les tailles de cache du port sans mesure.

Sources : [cache SDK](/home/videtics/Documents/videtics/gitlab/SaintsReborn/patches/rexglue-sdk.patch:1555),
[budget](/home/videtics/Documents/videtics/gitlab/SaintsReborn/project/src/main.cpp:723),
[cache GLB actuel](/home/videtics/Documents/videtics/gitlab/game/src/city.js:573),
[streaming actuel](/home/videtics/Documents/videtics/gitlab/game/src/tiles.js:28).

### 3.3 Priorités et budgets de travail

Le planificateur `world.h` combine distance, cône de vision, ancienneté, modèle
déjà connu et budget. Il évite l’affamement des objets moins prioritaires et
réduit le débit sous pression. C’est d’abord un ordonnanceur de réplication
réseau, pas un ordonnanceur CPU déjà branchable dans notre jeu.

Ses principes peuvent guider le préchargement et la préparation des secteurs :
sol/collisions indispensables, direction de déplacement, visibilité et âge de
la demande. Notre chargement choisit actuellement le prochain secteur par
proximité, avec des files distinctes pour secteurs et monuments. Garder les
invariants de sécurité des collisions et ne pas retarder indéfiniment une demande.

Source : [priorités et budget](/home/videtics/Documents/videtics/gitlab/SaintsReborn/core/WhompaysCoop/world.h:652).

## 4. Outils de cartes : la reprise la plus concrète

### 4.1 Marqueurs Blender → GLB → Three

L’extension crée des objets vides avec `sr_type` et `sr_value`, puis exporte
avec `export_extras=True`. Le convertisseur lit ces extras, avec une convention
de nommage en secours. Les marqueurs sont séparés des triangles du décor.

**Chaîne vérifiée réellement pendant l’inspection** : enregistrement de
l’extension en mémoire dans Blender 5.0, création de trois marqueurs, export
GLB, puis lecture par notre version de `GLTFLoader`. Les extras arrivent dans
`Object3D.userData` avec les bons types/valeurs. Il n’est donc pas nécessaire
de porter leur parseur C++ pour lire nos propres marqueurs.

Application proposée : des types propres au jeu, par exemple `player_spawn`,
`vehicle_spawn`, `mission_start`, `interaction`, et des identifiants stables.
Garder les GLB détaillés et leurs matériaux ; lire seulement les métadonnées.
Cela peut compléter les placements déjà importés de Godot, sans remplacer cet
éditeur. Définir des références vers nos propres voitures/armes/missions, plutôt
que conserver les noms de véhicules internes de Saints Row.

Points de conversion à expliciter : Blender Z-up, GLB Y-up ; le convertisseur
Saints Row inverse ensuite X pour son monde gauche. Notre chargeur Three n’a
pas besoin de cette inversion. Les rotations `.srmap` sont en degrés, les
marqueurs internes du convertisseur en radians, et les primitives de l’éditeur
ont une origine au centre de leur base. Tester aussi échelle, pivot et sens
de regard, pas seulement la position.

Sources : [export des extras](/home/videtics/Documents/videtics/gitlab/SaintsReborn/tools/mapconv/blender/saints_reborn_map_exporter/__init__.py:95),
[lecture/marqueurs](/home/videtics/Documents/videtics/gitlab/SaintsReborn/tools/mapconv/src/gltf_import.cpp:129),
[miroir X](/home/videtics/Documents/videtics/gitlab/SaintsReborn/tools/mapconv/src/gltf_import.cpp:177),
[contrôle Three](glb-metadata.log).

### 4.2 Scène éditable, historique et outils de placement

L’éditeur distingue objets, marqueurs, textures et références de modèles.
Son fichier JSON contient un nom de format/version ; `SaveMap`/`LoadMap`
effectuent l’aller-retour. L’historique conserve jusqu’à 200 états des objets,
marqueurs et nom de carte. Il propose duplication, aimantation, rotation,
alignement au sol et bibliothèque d’assets.

Le cœur de scène et les formes sont exploitables comme référence de format
et de logique. L’interface complète utilise Win32, Direct3D 11, ImGui et
ImGuizmo : la porter telle quelle serait un chantier distinct. Le registre
d’assets repose en plus sur un Asset Viewer séparé, non livré dans ce clone.

Pour Casablanca, la voie raisonnable est de versionner/enrichir notre format
de placements et les outils Blender/Godot : références GLB, matrice/pivot,
collision, LOD et interactions. Le test de round-trip exécuté ici donne une
base de critères, pas la preuve que le schéma Saints Row convient sans adaptation.

Sources : [données de scène](/home/videtics/Documents/videtics/gitlab/SaintsReborn/tools/mapconv/editor/src/scene.h:19),
[sérialisation](/home/videtics/Documents/videtics/gitlab/SaintsReborn/tools/mapconv/editor/src/scene.cpp:302),
[historique](/home/videtics/Documents/videtics/gitlab/SaintsReborn/tools/mapconv/editor/src/app.cpp:149),
[dépendance Asset Viewer](/home/videtics/Documents/videtics/gitlab/SaintsReborn/tools/mapconv/editor/src/assetlink.h:1).

### 4.3 Le convertisseur de packs n’améliorerait pas nos GLB

Il part de modèles existants et de fichiers de carte du jeu original. Il
produit des formats Saints Row avec collisions Havok MOPP ; ce n’est pas un
outil image → 3D et ses données ne sont pas un MeshBVH Three compatible.

Son import retient la couleur de base, décode les images en RGB et ne conserve
pas le jeu complet de cartes PBR/alpha de nos modèles. La taille par défaut
est 256 px ; les UV du builder sont quantifiés et écrêtés au-delà de leur plage.
Une conversion complète serait donc contraire à notre recherche de fidélité.

À reprendre : séparation géométrie/marqueurs, contrôles d’export, avertissements
sur triangles dégénérés, relecture de sortie et vérification de couverture des
collisions. Garder notre format GLB et nos textures.

Sources : [matières/import RGB](/home/videtics/Documents/videtics/gitlab/SaintsReborn/tools/mapconv/src/gltf_import.cpp:80),
[UV quantifiés](/home/videtics/Documents/videtics/gitlab/SaintsReborn/tools/mapconv/src/build.cpp:141),
[template nécessaire](/home/videtics/Documents/videtics/gitlab/SaintsReborn/tools/mapconv/src/build.cpp:166),
[contrôles collisions](/home/videtics/Documents/videtics/gitlab/SaintsReborn/tools/mapconv/src/build.cpp:423).

## 5. Gameplay, caméra et monde vivant

**Première personne : candidat utile.** Le module prévoit marche, position des
yeux, véhicule, limites de rotation, offsets et retour à la caméra normale dans
les contextes incompatibles. Reprendre les comportements/configurations dans
`src/camera.js` et `src/player.js`, pas les adresses mémoire. Prévoir le masquage
du visage/cheveux, le near plane, les armes et les transitions. Ce n’est pas
un simple changement de FOV à annoncer terminé.

Source : [réglages première personne](/home/videtics/Documents/videtics/gitlab/SaintsReborn/core/FirstPerson/mod.ini:7).

**LivingStilwater : référence de population.** Le module coordonne densités,
plafonds, rayons d’apparition et conservation des véhicules après rotation de
caméra. Notre jeu a déjà 70 passants et ses limites de trafic, du stationnement,
des distances de disparition et des temporisations d’IA. Augmenter les compteurs
sans budget n’est pas une optimisation. Chercher plutôt une meilleure continuité
des véhicules/personnes et des réglages par zone avec les missions prioritaires.

Source : [densité/persistance](/home/videtics/Documents/videtics/gitlab/SaintsReborn/modding/mods/LivingStilwater/main.lua:33).

**Mode Zombies : logique de vagues/portes/achats.** Le code inclut progression,
compte à rebours, plafond d’ennemis, points, portes et armes murales. Notre jeu
a déjà une mission holdout, des ennemis et des récompenses : on pourrait ajouter
des règles de progression et des éléments de niveau, mais pas présenter les
vagues comme un système entièrement absent. Les hooks natifs du mode ne se
chargent pas dans notre jeu.

Sources : [mode](/home/videtics/Documents/videtics/gitlab/SaintsReborn/core/Zombies/zombies.cpp:334),
[holdout actuel](/home/videtics/Documents/videtics/gitlab/game/src/missions.js:513).

**Personnalisation et musique : chantier secondaire.** Les curseurs de corps,
styles de déplacement et expressions pilotent les banques/rigs du jeu original.
Ils n’apportent pas automatiquement d’animations à notre personnage. Le lecteur
musical utilise MCI Windows et les playlists du jeu : pour nos sons, reprendre
les fonctions produit (playlist/volume), avec notre pile audio et nos propres
enregistrements. Les textures procédurales de l’éditeur peuvent servir de
secours/prototypage ; elles ne remplacent pas nos textures photographiques.

## 6. Multijoueur : bloc intéressant, portage important

Le fichier `net.h` contient un protocole de session séparé du jeu : séquences,
accusés, renvoi/ordre des messages fiables, snapshots non fiables, délais,
reconnexion et limites de file. Il inclut néanmoins Winsock et reste du C++.

`world.h` est plus directement générique : registre d’objets, autorité,
création/suppression fiables, mises à jour budgétées et contrôle de cohérence.
Il quantifie les positions à 2 cm autour d’une référence locale (portée limitée),
les rotations et vitesses. Les bandes près/milieu/loin sont à 20/10/2 Hz.
La vue et l’ancienneté entrent dans la priorité ; les passagers restent associés
à leur voiture. Il faut conserver l’origine locale pour une carte étendue.

L’intégration ajoute un tampon de snapshots, un délai ajusté au jitter et une
extrapolation bornée. Le trafic/piéton est généralement piloté par l’hôte ;
l’autorité de certains véhicules revient au joueur. Cela ne constitue pas,
à lui seul, un dispositif anti-triche complet.

Reprise conseillée : modèle de données et invariants, portés sur un transport
adapté à Electron/navigateur. Ne pas superposer aveuglément le renvoi UDP à un
transport déjà fiable. Démarrer avec deux joueurs, véhicule et objets simples,
puis piétons/missions. Les tests d’un protocole à 12 slots ne garantissent pas
12 joueurs fluides avec nos assets, ni une campagne synchronisée prête à livrer.

La documentation n’est pas homogène : le README du module parle encore de
deux joueurs et de versions anciennes, alors que `mod.ini` annonce 2.3.9 et
jusqu’à 12 joueurs. Retenir le commit, le protocole et les tests comme repères ;
la stabilité de toute l’intégration graphique n’a pas été vérifiée ici.

Sources : [session/réseau](/home/videtics/Documents/videtics/gitlab/SaintsReborn/core/WhompaysCoop/net.h:1),
[formats quantifiés](/home/videtics/Documents/videtics/gitlab/SaintsReborn/core/WhompaysCoop/world.h:84),
[cadences](/home/videtics/Documents/videtics/gitlab/SaintsReborn/core/WhompaysCoop/world.h:452),
[tampon et jitter](/home/videtics/Documents/videtics/gitlab/SaintsReborn/core/WhompaysCoop/coop.cpp:3174),
[version annoncée](/home/videtics/Documents/videtics/gitlab/SaintsReborn/core/WhompaysCoop/mod.ini:1).

## 7. Serveur de gangs : base réutilisable avec limites reproduites

Ce dossier est le candidat le plus proche de notre environnement JavaScript :
Cloudflare Worker, schéma SQL et shim D1 sur SQLite Node. Création de gangs,
appartenance, propriétaire/admin/membre, invitations et messages sont présents.
Les requêtes SQL lues utilisent des paramètres et les contrôles de rôle de
base testés fonctionnent. Le protocole binaire DemonWare sert à l’ancien jeu ;
notre client n’en a pas besoin pour utiliser ces concepts métier.

**Constats à traiter avant réutilisation :**

1. Les lectures de classement renvoient une liste vide ; les écritures de
   statistiques sont seulement journalisées dans ce chemin. Pas de leaderboard
   fonctionnel à annoncer comme livré.
2. Le compte est associé à une clé au premier login. La clé erronée d’un compte
   déjà enregistré est refusée (test passé), mais ce n’est pas une vérification
   d’identité Epic côté serveur. Le PUID arrive aussi par un en-tête client.
3. **Course reproduite localement : deux créations simultanées pour un même
   compte ont toutes deux répondu OK et produit deux appartenances.** Le contrôle
   préalable « déjà membre » n’est pas atomique avec les insertions ; le schéma
   n’interdit pas l’appartenance à deux équipes. Corriger l’invariant en stockage
   et l’écriture composée, pas seulement ajouter un contrôle dans l’interface.
4. La limite de corps de 64 Kio est présente. Aucune politique complète de
   limitation de débit, expiration des sessions et purge des journaux n’est
   visible dans ce service ; prévoir ces éléments pour une exploitation publique.

La course a été observée via le shim SQLite du dépôt, en mémoire, sans réseau.
Ce n’est pas une attaque d’un service déployé ni une validation exhaustive de D1.

Sources : [création non atomique](/home/videtics/Documents/videtics/gitlab/SaintsReborn/server/gangs/worker.js:202),
[schéma](/home/videtics/Documents/videtics/gitlab/SaintsReborn/server/gangs/schema.sql:1),
[stats incomplètes](/home/videtics/Documents/videtics/gitlab/SaintsReborn/server/gangs/worker.js:333),
[identité/clé](/home/videtics/Documents/videtics/gitlab/SaintsReborn/server/gangs/worker.js:392),
[preuve locale](server-tests.log).

## 8. Mods et distribution

Le mod loader sépare manifeste, options, fichiers, scripts et code natif ; la
distinction changements cosmétiques/gameplay sert aux sessions en ligne. On
peut en adapter les contrats sous forme de données/API JS, avec une isolation
des erreurs. Le système de hooks mémoire, MinHook et registres PowerPC ne
convient pas à notre application. L’installation de Lua n’est pas un prérequis
pour reprendre la méthode.

L’installateur Rust possède contrôle SHA256, reprise de téléchargement,
étapes dépendant d’empreintes, progression et conservation des données
utilisateur. La valeur pour nous concerne la fabrication/livraison de gros
assets et la vérification des versions. Notre application Electron peut garder
son packaging ; aucun besoin identifié de porter tout l’installeur Rust ou
la chaîne de recompilation Xbox.

Sources : [contrat mods](/home/videtics/Documents/videtics/gitlab/SaintsReborn/modding/README.md:28),
[compatibilité en ligne](/home/videtics/Documents/videtics/gitlab/SaintsReborn/modding/README.md:206),
[téléchargement vérifié](/home/videtics/Documents/videtics/gitlab/SaintsReborn/installer/src/report.rs:309),
[étapes d’installation](/home/videtics/Documents/videtics/gitlab/SaintsReborn/installer/README.md:7).

## 9. Licences, données et éléments à écarter

La racine déclare Apache-2.0 et un NOTICE attribuant le projet à **Saints Reborn
by Whompay**. Pour une reprise couverte par cette licence, conserver licence et
attributions pertinentes, et identifier les modifications lors d’une diffusion.
Le [texte officiel Apache, section 4](https://www.apache.org/licenses/LICENSE-2.0)
confirme ces conditions. Cela ne règle pas la provenance de chaque fichier.

L’extension Blender déclare **GPL-3.0-or-later** dans son manifeste, à distinguer
de la licence racine ; clarifier son périmètre avant de copier son implémentation.
Le patch SDK relève des notices BSD du SDK ; les bibliothèques tierces ont leurs
propres textes. Le rapport technique ne vaut pas validation globale des droits.

Le README affirme ne livrer aucune donnée du jeu. L’inventaire trouve néanmoins
des banques binaires dans le module de personnages : sa propre documentation
évoque des formes/expressions SR2 et des modules adaptés du SR Tweak Menu.
Ce constat exige une vérification de provenance ; il ne permet pas de traiter
ces fichiers comme une bibliothèque d’assets librement réutilisable. Ne pas
les importer dans Casablanca sur la seule foi du LICENSE racine.

Il n’y a pas de catalogue de bâtiments, voitures et animations GLB prêt à
prendre : le GLB de démonstration est une arène simple. L’éditeur demande les
assets de la copie du jeu et un Asset Viewer distinct. Les banques corporelles,
le vêtement `.morph_xbox2`, les fichiers extraits/générés du jeu original,
logos/marques et enregistrements audio ne sont pas sélectionnés pour notre jeu.

Les patchs de recompilation PowerPC, rendu Xenos/D3D12, buffers GPU/fences,
skinning SIMD lié au format invité, PGO et patch « Unlock FPS » répondent à ce
port précis. Aucun gain automatique pour Three.js à attendre d’une copie.
Notre application utilise déjà requestAnimationFrame, son propre traitement
du delta et des sous-pas de physique ; le patch 60 FPS ne s’y applique pas.

Sources : [licence](/home/videtics/Documents/videtics/gitlab/SaintsReborn/LICENSE:90),
[notice](/home/videtics/Documents/videtics/gitlab/SaintsReborn/NOTICE:1),
[manifeste Blender](/home/videtics/Documents/videtics/gitlab/SaintsReborn/tools/mapconv/blender/saints_reborn_map_exporter/blender_manifest.toml:9),
[provenance corps](/home/videtics/Documents/videtics/gitlab/SaintsReborn/core/SaintsRebornCharacter/body_gender.lua:1),
[état personnalisation](/home/videtics/Documents/videtics/gitlab/SaintsReborn/core/SaintsRebornCharacter/README.md:1),
[tiers](/home/videtics/Documents/videtics/gitlab/SaintsReborn/THIRD_PARTY_NOTICES.md:1).

## 10. Contrôles exécutés et portée des résultats

| Contrôle | Résultat | Limite |
| --- | --- | --- |
| `world_test.cpp`, graines 12345/7/42 | 60 contrôles par graine, aucun échec | Simulation autonome, pas d’intégration graphique |
| `net_test.cpp`, mêmes graines | 27 contrôles par graine, aucun échec | Réseau simulé ; en-tête POSIX d’adaptation des adresses Winsock, aucune socket réelle |
| Build du convertisseur | Bibliothèque et exécutable compilés sur Linux avec GCC/G++ | Compilation manuelle, CMake absent du PATH utilisé ; pas de pack complet sans les templates du jeu |
| Import d’arène + MOPP | 192 triangles, 4 matériaux, 26 marqueurs ; clés couvertes pour 1/32/257 éléments | Pas de test du moteur Havok en jeu |
| Cœur de l’éditeur | 0 face erronée sur 180 ; JSON identique, 10 objets/6 marqueurs/6 textures | Interface Direct3D non lancée ; export de pack volontairement ignoré sans game data |
| Extension Blender | GLB exporté avec 3 marqueurs et valeurs conservés | Module enregistré en mémoire, pas installé dans le profil ; pas d’export de pack |
| Notre GLTFLoader | Extras récupérés en userData, conversion de position vérifiée | Petit modèle de test sans textures complexes |
| Serveur gangs | 10 contrôles de base passés ; course concurrente reproduite | SQLite en mémoire ; aucune connexion Cloudflare/Epic, ni audit de sécurité exhaustif |

261 résultats PASS des suites monde/réseau correspondent à 87 contrôles sur
trois graines, **pas à 261 fonctionnalités distinctes garanties en jeu**.
Les scripts de contrôle additionnels sont dans ce dossier ; les binaires,
objets de compilation et fichiers de test générés restent sous
`/tmp/codex_saintsreborn_audit_20261029/`. Seuls les journaux sont conservés dans
le dépôt du jeu. Aucun téléchargement de SDK, aucune donnée propriétaire
recherchée/extrait, aucun service déployé et aucune session multijoueur réelle.

La README générale, celle du co-op et des modules expérimentaux ne donnent pas
toujours le même niveau de maturité. Les tests exécutés renforcent la confiance
dans des cœurs autonomes ; ils ne valident pas toutes les affirmations du projet.

## 11. Ordre de travail recommandé

1. **Rapport de performance en parcours réel**, avec mesures chaud/froid et A/B.
   C’est ce qui permettra d’investir ensuite dans le véritable coût dominant.
2. **Cache de ressources mesuré et borné**, avec invalidation et aller-retour
   entre secteurs comme scénario de contrôle ; ajouter des collisions préfabriquées
   seulement après définition d’une clé de validité fiable.
3. **Marqueurs de gameplay dans nos GLB**, en complétant Blender/Godot ; petit
   prototype avec un départ, une voiture et une interaction, sans toucher aux PBR.
4. **Première personne**, comme amélioration de visite et de conduite.
5. **Prototype co-op séparé**, puis seulement gangs/services persistants si ce
   mode fait partie du produit souhaité.

Ce plan conserve les modèles et pipelines actuels. Les composants ont été
sélectionnés et vérifiés à la portée décrite ; aucune intégration n’a été
effectuée à l’issue de cette inspection.

## 12. Reproduire les contrôles locaux

Les scripts additionnels n’ouvrent pas de serveur et ne contactent aucun service.
Leur chemin source par défaut est celui du clone examiné.

```sh
/home/videtics/.local/node/bin/node --experimental-default-type=module reports/saintsreborn_20261029/check_server.mjs
blender -b --factory-startup --python reports/saintsreborn_20261029/check_blender_export.py
/home/videtics/.local/node/bin/node --experimental-default-type=module reports/saintsreborn_20261029/check_glb_metadata.mjs
```

Le dernier contrôle lit le GLB généré par le contrôle Blender, conservé dans
le dossier temporaire d’audit. Le serveur utilise le shim `node:sqlite` du clone
avec une base en mémoire ; Node 22 affiche un avertissement expérimental.

Pour les tests C++ autonomes, la suite monde se compile avec G++ C++20 sur ce
clone. Le test réseau a été compilé avec `-pthread` et un `winsock2.h` temporaire
contenant uniquement `sys/socket.h`, `netinet/in.h` et `arpa/inet.h` : ce pont
porte les types d’adresses du simulateur, pas une pile réseau Windows.

Le cœur mapconv a été compilé en C++17 (build/chunk/collision/geometry/
gltf_import/peg/vpp), `puff.c` compilé en C avec GCC puis lié aux autres objets.
`check_mapconv.cpp` se lie à cette bibliothèque et prend le chemin du GLB en
argument. Le test de l’éditeur se lie à ce même cœur avec `scene.cpp` et
`textures.cpp`, plus les chemins d’en-têtes editor/src, editor/third_party,
src et third_party. Ses sorties sont créées sous le répertoire temporaire,
sans argument de packfiles. Aucun exécutable du jeu original n’est nécessaire
à ces contrôles partiels.
