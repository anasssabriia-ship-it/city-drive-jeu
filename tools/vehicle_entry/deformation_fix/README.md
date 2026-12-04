# Correction des déformations à l’entrée en voiture — 9 novembre 2026

## Cause et correction

Le contrôle initial vérifiait les articulations mais ne détectait pas suffisamment la déformation de la peau. Trois problèmes corrigés :

- Rotations indépendantes des segments : orientation axiale des cuisses et bras incohérente. `src/limbPose.js` calibre un plan de flexion sur la pose de repos anatomique, transporte son orientation entre les pas, amortit les singularités près de l’axe de portée et réinitialise cet état à chaque entrée. Flexion limitée à 145° et vitesse angulaire des poses bornée à 10 rad/s. Les longueurs restent celles du modèle ; les cibles hors de portée sont limitées.
- Transition depuis la marche : `slerpQuaternions` recevait la rotation destination comme résultat et comme cible ; sa copie interne écrasait la cible. Une copie explicite permet maintenant le mélange pendant les premières 0,16 s.
- Attaches trop discontinues sur des sommets voisins : diffusion locale et topologique des poids autour du bassin, des genoux, des épaules et des coudes. Les coutures UV coïncidentes sont regroupées pour cette opération ; aucun pont n’est créé entre un bras et le torse. 5 710 sommets concernés sur 13 641. Mains, visage, chaussures et centres rigides des segments conservés.

L’entrée passe également de la poignée extérieure au centre de l’accoudoir intérieur pour fermer la porte ; la fermeture commence plus tôt. Le bras n’est plus forcé à rester tendu vers la poignée extérieure depuis le siège. Main droite libre légèrement écartée du jean. Les chevilles assises sont abaissées vers le plancher pour éviter de garder les genoux trop remontés.

## Modèle et sauvegardes

`before.glb` est le personnage installé avant cette correction ; `candidate.glb` est sa version corrigée et installée dans `assets/characters/morocco/morocco.glb`. Taille identique : **2 791 156 octets**. Seuls les indices d’os et les poids de peau diffèrent. Positions, normales, UV, indices de triangles, matériaux, images, palette, squelette et cinq clips sont identiques octet par octet. Empreinte installée : `12302c6243f76bd7beeca345309552410aed82c6dba49f2ed7b31170228900c5`.

Les sources de pose et de séquence précédentes sont `vehicleEntryPose.before.js` , `vehicleDoor.before.js` et `vehicleEntry.before.js` ; `poses.before.json` conserve les poses du défaut. Le GLB de la BMW reste inchangé.

```sh
node tools/vehicle_entry/refine_entry_skin.mjs
# Produit candidate.glb depuis before.glb ; ne remplace pas le modèle installé.
MOROCCO_GLB=tools/vehicle_entry/deformation_fix/candidate.glb node tests/vehicle-entry-deformation.test.mjs
node tools/vehicle_entry/audit.mjs
node tools/vehicle_entry/audit_deformation.mjs
./blender-5.0.0-linux-x64/blender -b -t 6 --python tools/vehicle_entry/inspect.py
```

## Vérification et limites

42 tests ciblés réussis : entrée 11, déformations 3, déplacements/intégration 8, appuis/naturel 9, personnage 4, transferts 3, épaules 3, interactions 1. Les deux essais de peau utilisent le modèle réel et la BMW à 30 et 60 pas/s, avec deux orientations ; chaque pas du geste est mesuré. Aucun étirement simultanément supérieur à 5× sa longueur de repos et à 8 cm. Contrôle aussi de la reprise du repos et des rotations brusques ; saut angulaire maximal par pas ~0,167 rad à 60 Hz et ~0,333 rad à 30 Hz. Ces valeurs incluent les pieds et ne sont pas des amplitudes de torsion de l’épaule.

Sur le relevé espacé de 50 ms (`../deformation.json`), le même critère de pointe donne **18 occurrences avant, zéro après**. Il s’agit d’occurrences au cours des poses, pas de 18 défauts distincts. Le percentile 99 des rapports de longueur aux épaules passe d’environ 2,54 à 1,59. Une flexion normale comprime et étire encore le vêtement ; le critère ne prouve pas une conservation parfaite des volumes ou l’absence de toute intersection.

La main suit la poignée extérieure à moins de 10 cm sur le contrôle d’ouverture. Pendant le transfert vers l’accoudoir, la limite de flexion/vitesse peut l’écarter du point demandé (maximum mesuré ~10,6 cm), ce qui reste un ajustement artistique à vérifier dans le jeu.

`compose_deformation.py` assemble le comparatif à partir des rendus.

Les rendus `before/`, `after/`, `comparaison.jpg` et `correction_corps.gif` montrent le vrai maillage et les matrices du contrôleur, restitués dans Blender, sans la voiture pour examiner les articulations. L’aperçu complet actualisé se trouve dans le dossier parent (`entree_voiture.gif`). Electron n’a pas pu être lancé dans cet environnement ; l’aspect dans la ville et les autres carrosseries restent à vérifier en jeu. Les doigts restent attachés à un seul os de main.
