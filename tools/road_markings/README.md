> Intervention annulée à la demande de l’utilisateur : anciens marquages et anciens trottoirs restaurés le 10 novembre 2026. Les outils et aperçus ci-dessous sont conservés comme archives.

# Marquages routiers — 10 novembre 2026

Retraçage hors ligne de la peinture des tuiles de Casablanca et des quatre
tronçons de route ajoutés sur la corniche. Les nouveaux GLB remplacent les
anciens fichiers chargés par le jeu : aucun chargeur, shader, texture ou
calcul par image supplémentaire.

## Tracés

- Axes des grandes routes issus du graphe existant `assets/roads.json`,
  raccordés en polylignes et lissés pour éliminer les oscillations dues au
  squelette métrique et aux anciens milieux de triangles.
- Séparateurs de 14 cm, pointillés de 3 m avec 5 m d'intervalle, mesurés le
  long du tracé ; une même phase traverse les limites des tuiles.
- Interruptions aux intersections, absence de peinture sur les trottoirs
  et îlots, suppression des petits résidus laissés par les découpes.
- Lignes de rive de 12 cm reconstruites à partir des véritables emprises
  de chaussée, en conservant les interruptions prévues dans les anciens
  corridors de peinture. Anneaux de pointillés existants des ronds-points
  conservés.
- Corniche : raccords des lignes de rive lissés, voies et pointillés
  dessinés précédemment conservés, mêmes corrections dans les variantes KTX2.

Le tracé vise une présentation plus régulière. Ce n'est pas une restitution
de la signalisation réelle de chaque rue : le nombre de voies de la carte
est estimé depuis les largeurs du graphe existant. Les autres routes propres
à des bâtiments ou aménagements autonomes gardent leur modèle.

Les maillages de chaussée, trottoirs, bâtiments, végétation et mobilier sont
préservés. Les empreintes des attributs et indices hors peinture sont vérifiées
avant et après écriture. Les matériaux/images d'origine sont conservés ;
la compaction du GLB peut renuméroter leurs vues de buffers.

## Production et contrôles

```sh
python3 tools/road_markings/build.py
python3 tools/road_markings/install.py
python3 tools/road_markings/corniche.py
python3 tools/road_markings/verify_math.py
python3 tests/corniche_corners_test.py
node --experimental-default-type=module tools/road_markings/validate_loader.mjs
MPLCONFIGDIR=/tmp/city-markings-mpl python3 tools/road_markings/preview.py
```

Ces scripts constituent une passe sur les copies avant intervention, et non
un correcteur générique de futurs modèles modifiés. L'installateur refuse
d'écraser une tuile modifiée indépendamment depuis sa sauvegarde. Le cache
`network-v1.pkl` est produit localement ; le supprimer si le graphe ou les
paramètres de génération sont modifiés.

Sauvegardes, candidats et rapports : `render-backups/road_markings_20261110/`.
`installed.json` et `corniche.json` indiquent les comptes de triangles, tailles
et empreintes des fichiers installés. La génération vérifie la présence des
triangles de peinture sur la chaussée ; l'installation vérifie les données
finies et élimine les triangles effondrés après conversion en float32.

Les contrôles portent sur les longueurs/espacements, la phase des pointillés,
les courbes, les indices et le chargement par le vrai GLTFLoader de Three.js.
Les tests des angles de corniche vérifient que les géométries corrigées et
leurs textures restent intactes. Leur comparaison des images utilise les
références d'images de chaque fichier, afin d'accepter la renumérotation valide
des buffers après compaction.

Les images dans `comparaisons/marquages_20261110/` sont des vues en plan des
vrais maillages avant/après, sans bâtiments ni ajouts de décor et sans les
effets du moteur. Elles ne sont pas des captures Electron. Aucun FPS ni
temps GPU n'est mesuré dans cette session.
