# Entrée en voiture — vidéo du 10 novembre 2026

Référence locale : `/home/videtics/Téléchargements/v2_awv-e0e61d51ac5770fa.mp4` (1344 × 768, 24 i/s, 5,167 s). Le film sert à observer les gestes ; il ne contient pas de capture de mouvement 3D ni de squelette à transférer.

Enchaînement observé : approche (~0–1 s), poignée puis ouverture (~1–3 s), flexion du buste et jambe droite (~3–3,6 s), bassin assis et seconde jambe (~3,6–4,3 s), fermeture (~4,3–4,7 s). Le temps d'approche dans le jeu dépend de la position initiale et des obstacles. La partie animée dure 3,65 s : ouverture 1,50 s, installation 1,50 s, fermeture 0,65 s.

Le contrôleur `src/vehicleEntry.js` garde la porte entièrement ouverte pendant l'installation. Les courbes monotones du bassin, les appuis séparés et le passage du pied vers l'avant avant de franchir le seuil remplacent le déplacement linéaire. Les trajectoires du seuil utilisent les axes de la voiture, quelle que soit son orientation. La main relâche la poignée extérieure avant de rejoindre l'accoudoir intérieur. Le pied porteur garde son orientation pendant le pivot.

`vehicleEntryPose.js` conserve les solveurs à charnière et les limites de flexion. Pour les jambes, la vitesse du plan de flexion est limitée dans `limbPose.js`, tout en gardant le contact du pied ; limiter séparément les rotations déjà résolues faisait glisser le pied. Les chevilles et le haut du corps gardent leur limite angulaire. Une enveloppe de tête commande une flexion supplémentaire avant le bord du toit ; l'assise minimale des voitures basses est de 28 cm. La prise intérieure est déplacée de 15 cm vers l'avant sur l'accoudoir temporaire existant.

Ni le GLB du personnage, ni ses textures, ses poids de peau ou ses clips de marche/course ne sont modifiés. Les voitures conservent leurs fichiers d'origine. Pas d'animation externe ni de nouveau chargement de modèle à l'entrée.

## Vérification et reproduction

Depuis la racine du dépôt, utiliser le mode module existant :

```sh
node --experimental-default-type=module tests/vehicle-entry.test.mjs
node --experimental-default-type=module tests/vehicle-entry-reference.test.mjs
node --experimental-default-type=module tests/vehicle-entry-deformation.test.mjs
node --experimental-default-type=module tests/locomotion-interaction.test.mjs
node --experimental-default-type=module tests/original-movement-restore.test.mjs
ENTRY_OUTPUT=render-backups/vehicle_entry_video_20261110/after/ node --experimental-default-type=module tools/vehicle_entry/audit.mjs
ENTRY_OUTPUT=render-backups/vehicle_entry_video_20261110/after ENTRY_SAMPLES=8 ENTRY_RENDER_SCALE=75 ./blender-5.0.0-linux-x64/blender -b -t 4 --python tools/vehicle_entry/render.py
python tools/vehicle_entry/video_reference/compose.py
```

Le répertoire de sortie doit exister. `ENTRY_CAR` et `ENTRY_CAR_LENGTH` permettent d'auditer une autre voiture. Le chargeur du banc enlève seulement les images pour le calcul Node ; l'export de prévisualisation reprend les matériaux et textures du GLB source.

Tests : accès bloqué, annulation dans toutes les phases, restitution des géométries/réservations, ordre des sons et fin de l'entrée ; vrais squelettes BMW/Classe S/Aventador, rotation et altitude du véhicule, appui planté, ordre des jambes, enveloppes du seuil et du toit, prise intérieure ; peau déformée réellement évaluée à 30/60 i/s, vitesse angulaire et empreinte du personnage. Les enveloppes de tête/semelle ne constituent pas une recherche exhaustive de toutes les intersections peau/carrosserie.

Les images Blender rejouent les matrices calculées par le vrai contrôleur Three.js. C'est une prévisualisation technique en studio, pas une capture du jeu lancé dans Electron. Electron/GPU n'est pas disponible dans l'environnement d'exécution ; l'appréciation depuis la caméra de jeu reste à confirmer sur le poste de jeu.
