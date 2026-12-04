# Mouvement complet et mains — 9 novembre 2026

Passe réalisée après les corrections des épaules, pour reprendre les défauts de l'ensemble du mouvement et réduire les mains à la demande de l'utilisateur.

## Résultat installé

- Mains réduites de **13 %** autour du poignet, avec raccord progressif à l'avant-bras. Enveloppes mesurées d'environ 21,6/20,9 cm ramenées à 18,8/18,1 cm. 1 551 sommets modifiés ; visage et vêtements conservés.
- Articulations du bassin relevées de 7,5 cm pour rejoindre le bassin du maillage. Genoux et chevilles recalés en profondeur sur les centres mesurés des jambes ; matrices de liaison reconstruites en conservant la surface au repos.
- Chaussures rattachées aux pieds, avec transition progressive dans les bas de pantalon. Auparavant, la chaussure droite suivait en moyenne autant le tibia que le pied : elle se déformait et perturbait le calage au sol.
- Repos équilibré sur les deux pieds, avec respiration légère. Posture plus droite en course, contre-rotation du buste conservée et regard stabilisé.
- Cycles de marche/course reconstruits avec appui, déroulé du pied, propulsion et retour aérien. Genoux guidés vers l'avant et torsions parasites des jambes supprimées. Les variations du haut du corps et des bras proviennent des prises fournies, adoucies pour ce squelette.
- Cadence liée à la distance réellement parcourue. Aux vitesses du jeu, cycles d'environ 0,533 s à la marche et 0,480 s en course. Déplacement physique toujours à 3/7,5 m/s.
- Appuis maintenus dans le monde par résolution analytique des deux articulations de chaque jambe. Relâchement au saut, au changement d'appui ou à la limite de portée. Léger équilibre du buste dans les virages.
- Hauteur du sol échantillonnée sous le pied au nouveau contact, via l'API existante du monde. Aperçu autonome sans monde : plan à la hauteur du personnage.
- Saut recalé sur les 0,64 s de la trajectoire physique existante, avec repli puis préparation à la réception. Réinitialisation au saut suivant. Séquence de référence du GIF maintenue à 1,68 s, adaptée au nouveau squelette.

Fichier : `assets/characters/morocco/morocco.glb`, **2 791 156 octets**, 23 999 triangles, 13 641 sommets, 21 os, cinq animations. Augmentation de 102 796 octets. Textures, UV, matériaux et indices de triangles identiques ; aucune nouvelle texture ou passe graphique.

## Contrôleur et outils

`src/twoBoneIK.js` résout les deux segments sans modifier leurs longueurs. `src/locomotionFeet.js` gère appuis, portée et équilibre. `src/embeddedCharacter.js` utilise les métadonnées `naturalLocomotion` du modèle ; les autres modèles suivent leur chemin habituel. `src/player.js` fournit la distance après résolution des collisions et l'accès au sol. Vitesses, gravité, saut, collisions et commandes conservés.

`preview.html` avance réellement le personnage et accompagne la caméra : les appuis au sol correspondent ainsi au mouvement montré.

Les sauvegardes sont `before.glb`, `embeddedCharacter.before.js` et `player.before.js`. Le générateur repart de `before.glb`, donc les retouches ne s'accumulent pas.

```sh
python tools/morocco_character/natural_masks.py
node tools/morocco_character/refine_natural.mjs
python tools/morocco_character/verify_natural.py
MOROCCO_GLB=tools/morocco_character/natural/candidate.glb node tests/natural-locomotion.test.mjs
MOROCCO_GLB=tools/morocco_character/natural/candidate.glb node tests/morocco-character.test.mjs
MOROCCO_GLB=tools/morocco_character/natural/candidate.glb node tests/morocco-retarget.test.mjs
MOROCCO_GLB=tools/morocco_character/natural/candidate.glb node tests/morocco-shoulders.test.mjs
node tools/morocco_character/audit_natural.mjs
./blender-5.0.0-linux-x64/blender -b -t 6 --python tools/morocco_character/render_natural.py
python tools/morocco_character/compose_natural.py
```

Cette passe vient après `refine_motion.mjs`, puis `refine_shoulders.mjs`. Le test historique de phase zéro vérifie désormais le véritable contact de la semelle pour cette version ; le maximum d'avancée du pied se produit juste avant le contact.

## Validation et portée

**27 tests réussis** : naturel et appuis (9), personnage (4), transferts (3), épaules (3), déplacements d'origine (7), interactions (1). Contrôles de contacts pendant des déplacements réels de Player à 30 et 60 images/s, portées et longueurs, virages, arrêt, sauts successifs et petite bordure. Conservation de l'atlas, des UV, des triangles et des proportions hors des mains vérifiée dans `verification.json`.

Le relevé à 120 pas/s donne 347 échantillons d'appuis consécutifs en marche et 114 en course sur trois secondes de chaque essai, avec dérive horizontale des articulations plantées inférieure au micromètre numérique. Cela vérifie le maintien de l'articulation ; le déroulé du pied et les déformations du tissu continuent pendant l'appui.

Hauteur du bassin en course : environ 0,835–0,899 m, contre 0,714–0,838 m auparavant ; en marche : 0,827–0,863 m, contre 0,817–0,886 m. Le relevé CPU Node, hors rendu, mesure environ 0,045 ms médiane pour Player et son animation, contre 0,016–0,020 ms auparavant. Ces mesures courtes ne sont pas des FPS du jeu.

`runtime-poses.json` contient les matrices calculées par Player, Three.js et les appuis, pas seulement les clips bruts. Blender restitue ces poses dans les comparatifs `marche_avant_apres.gif`, `course_avant_apres.gif`, `saut_avant_apres.gif` et `comparaison.jpg`. Les GIF alignent les phases des cycles avant/après ; la cadence de référence à comparer reste dans `runtime-metrics.json`.

Electron n'a pas pu être lancé dans cet environnement. La qualité artistique dans la scène complète, les performances GPU et les appuis sur toutes les géométries de la ville restent à examiner en jeu. Les doigts utilisent encore l'os de la main ; cette passe conserve la forme et la texture des doigts du modèle fourni.
