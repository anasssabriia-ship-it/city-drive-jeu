# Étude des blocages — 9 novembre 2026

Le rapport principal est `etude_blocages_codex.md` / `.txt` à la racine du projet.
Les huit journaux capturés, résultats JSON, graphiques et empreintes sont dans
`render-backups/freeze_study_20261109/`. Les instantanés ne sont pas des journaux
de toutes les images : aucun taux de blocage ni FPS quotidien n’en est déduit.

- `analyse_logs.py` : seuils, attribution prudente et positions des accrocs.
- `historical.py` : anciens trajets, A/B et profils CPU datés.
- `catalog.mjs` : exécute seulement la configuration de `main.js`, avant le
  renderer, avec lecture locale des JSON ; ajoute les définitions de villas.
- `assets.py` : coûts de fichiers, bornes transformées et scénarios de résidence.
  Les nombres de triangles sont des inventaires, pas des dessins mesurés.
- `traffic_probe.mjs` : vrai chargement/préparation des géométries de 59 modèles,
  variantes de vitrage et reproductions de cycle de vie. Les images ont leurs
  dimensions réelles mais ne sont pas décodées ; la moyenne de couleur est blanche.
  Le test de déformation appelle la vraie méthode `Car.dent` sur des géométries
  physiques réelles, sans constructeur/clignotants ni contexte WebGL.
- `variants.py` : empreintes source/KTX2/LOD et indices de matériaux.
- `system_snapshot.py` : deux secondes de compteurs système, indépendantes des
  moments des blocages. Le namespace ne permet pas d’observer tout le bureau.
- `figures.py` et `report.py` : pièces jointes et synthèse à partir des résultats.

Les commandes de reproduction sont dans le rapport. Les copies initiales des
journaux et `source-hashes-start.json` sont conservées pour cette étude ; une
nouvelle campagne doit créer un autre dossier daté et capturer ses propres sources.
Les scripts ne modifient ni le code du jeu, ni ses actifs, ni sa configuration.
Les observations GPU nouvelles restent indisponibles dans cet environnement.
