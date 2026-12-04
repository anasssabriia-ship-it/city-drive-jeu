# Entrée en voiture — 9 novembre 2026

Séquence originale inspirée du déroulement demandé par l'utilisateur dans GTA IV / Mafia III : approche, poignée, ouverture, jambe droite dans l'habitacle, bassin abaissé et pivot vers le siège, jambe gauche, traction de la porte et installation au volant. Les modèles et animations de ces jeux ne sont pas utilisés.

## Comportement

- E ou F lance l'entrée dans un véhicule à l'arrêt ou très lent (au plus 1,2 m/s). La prise de contrôle et le démarrage interviennent à la fin de l'installation.
- Le personnage reste visible pendant le geste. L'approche contourne la carrosserie depuis l'autre côté et vérifie les obstacles, le sol et la place nécessaire à l'ouverture.
- La main gauche suit la porte pendant l'ouverture et l'installation ; le personnage garde le buste baissé pour passer sous le toit. La jambe droite passe d'abord le seuil, puis la gauche. La fermeture commence pendant la fin de l'installation et se termine au siège.
- E, F ou Échap annule l'action. Le personnage revient à pied à l'extérieur ; porte et état du squelette sont nettoyés. Dégâts, destruction, réparation, mort et réapparition interrompent aussi l'action.
- Le véhicule réservé reçoit ses commandes de stationnement pendant l'entrée ; une touche d'accélérateur maintenue ne permet pas de partir avant la fin.
- Lors d'un vol, le conducteur et le signalement interviennent à l'ouverture. Une annulation avant ouverture restitue le même véhicule au trafic, sans signalement. Si le véhicule subit des dégâts, son état physique est conservé.
- La caméra accompagne le geste et les sons de loquet/fermeture sont synchronisés.

La séquence de porte/installation dure environ 1,96 s, à laquelle s'ajoute l'approche. Exemple mesuré depuis le côté conducteur : environ **2,72 s**. Venir depuis l'autre côté demande le temps de contourner la voiture.

## Réalisation

`src/vehicleEntryPath.js` calcule une route autour de l'emprise et les repères de porte/siège. `src/vehicleEntry.js` pilote la séquence, la réservation, l'annulation et les cibles. `src/vehicleEntryPose.js` utilise le squelette réel ; `src/limbPose.js` maintient les deux segments dans un plan de flexion continu pour les mains et les pieds. Le mélange avec la dernière foulée utilise une copie de la rotation cible pour éviter une transition brusque.

`src/vehicleDoor.js` partitionne temporairement la géométrie existante de la porte conducteur, en interpolant positions, normales et UV aux coupes. La préparation est répartie en petits lots pendant l'approche (budget visé de 3 ms par mise à jour). Un intérieur très simple (panneau, siège, tableau et volant) accompagne les modèles essentiellement extérieurs. Géométries et matériau temporaires sont libérés à la fermeture/annulation ; les géométries d'origine sont réinstallées exactement.

Le GLB de la BMW est inchangé. Le personnage conserve 2 791 156 octets, le même atlas, les mêmes couleurs, positions, normales, UV et clips. La correction du 9 novembre reprend uniquement les attaches aux os près des articulations ; voir [deformation_fix/README.md](deformation_fix/README.md). Le contrôleur s'intègre dans `main.js` ; les petits raccords concernent `embeddedCharacter.js`, `car.js` (interruption avant dégâts/réparation), `traffic.js` (restitution d'un véhicule détaché) et `audio.js` (loquet). Les vitesses et la physique de déplacement/conduite sont conservées.

## Contrôles et aperçu

42 tests réussis : déformations du maillage (3), entrée (11), déplacements et intégration (8), naturel/appuis (9), personnage (4), transferts (3), épaules (3), interactions (1). Ils couvrent plusieurs orientations et côtés d'approche, passages bloqués, obstacles mobiles, maintien visible jusqu'à la fin, annulation, restitution du trafic, dégâts/réparation, reprise de la locomotion et accélération retardée.

Les trois nouveaux contrôles vérifient la peau déformée à chaque pas d’entrée, à 30/60 images/s et selon deux orientations, les rotations brusques et la conservation des données visuelles/animations.

Sur la BMW réelle du projet : 338 triangles extérieurs de porte sont mobilisés. La main est contrôlée près de la poignée et la tête reste sous le toit pendant l'insertion. `audit.json` contient les mesures CPU du contrôleur, les points du squelette et les dimensions ; ces données hors rendu ne sont pas des FPS de la scène complète.

```sh
node tests/vehicle-entry.test.mjs
node tests/vehicle-entry-deformation.test.mjs
node tests/original-movement-restore.test.mjs
node tools/vehicle_entry/audit.mjs
node tools/vehicle_entry/audit_deformation.mjs
./blender-5.0.0-linux-x64/blender -b -t 6 --python tools/vehicle_entry/render.py
python tools/vehicle_entry/compose.py
```

`entree_voiture.gif` et `etapes.jpg` montrent le vrai contrôleur, la BMW partitionnée et le squelette du personnage, restitués dans Blender. `preview.html` propose un aperçu interactif via le serveur local du projet (`npm run serve`), avec rejeu, approche de l'autre côté et annulation.

Les dimensions de porte et de siège sont déduites de chaque véhicule ; les modèles de formes différentes demandent encore un examen en jeu. Le squelette fourni ne possède pas d'articulations individuelles des doigts. L'intérieur ajouté est volontairement simple. Electron reste bloqué dans cet environnement : les captures sont des contrôles Blender et les performances de la scène complète ne sont pas mesurées.

Les sauvegardes des sources antérieures à cette passe sont les fichiers `*.before.js` de ce dossier. Le rapport et les sorties de prévisualisation restent ici, hors des fichiers distribués du jeu.
