# Personnage affiné — 9 novembre 2026

La version actuelle est décrite dans la [passe de mouvement complet et des mains](../natural/README.md), réalisée après les deux premières passes.

Complément installé ensuite : [correction des épaules et des bras](../shoulders/README.md). Pour reconstruire la version actuelle, appliquer aussi `refine_shoulders.mjs` après cette première passe. Les chiffres et rendus ci-dessous décrivent la première passe.

Référence visuelle : `Avenue marocaine vers la grande mosquée.png`, fournie par l'utilisateur. Le personnage existant reste la base : visage, cheveux, maillot marocain rouge et vert, jean bleu, baskets blanches, montre et atlas PBR conservés. Le jean est resserré autour des axes de chaque jambe, notamment aux mollets et aux chevilles ; le maillot est légèrement ajusté à la taille. Les normales sont recalculées en raccordant les coutures UV.

Les animations proviennent des fichiers de l'utilisateur :

- **Walk** : `mr_man_walking.glb`, cycle unique recalé sur un contact du pied gauche, joué en 0,8 s pour la marche du jeu.
- **Run** : `neymar_runing.glb`, prise contenant presque deux cycles. Période mesurée de 0,644 s ; extraction d'un seul cycle, également démarré au contact gauche pour les transitions.

Les rotations, torsions, coudes et balancements du buste sont transférés entre les repères des squelettes. La translation horizontale est retirée. Les semelles du maillage exporté servent à corriger la hauteur, en conservant l'envol présent dans la course. Cette correction inclut les parties des chaussures pondérées sur le bas des jambes. L'échelle du squelette de Neymar diffère fortement de celle du personnage : une copie des positions aurait placé ses pieds presque un mètre au-dessus du sol.

`Idle`, `Jump` et `GIFReference` restent inchangés. Les vitesses physiques du joueur, ses collisions, sa hauteur de saut et le contrôleur de mélange restent inchangés. Les mouvements fournis sont adaptés aux proportions du personnage ; cela ne garantit pas une absence totale de glissement des pieds à toutes les vitesses du jeu.

## Fichier du jeu

`assets/characters/morocco/morocco.glb` : **2 688 232 octets**, 23 999 triangles, 13 641 sommets, un squelette, cinq clips. L'augmentation est de 42 528 octets. Aucun des deux personnages donneurs et aucune nouvelle texture ne sont chargés à l'exécution.

`before.glb` est la sauvegarde exacte de l'ancien fichier. `motion.glb` est le résultat installé. `verification.json` contient les empreintes SHA-256, les dimensions de la modification et les contrôles de conservation des textures, UV, poids et topologie.

## Reproduire

Depuis la racine du projet, avec les deux GLB toujours dans `/home/videtics/Téléchargements` :

```sh
python tools/morocco_character/refine_denim.py
node tools/morocco_character/refine_motion.mjs
python tools/morocco_character/refine_verify.py
MOROCCO_GLB=tools/morocco_character/refinement/motion.glb node tests/morocco-character.test.mjs
MOROCCO_GLB=tools/morocco_character/refinement/motion.glb node tests/morocco-retarget.test.mjs
```

Le script repart toujours de `before.glb` : les retouches ne s'accumulent pas à chaque exécution. Ne pas relancer l'ancienne chaîne `prepare_provided.py` sur le fichier installé sans réappliquer cette étape.

## Contrôles

15 tests réussis : personnage (4), retarget et contacts (3), déplacements d'origine (7), interactions (1). Les deux cycles sont échantillonnés sur 100 poses pour vérifier les contacts, la translation du bassin et les pointes du maillage. Les transitions marche/course/saut/réception sont exercées sur le vrai squelette dans Three.js.

Les vues `final_*.png` et `comparaison.jpg` sont des **rendus Blender du GLB exporté**, sous éclairage de contrôle. Ce ne sont pas des captures d'Electron. Le lancement d'Electron reste bloqué dans cet environnement ; l'aspect et la cadence en situation de jeu doivent être examinés depuis la session graphique habituelle.

Aperçu animé : `tools/morocco_character/preview.html`, via le serveur local du projet (`npm run serve`).
