# Minimap Radar GTA + Audio Casablanca complet + Chaussée mouillée dynamique (2026-11-29)

## 1. Minimap / Radar GTA en bas à gauche (`CasaProjectionHUD`, `CasaCirculation`, `CasaReglages`)
- Collecte O(1) via la grille 100 m de `ACasaCirculation::CollecterMinimap()` (rues secondaires, grands boulevards `bPrincipal`, trafic proche).
- Radar orienté cap caméra (*heading-up* façon GTA V) avec clipping 2D Liang-Barsky, zoom adaptatif (`165 m` à pied → `300 m` à grande vitesse), flèche joueur centrée, indicateur Nord (`N`) rotatif sur le cadre, repères clés de Casablanca (`H2`, `ELH`, `COR`, `TC`, `MV`, `MED`), nom du quartier en direct sous le radar + pastille `PLUIE` quand `R` est actif.
- Touche **`M`** : afficher / masquer le radar (masqué automatiquement pendant `-CasaTour`).

## 2. Audio complet de Casablanca + vagues Atlantique + pluie (`DefaultGame.ini`, `CasaAmbiance`)
- 5 dossiers audio City Sample ajoutés à `DirectoriesToAlwaysCook` (`/Game/Audio/Ambient`, `/Game/Audio/MetaSounds/Ambient`, `/Game/Audio/MetaSounds/Character/NPC`, `/Game/Audio/SoundWaves/Ambient/VariousCity`, `/Game/Audio/SoundWaves/Ambient/Dock_Water_Loops_Stereo`).
- Tous les fonds sonores (`Starter_Wind05`, `amb_veh_freeway_01`, vagues `Docks_Water_Waves` sur la Corniche, pluie `Starter_Wind06` avec filtre passe-bas `1350 Hz` en habitacle) préchargés en async → **14 sons chargés** (`fond=1 trafic=1 vagues=1 pluie=1`), **0 `FlushAsyncLoading`**.

## 3. Chaussée mouillée & flaques dynamiques avec `R` (`creer_pluie_asphalte.py`, `MPC_Casa_Meteo`, `M_Casa_Asphalte`, `CasaAmbiance`)
- Création de `/Game/Casa/Effets/MPC_Casa_Meteo` (paramètre scalaire `Pluie` de `0.0` à `1.0`).
- Enrichissement de `/Game/Casa/Materiaux/M_Casa_Asphalte` (`M_102865n` conservé avec ses réglages secs) : quand `Pluie` monte doucement (`~3 s`) sur appui de **`R`**, l'asphalte s'assombrit, la rugosité descend à `0.22` (et `0.04` avec normale aplatie dans les flaques procédurales pour des reflets miroir). À `Pluie=0`, le rendu sec est 100 % identique à avant.

## Vérification (`Casa.exe`, `Casa.log`)
- `BUILD SUCCESSFUL` (`10m 54s`), **0 `Ensure`**, **0 `FlushAsyncLoading` en jeu**.
- `[optimisation] ambiance : 14 sons (fond=1 trafic=1 vagues=1 pluie=1 mpc=1) + niagara (poussiere=1 papiers=1 pluie=1)`.
- `[optimisation] audio joueur async : klaxon=1 walk=1 run=1 land=1`.
