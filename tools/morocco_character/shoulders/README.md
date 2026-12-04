# Course : épaules et bras — 9 novembre 2026

Étape historique, complétée par la [passe de mouvement complet et des mains](../natural/README.md). Le fichier installé et le bilan actuels sont décrits dans cette dernière.

Passe demandée après le premier transfert des animations de `neymar_runing.glb`. Le transfert reproduisait les clavicules très descendantes du donneur, ses bras très écartés et certains coudes presque tendus. Le maillot était également entraîné par les bras sur une partie du haut du torse.

## Correction installée

- Clavicules replacées autour du repos anatomique de ce personnage ; variations capturées atténuées et lissées sur le cycle.
- Balancement des bras principalement vers l'avant et l'arrière, proche du buste. Les torsions axiales du donneur ne sont plus imposées aux manches ; orientation reconstruite depuis le repos du personnage.
- Coudes fléchis pendant toute la course, pliant vers l'avant, poignets moins cassés.
- 1 025 sommets du haut du torse repondérés progressivement : le tissu près du sternum suit davantage la cage thoracique ; les manches suivent toujours les bras. Quatre influences normalisées au maximum.
- Rythme, coordination avec les jambes et contact du pied gauche conservés. Rotations de jambes, bassin et buste inchangées. Textures, UV, couleurs, géométrie et squelette identiques à la passe précédente.

Les pistes des autres animations sont identiques ; leur déformation du haut du torse bénéficie aussi des nouveaux poids. Fichier installé : `assets/characters/morocco/morocco.glb`, **2 688 360 octets** (128 octets supplémentaires de métadonnées). Aucun calcul ni composant supplémentaire à chaque image du jeu.

## Reproduire et contrôler

`before.glb` est la sauvegarde exacte du modèle installé avant cette passe. `candidate.glb` est la sortie. Depuis la racine :

```sh
node tools/morocco_character/refine_shoulders.mjs
python tools/morocco_character/verify_shoulders.py
MOROCCO_GLB=tools/morocco_character/shoulders/candidate.glb node tests/morocco-shoulders.test.mjs
MOROCCO_GLB=tools/morocco_character/shoulders/candidate.glb node tests/morocco-character.test.mjs
MOROCCO_GLB=tools/morocco_character/shoulders/candidate.glb node tests/morocco-retarget.test.mjs
node tools/morocco_character/audit_shoulders.mjs
node tools/morocco_character/audit_shoulders.mjs tools/morocco_character/shoulders/candidate.glb
node tools/morocco_character/audit_shoulder_deformation.mjs
./blender-5.0.0-linux-x64/blender -b -t 6 --python tools/morocco_character/render_shoulders.py
python tools/morocco_character/compose_shoulders.py
```

Cette étape vient après `refine_motion.mjs` ; elle repart de sa propre sauvegarde pour éviter toute accumulation des corrections.

## Résultats et limites

Sur 32 poses : écartement apparent maximal des bras par rapport au buste ramené d'environ 65–71° à 14° ; angles des coudes maintenus autour de 73–100°, contre environ 9–120° auparavant. Les tests vérifient aussi les clavicules, la coordination bras/jambes, les influences du sternum et la normalisation de tous les poids.

18 tests réussis : épaules (3), personnage (4), animations transférées (3), déplacements (7), interactions (1). Vérification des octets de textures et des pistes non concernées dans `verification.json`.

`deformation.json` mesure les changements de longueur de 3 270 arêtes du haut du torse sur 48 poses. La médiane et les percentiles 95/99 s'améliorent ; quelques compressions extrêmes locales subsistent dans les plis. Ce diagnostic ne remplace pas l'examen visuel et ne constitue pas une simulation de tissu.

`comparaison_epaules.jpg` présente quatre phases appariées de face ; `course_avant_apres.gif` montre la course de dos sur douze phases. Ce sont des rendus Blender des deux vrais GLB, à caméra et éclairage identiques, **pas des captures du jeu**. Electron demeure bloqué dans cet environnement : cadence et aspect dans la scène complète restent à vérifier depuis la session graphique habituelle.
