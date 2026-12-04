# Historique Gemini (`gemini_results`)

Ce fichier recense les travaux réalisés par Gemini dans `C:\dev\game`, en complément du journal condensé [gemini_changes.txt](../gemini_changes.txt).

---

## 2026-11-28 — Retexturage PBR : Empire Hotel

- **Source** : `C:\Users\anass\Pictures\agentic_0003_pack_glb_model (4).glb` (0,82 Mo, 22 maillages, 11 matériaux unis sans textures ni UV complets).
- **Objectif** : Rendre les textures fidèles à la planche de référence *EMPIRE HOTEL* (crépi vieilli sale avec coulures de pluie, soubassement et bandeau rouge oxyde écaillé, persiennes/portes acajou foncé, stores bordeaux et brun charbon, rideau métallique ondulé du garage, toit béton taché avec salissure d'acrotère).
- **Méthode** :
  1. Génération des textures de base sans raccord (crépi à la chaux, peinture rouge oxyde, bois acajou, béton de toiture, toile de store, tôle ondulée galvanisée) + cartes de hauteur associées.
  2. Correction des normales inversées sur les 22 maillages (notamment les corbeaux sous le bandeau rouge).
  3. Dépliage UV en 4 atlas PBR optimisés (`Empire_Walls` 4096², `Empire_Joinery` 2048², `Empire_Roof` 2048², `Empire_Glass` 512²) avec réduction d'échelle UV sur les faces strictement intérieures et les fondations.
  4. Shading Cycles triplanaire monde + occlusion ambiante (large + serrée) + coulures verticales (acrotère, bandeau, clim, appuis) + usure basse et baking CUDA complet (`BaseColor`, `Normal`, `ORM`).
- **Résultat** :
  - GLB final : [empire_hotel_textured.glb](empire_hotel/empire_hotel_textured.glb) (10,47 Mo, 4 matériaux PBR glTF 2.0, 22 nœuds et emprise conservés à l'identique).
  - Planche 5 vues : [planche_turnaround.jpg](empire_hotel/planche_turnaround.jpg)
  - Comparaison Avant / Référence / Après : [comparaison_avant_apres_ref.jpg](empire_hotel/comparaison_avant_apres_ref.jpg)
  - Notes détaillées : [NOTES.md](empire_hotel/NOTES.md)

---

## 2026-11-28 — Retraçage des lignes de routes : 6 quartiers modifiés (planches de validation)

- **Périmètre** : `zone24`, `zone29`, `bourgogne`, `bourgogne2`, `bourgogne3`, `bourgogne4` (`X = [-1219, 1198]`, `Y = [-20, 1041]`, `25,65 ha` d'asphalte réel, hors `promenade_hassan2` déjà refaite).
- **Corrections apportées** :
  - Recentrage mathématique de chaque axe sur la vraie largeur de chaussée (fin des lignes décentrées ou collées au trottoir).
  - Reprise complète des boulevards divisés absents de `roads.json` (notamment les deux chaussées 3 voies du Bd Zerktouni et les boulevards à terre-plein de Bourgogne).
  - Anneaux concentriques lisses sur les 9 vrais ronds-points circulaires ; interruptions nettes aux carrefours et passages piétons zébrés ; zéro peinture sur les trottoirs ou îlots.
- **Livrables (validation préalable, rien installé dans `assets/` ni Unreal)** :
  - Vue d'ensemble Avant / Après : [planche_ensemble_avant_apres.jpg](lignes_routes/planche_ensemble_avant_apres.jpg)
  - Zone 24 / Bourgogne 1 & 3 : [planche_zone24_bourgogne1_3.jpg](lignes_routes/planche_zone24_bourgogne1_3.jpg)
  - Bourgogne 2 & 4 : [planche_bourgogne2_4.jpg](lignes_routes/planche_bourgogne2_4.jpg)
  - Zone 29 : [planche_zone29.jpg](lignes_routes/planche_zone29.jpg)
  - Zooms rapprochés (carrefours, ronds-points, Bd Zerktouni) : [planche_zooms_details.jpg](lignes_routes/planche_zooms_details.jpg)
  - GLB candidat (`58 152` triangles, `2,34 Mo`) : [marquages_quartiers_modifies.glb](lignes_routes/marquages_quartiers_modifies.glb)
  - Notes techniques : [NOTES.md](lignes_routes/NOTES.md)

---

## 2026-11-28 — Optimisation Empire Hotel sous 1 Mo (`10,47 Mo → 940,6 Ko`)

- **Contrainte** : ne pas dépasser `1 Mo` en glTF 2.0 standard (sans Draco).
- **Actions** :
  - Nettoyage des `2 841` faces strictement invisibles à l'intérieur du bâtiment (dos de murs intérieurs, sous-face de toiture, fondation enterrée, dos des lames de volets d'étage) et fusion en 1 maillage propre (`14 902 → 11 482` triangles, 4 matériaux PBR, `739 Ko` de géométrie).
  - Re-baking CUDA sur les seules faces visibles + compression JPEG équilibrée des 9 cartes PBR (`196 Ko` au total, vitrage PBR natif 0 Ko).
- **Résultat** : [empire_hotel_textured.glb](empire_hotel/empire_hotel_textured.glb) (**`940,6 Ko` = `0,92 Mo`**), contrôlé sur les 5 vues ([planche_turnaround.jpg](empire_hotel/planche_turnaround.jpg), [comparaison_avant_apres_ref.jpg](empire_hotel/comparaison_avant_apres_ref.jpg)).

---

## 2026-11-28 — Application en jeu des lignes de routes retracées (Unreal + build Windows)

- **Installation des fichiers** :
  - Nouveau maillage installé dans `assets/marquages_gemini/marquages_quartiers_modifies.glb` (`58 152` triangles, `2,34 Mo`), relevé à **`Z = 0,075 m` (`7,5 cm`)** (identique à `assets/ain_diab_lignes/marquages.glb`, soit `+2,1 cm` au-dessus de tous les patchs `ilots_ville/asphalte_*.glb`).
  - Anciens marquages retirés uniquement dans l'emprise des 6 quartiers sur `assets/marquages_arrondis/m_-1_0.glb` (`-14 578` triangles) et `m_0_0.glb` (`-7 965` triangles), avec sauvegardes `.avant_gemini_lignes_20261128`.
  - Ajout de `'marquages_gemini/'` dans `TOUJOURS_POSER` de [import_unreal.py](../tools/mur_foret/import_unreal.py).
- **Import Unreal & Build Windows** :
  - Import + pose ciblée dans World Partition via [unreal_importer_et_poser.py](lignes_routes/unreal_importer_et_poser.py) (chargement ciblé des seuls acteurs concernés, matériau `M_r8jhh8`, Nanite désactivé, collision désactivée via `sans_collision.py`, sauvegarde `SAUVE_OK`).
  - Compilation Windows (`Casa.exe`) réussie (`BUILD SUCCESSFUL`).
- **Vérification en jeu (5 captures)** :
  - Planche récapitulative : [planche_captures_jeu.jpg](lignes_routes/planche_captures_jeu.jpg)
  - Captures individuelles : `captures_jeu/{000_rond_point_bourgogne,001_bd_zerktouni_haut,002_bd_zerktouni_rue,003_bourgogne4_blvd,004_zone29_avenue}.jpg` — lignes blanches nettes, continues et sans chevauchement d'asphalte ni anciens tracés résiduels.

---

## 2026-11-28 — Reconstruction HD des 14 immeubles du catalogue (`catalogue_immeubles_20261127`)

- **Immeubles refaits de zéro en géométrie architecturale HD creusée + PBR** :
  `B07 barre_blanche`, `B08 beige_climatiseurs`, `B11 blanc_courbe`, `B12 blanc_palmiers`, `B14 boulevard_jaune`, `B23 mixte_bleu`, `B24 moderniste_bas`, `B25 ocre_paraboles`, `B26 oriels`, `B27 pluriel`, `B28 quatre_couleurs`, `B29 rangee_pastel`, `B30 residence_beige_angle`, `B31 saham`.
- **Qualité & précision** :
  - Vraies baies creusées (`24–38 cm`) avec tableaux/linteaux assombris par AO, appuis saillants, volets roulants ou persiennes bois à deux vantaux, et verre PBR texturé avec profondeur intérieure.
  - Vraies loggias profondes (`1,1–1,35 m`) et courbes lisses (`14–16` segments), suppression de tous les défauts du catalogue (palmiers collés, balcons flottants, toits triplés ou en peigne, arrières Minecraft, paraboles plates bleues, trous de ciel).
  - Poids global divisé par plus de 2 (`24,6 Mo → 11,1 Mo`, `11/14` sous `1 Mo`, moyenne `8 867` triangles par immeuble, emprises et origines compatibles `bourgogne4`).
- **Livrables (validation avant installation dans `assets/` et Unreal)** :
  - Planche catalogue générale 14 immeubles : [planche_catalogue_14_immeubles.jpg](immeubles_refaits/planche_catalogue_14_immeubles.jpg)
  - Planches individuelles 4 vues : `immeubles_refaits/planches_comparaison/<cle>_comparaison.jpg`
  - Modèles GLB : `immeubles_refaits/glbs/<cle>.glb`
  - Tableau complet et notes : [NOTES.md](immeubles_refaits/NOTES.md)


---

## 2026-11-28 — Retravail des textures Photo HD sur les 14 immeubles du catalogue

- **Objectif** : Conserver exactement la géométrie 3D propre reconstruite (courbes 14–16 segments, angles arrondis/chanfreinés, toits unifiés, véranda émeraude, pavés de verre, vraies paraboles 3D, zéro balcon flottant ni toit triplé) tout en retrouvant **les textures exactes des planches de référence** (patines, commerces, enseignes, volets, façades).
- **Méthode (`prep_photo_data.py` + `photo_layer.py` + `build_photo.py`)** :
  - Nettoyage automatique par remplissage des halos blancs de ciel en bord supérieur des photos sources (`photo_tex_clean/<cle>/`, sans modifier `assets/bourgonne/`).
  - Subdivision automatique des murs sur chaque frontière de plan photo (`barre_blanche` 8 travées, `blanc_palmiers` arrière double, `quatre_couleurs` arrière 4 pans + suppression de la marge blanche sur `arr2`, `mixte_bleu` socle travertin, `beige_climatiseurs` aile gauche + faille courbe).
  - Calage précis (`PLAN_FIT`) des hauteurs/largeurs photo, embrasures de fenêtres creusées (`20 cm`), et conservation des arrières HD creusés propres sur crépi photo réel (`mur.jpg`) pour `boulevard_jaune`, `ocre_paraboles` et `oriels`.
- **Résultat (14/14 contrôlés visuellement)** :
  - **Tous les 14 GLB sont sous `760 Ko`** (`346 Ko` à `755 Ko`, total **`6,99 Mo`** contre `24,6 Mo` d'origine = `-72 %`, moyenne **`1 784` triangles** contre `18 225` avant).
  - Planche catalogue générale 14 immeubles : [planche_catalogue_14_immeubles.jpg](immeubles_refaits/planche_catalogue_14_immeubles.jpg)
  - 14 planches comparatives 4 vues (Photo HD) : `immeubles_refaits/planches_comparaison_photo/<cle>_comparaison.jpg`
  - 14 modèles GLB finaux : `immeubles_refaits/glbs_photo/<cle>.glb`
  - Tableau complet : [NOTES.md](immeubles_refaits/NOTES.md)


---

## 2026-11-28 — Reprise complète des angles, courbes et balcons 3D (14 immeubles v3)

- **Corrections structurelles (angles & courbes)** :
  - Projection photo rendue **strictement coplanaire** (`dot >= 0,96`, tolérance de plan `<= 0,42 m`) : aucune photo plate n'est plus étirée à 45° sur les cylindres courbes, chanfreins, bandeaux horizontaux, dalles de balcons ou pilastres.
  - Extraction d'échantillons photo sans raccord dépliés en **longueur d'arc** : `moderniste_bas` (vrais pavés de verre gris-olive, bandeaux béton crème, acrotère écaillé calé `1:1`, entrée d'angle en retrait sous porte-à-faux) et `mixte_bleu` (moucharabieh photo enroulé à 90°, angle courbe bleu poudre calibré, bandeaux blancs continus, édicule propre).
  - **Restauration de tous les vrais balcons, garde-corps 3D et loggias d'angle** : `blanc_courbe` (5 balcons quart-de-rond + portes courbes + baie 3 pans + terrasse 2e), `barre_blanche` (5 balcons d'angle chanfreinés soutenant solidement la véranda émeraude), `blanc_palmiers` (5 balcons courbes Art Déco + doubles portes), `beige_climatiseurs` (vrai angle gauche arrondi `R = 1,65 m` + pergola courbe + faille courbe de 7 balcons), `boulevard_jaune` (6 balcons chanfreinés X 3D + 7 niveaux de loggias latérales turquoise), `saham` (pile arrondie lisse + terrasse supérieure courbe en retrait + façade droite 4 cols & enseignes `SAHAM`), `residence_beige_angle` (chanfrein gauche fenêtré + édicule toiture chanfreiné sans débord + balcons latéraux), `rangee_pastel` (loggias d'angle droit à écrans perforés), `pluriel`, `oriels`, `ocre_paraboles` (garde-corps X 3D) et `quatre_couleurs`.
- **Résultat (14/14 contrôlés visuellement, 14/14 sous `1 Mo`)** :
  - Poids : `372 Ko` à `993 Ko`, total **`9,58 Mo`** contre `24,6 Mo` d'origine (**`-61 %`**), moyenne **`4 623` triangles** contre `18 225` avant (**`-75 %`**).
  - Planche catalogue générale : [planche_catalogue_14_immeubles.jpg](immeubles_refaits/planche_catalogue_14_immeubles.jpg)
  - 14 planches comparatives 4 vues : `immeubles_refaits/planches_comparaison_photo/<cle>_comparaison.jpg`
  - 14 GLB finaux : `immeubles_refaits/glbs_photo/<cle>.glb`
  - Tableau détaillé : [NOTES.md](immeubles_refaits/NOTES.md)


---

## 2026-11-28 — Vraies vitres & vrais garages façon *Empire Hotel* (14 immeubles) + refonte `blanc_courbe`, `ocre_paraboles`, `pluriel` (v4)

- **Vraies vitres PBR sur les 14 immeubles** : chaque fenêtre creusée (`22 cm`) et vitrine utilise désormais un vrai verre physique fumé ou bleu réfléchissant (`Roughness = 0,06–0,07`, `Metallic = 0,22–0,28`, `Coat = 0,85–0,90`) avec cadres 3D, meneaux et volets roulants/persiennes (zéro fenêtre photo mate).
- **Vrais garages 3D sur les 14 immeubles** : cavités profondes (`36–38 cm`) avec rideaux métalliques ondulés galvanisés (`Metallic = 0,62`, normale `0,85`), caisson acier supérieur, glissières latérales, barre basse acier et serrure, plus vitrines commerciales fumées 3D.
- **Refonte complète des 3 immeubles signalés** :
  - `B11 blanc_courbe` (`966,4 Ko`) : façade droite plate + **5 balcons semi-elliptiques** en façade + **oriel quart d'ellipse 14 segments** vitré + terrasse ouverte au 2e + arrière exact en **3 gradins** + 6 garages/vitrines.
  - `B25 ocre_paraboles` (`886,5 Ko`) : **7 étages exacts 1:1** + **4 bow-windows trapézoïdaux** alignés au pixel (menuiseries blanches 6 carreaux + croisillons fer forgé X 3D) + soubassement grillagé + arrière 6×7 + 10 paraboles 3D.
  - `B27 pluriel` (`957,3 Ko`) : abandon des textures palmiers fondues/déformées, reconstruction propre avec **angle avant-gauche arrondi (`R = 3,0 m`)**, **tour centrale `Pluriel`** nette, loggias/balcons 3D et 12 garages/vitrines.
- **Livrables (14/14 sous `1 Mo`, total `10,68 Mo` vs `24,6 Mo`)** :
  - Planche catalogue générale : [planche_catalogue_14_immeubles.jpg](immeubles_refaits/planche_catalogue_14_immeubles.jpg)
  - 14 planches 4 vues : `immeubles_refaits/planches_comparaison_photo/<cle>_comparaison.jpg`
  - 14 GLB finaux : `immeubles_refaits/glbs_photo/<cle>.glb`
  - Tableau complet : [NOTES.md](immeubles_refaits/NOTES.md)



---

## 2026-11-28 — Raffinement final haute précision des 14 immeubles (< 2,5 Mo chacun, v5)

- **Objectif** : Pousser au maximum la finesse géométrique, matérielle et architecturale des 14 immeubles tout en respectant strictement la limite de **`2,5 Mo`** par GLB.
- **Améliorations globales (`prep_photo_data.py`, `arch_kit_hd.py`, `photo_layer.py`)** :
  - Photos nettoyées en qualité `JPEG 90` + export glTF `86` (garde-fou automatique `< 2 450 Ko`) + liaison d'une **carte normale d'enduit** (`plaster_nrm.jpg`) sur toutes les façades photo.
  - Verre *Empire Hotel* encore plus réaliste (`Roughness 0,050–0,055`, `Coat 0,90–0,95`), encadrements & meneaux extrudés en **3D**, **appuis de fenêtres saillants (`+9,5 cm`)**, **garages 3D complets** (caisson acier, rails, rideau ondulé galvanisé, barre basse en T, serrure, poignée, seuil basalte) et vitrines à poignées métalliques.
  - Courbes lissées à **16–20 segments**, garde-corps fer forgé densifiés, couvertines d'acrotère et **édicules de toiture détaillés** (`add_roof_bulkhead` avec débord, porte acier 3D et groupe clim).
- **Raffinements ciblés par immeuble (`build_hd_wave1..4.py`)** :
  - `B24 moderniste_bas` (`522,5 Ko`) : auvents bois persiennés inclinés 3D, angle pavés de verre 20 segs, entrée courbe 18 segs, édicule + clim.
  - `B23 mixte_bleu` (`739,4 Ko`) : grilles ventrues en fer forgé 3D sur l'aile beige, garde-corps terrasse 14 segs, débord d'édicule + clim.
  - `B11 blanc_courbe` (`1 233,2 Ko`) : oriel quart d'ellipse et 5 balcons semi-elliptiques lissés à 18 segs, prune foncé enrichi, édicule détaillé.
  - `B14 boulevard_jaune` (`1 390,1 Ko`) : croisillons X denses + console basse sous balcons chanfreinés, 2 édicules détaillés.
  - `B25 ocre_paraboles` (`1 675,2 Ko`) : croisillons X enveloppant face & pans biais des 4 bow-windows, 12 paraboles concaves, 2 antennes TV, édicule détaillé.
  - `B26 oriels` (`937,0 Ko`) : balcons & garde-corps 3D ajoutés sur les piles gauche et droite, marbre foncé brillant, édicule détaillé.
  - `B08 beige_climatiseurs` (`1 807,4 Ko`) : angle gauche 16 segs avec **entresol vitré bleu courbe**, faille courbe 12 segs à 4 lisses, entrée centrale moulurée, édicule détaillé.
  - `B28 quatre_couleurs` (`617,9 Ko`), `B29 rangee_pastel` (`932,6 Ko`), `B07 barre_blanche` (`735,0 Ko`), `B12 blanc_palmiers` (`1 471,7 Ko`), `B27 pluriel` (`1 209,6 Ko`), `B30 residence_beige_angle` (`1 234,4 Ko`), `B31 saham` (`1 506,9 Ko`) : entrées d'angle vitrées 3D (`barre_blanche`, `residence_beige_angle`, `pluriel`, `saham`), 2 fenêtres courbes/étage + bandeau RDC (`pluriel`), couronne Art Déco moulurée à gradins + 2 rideaux courbes cadrés (`blanc_palmiers`), édicules de toiture détaillés.
- **Résultat (14/14 contrôlés visuellement, 14/14 sous `1,8 Mo` — bien en dessous de `2,5 Mo`)** :
  - Total **`15,64 Mo`** (vs `24,6 Mo` d'origine = `-36 %`), moyenne **`1,12 Mo`**, max **`1,77 Mo`** (`beige_climatiseurs.glb`).
  - Planche catalogue générale : [planche_catalogue_14_immeubles.jpg](immeubles_refaits/planche_catalogue_14_immeubles.jpg)
  - 14 planches 4 vues : `immeubles_refaits/planches_comparaison_photo/<cle>_comparaison.jpg`
  - 14 GLB finaux : `immeubles_refaits/glbs_photo/<cle>.glb`
  - Tableau complet : [NOTES.md](immeubles_refaits/NOTES.md)



---

## 2026-11-28 — Remplacement en jeu des immeubles refaits (Unreal Engine 5.8 + `Casa.exe`)

- **Détection & installation des fichiers** :
  - Remplacement des **14 modèles sources** dans `assets/bourgonne/<cle>.glb` (sauvegardes `.avant_gemini_v5_20261128`).
  - Détection dans `export_unreal/manifeste.json` et `C:\dev\Casa\Content\Casa\Reperes\` des **4 bâtiments déjà déployés dans Bourgogne 4** (`18` StaticMeshes, **`49` instances** au total) :
    - `B08 beige_climatiseurs` (`5` instances : base, `_c1`, `_c2`, `beige_court` recoupé à `25,0 m`, `beige_court_c2` + asset `beige_court_c1`).
    - `B27 pluriel` (`20` instances : base, `_c1`, `_c2`, `_c3`).
    - `B28 quatre_couleurs` (`5` instances : base, `_c1`, `_c2`, `_c3`).
    - `B31 saham` (`19` instances : base, `_c1`, `_c2`, `_c3`).
  - Régénération propre de `assets/bourgogne4/beige_court.glb` (`1 638,3 Ko`) et des **13 variantes couleur** `_c1.._c3` (`587,9 Ko` à `1 778,5 Ko`, toutes `< 2,5 Mo`, en préservant intactes toutes les cartes normales, vitres, toits, enseignes, volets et stores).
- **Import Unreal & Build Windows** :
  - Réimport ciblé World Partition via [unreal_remplacer_immeubles.py](immeubles_refaits/unreal_remplacer_immeubles.py) : `18` StaticMeshes réimportés avec matériaux PBR, Nanite + collision complexe exacte (`CTF_USE_COMPLEX_AS_SIMPLE`), `49` acteurs remplacés aux positions exactes (`SAUVE_OK`, `EMPREINTES_OK`).
  - Compilation Windows (`Casa.exe`) réussie (`BUILD SUCCESSFUL`).
- **Vérification en jeu (6 captures)** :
  - Planche 6 vues en jeu : [planche_captures_jeu_bourgogne4.jpg](immeubles_refaits/planche_captures_jeu_bourgogne4.jpg)
  - Captures individuelles : `immeubles_refaits/captures_jeu/{000_01_quatre_couleurs,001_02_beige_climatiseurs,002_03_beige_court,003_04_pluriel_rue,004_05_saham_angle,005_06_bourgogne4_aerien}.jpg` — alignement exact sur les trottoirs, vitres réfléchissantes, vrais garages 3D, enseignes `SAHAM` / `Pluriel` nettes et variantes couleur cohérentes.



---

## 2026-11-28 — Amélioration complète du jeu **Casa** (Performances, Golden Hour/Jour-Nuit, Physique/Caméra, Audio, IA & HUD — `Casa.exe`)

- **Performances & Assets Unreal** :
  - **4 LODs** générés sur `SM_ClotureJardin_PalmierCanaries` (`194 101` instances) + **3 LODs** sur 6 gros maillages instanciés + **Nanite** activé sur les 7 haies haut-poly ([optimiser_assets_unreal.py](amelioration_complete/optimiser_assets_unreal.py)).
  - Calibration VRAM RTX 3070 (`DefaultScalability.ini` : pool `3 000 Mo` en High, TSR + `r.PSOPrecaching=1` dans `DefaultEngine.ini`, zéro `Ensure`).
  - Suppression des HairStrands Grooms sur la foule (`CasaFoule.cpp`), throttling du scan d'acteurs (`CasaInstances.cpp`) et préchargement async du klaxon/Foley (`CasaControleur.cpp`).
- **Lumière, Couleurs & Cycle Jour/Nuit (`T`)** :
  - Réactivation de **`USkyAtmosphereComponent`**, **`UVolumetricCloudComponent`**, **`SkyLight` temps réel** et **ACES Filmic** avec `LocalExposure`, passage par défaut en **Golden Hour atlantique (`16h00`)** et cycle complet sur la touche **`T`** (Golden Hour / Matin / Midi / Coucher / Nuit / Auto).
- **Physique Véhicules, Caméra & VFX** :
  - Personnalité physique calibrée sur les **11 fiches voitures JSON** (grip, ABS, TCS, barres anti-roulis), **FOV dynamique (`74° → 88°`)**, **4 vues caméra (`C`)**, collision caméra murs, micro-secousses chocs/bosses/haute vitesse, **phares avant (`X` + auto nuit)**, **traces de pneus persistantes (`M_Skidmark_Decal`)**, bris de verre GPU Niagara (`NS_Squib_Glass`), 4 `PhysicalMaterial` et bruit de vent/roulement.
- **Audio, IA & HUD** :
  - Filtre passe-bas d'isolation habitacle (`1 650 Hz`) + brise côtière Corniche (`CasaAmbiance`), bruitages de pas Foley + atterrissage (`CasaControleur`), trafic porté à `52` voitures + `18` garées avec **klaxon IA** (`CasaCirculation`), foule à `48` piétons, et nouveau **HUD Canvas moderne** (`CasaProjectionHUD`).
- **Build & Contrôle en jeu (`BUILD SUCCESSFUL`, zéro `Ensure`)** :
  - Planche 6 vues en jeu : [planche_amelioration_en_jeu.jpg](amelioration_complete/planche_amelioration_en_jeu.jpg)
  - Notes détaillées : [NOTES.md](amelioration_complete/NOTES.md)

## 2026-11-29 — Effets Niagara GPU Stateless sur mesure (`Casa.exe`)
- 5 matériaux procéduraux + 6 systèmes Niagara GPU *Stateless* (`NS_Casa_Etincelles`, `NS_Casa_Echappement`, `NS_Casa_Flamme`, `NS_Casa_AmbianceRue`, `NS_Casa_Papiers`, `NS_Casa_Pluie`) générés dans `/Game/Casa/Effets/` et préchargés en async (zéro `FlushAsyncLoading`, zéro `Ensure`).
- Touche `R` ajoutée pour la pluie en option (éteinte par défaut). Voir `gemini_results/niagara_vfx/NOTES.md`.

## 2026-11-29 — Minimap Radar GTA + Audio Casablanca (14 sons) + Chaussée mouillée dynamique (`Casa.exe`)
- Radar GTA orienté caméra en bas à gauche (`M`) avec rues `routes.bin`, trafic, repères, Nord rotatif et nom de quartier en direct.
- 14 sons d'ambiance City Sample + vagues Atlantique sur la Corniche + pluie filtrée en habitacle (`fond=1 trafic=1 vagues=1 pluie=1 mpc=1`), 0 `Ensure`, 0 `FlushAsyncLoading` en jeu.
- `MPC_Casa_Meteo` + `M_Casa_Asphalte` : route mouillée et flaques miroir progressives sur `R` (100 % identique à sec). Voir `gemini_results/minimap_audio_pluie/NOTES.md`.


---

## 2026-12-03 — Intégration des 7 améliorations SandbarCity validées (Casa UE 5.8)

- **Rapport d'audit comparatif** : [rapport_sandbarcity_vs_casa.html](rapport_sandbarcity_vs_casa.html) (analyse approfondie + grille interactive).
- **7 améliorations cochées implémentées (3 non cochées strictement laissées intactes)** :
  1. **Local Exposure (`0.8 / 0.8`)** : `DefaultEngine.ini` + `CasaLumiere.cpp`.
  2. **HLSL Interior Mapping 3D (0 texture)** : `/Game/Casa/Materiaux/M_Casa_Fenetre_Interior`, `zb_glass1`, `cafe_glass`, `cafe_window` (profondeur diurne subtile + pièces chaudes illuminées la nuit via `MPC_Casa_Meteo.Nuit`).
  3. **`wallBase` Vertical Grime** : injecté en HLSL (safe sur pentes via `ObjectPositionWS`/`ObjectBounds`) sur le maître `/Game/Casa/Materiaux/M_Casa_Maitre` (+ 6 matériaux `zb_*`), couvrant les 1 790+ immeubles OSM de Casablanca.
  4. **Pack 51 decals CC0 ambientCG (~8,55 Mo)** : extraits dans `Content/Decals/` (`M_Decal_Master`, `Tactile`, `Leaking`, `WallGrime`, `ChewingGum`, `Graffiti`, `Mural`), streamés autour de la caméra (`2 380` placements dans `Donnees/details_urbains.json`).
  5. **Flotte côtière animée (4 modèles CC BY 4.0 Sketchfab)** : `SM_SM_Riva`, `SM_SM_Sailboat`, `SM_SM_Yacht`, `SM_SM_YachtB` (`35` bateaux au large de Hassan II, Marina, El Hank, Corniche à `Z = -35 cm` avec houle douce 20 Hz).
  6. **Micro-détails de rue HISM (CC BY 4.0 Sketchfab)** : `2 200` props (`SM_Manhole0..3`, `SM_StormDrainScan`, `SM_TrashCanCity`, `SM_DumpsterBig`, `SM_SM_CafeTableSet`, `CafeUmbrella`, chariots café/hotdog/glaces) avec recalage sol `ECC_WorldStatic`.
  7. **Équations de conduite Chaos (`CasaVoiture.h/.cpp`)** : direction bornée en accélération latérale (`1100 cm/s²`) avec compensation `Sqrt()`, baisse d'adhérence arrière au frein à main (`3.24 -> 1.50`, avant `2.65`), COM abaissé (`<= 28 cm`), caméra marche arrière auto 180° (`< -180 cm/s`).
- **Attributions CC0 & CC BY 4.0** : `C:\dev\Casa\CREDITS_SANDBAR_CC.md`.
- **Vérification (`-CasaTest` + `-CasaTour` jour `16h00` & nuit `21h30`)** : `ExitCode=0`, `0 Ensure`, `0 Fatal`, `0 warning ISM Sketchfab`, `0 warning AttachTo`, `[details] pret : bateaux=4/4 (35 poses), props=12/12 (2200 plans), decals=25/25 (2380 plans)`. Captures dans `sandbarcity_upgrades/{jour,nuit}/`.

---

## 2026-12-03 — Reconstruction 3D propre + stuc PBR haute définition sous 3 Mo : Façade Hi3D (`48,73 Mio → 2,38 Mio`)
- **Source** : `Pictures/Hi3D_Modèle de Façade d'Immeuble Résidentiel Urbain 3D Réaliste_allparts_20261203_202403.glb` (`48,73 Mio`, `1 957 088` triangles, 2 textures `8192²`).
- **Méthode** : reconstruction architecturale 3D complète (vraies fenêtres 3D creusées à verre PBR réfléchissant, balcons courbes 18 segments verre turquoise + alu brossé, balcons Art Déco 14 segments, loggias à portes coulissantes et garde-corps 3D, vrais joints de dalles 3D sur pignons, atlas enseignes `2048×1024`), habillée d'un **jeu PBR d'enduit taloché marocain raccordable haute définition** (`plaster_stucco_albedo.jpg` 1024² + `plaster_stucco_normal.jpg` 768² + `plaster_stucco_orm.jpg` 512² + `roof_concrete.jpg` 512²) teinté aux couleurs exactes prélevées sur l'original + patine architecturale douce en `COLOR_0` (pied de mur et acrotères, zéro tache d'inpainting).
- **Livrables** : [hi3d_immeuble_facade_lite.glb](hi3d_immeuble_facade/hi3d_immeuble_facade_lite.glb) (**`2,38 Mio` / `2,50 Mo`**, **`21 212` triangles**, `-95,1 %` de poids, `-98,9 %` de triangles, glTF 2.0 standard sans Draco), [planche_avant_apres.jpg](hi3d_immeuble_facade/planche_avant_apres.jpg), [comparaison_lissage_gros_plan.jpg](hi3d_immeuble_facade/comparaison_lissage_gros_plan.jpg), [NOTES.md](hi3d_immeuble_facade/NOTES.md), [ALGORITHME.md](hi3d_immeuble_facade/ALGORITHME.md).

---

## 2026-12-03 — Reconstruction 3D propre + stuc PBR sous 3 Mo (v2 enrichie) : 2 Immeubles d'Angle Hi3D (Art Déco & Réaliste)
- **Immeuble d'Angle Art Déco v2** (`52,74 Mio / 1 963 138 tris → 2,48 Mio / 28 222 tris`, `-95,3 %` de poids, `-98,6 %` de triangles, glTF 2.0 standard sans Draco) :
  - Chapiteaux classiques 3D sur pilastres cannelés, denticules de corniche, frise & ardoises normal-mappées, tambour de coupole fenêtré, encadrements moulurés + petits carreaux + voilages, ferronneries fines Art Déco à losanges/anneaux, enseigne vectorielle `CAFÉ RESTAURANT · LES ARCHERS`, enduit stuc PBR isotrope + patine `COLOR_0`.
  - Livrables : [hi3d_immeuble_angle_artdeco_lite.glb](hi3d_immeuble_angle_artdeco/hi3d_immeuble_angle_artdeco_lite.glb), [planche_avant_apres.jpg](hi3d_immeuble_angle_artdeco/planche_avant_apres.jpg), [NOTES.md](hi3d_immeuble_angle_artdeco/NOTES.md).
- **Immeuble d'Angle Réaliste v2** (`50,54 Mio / 1 954 844 tris → 2,84 Mio / 39 826 tris`, `-94,4 %` de poids, `-98,0 %` de triangles, glTF 2.0 standard sans Draco) :
  - **Vrais balustres tournés galbés 3D en vase** sur toutes les balustrades pierre & tourelles, 3 tourelles courbes à 3 fenêtres par étage + balcons alternés pierre/fer + médaillons octogonaux terre cuite normal-mappés, baies chanfreinées 45° à doubles portes-fenêtres & colonnes cannelées + fenêtre bleutée, arcs 3D à clés de voûte, 2 claustras terre cuite en acrotère, lucarne cintrée & penthouse mansardé à pinacles, aile arrière moderniste, enduit stuc PBR isotrope + patine `COLOR_0`.
  - Livrables : [hi3d_immeuble_angle_realiste_lite.glb](hi3d_immeuble_angle_realiste/hi3d_immeuble_angle_realiste_lite.glb), [planche_avant_apres.jpg](hi3d_immeuble_angle_realiste/planche_avant_apres.jpg), [NOTES.md](hi3d_immeuble_angle_realiste/NOTES.md).

---

## 2026-12-04 — Upgrade AAA 2K PBR Complet Visage + Corps + Vêtements (v10, basé sur Jason GTA VI & modèle corps) (`morocco_visage.glb`)
- **Sources** : base riggée `resultats_codex/.../forme_v3/morocco_visage.glb` (`MoroccoRig` + 5 animations préservés) + calibration PBR/anatomie depuis `jason_duvall_-_gta_vi.glb` (visage/peau/micro-poils) et `e6eefc3185fb4bcda7cdf9753924e162.glb` (corps/musculature/vêtements).
- **Améliorations 3D & PBR 2K (`9,60 Mio` / `10,07 Mo`, 0 buffer mort)** :
  - **Visage & barbe PBR 2K (`2048×1024` BaseColor + Normal + ORM)** : ~106 000 micro-poils fins réalistes (barbe, moustache, mouchette, dégradé crânien) avec relief normal dédié et rugosité kératine mate (`0,85`), micro-pores soyeux, yeux brillants (`0,18`), lèvres 3D sculptées (`0,40`), zone T satinée (`0,57`), micro-anatomie 3D paupières/pommettes/lèvres, nez exact de profil, yeux 3/4 naturels, cou court, oreilles 3D normal-mappées et vraies lunettes Wayfarer 3D.
  - **Corps athlétique & tenue Maroc PBR 2K (`2048×2048` BaseColor + Normal RNM + ORM)** : épaules/deltoïdes, bras/biceps et buste en V affinés en 3D (100 % compatible rig), bras/mains unifiés sur la peau méditerranéenne du visage, maillot `#2 MAROC` à micro-maille sport (`0,76`), jean denim à sergé diagonal 45° (`0,88`), baskets cuir grain fin (`0,50`) et montre métallique (`M=0,80`).
- **Livrables** : [morocco_visage.glb](personnage_visage/morocco_visage.glb), [comparaison_visage.jpg](personnage_visage/comparaison_visage.jpg), [comparaison_corps_complet.jpg](personnage_visage/comparaison_corps_complet.jpg), [NOTES.md](personnage_visage/NOTES.md).

---

## 2026-12-04 — Refonte Visage v11 : Greffe directe de la vraie tête 3D sculptée (`jason_duvall_-_gta_vi.glb`) sur `MoroccoRig` (`morocco_visage.glb`)
- **Pivot technique** : abandon de l'ancienne sphère paramétrique `prim 1` au profit d'une **greffe directe de la vraie tête sculptée 3D de Jason Duvall** (`32 000` triangles, auto-bakée sans artefact en `2048²` BaseColor + Normal + ORM), adaptée à l'identité exacte du personnage et soudée sans couture sur le corps athlétique `#2 MAROC` (`MoroccoRig` + 5 animations intacts).
- **Résultat (`10,17 Mio` / `10,67 Mo`, 0 buffer mort)** :
  - Vrais yeux 3D sculptés (paupières, globes humides `R=0,08`, iris bleu acier réaliste), vraie barbe/moustache/mouchette 4K photographique densifiée (`R=0,84`, normal `1,65×`), crâne rasé `0,5 mm` + front lisse, oreilles 3D sculptées intégrées, teinte peau unifiée `1:1` avec les bras (`RGB [213, 143, 101]`), cou continu sans couture dans le col vert, et lunettes Wayfarer 3D ajustées sur le pont du nez et les oreilles.
- **Livrables** : [morocco_visage.glb](personnage_visage/morocco_visage.glb), [comparaison_visage.jpg](personnage_visage/comparaison_visage.jpg), [comparaison_corps_complet.jpg](personnage_visage/comparaison_corps_complet.jpg), [NOTES.md](personnage_visage/NOTES.md).

---

## 2026-12-04 — Remplacement complet par `man_base_mesh.glb` (sans barbe, cheveux rasés, tenue Maroc `#2`, riggé 5 anims & allégé à `2,11 Mio`)
- **Remplacement intégral** : adoption directe de `man_base_mesh.glb` (`8,39 Mio`, `37 874` tris) avec suppression complète de la barbe 3D + barbe peinte, suppression des `28 032` tris de cheveux 3D + rasage propre de la texture crânienne (dôme crânien subdivisé et lissé, yeux bleus 3D conservés, peau unifiée tête/cou/bras/mains).
- **Habillage & Animation** : retargeting anatomique en pose de repos `MoroccoRig` (`5` animations `GIFReference`, `Idle`, `Jump`, `Run`, `Walk` intactes), habillage avec le maillot `#2 MAROC`, jean denim bleu, baskets blanches et montre métallique au poignet gauche, zéro traversée de peau.
- **Allègement (`8,39 Mio → 2,11 Mio`, `-75 %`, `25 634` tris)** : suppression des buffers morts + PBR `2K BaseColor / 1K Normal / 512 ORM` optimisé sans perte visuelle.
- **Livrables** : [morocco_visage.glb](personnage_visage/morocco_visage.glb), [comparaison_visage.jpg](personnage_visage/comparaison_visage.jpg), [comparaison_corps_complet.jpg](personnage_visage/comparaison_corps_complet.jpg), [NOTES.md](personnage_visage/NOTES.md).
