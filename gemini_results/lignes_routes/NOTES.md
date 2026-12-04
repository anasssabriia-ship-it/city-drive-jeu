# Retraçage des lignes de routes — 6 quartiers modifiés (2026-11-28)

## Périmètre
Union des 6 quartiers modifiés déclarés dans `tools/zone24/zones.json` (+65 m de marge pour boucler les boulevards périphériques, hors zones côtières déjà refaites comme `promenade_hassan2`) :
- `zone24`, `zone29`, `bourgogne`, `bourgogne2`, `bourgogne3`, `bourgogne4`
- Emprise : `X = [-1219, 1198]`, `Y = [-20, 1041]` (`138,6 ha`, `25,65 ha` de chaussée réelle)

## Méthode hybride (chaussées réelles + graphe + squelette)
1. Extraction de l'emprise d'asphalte réelle (`roads_*`) depuis les 12 tuiles `export_unreal/tuiles/*.glb` (`Z_road = 0,042 m`, marquage posé à `Z = 0,060 m`).
2. Détection stricte des **9 vrais ronds-points circulaires** (circularité `>= 0,87`, variance radiale `<= 11 %`, exclusion des îlots séparateurs et îlots bâtis) → anneaux concentriques lisses.
3. Fusion des arêtes colinéaires de `assets/roads.json` (hors `routes_fermees.json`) + **reprise automatique par squelette morphologique** des 83 tronçons d'asphalte absents de `roads.json` (dont les deux chaussées séparées du Bd Zerktouni et des boulevards à terre-plein).
4. **Recentrage exact** de chaque axe sur le vrai milieu de la chaussée par lancer de rayons perpendiculaires gauche/droite (pas `0,25 m`), avec détection automatique des chaussées à sens unique parallèles (boulevards divisés).
5. Hiérarchie lisible et découpage strict à l'intérieur de l'asphalte (`buffer -0,18 m`, zéro peinture sur trottoirs/îlots) :
   - `< 5,2 m` : ruelles non marquées ;
   - `5,2 – 7,8 m` : axe médian pointillé propre (`3 m / 5 m`, largeur `14 cm`) ;
   - `>= 7,8 m` : rives continues (`12 cm` à `0,32 m` du bord, ouvertes aux rues transversales) + voies pointillées (`3 m / 5 m`) + **double ligne continue** sur les grands boulevards bidirectionnels `>= 12,8 m` ;
   - Passages piétons zébrés aux grands carrefours et entrées de ronds-points (espacés `>= 45 m`, avec coupure nette des lignes de voie).

## Fichiers livrés (planches pour validation avant installation)
- `planche_ensemble_avant_apres.jpg` — vue d'ensemble Avant / Après sur les 6 quartiers
- `planche_zone24_bourgogne1_3.jpg` — zoom Zone 24, Bourgogne 1 & 3, rond-point et Bd Zerktouni
- `planche_bourgogne2_4.jpg` — zoom Bourgogne 2 & 4, boulevards à terre-plein et rues
- `planche_zone29.jpg` — zoom Zone 29 (avenues et réseau est)
- `planche_zooms_details.jpg` — 4 zooms très serrés (`0,22 m/px`) sur rond-point, Bd Zerktouni, boulevard divisé et Zone 29
- `marquages_quartiers_modifies.glb` — maillage candidat prêt à intégrer (`58 152` triangles, `2,34 Mo`, matériau `M_r8jhh8`, coordonnées monde exactes)
- `zone_marquage.json` — polygone GeoJSON de la zone retracée (pour masquer les anciens marquages uniquement dans cette zone lors de l'installation)
- `retrace_modified_roads.py` & `export_road_markings_glb.py` — scripts reproductibles

## Application en jeu (Unreal Engine + Build Windows)
- **Hauteur finale** : relevée à **`Z = 0,075 m` (`7,5 cm`)** via `raise_height_glb.py` (même hauteur que `assets/ain_diab_lignes/marquages.glb`, soit `+2,1 cm` au-dessus de tous les patchs `assets/ilots_ville/asphalte_*.glb` culminant à `5,4 cm`).
- **Assets mis à jour** :
  - `assets/marquages_gemini/marquages_quartiers_modifies.glb` (installé)
  - `assets/marquages_arrondis/m_-1_0.glb` (`-14 578` anciens triangles retirés dans la zone, sauvegarde `.avant_gemini_lignes_20261128`)
  - `assets/marquages_arrondis/m_0_0.glb` (`-7 965` anciens triangles retirés dans la zone, sauvegarde `.avant_gemini_lignes_20261128`)
  - `tools/mur_foret/import_unreal.py` (`'marquages_gemini/'` ajouté à `TOUJOURS_POSER`)
- **Import Unreal & Build** :
  - Import + pose ciblée dans World Partition (`unreal_importer_et_poser.py`, `M_r8jhh8`, Nanite OFF, collision OFF via `sans_collision.py`, `SAUVE_OK` dans `import_poser.txt`).
  - Build Windows (`Casa.exe`) réussi (`BUILD SUCCESSFUL`).
- **Vérification visuelle en jeu** : `planche_captures_jeu.jpg` et `captures_jeu/*.jpg` (5/5 vues validées : Rond-Point Bourgogne, Bd Zerktouni vue aérienne & vue conducteur, Bourgogne 4, Zone 29).

> **Statut** : appliqué dans `assets/`, importé et posé dans Unreal Engine (`/Game/Maps/Casa`), compilé (`Casa.exe`) et validé visuellement en jeu.
