"""Publish the study from its captured evidence, with explicit confidence limits."""
from pathlib import Path
import json,hashlib
ROOT=Path(__file__).resolve().parents[2];OUT=ROOT/'render-backups/freeze_study_20261109'
def read(name):return json.loads((OUT/name).read_text())
h=read('hitch-analysis.json');t=read('traffic-probe.json');a=read('asset-analysis.json');v=read('variant-analysis.json')['summary'];hist=read('historical-analysis.json');system=read('system-snapshot.json')
d=h['today'];recent=h['recent_after20UTC'];bycar={r['url']:r for r in t['assets']}
traffic_table='\n'.join(f"| {Path(r['url']).stem} | {r['near']['triangles']:,} | {r['far']['triangles']:,} | {r['far']['attributeBytes']/1048576:.2f} Mio |"for r in sorted(t['assets'],key=lambda r:-r['far']['triangles'])[:10])
trans_table='\n'.join(f"| {Path(r['url']).stem} | {', '.join(m['name'] for m in r['transmissiveNear'])} | {'oui' if r['transmissiveFar'] else 'non'} |"for r in t['assets']if r['transmissiveNear'])
zone_table='\n'.join(f"| ({r['x']}, {r['z']}) | {r['residentIfSpawnDirectlyHere']} | {r['residentByInitialDistanceOrAlways']} | {r['referenceUniqueImageGpuBytes']/1048576:.0f} Mio |"for r in a['positions'])
ab_table='\n'.join(f"| {r['name']} | {r['stats']['fps']:.1f} | {r['stats']['p99Ms']:.1f} ms | {r['stats']['worstMs']:.1f} ms | {r['stats']['over100ms']} |"for r in hist['runs']if r['name']in ['ab_jpeg_1','ab_jpeg_2','ab_ktx2_1','ab_ktx2_2'])
stale='\n'.join('- '+u for u in v['lod_stale_source'])
body=f'''# Étude approfondie des blocages de City Drive

Étude du 9 novembre 2026, projet `/home/videtics/Documents/videtics/gitlab/game`.
Symptôme confirmé par l’utilisateur : toute l’image se fige, à plusieurs endroits précis.

Le diagnostic principal est un blocage de la chaîne de rendu, aggravé par plusieurs mécanismes de gestion des ressources. Les collisions et les calculs du personnage ne sont pas les premiers responsables dans les accrocs qui peuvent être attribués. La cause native exacte de chaque attente GPU/pilote reste à mesurer : un chronométrage de `graphics.render()` mesure une durée côté CPU, qui peut inclure des attentes du pilote, et pas un temps GPU pur.

Des défauts et coûts importants sont reproduits dans le code actuel. Ils expliquent pourquoi un fichier de quelques Mo ou une scène apparemment déjà chargée peuvent encore provoquer des à-coups. Les voitures récentes constituent des aggravations possibles du jeu actuel ; elles ne peuvent expliquer seules les accrocs archivés avant leur intégration.

## 1. Ce qui a réellement été étudié

- {h['all']['records']:,} accrocs issus de sept journaux datés du 2 au 9 novembre, sauvegardés avant analyse ; {len(h['parse_errors'])} ligne illisible.
- {d['records']} événements datés du 9 novembre, de {d['first']} à {d['last']}.
- {recent['records']} événements du 9 novembre après 20 h UTC, dont {recent['loading_flags'].get('not_loading',0)} sans chargement de tuile/monument signalé.
- Configuration actuelle évaluée jusqu’avant la création du renderer : {a['definitions']} placements de monuments/bâtiments, {v['sources']} sources distinctes ; ajouts Godot, déplacements conditionnels et catalogue LOD inclus.
- Exécution CPU des vrais traitements de géométrie pour les {t['assetCount']} modèles du trafic, avec leurs fichiers réels et les matériaux PBR réels.
- Quatre profils CPU historiques et les rapports de trajets/A-B existants ; dates et limites conservées.
- Inspection du moteur Three.js 0.160 réellement installé, des matériaux, du chargement, de la mémoire, des collisions et de la boucle principale.

La reproduction CPU ne décode pas les pixels : elle conserve les dimensions réelles PNG/JPEG et utilise une couleur moyenne blanche de remplacement. Cela conserve les comptes de triangles/buffers et les branches de matériaux testées ; ce n’est ni un rendu visuel ni un benchmark GPU. L’éclairage, les couleurs, les modèles et le code exécuté par le jeu n’ont pas été modifiés par cette étude.

Aucune nouvelle partie n’a pu être profilée sur le GPU depuis cet environnement : `/dev/dri` et `/dev/nvidia0` ne sont pas exposés. Les anciennes tentatives Electron dans cet environnement échouaient sur la sandbox. Les valeurs de FPS ci-dessous proviennent donc uniquement des anciens rapports, et les reproductions nouvelles sont explicitement CPU.

## 2. Les journaux désignent le rendu

Sur les {d['records']} accrocs du 9 novembre :

- {d['over1s']} dépassent une seconde et {d['over5s']} dépassent cinq secondes ; maximum {d['hitch_ms']['max']/1000:.3f} s.
- {d['profiled_records']} ont un profil de la boucle qui couvre au moins 60 % de l’intervalle observé. Ce seuil est un filtre diagnostique, pas une preuve causale.
- Dans ces événements, le rendu est la plus grosse section {d['dominant_section_counts']['render']} fois, les tuiles {d['dominant_section_counts'].get('tiles',0)} fois.
- Dans {d['render_dominates_60percent_of_interval']} événements, l’appel de rendu représente à lui seul au moins 60 % de l’intervalle.
- {d['loading_flags']['not_loading']} événements indiquent aucune tuile/monument en chargement. Ce drapeau ne couvre pas le premier envoi des buffers au GPU, les shaders, ni les nouveaux objets du trafic.
- {d['dominant_section_counts']['outside_callback_or_missing_profile']} événements restent insuffisamment attribués : travail entre deux callbacks, compteurs remis à zéro, GC, ordonnancement, attente du pilote ou préparation asynchrone.

Exemple particulièrement net : le 9 novembre à 00:06:36 UTC, près de (-4235, 1180), intervalle de 8 332 ms ; section `render` de 8 317,4 ms et total profilé de 8 328,3 ms. Les drapeaux de chargement sont faux. Un autre événement près de (-4196, 1285) contient 7 106,4 ms dans le rendu, avec swap enregistré à 8 192 Mio.

Ce sont des temps passés dans l’appel de rendu côté CPU. Ils ne prouvent pas que les shaders ont effectué huit secondes de calcul sur la carte graphique. Un pilote bloqué, une allocation, une compilation, un transfert ou un GPU en attente peuvent immobiliser cet appel.

Les événements ne couvrent que les images au-delà du seuil du journal. Impossible de déduire leur fréquence réelle, un FPS moyen de la journée, ou une probabilité de blocage par quartier à partir de ces seuls enregistrements. Les positions sont arrondies ; la vitesse consignée est celle de la voiture, même en mode piéton : une vitesse nulle en mode piéton ne suffit pas à prouver l’immobilité du personnage.

![Synthèse des observations](render-backups/freeze_study_20261109/analyse_blocages.png)

## 3. Coût caché confirmé : certaines vitres redessinent la scène opaque

Fichiers : `src/traffic.js:688`, `src/carGltf.js:29` et `node_modules/three/src/renderers/WebGLRenderer.js:1403` / `:1428`.

Les matériaux suivants conservent `transmission=1` dans les objets réellement préparés par le chargeur :

| Modèle | Matériaux transmissifs proches | Effet conservé au loin |
|---|---|---|
{trans_table}

Dans cette version de Three.js, dès qu’un matériau transmissif visible existe, `renderTransmissionPass()` redessine les objets opaques dans une cible supplémentaire avant le rendu normal. La cible utilise la taille du drawing buffer, quatre échantillons MSAA en WebGL2 et des mipmaps ; les matériaux double face peuvent ajouter une passe arrière et une nouvelle génération de mipmaps.

Ce coût ne concerne donc pas seulement quelques triangles de vitre. Une voiture peut déclencher une passe de la ville opaque entière. Ce n’est pas obligatoirement un doublement du temps total : ombres, transparence et post-traitement ont aussi leur propre coût. En revanche, le travail supplémentaire est certain dans ce chemin du moteur.

Point important : la Civic et la Fusion gardent cette transmission jusque dans leur représentation lointaine. L’A45 la garde dans sa représentation proche. Le système lointain réutilise le matériau de la première pièce vitrée, au lieu de choisir systématiquement un vitrage bon marché. Aucun matériau transmissif n’a été trouvé dans le catalogue statique de monuments audité : ce mécanisme est bien présent dans les voitures actuelles, et ne doit pas être confondu avec la simple transparence alpha des autres fenêtres.

La cible et les variantes de shader correspondantes ne sont pas réellement dessinées par la précompilation actuelle. Leur première utilisation peut ajouter un coût de démarrage. Le surcoût régulier et la création de cette passe sont démontrés par le code ; leur part exacte dans chaque gel reste à mesurer sur GPU.

Correction prioritaire à préparer : vitrage lointain sans transmission physique, en conservant teinte, transparence et reflets appropriés. Pour un éventuel véhicule de premier plan conservant la réfraction, initialiser et mesurer ce chemin pendant le chargement. Comparer les mêmes vues pour valider l’apparence.

## 4. Le trafic lointain réduit les dessins, pas les triangles

Fichiers : `src/traffic.js:651` et `:688`. Résultat exact de la reproduction : pour les 59 modèles, le nombre de triangles du proche et du lointain est identique.

| Modèle | Triangles proches | Triangles lointains | Attributs du lointain |
|---|---:|---:|---:|
{traffic_table}

`farModel()` fusionne peinture, vitres et reste en quelques morceaux, mais ne décime aucune géométrie. Les attributs de couleur par sommet et de finition peuvent même rendre ses buffers plus gros que ceux du modèle proche. Réduire les appels de dessin est utile ; cela ne constitue pas un niveau géométrique simplifié.

La flotte préparée conserve environ {sum(r['retainedGeometry']['cpuBackingBytes']for r in t['assets'])/1048576:.1f} Mio de buffers géométriques CPU dans le chemin testé, en comptant les géométries de base, proches et lointaines par identité. Cela exclut textures, colliders, matériaux, surcoûts JS et copies du pilote. Ces buffers sont partagés entre exemplaires d’un même modèle : il ne faut pas multiplier ce poids mémoire par chaque voiture affichée. Le travail de dessin des triangles, lui, se répète pour chaque exemplaire visible.

Le jeu vise 35 voitures mobiles et 14 stationnées avant les ajouts particuliers ; les enregistrements comportent parfois davantage de véhicules. Plusieurs modèles à 50 000–95 000 triangles dans le lointain peuvent donc charger fortement une scène qui contient déjà les bâtiments et leurs ombres.

Les copies légères livrées dans Téléchargements ne sont pas les fichiers exacts finalement chargés par le jeu. Actuellement, `assets/cars/mercedes_a45.glb` pèse {bycar['assets/cars/mercedes_a45.glb']['diskBytes']/1e6:.2f} Mo et la S600 {bycar['assets/cars/mercedes_s600.glb']['diskBytes']/1e6:.2f} Mo. Le chargeur déquantifie les attributs en Float32, puis le trafic passe en triangles non indexés et crée ses variantes. Le poids du GLB ne correspond donc pas au poids des buffers en fonctionnement.

Correction recommandée : de vrais LOD géométriques préparés hors du jeu pour les voitures lourdes, puis un modèle très léger au loin. Les valeurs cibles devront être fixées selon la taille à l’écran et les silhouettes ; pas de réduction uniforme du véhicule utilisé de près. Mesurer séparément appels de dessin, triangles et qualité d’image.

## 5. La préparation GPU actuelle est incomplète

Fichiers : `src/main.js:905`, `:944`, `:1153` ; `src/tiles.js:183`.

Le jeu fait déjà plusieurs choses utiles : envoi des textures avant affichage, attente entre textures, compilation asynchrone des shaders et préparation de leurs uniformes. Mais `renderer.compileAsync()` prépare des matériaux/programmes ; son implémentation ne réalise pas le dessin ni l’envoi des buffers géométriques comme le ferait un vrai `renderBufferDirect()`.

Le groupe de préchauffage du trafic n’est jamais réellement rendu pendant ce préchauffage. Les premières géométries visibles, certaines variantes de profondeur/ombres, la réfraction et ses cibles peuvent donc encore être initialisées pendant le jeu. Cela correspond à une famille de blocages qui peut apparaître sur un premier passage dans une zone ou au premier modèle rencontré, sans drapeau « chargement de quartier ».

Les budgets actuels ne sont pas des garanties strictes : attendre après une texture ou tester les six millisecondes entre deux groupes ne coupe pas une unique opération déjà longue. Un envoi de gros buffer, une texture, une fusion ou une interrogation d’un programme peuvent dépasser ce budget à eux seuls. La limite de quatre secondes autour de `compileAsync` ne supprime pas une compilation en cours.

Les nombreux cas sans `newPrograms` ne suffisent pas à innocenter le pilote : ce compteur ne mesure ni VBO, ni VAO, ni cibles de rendu, ni attente native. Il est aussi enregistré dans une fenêtre imparfaitement alignée avec l’intervalle qui vient de bloquer.

Correction recommandée : mesurer les premières utilisations réelles et préparer progressivement les géométries ainsi que les variantes réellement dessinées. Préserver les conditions de la scène finale, éviter un grand dessin unique de tout le quartier, et subdiviser les plus gros éléments si une opération isolée reste trop longue.

## 6. Défaut de comptage mémoire reproduit

Fichiers : `src/main.js:905`, `src/sceneResources.js:59`, `src/memoryCache.js`.

Après l’envoi au GPU, le jeu ferme les ImageBitmap pour libérer les pixels décodés. C’est une optimisation utile. Mais `estimateSceneBytes()` utilise ensuite `image.width` et `image.height` pour estimer également la texture GPU. Ces dimensions deviennent nulles après fermeture pour les images non KTX2.

Reproduction CPU du cas d’une texture RGBA8 2048² avec mipmaps : estimation totale de cache {t['closedBitmapCacheAccounting']['estimateBeforeClose']:,} octets avant fermeture, puis {t['closedBitmapCacheAccounting']['estimateAfterClose']:,} après dimensions remises à zéro. Une texture de ce format déjà envoyée au GPU représenterait encore environ {t['closedBitmapCacheAccounting']['expectedStillResidentGpuBytes']/1048576:.2f} Mio hors surcoûts du pilote. Cette allocation restante est une estimation théorique du format, pas une mesure GPU effectuée par le test CPU.

Ainsi, le budget de 256 Mio peut sous-estimer des ressources GPU. Il ne couvre de toute façon que les ressources inactives mises en cache, pas la scène active, les sources partagées, les familles de véhicules ou les empreintes conservées. Les entrées KTX2 ont une autre logique : il ne faut pas généraliser ce défaut à toutes les textures.

Correction recommandée : enregistrer les dimensions/formats et le coût GPU avant de fermer l’image, distinguer pixels CPU libérés et allocation GPU conservée, et maintenir une comptabilité par identité/propriétaire. Changer seulement la taille du cache ne répare pas le comptage.

## 7. Une autre conséquence de la fermeture des images casse le préchauffage

Fichier : `src/traffic.js:97`, `:138`, et autres décisions similaires dans `src/main.js:1377` / `:1398`.

Le code décide qu’une petite carte est une couleur plate avec `paint.map.image.width <= 32`. Pour un bitmap fermé, la largeur vaut aussi zéro : un vrai atlas de 512 px peut donc être classé comme une texture plate.

Reproduction sur l’Aventador réellement préparée : largeur initiale {t['lifecycle']['imageWidthBefore']} ; après fermeture {t['lifecycle']['imageWidthAfterClose']} ; atlas présent pendant le préchauffage, absent sur la peinture de l’exemplaire créé ensuite. Ce défaut change l’apparence et la variante de shader par rapport à celle préchauffée. Il n’explique pas à lui seul tous les gels, mais c’est une incohérence confirmée. L’Aventador n’est pas redirigée vers un GLB KTX2 dans le registre actuel.

Correction recommandée : utiliser une métadonnée durable sur la taille/type de texture ou une classification explicite, indépendante de l’état de vie du bitmap. Réutiliser cette même décision dans préchauffage, trafic, missions et police.

## 8. Des ressources propres aux véhicules ne sont pas explicitement libérées

Fichiers : `src/traffic.js:187`, `:474` ; `src/car.js:190` ; `src/main.js:1418`.

Le retrait ordinaire d’une voiture du trafic enlève son groupe mais n’émet aucun `dispose()` sur sa peinture propre dans la reproduction. Les géométries du trafic sont partagées et doivent bien rester en place ; les matériaux réellement possédés par un exemplaire demandent un traitement différent.

`Car.dent()` clone la géométrie des morceaux de carrosserie pour les déformer. Sur une S600 physique issue du trafic, la reproduction crée {t['dentLifecycle']['ownedClonedGeometries']} géométries propres représentant {t['dentLifecycle']['ownedGeometryBytes']/1048576:.2f} Mio de buffers géométriques, hors copies de repos et pilote. L’appel observé prend {t['dentLifecycle']['dentCpuMs']:.1f} ms dans cet échantillon CPU unique ; ce n’est pas un temps garanti ni une mesure en jeu. La suppression actuelle retire le véhicule de la liste, mais n’émet aucun événement de libération sur ces géométries propres.

Le défaut de nettoyage explicite est confirmé ; le volume de fuite GPU réel après une longue partie reste à mesurer. Les références de rendu et objets graphiques ont un cycle de vie qui ne se confond pas avec le ramasse-miettes JS.

Attention à la correction : `Traffic.detach()` transfère une peinture à une voiture physique, et une entrée annulée peut rendre ce même véhicule au trafic. Ajouter aveuglément `dispose()` dans tous les retraits pourrait détruire une ressource encore utilisée. Il faut différencier suppression définitive, transfert et restauration, puis libérer les seules géométries/matériaux possédés.

## 9. Pourquoi les mêmes secteurs peuvent être touchés

Le catalogue statique reproduit les placements actuels. À titre d’inventaire, sans visibilité caméra ni mesure VRAM :

| Position | Modèles résidents estimés si départ sur place | Après arrivée depuis le départ par défaut | Images GPU, référence par fichiers du second cas |
|---|---:|---:|---:|
{zone_table}

Le modèle d’inventaire utilise le rayon de chargement 900 m ; l’hystérésis peut garder des éléments jusqu’à 1 400 m après déplacement. Les nombres ne sont pas des appels de dessin. Les montants d’images sont des estimations RGBA8 avec mipmaps ou BC7 de référence, sans déduplication entre fichiers et sans copies du pilote ; les matériaux partagés peuvent modifier les totaux. Coupes de terrain, déformations, éléments procéduraux et visibilité réelle ne sont pas simulés.

Près de Mégarama : Opra, parking et voitures de parking, halle et promenade peuvent être présents ensemble. Vers Azur/Bab Atlas : plusieurs modèles autour de 200 000–250 000 triangles se recouvrent dans le rayon. Vers Calypso/Nassa/Val d’Anfa : le jardin Nassa représente 658 555 triangles dans sa scène source et environ 83 Mio d’images GPU de référence ; Val d’Anfa représente 488 458 triangles en comptant les instances de la scène source. Ce n’est pas le nombre de triangles effectivement rendus dans une vue donnée.

Le jardin Nassa n’a pas de LOD de bâtiment associé dans le catalogue courant. Les clubs corniche 2–5 représentent chacun environ 40 Mio d’images non KTX2 de référence. Ces contenus sont des cibles concrètes pour des LOD et une compression de textures adaptée, avant une baisse générale de la qualité visuelle.

{a['alwaysUnion']} placements sont retenus par la politique « toujours » dans la configuration par défaut : {a['alwaysHeight']} par hauteur et {a['alwaysSpawn']} par proximité/bornes du départ. Les grandes emprises des fichiers `stations/signs.glb`, `cafes.glb` et de certains îlots chargent des ensembles sur plusieurs kilomètres. Les maillages peuvent encore être éliminés individuellement du dessin ; cela ne libère pas pour autant le fichier et ses ressources.

Cette combinaison rend les mêmes transitions de quartier et directions de vue sensibles : nouvelles ressources visibles, changement de LOD ou d’ombres, première voiture à réfraction, et chevauchement des ensembles déjà résidents.

## 10. Pression mémoire : facteur d’amplification, pas verdict automatique

Les journaux du 9 novembre montent à {d['memory']['textures']['max']} textures et {d['memory']['geometries']['max']} géométries GPU comptabilisées ; le tas JS atteint {d['memory']['heapMB']['max']} Mio. Certains événements montrent environ {d['memory']['pcFreeMB']['min']} Mio disponibles sur le PC et un swap occupé à 8 192 Mio.

Le champ `appMB` additionne les working sets des processus Electron : il peut compter des pages partagées plusieurs fois et n’est pas une mesure de RAM privée exclusive. L’occupation du swap concerne tout le PC et peut contenir des pages anciennes. Elle ne prouve pas à elle seule que le jeu est en train de paginer.

Pendant le prélèvement de cette étude, environ {system['after']['availableKiB']/1048576:.2f} Gio sont disponibles, avec {system['after']['swapUsedKiB']/1048576:.2f} Gio de swap occupé. Sur deux secondes, {system['delta_swapin_pages']} pages entrent depuis le swap et {system['delta_swapout_pages']} en sortent. Ce prélèvement n’est pas synchronisé à un gel et ne montre pas, à lui seul, un fort emballement de pagination. La VRAM réellement utilisée n’est pas accessible ici.

Le lien pression mémoire / blocage est plausible et cohérent avec certains événements, mais il faut un relevé synchronisé des défauts de pages, de la pression mémoire, du GPU et des appels natifs pour attribuer chaque pause.

## 11. Causes secondaires et protections déjà en place

- Mini-carte : {d['minimap_over50ms']} accrocs du 9 novembre comprennent plus de 50 ms dans sa section. Elle redessine un extrait d’une image 5250² à chaque image ; sa surface décodée RGBA8 théorique est d’environ 105 Mio. Les temps observés vont parfois au-delà de 100–200 ms au premier dessin. Cela peut ajouter un à-coup, mais n’explique pas les huit secondes presque entièrement dans `render`.
- Préparation de tuiles : transformations, soupes de triangles, retexturage, reliefs et fusions contiennent des opérations synchrones entre les points où le code rend la main. Les workers BVH existent déjà et fonctionnaient sans échec dans les trajets historiques examinés ; certains morceaux de préparation et les petits BVH restent sur le fil principal. Les drapeaux de chargement ne disent pas quelle opération a pris du temps.
- Population et allocations : le scan des surfaces piétonnes traverse la scène toutes les deux secondes et crée des objets pour les nouveaux triangles. Cela peut ajouter CPU et GC à une arrivée dans un secteur. Les anciennes mesures ne le placent pas en première cause des grands gels.
- Post-traitement, ombres et végétation : occlusion, passes de bloom, résolution réelle, alpha des palmes et ombres maintiennent une charge de base. Sans mesure GPU actuelle on ne peut pas leur attribuer précisément les gels. Certaines optimisations existent déjà : AO partageant la profondeur, ombres une image sur deux en style GTA IV, LOD de bâtiments et végétation.
- Matrices statiques : `freeze()` désactive déjà les mises à jour locales ET mondiales des objets fixes. Il serait incorrect de présenter leur absence comme un défaut actuel. Les voitures restent dynamiques et leurs deux représentations existent dans la hiérarchie.
- Jour/nuit : `HOURS_PER_SECOND=0` actuellement. Le recalcul permanent d’un soleil accéléré n’est donc pas une explication du problème actuel ; une variation météo peut encore refaire l’environnement.
- Limite d’images : la politique d’arrière-plan à 30 i/s explique des intervalles proches de 33 ms, pas des gels de plusieurs secondes.
- Écriture des journaux : Electron utilise des écritures synchrones. C’est à rendre asynchrone pour un diagnostic discret, mais rien dans cette étude ne démontre que ces petites écritures sont la cause dominante.

## 12. Contrôle des variantes et des diagnostics existants

Sur les sources actuelles : {v['ktx_checked']} variantes KTX2 référencées contrôlées, aucun fichier manquant, aucune empreinte source périmée et aucune divergence de structure géométrique détectée. Ce contrôle structurel ne compare pas tous les octets ni chaque pixel.

Sur {v['lod_checked']} sources avec LOD enregistrés, {len(v['lod_stale_source'])} empreintes ne correspondent plus à la source :

{stale}

Aucun indice de matériau LOD indisponible n’a été trouvé dans le contrôle. Une empreinte périmée montre une dérive de la chaîne de production ; elle ne prouve pas que le LOD est inutilisable ni qu’il cause un gel. Il faut régénérer et valider les variantes dans un seul processus cohérent après modification d’un modèle.

Les anciennes comparaisons JPEG/KTX2 du 6 novembre ont enregistré :

| Essai historique | FPS moyen du trajet | p99 | Pire intervalle | Images >100 ms |
|---|---:|---:|---:|---:|
{ab_table}

Ces chiffres montrent qu’une bonne moyenne peut coexister avec un gros à-coup, et que compresser les textures n’éliminait pas toutes les pauses dans ces essais. Les trajets, durées, caches et versions diffèrent ; il ne s’agit pas d’une estimation des FPS du jeu actuel.

Dans le profil KTX2 du 6 novembre, sur environ 500 secondes échantillonnées : ~26 s de temps propre dans `projectObject`, ~23,6 s dans `renderBufferDirect`, ~22,8 s dans `updateMatrixWorld`, ~20,9 s dans `setProgram`. Environ 9,7 s sont attribuées au GC et 0,18 s au marqueur de construction BVH dans les piles. Ces catégories ne sont pas une décomposition GPU ; les temps inclusifs peuvent se recouvrir et un faible total ne suffit pas à exclure une pointe isolée.

Limites des outils actuels qui peuvent masquer une cause :

1. Le journal de FPS ignore les intervalles de cinq secondes et plus (`src/main.js:2109`) : les plus grands gels doivent être lus dans ACCROC, pas dans la seule moyenne PERF.
2. Le journal ACCROC ne possède pas de dénominateur de toutes les images ni de trace des premières utilisations GPU. Les menus, resets de profils et travaux entre callbacks rendent une partie des événements ambigus.
3. `game.off.traffic` et `game.off.crowd` arrêtent surtout leur simulation ; les voitures/piétons déjà présents restent dessinés. Ces interrupteurs ne constituent pas un test de suppression de leur coût graphique. Pour cela il faut masquer temporairement leurs objets et restaurer leur visibilité.
4. Les outils de trajet créent par défaut un profil Chromium temporaire. Le cache de shaders n’a alors pas les mêmes conditions que le profil habituel du joueur ; un profil réutilisé explicitement est nécessaire pour comparer chaud/froid.
5. Des séries de « GPU process has crashed » dans d’anciens logs suivent l’arrêt forcé du groupe de processus par le banc de test. Par exemple `ab_jpeg_2` se termine à 21:26:54.910 UTC et les erreurs surviennent immédiatement après. Je ne les utilise pas comme preuve d’un crash GPU pendant le trajet.
6. D’anciennes erreurs de texture de largeur nulle existent dans des logs du 6 novembre. Elles renforcent la nécessité de contrôler le cycle de vie, mais ne prouvent pas la même erreur dans chaque gel actuel.

## 13. Ordre concret des corrections proposées

Ces corrections sont proposées, pas appliquées au jeu pendant cette étude.

| Priorité | Intervention | Motif et contrôle attendu |
|---|---|---|
| P0 | Vitres lointaines sans réfraction physique, surtout Civic/Fusion | Éviter qu’un véhicule éloigné déclenche la passe opaque supplémentaire ; vérifier les couleurs et silhouettes, puis compter les passes réelles. |
| P0 | Corriger les métadonnées de texture après fermeture | Réparer estimation du cache et décision atlas/couleur plate ; conserver les pixels CPU libérés et le coût GPU compté. |
| P1 | Préchauffage des premières utilisations et variantes réelles | Mesurer VBO, VAO, shaders de profondeur, transmission et allocations ; réduire les pics au premier passage sans introduire une unique grosse préparation. |
| P1 | Vrais LOD géométriques du trafic lourd et du jardin Nassa | Réduire les triangles au loin, pas seulement le nombre de dessins ; garder la qualité de près. |
| P1 | Propriété et libération des ressources de véhicules | Séparer suppression définitive et transfert/annulation ; tester peinture, géométrie abîmée et stabilité après plusieurs cycles. |
| P2 | Compresser de façon ciblée les grosses textures encore non KTX2 | Réduire mémoire et coût de premier envoi des jardins/clubs ; contrôler alpha, palette et registres. Pas une promesse de supprimer tous les gels. |
| P2 | Découpage spatial/résidence des gros ensembles et empreintes | Éviter de conserver un fichier de plusieurs kilomètres à cause d’une petite partie proche ; limiter la mémoire active et les retours à froid. |
| P2 | Synchroniser les dix LOD périmés | Empêcher des variantes anciennes de survivre aux imports ; revalider indices de matériaux et bornes. |
| P3 | Cadencer la mini-carte et affiner préparation/collecte | Réduire à-coups secondaires et bruit de diagnostic ; maintenir une lecture fluide des commandes. |

La meilleure première passe vise ces coûts et défauts de gestion, en conservant la palette et le rendu de près. Une baisse globale de qualité n’est pas nécessaire pour démontrer les premiers mécanismes.

## 14. Mesure en jeu nécessaire pour attribuer les attentes natives

Pour chaque lieu signalé : passage à froid, deuxième passage au même endroit, départ direct sur place, puis arrivée depuis une autre zone. Garder caméra, heure, météo, résolution et profil Chromium identiques ; relever suffisamment d’images normales en plus des accrocs.

Enregistrer simultanément : durée CPU de chaque section et des tâches longues entre images ; premières géométries/textures réellement utilisées ; compte des objets transmissifs/passes ; état du worker collision ; défauts de pages et pression mémoire ; GPU/VRAM et temps GPU via requêtes non bloquantes quand disponibles. Tester séparément vitrage transmissif lointain, vrais objets de trafic masqués, ombres et mini-carte. Ne pas employer `gl.finish()` ou une lecture GPU synchrone pour chronométrer toutes les images : cela modifierait la charge qu’on cherche à mesurer.

Pour un blocage qui ne revient jamais : il faut également journaliser exceptions JS, rejets non traités, `webglcontextlost/restored`, disparition du renderer et redémarrage du processus GPU. La prochaine rAF n’est programmée qu’à la fin de la boucle ; une exception avant cette ligne peut arrêter les images. Les bitmaps/mips libérés demandent aussi une stratégie de rechargement si le contexte graphique est perdu. Ce sont des voies non exclues pour un gel permanent, pas des événements démontrés dans les journaux actuels.

Critère de réussite : comparer les p95/p99, maximum, images >100/>500/>1000 ms et leurs lieux, avec un nombre total d’images et des essais répétés. Une moyenne de FPS seule ne valide pas la disparition des blocages.

## 15. Reproduction et pièces jointes

Les scripts sont dans `tools/freeze_study/` :

```
python tools/freeze_study/analyse_logs.py
python tools/freeze_study/historical.py
node --experimental-default-type=module tools/freeze_study/catalog.mjs
python tools/freeze_study/assets.py
node --experimental-default-type=module --expose-gc tools/freeze_study/traffic_probe.mjs
python tools/freeze_study/variants.py
python tools/freeze_study/system_snapshot.py
python tools/freeze_study/figures.py
python tools/freeze_study/report.py
```

Les commandes réutilisent les copies de journaux déjà présentes dans `render-backups/freeze_study_20261109/logs/`. Le catalogue et les coûts doivent être régénérés ensemble si les sources changent ; les autres mesures dépendent de la version inspectée. Les scripts CPU ne lancent pas Electron et ne changent pas les réglages du jeu.

Pièces jointes : `log-snapshots.json`, `source-hashes-start.json`, `hitch-analysis.json`, `traffic-probe.json`, `asset-analysis.json`, `variant-analysis.json`, `historical-analysis.json`, `system-snapshot.json` et `analyse_blocages.png/.svg` dans le même dossier de diagnostic. Les lignes de code citées correspondent à la version capturée ; elles peuvent bouger après modification.

Conclusion : les gels du rendu sont réels et documentés. Le trafic lointain coûte trop de géométrie pour les nouveaux modèles lourds ; certaines vitres ajoutent une passe de la ville ; les premières utilisations GPU ne sont pas toutes préparées ; le comptage et la propriété de ressources présentent des défauts reproduits. Les grosses scènes locales et la pression mémoire peuvent amplifier ces mécanismes. La trace native synchronisée reste nécessaire pour départager la compilation, les allocations/transferts et l’attente du pilote dans chaque gel précis.
'''
(ROOT/'etude_blocages_codex.md').write_text(body)
(ROOT/'etude_blocages_codex.txt').write_text(body)
print('Étude publiée :',len(body.split()),'mots ;',len(body),'caractères')
