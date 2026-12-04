# Reconstruction HD v5 — Raffinement final haute précision des 14 immeubles (< 2,5 Mo chacun) (2026-11-28)

## Nouveautés majeures de la passe finale v5 (sur les 14 immeubles)
1. **Qualité photo & micro-relief PBR rehaussés (budget `<= 2,5 Mo` garanti)** :
   - Photos sources nettoyées restaurées en haute qualité (`JPEG 90`, export glTF `86` avec sécurité automatique `< 2 450 Ko`).
   - Liaison d'une **carte normale d'enduit casablancais** (`plaster_nrm.jpg`, force `0,22`) sur toutes les façades photo et moulures enduites pour accrocher la lumière rasante.
   - Verre physique façon *Empire Hotel* encore plus réaliste (`Roughness = 0,050–0,055`, `Metallic = 0,24–0,30`, `Coat = 0,90–0,95`), marbre foncé veiné brillant (`oriels`), prune foncé plus riche (`blanc_courbe`) et tôle ondulée galvanisée plus marquée (`Metallic = 0,65`, normale `0,90`).
2. **Menuiseries, vitrines & garages 3D complets façon *Empire Hotel*** :
   - Encadrements et meneaux extrudés en **vrai relief 3D (`4,2 cm`)** devant les vitres brillantes, **appuis de fenêtres saillants (`+9,5 cm`)**, lames basses de volets roulants 3D, et **reliefs signatures par bâtiment** : **auvents persiennés bois inclinés** sur `moderniste_bas` et **grilles ventrues en fer forgé 3D** sur l'aile beige de `mixte_bleu`.
   - Garages 3D complets (`38 cm` de profondeur, caisson acier, rails latéraux, rideau ondulé galvanisé, barre basse en T + serrure + poignée + seuil basalte) et vitrines commerciales à poignées métalliques.
3. **Courbes ultra-lisses, garde-corps denses, angles vitrés & toitures détaillées** :
   - Courbes passées à **16–20 segments** (`moderniste_bas`, `blanc_courbe`, `beige_climatiseurs`, `blanc_palmiers`, `pluriel`, `saham`), garde-corps fer forgé densifiés (`0,28 m` vertical / `0,85–0,90 m` croisillons X), couvertines en pierre sur les acrotères et **édicules de toiture détaillés** (débord de dalle, porte d'accès acier 3D + groupe clim de toit) sur tous les immeubles concernés.
   - Raffinements ciblés : **entresol vitré bleu courbe** sur l'angle gauche de `beige_climatiseurs`, **balcons & garde-corps 3D** sur les piles gauche/droite d'`oriels`, **croisillons X enveloppant les pans biais** + **12 paraboles concaves** + **2 antennes TV** sur `ocre_paraboles`, **entrées d'angle vitrées 3D** sur `barre_blanche`, `residence_beige_angle`, `pluriel` et `saham`, **double colonne de fenêtres courbes** sur `pluriel`, **couronne Art Déco moulurée à gradins** & rideaux courbes cadrés sur `blanc_palmiers`.

## Bilan final des 14 immeubles (`glbs_photo/` — **14/14 strictement sous `2,5 Mo`**, max `1,77 Mo`)

Total : **`15,64 Mo`** contre `24,6 Mo` d'origine (**`-36 %`**), moyenne **`1,12 Mo`** et **`11 019` triangles** (contre `18 225` avant, **`-40 %`**).

| Code | Clé | Ancien GLB | Nouveau GLB (v5) | Triangles | Détails clés vérifiés |
|---|---|---:|---:|---:|---|
| B07 | `barre_blanche` | 1 909 Ko | **735,0 Ko** (`0,72 Mo`) | 6 277 | Entrée d'angle chanfreinée vitrée 3D, vrais garages/vitrines, 5 balcons chanfreinés + véranda émeraude, 3 édicules détaillés |
| B08 | `beige_climatiseurs` | 2 126 Ko | **1 807,4 Ko** (`1,77 Mo`) | 19 638 | Entresol vitré bleu courbe 16 segs, pergola courbe 16 segs, faille courbe 12 segs à 4 lisses, 8 garages + entrée cintrée, clims |
| B11 | `blanc_courbe` | 1 734 Ko | **1 233,2 Ko** (`1,20 Mo`) | 13 876 | Oriel quart d'ellipse 18 segs vitré brillant, 5 balcons semi-elliptiques 18 segs, socle prune 6 garages/vitrines, arrière 3 gradins |
| B12 | `blanc_palmiers` | 1 954 Ko | **1 471,7 Ko** (`1,44 Mo`) | 14 478 | Angle Art Déco 18 segs, couronne moulurée à gradins, 2 rideaux courbes bruns cadrés 3D, 5 balcons courbes denses, 3 édicules |
| B14 | `boulevard_jaune` | 2 108 Ko | **1 390,1 Ko** (`1,36 Mo`) | 12 822 | 6 balcons chanfreinés à croisillons X denses + console basse, 7 loggias latérales turquoise, pierre bossagée + garages, 2 édicules |
| B23 | `mixte_bleu` | 758 Ko | **739,4 Ko** (`0,72 Mo`) | 6 546 | Grilles ventrues fer forgé 3D sur aile beige, angle courbe bleu poudre + moucharabieh 90°, 3 garages, édicule + clim de toit |
| B24 | `moderniste_bas` | 533 Ko | **522,5 Ko** (`0,51 Mo`) | 3 116 | Auvents persiennés bois 3D inclinés, angle pavés de verre 20 segs, entrée d'angle courbe 18 segs, acrotère écaillé, édicule + clim |
| B25 | `ocre_paraboles` | 1 989 Ko | **1 675,2 Ko** (`1,64 Mo`) | 17 878 | 7 étages 1:1, 4 bow-windows trapézoïdaux + croisillons X face & biais, 12 paraboles concaves + 2 antennes TV + édicule, arrière 6×7 |
| B26 | `oriels` | 1 986 Ko | **937,0 Ko** (`0,92 Mo`) | 7 840 | Vrais balcons & garde-corps 3D gauche/droite, socle marbre veiné brillant + vitrines, pilastres/oriels/pergola 7 poutres, édicule |
| B27 | `pluriel` | 1 831 Ko | **1 209,6 Ko** (`1,18 Mo`) | 13 440 | Angle gauche arrondi 18 segs (vitrine courbe + 2 fenêtres/étage), tour `Pluriel` nette + 2 garages, bandeau RDC, 12 garages, 3 édicules |
| B28 | `quatre_couleurs` | 1 633 Ko | **617,9 Ko** (`0,60 Mo`) | 3 446 | 4 travées colorées, stores 3D rouge/bleu/jaune sur vrais garages, persiennes bois + vitres brillantes, toit terre cuite, 4 paraboles |
| B29 | `rangee_pastel` | 1 499 Ko | **932,6 Ko** (`0,91 Mo`) | 8 286 | 5 modules pastel à loggias profondes, socle sombre 12 garages/vitrines, écrans perforés d'angle droit, 3 édicules détaillés |
| B30 | `residence_beige_angle` | 2 082 Ko | **1 234,4 Ko** (`1,21 Mo`) | 12 356 | Entrée d'angle chanfreinée vitrée 3D + bandeau enveloppant, bande balcons saumon, véranda vitrée, édicule chanfreiné + 3 édicules |
| B31 | `saham` | 2 038 Ko | **1 506,9 Ko** (`1,47 Mo`) | 14 266 | Pile arrondie 18 segs + entrée d'angle courbe vitrée, terrasse haute courbe 16 segs + corniche 18 segs, enseignes SAHAM, toit tuiles |

## Fichiers livrés
- Planche générale 14 immeubles : `planche_catalogue_14_immeubles.jpg`
- 14 planches comparatives 4 vues : `planches_comparaison_photo/<cle>_comparaison.jpg`
- 14 GLB finaux (`0,51–1,77 Mo`, tous `< 2,5 Mo`) : `glbs_photo/<cle>.glb`
- Scripts reproductibles : `prep_photo_data.py`, `photo_layer.py`, `arch_kit_hd.py`, `build_hd_wave{1..4}.py`, `build_photo.py`, `run_photo.ps1`

> **Statut** : livrés et contrôlés visuellement (14/14 sous `1,8 Mo`, budget `< 2,5 Mo` respecté avec marge) dans `gemini_results/immeubles_refaits/` avant installation dans `assets/` et Unreal.


## Application en jeu (Unreal Engine 5.8 + Build Windows `Casa.exe`) — 2026-11-28
- **Détection automatique dans `export_unreal/manifeste.json` & `C:\dev\Casa\Content\Casa\Reperes\`** :
  - **14/14** modèles sources mis à jour dans `assets/bourgonne/<cle>.glb` (avec sauvegardes `.avant_gemini_v5_20261128`).
  - **4 immeubles de notre lot déjà posés en jeu dans Bourgogne 4** (`18` StaticMeshes, **`49` instances**) :
    - **`B08 beige_climatiseurs`** : `5` instances (`beige_climatiseurs`, `_c1`, `_c2`, `beige_court` recoupé proprement à `x = 25,0 m`, `beige_court_c2` + asset `beige_court_c1`).
    - **`B27 pluriel`** : `20` instances (`pluriel`, `_c1`, `_c2`, `_c3`).
    - **`B28 quatre_couleurs`** : `5` instances (`quatre_couleurs`, `_c1`, `_c2`, `_c3`).
    - **`B31 saham`** : `19` instances (`saham`, `_c1`, `_c2`, `_c3`).
  - **14 variantes** régénérées dans `assets/bourgogne4/` (`587,9 Ko` à `1 778,5 Ko`, toutes `< 2,5 Mo`, recoloration uniquement de l'enduit en protégeant toutes les cartes normales, vitres, toits, enseignes, volets et stores).
- **Import Unreal & Build Windows** :
  - Réimport ciblé World Partition (`unreal_remplacer_immeubles.py`) : `18` StaticMeshes réimportés avec matériaux PBR, Nanite + collision complexe exacte (`CTF_USE_COMPLEX_AS_SIMPLE`), `49` anciens acteurs détruits et `49` neufs reposés aux matrices exactes (`SAUVE_OK`, `EMPREINTES_OK`).
  - Build Windows (`construire_windows.ps1`) réussi (`BUILD SUCCESSFUL`, ExitCode `0`).
- **Contrôle en jeu (`Casa.exe`)** :
  - Planche 6 vues en jeu : `planche_captures_jeu_bourgogne4.jpg`
  - Captures individuelles : `captures_jeu/{000_01_quatre_couleurs,001_02_beige_climatiseurs,002_03_beige_court,003_04_pluriel_rue,004_05_saham_angle,005_06_bourgogne4_aerien}.jpg`
