# Étude du réalisme et des performances — City Drive

Date : 2 novembre 2026. Périmètre : version Three.js 0.160 / Electron 33 du dossier courant.

## Conclusion

La priorité est de rendre cohérents les matériaux, la lumière et les niveaux de détail, tout en supprimant les surcoûts de présentation et de mémoire. Un filtre de couleur supplémentaire ne résoudra ni le manque de réalisme ni les gels. Une amélioration simultanée est plausible avec des assets mieux préparés et un meilleur budget de rendu ; aucun gain de FPS n'est démontré par cette étude.

## Preuves et limites

Lecture du pipeline actuel : `src/graphics.js`, `landmarkLook.js`, `tiles.js`, `city.js`, `ocean.js`, `sunShafts.js`, `frameTimings.js`. Inspection visuelle de la capture historique `render-backups/gta4_look_20261101/preview/original_13.png`. Réutilisation explicitement historique du diagnostic du 1 novembre : `render-backups/diagnostic_zones_20261101/README.md` et inventaire `asset_cost.json`.

GTA IV est installé dans `/home/videtics/.steam/debian-installation/steamapps/common/Grand Theft Auto IV/GTAIV`. Ses fichiers locaux comprennent un timecycle et des familles de shaders de normales, reflets, décalcomanies, verre, véhicules et personnages. Lecture de l'en-tête de `pc/data/timecyc.dat` : paramètres séparés pour éclairage ambiant/direct, ciel, brouillard, exposition, bloom, correction colorimétrique, profondeur de champ et réflexion de l'eau. Leur présence n'établit ni leur coût ni les réglages réellement actifs.

Cette session ne peut ouvrir l'affichage `:1` (échec de `xdpyinfo`) ; `nvidia-smi` ne communique pas avec le pilote. Cela décrit les capacités de cette session, pas une panne démontrée de l'ordinateur. GTA IV n'a pas été lancé et aucune comparaison visuelle interactive ou mesure GPU actuelle n'a été effectuée. La version, les mods et les paramètres GTA IV restent à identifier. La capture historique ne représente pas forcément toutes les retouches du 2 novembre.

Le précédent profil « liberty » a été annulé par l'utilisateur selon son archive. Il ne faut pas le réintroduire comme solution implicite. Aucun fichier du moteur n'est modifié par cette étude.

## Lecture de l'image disponible

| Élément | Observation sur la capture de jour | Travail proposé |
|---|---|---|
| Ombres | Terrasse presque noire, détails de la voiture peu lisibles | Revoir lumière indirecte et étalonnage ensemble ; protéger les noirs avant de monter l'exposition |
| Sol | Asphalte très granuleux, marquages très blancs et réguliers | Calibrer la taille des grains, varier rugosité et usure des lignes, conserver les contacts nets |
| Végétation | Vert vif, pelouse uniforme, ruptures fortes avec le bitume | Variations de teinte/roughness sobres, terre aux bordures, vérifier normales des feuilles |
| Bâtiments | Qualité et finesse différentes entre façades ; zones très claires | Harmoniser densité de texels et réponse à la lumière ; préserver détails architecturaux |
| Voiture | Silhouette lisible, carrosserie sombre avec peu d'information environnementale | Reflets locaux économes et séparation peinture/verre/pneus |
| Mobilier | Grandes surfaces lisses au premier plan et contraste fort | Relief normal fin et rugosité cohérente ; éviter d'ajouter des polygones inutiles |

Une image fixe ne permet pas de juger le scintillement, les transitions LOD, l'animation ou les à-coups. Ces points restent à contrôler en mouvement. Une direction réaliste pour Casablanca doit conserver sa lumière et ses matériaux ; copier la palette de Liberty City ne suffit pas.

## Pipeline actuel et implications

1. ACES, exposition, soleil et lumière hémisphérique ; environnement calculé depuis le ciel. L'environnement n'inclut donc pas les façades voisines : une carrosserie ne peut refléter fidèlement la rue avec cette seule carte.
2. Ombre directionnelle 4096² en haute qualité, 2048² en rapide ; zone de 140 m de large. Résolution théorique au sol : environ 3,4 cm puis 6,8 cm par texel, avant orientation/filtrage. L'ombre est demandée à chaque rendu. Stabiliser sa projection sur les texels peut réduire le tremblement ; espacer arbitrairement les mises à jour ferait sauter les ombres des acteurs.
3. GTAO à la taille de rendu : 16 échantillons, débruitage 16 échantillons, profondeur du rendu principal partagée. Le commentaire qui parle encore d'un second rendu complet en mode élevé est obsolète : `setGBuffer(depth)` évite ce chemin. Ne pas annoncer une optimisation déjà présente.
4. Rayons de soleil à demi-résolution, 48 échantillons lorsque leur calcul est actif ; bloom, OutputPass, étalonnage puis SMAA. FSR 1 disponible. Chaque effet possède un coût distinct à mesurer.
5. Le contraste 1,15 et la saturation 1,18, avec split toning, agissent après tone mapping. Le shader termine par un clamp : des valeurs peuvent être écrêtées. Tester des réglages plus neutres est justifié, mais ils ne constituent pas une correction universelle de l'éclairage.
6. Reflets de ciel recalculés au changement suffisant de soleil/météo : mécanisme déjà amorti. Aucun besoin de les refaire à chaque image.
7. Les matériaux des monuments sont classés par expressions régulières sur leurs noms. Le verre reçoit une très faible rugosité et certains métaux sont forcés à une métallicité minimale. Une classification nominale peut confondre métal peint et métal nu ; préférer à terme des métadonnées explicites.
8. LOD proche/lointain déjà disponible pour les monuments possédant une variante `far`. Fusion des bâtiments, proxies d'ombre, caches et visibilité existent : compléter leur couverture, pas les présenter comme absents.
9. Océan : grille de 400 segments, soit environ 320 000 triangles pour une grille complète. Vérifier visibilité et coût réel avant de réduire sa densité ; conserver la qualité de silhouette près du rivage.

## Performance : ce que montrent les mesures historiques

Le diagnostic du 1 novembre utilisait une RTX 3060 Laptop, 1600 × 900, 13 h, temps sec, simulation active. Les parcours ne sont pas un benchmark actuel.

| Secteur | FPS moyens historiques premier / retour |
|---|---:|
| Mosquée | 30,3 / 31,0 |
| Marina | 30,4 / 26,1 |
| Twin / Zerktouni | 24,5 / 28,6 |
| El Hank | 23,3 / 29,3 |
| Mégarama | 37,4 / 35,7 |
| Hôtels, reprise valide | 23,6 / 24,4 |
| Villas Anfa | 21,4 / 22,1 |

Trois problèmes indépendants :

- **Présentation** : trace historique de 2 016,6 ms comprenant environ 2 010 ms dans `GLES2::ReadPixels`. Chromium indiquait une composition logicielle et WebGL avec readback sur NVIDIA. Les gels persistent sans chargement. Une simplification des modèles ne démontre pas leur résolution. Vérifier le chemin de composition de la session réelle avant toute modification système.
- **Cadence régulière** : 10–12 millions de triangles soumis par image dans certains passages, toutes passes comprises. Ce ne sont pas des triangles uniques. AO désactivée : 47,5 FPS dans un essai local, contre des références adjacentes de 32,7 et 39,6, affectées différemment par les gels. Aucun pourcentage universel à en tirer.
- **Mémoire** : arrêt historique confirmé par earlyoom avec swap plein. L'estimation de ressources d'une scène atteint 4,07 Gio ; ce n'est pas une lecture VRAM. Le cache inactif de 256 Mio ne borne pas les ressources actives ni toutes les copies du pilote.

Inventaire historique : Regraga 1 990 972 triangles ; Val d'Anfa 819 558 ; Hank Point 576 764. Le poids seul ne prouve pas un goulot GPU : multiplier par visibilité, passes, fréquence et surface à l'écran.

Une image RGBA8 8192² occupe 256 Mio sans mipmaps, environ 341 Mio avec une chaîne complète ; le JPEG sur disque peut être bien plus petit. À 2048² : environ 21,3 Mio avec mipmaps. Calcul théorique par texture, pas mesure de consommation réelle ; vérifier format et copies conservées.

## Programme d'amélioration, par ordre

### 1. Référence reproductible et présentation

Capturer l'état GPU de Chromium, résolution interne et affichée, mode de composition, mémoire disponible et réglages. Rejouer une trajectoire déterministe à simulation contrôlée, puis un parcours avec simulation active. Distinguer temps CPU, temps GPU si extension de chronométrage disponible, et intervalle réellement présenté. Ne pas modifier les pilotes ou la session graphique sans diagnostic correspondant.

### 2. Assets : premier investissement visuel durable

Prendre un bâtiment lourd et représentatif. Produire plusieurs LOD en préservant silhouette, balcons, enseignes et contours des fenêtres. Transférer les détails fins vers normal maps et occlusion précalculée. Réduire les textures selon leur taille projetée ; conserver les originaux. Étudier KTX2/Basis pour la mémoire GPU après vérification des formats matériels et de la qualité des normales. Une compression de géométrie réduit surtout transfert/stockage, pas automatiquement le nombre de triangles dessinés.

Utiliser proxies simples pour les ombres lointaines. Distinguer géométrie visuelle et collisions. Ajouter de l'hystérésis aux transitions et contrôler les apparitions sur un trajet rapide. Ne pas fusionner toute une rue au prix d'un culling devenu trop grossier.

### 3. Éclairage et matériaux

Créer une scène témoin avec enduit blanc, béton, métal peint, métal nu, vitrage, asphalte sec/mouillé et peau. Vérifier espaces colorimétriques : couleur en sRGB, normales/roughness/metalness comme données. Calibrer taille réelle des textures et rugosité avant le grading. Tester un éclairage indirect précalculé pour les constructions statiques, avec variante jour/nuit ou solution neutre : une ombre de soleil gravée dans la couleur serait incohérente avec le cycle.

Conserver les ombres de contact, éclaircir sélectivement les zones ombragées par la lumière indirecte et contrôler les hautes lumières. Réduire les salissures uniformes : les concentrer aux pieds, joints, ruissellements et zones de passage. Ne pas salir les matériaux qui incorporent déjà ce détail dans leurs photos.

### 4. Post-traitement à budget limité

Tester une AO à résolution réduite avec reconstruction guidée par profondeur ; comparer halos et stabilité sur grilles, palmes et roues. Le gain est à mesurer, la modification n'est pas un simple changement de taille aveugle. Comparer ombres 2048 stabilisées et 4096. Mesurer bloom et shafts séparément ; les supprimer seulement si leur contribution visuelle ne justifie pas leur coût dans le profil ciblé.

FSR 0,77 dessine théoriquement 59,3 % des pixels natifs avant reconstruction. Cela ne signifie pas 40,7 % de gain FPS : CPU, géométrie, ombres et reconstruction restent coûteux. Garder SMAA/FSR comme compromis vérifié en mouvement ; FSR 1 n'apporte pas la reconstruction temporelle des versions plus récentes.

### 5. Reflets, végétation et acteurs

Probes locales précalculées pour les rues et vitrines, ciel conservé pour la météo. Prioriser la voiture du joueur et contrôler les raccords entre probes ; éviter de rendre six vues de toute la ville par image. Vérifier les matériaux de peau, vêtements, cheveux et leur exposition séparément. Pour les plantes : normals, alpha et surdessin avant densification ; réserver la géométrie fine à proximité. Océan : mesurer séparément au bord de mer et en ville.

## Comparaison GTA IV à effectuer sur le bureau accessible

Identifier version, mods, résolution et options. Observer successivement les jeux, pour ne pas faire concourir deux processus lourds. Constituer six paires : rue au soleil, rue à l'ombre, façade proche, voiture, végétation, pluie/nuit. Comparer taille dans l'image, hauteur de caméra, éclairage et résolution autant que possible. Examiner contacts, matière, profondeur, exposition et stabilité temporelle. Les FPS de deux moteurs et de deux villes différentes ne constituent pas un classement direct de leur efficacité.

Les données locales de GTA IV montrent une coordination de nombreux paramètres par météo/heure. La leçon transférable est cette cohérence, pas la copie brute de ses valeurs : les unités et le pipeline de City Drive diffèrent.

## Critères de validation et budget

Objectif possible : 60 FPS = 16,67 ms par image ; palier 45 FPS = 22,22 ms. Ce sont des objectifs, pas une promesse pour cette machine. Réserver une marge aux traversées, uploads et simulation ; ne pas additionner naïvement temps CPU et GPU, qui peuvent se chevaucher.

Pour chaque modification : ordre A/B/B/A, au moins trois séries de 60 s après chauffe, mêmes poses, résolution, météo et réglages. Rapporter médiane, p95/p99, pire intervalle, nombre de pauses >50/100/500 ms, mémoire et draw calls toutes passes comprises. Garder les grands gels dans la moyenne principale. Séparer premier passage et cache chaud. Ajouter un parcours continu de dix minutes pour les fuites et le streaming.

Valider visuellement images fixes et séquences : détails dans les ombres, blancs non écrêtés, fenêtres lisibles, marquages stables, ombres sans tremblement, absence de trous et de transitions LOD brutales. Accepter une optimisation seulement si le gain dépasse la variabilité des références et si la qualité visuelle ciblée est conservée.

## Livrable et suite concrète

Cette étude fournit l'audit initial, les preuves disponibles, les priorités et le protocole. Elle n'est pas une refonte réalisée. Le prochain lot concret est un pilote sur un bâtiment lourd et une scène témoin de matériaux, puis validation dans le moteur avec accès GPU. Les captures de référence GTA IV et le profilage actuel restent nécessaires pour compléter la comparaison approfondie en conditions réelles.
