# Voitures et piétons — 10/11 novembre 2026

Travail sur la base existante ; sauvegardes avant modification dans
`render-backups/vehicle_refine_20261110/before`.

## Sons

`src/engineProfiles.js` associe les URL des modèles à neuf profils. Le profil
est conservé par `Traffic.physicsModel` puis `Car` lorsqu'on vole une voiture.
Le moteur utilise quinze courtes boucles mono, trois par enregistrement,
mélangées suivant régime et charge. Chargement/décodage asynchrones partagés,
repli synthétique immédiat. Aucun téléchargement pendant la conduite : tous
les fichiers viennent des assets locaux. Le travaillet garde roulement,
patinage et solution de repli par architecture moteur. La Tesla reste calme
à l'arrêt et ne joue plus de bruit de démarreur thermique.

Sources et licences : [engine-recordings.md](../../licenses/engine-recordings.md).
Téléchargement reproductible : `fetch_sounds.py`, préparation : `engine_loops.py`.
Les régimes de référence des extraits sont estimés ; ce ne sont pas des
mesures constructeur ni des banques audio professionnelles. S600/CLS/Tesla
restent synthétiques. Le Lodgy partage l'enregistrement de Logan ; le type
précis de motorisation de cet enregistrement n'est pas documenté.

## Piétons

Huit couples DFF/TXD proviennent de l'archive locale de l'utilisateur
`/home/videtics/Téléchargements/game.tar.gz`. Décodage D3D8/DXT1, puis
reprojection des UV de chaque personnage vers les géométries de foule déjà
présentes. `vice_textures.py` décode les sources ; `bake_vice.py` effectue la
reprojection. Les plans UV diffèrent selon les personnages. Les neuf atlas
512 × 256 sont partagés : les douze maillages instanciés et les animations
existants sont conservés, ainsi que les uniformes policiers et les robes.
Le rendu conserve donc les silhouettes de notre jeu, avec des pixels et des
tenues originaux adaptés ; ce n'est pas un import complet des modèles GTA.
Les textures d'origine restent attribuées à Rockstar/Take-Two.

## Entrée et sortie

L'entrée existante, son approche et son IK sont conservés. Le plafond utilise
la carrosserie peinte pour éviter de prendre l'enseigne du taxi pour le toit.
La sortie utilise les mêmes portes temporaires, gestes IK et limites de
flexion : arrêt du véhicule, ouverture 0,80 s, jambes/appui/redressement
1,55 s, fermeture 0,65 s. Choix du côté conducteur, repli passager si bloqué,
contrôle du débattement de porte et des autres voitures. Réservation du
véhicule jusqu'à la fin, annulation, dégâts et réapparition pris en compte.
La porte passager est une partition symétrique de la carrosserie existante.

## Taxis de Claude

`taxis.py` reprend exclusivement les deux GLB légers existants, depuis la
sauvegarde. Peinture moins métallique, vitres moins rugueuses, petites bosses
de réduction lissées avec déplacement borné à 6/12 mm. Sur le Lodgy, les
contours irréguliers des vitres IA sont remplacés par huit panneaux ajustés
et leurs montants. Damier, enseigne, atlas et roues d'origine conservés.
Les deux fichiers restent sous 900 Ko. Vérification : `verify_assets.py`.
Le blanc conserve des irrégularités du modèle IA sur les parties basses.
Le chargeur exclut aussi les nœuds alternatifs `LOD1_…`, `LOD2_…`, etc. : ils
étaient dessinés en même temps que le modèle proche, créant des superpositions
très visibles après le lissage. Le test `car-lod.test.mjs` contrôle le nombre
exact de triangles et la conservation des quatre roues mobiles.

## Vérifications

Onze fichiers de tests passent, dont niveaux de détail, moteur/profils, circulation, foule,
entrée, déformation de peau, sortie et interaction. Rapports :
`render-backups/vehicle_refine_20261110/final-tests.txt`.
Les contrôles de sortie couvrent S600, S600 côté passager, Aventador, Logan et
Lodgy à 30/60 i/s, nettoyage des géométries, plafond et annulation.

`tools/diagnostics/vehicle_refine.mjs` lance une session isolée et capture le
jeu. Les voitures de comparaison sont temporaires ; leurs dégâts sont
désactivés pour que les collisions du trafic n'altèrent pas les captures.
L'animation et le mixage utilisent le code du jeu. Le relevé de cadence est
court et à l'arrêt ; il ne constitue pas une comparaison de streaming sur
toute la ville. Les anciens blocages de chargement ne sont pas réévalués ici.
