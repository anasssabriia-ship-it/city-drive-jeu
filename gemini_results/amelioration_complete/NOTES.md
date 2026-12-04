# Amélioration complète du jeu Casa (UE 5.8) — 2026-11-28

## Modifications appliquées et compilées dans `Casa.exe` (`BUILD SUCCESSFUL`, zéro `Ensure`)

### 1. Performances & VRAM (`DefaultScalability.ini`, `DefaultEngine.ini`, `optimiser_assets_unreal.py`, `CasaInstances`, `CasaFoule`)
- **`SM_ClotureJardin_PalmierCanaries`** (`194 101` instances) : **4 LODs générés** (`100 % → 45 % → 18 % → 6 %`).
- **6 autres gros maillages instanciés à 1 seul LOD** (`Agave`, `1hgavu9`, `1ufn21y`, `1sfi4db`, `zl68tu`, `1qhxzbm`) : **3 LODs générés**.
- **7 haies & buissons haut-poly** (`Retombee`, `Couronne`, `HaieTaillee`, `BuissonDore`, `CrotonA/B/C`) : **Nanite activé**.
- **`CasaInstances.cpp`** : scan `DesactiverAnciens()` limité à 1 fois toutes les `3 s` et uniquement si le nombre d'acteurs du monde a changé (au lieu de 4×/s sur toute la carte) ; ombres coupées sur le petit mobilier (`bin`, `sign`, `streetlight`, `trafficlight`, `tree_pit`, `gazon_brins`, `median_agave`) et rayons palmiers/arbres optimisés (`420–450 m`).
- **`CasaFoule.cpp`** : suppression des `UGroomComponent` (HairStrands GPU) sur la foule de rue + `SetForcedLOD(2)` (`-CasaFouleGrooms` pour réactiver si besoin).
- **`Config/DefaultScalability.ini` + `DefaultEngine.ini`** : pool streaming VRAM calibré (`1500 / 2200 / 3000 / 3600 Mo`, `LimitPoolSizeToVRAM=1`, anisotropie 16×), `r.AntiAliasingMethod=4` (TSR) + `r.PSOPrecaching=1` (zéro ensure `ECVF_Scalability`).

### 2. Lumière, Couleurs & Cycle Jour/Nuit (`CasaLumiere.h/.cpp`, `Donnees/lumiere.ini`, `CasaReglages.cpp`)
- Réactivation de la vraie **`USkyAtmosphereComponent`**, **`UVolumetricCloudComponent`** et **`SkyLight` temps réel** (`SLS_CapturedScene`, `bRealTimeCapture=true`) + pipeline **ACES Filmic** borné (`AEM_Histogram`, `LocalExposure` `0.82 / 0.85`).
- **Golden Hour atlantique par défaut (`Heure=16.0`)** : soleil rasant révélant le relief des façades, balcons et reflets de ciel sur les vitrages.
- **Touche `T`** : cycle complet `16h00 Golden Hour → 09h30 Matin → 12h30 Midi → 18h15 Coucher Atlantique → 21h30 Nuit Casablanca → Cycle Jour/Nuit auto` (fonctionne dans tous les modes).

### 3. Physique Véhicules, Caméra, Phares & VFX (`CasaVoiture.h/.cpp`, `CasaSonsVoiture.h/.cpp`, `CasaDegatsVoiture.cpp`, `Donnees/voitures/*.json`)
- **Personnalité par voiture** sur les 11 fiches JSON (`grip_avant`, `grip_arriere`, `abs`, `tcs`, `barre_avant`, `barre_arriere`, `charge_frottement`) : Camaro 1970 / 190E Evo2 sans TCS joueuses, BMW M5 / Ferrari / Lamborghini précises, S600 / Taxis souples ; léger tirage de direction quand santé `< 45 %`.
- **Caméra dynamique** : FOV réactif à la vitesse (`74° → 88°` + punch accélération), **4 vues caméra sur `C`** (`Extérieure → Proche → Capot → Pare-chocs`), collision intelligente sur murs verticaux, micro-secousses sur chocs/bosses/haute vitesse (`> 110 km/h`).
- **Phares avant (`2× USpotLightComponent`)** : allumage automatique la nuit + bascule manuelle sur **`X`**.
- **Traces de pneus persistantes (`M_Skidmark_Decal`)** : decals caoutchouc sous les roues arrière au dérapage / frein à main (pool capé à 110 decals, 22 s).
- **Bris de verre GPU Niagara** (`NS_Squib_Glass` à la place des 12 `SpawnActor` CPU) + sons de crash MetaSounds sur chocs forts + boucle vent/roulement (`Starter_Wind06`) de `35` à `180 km/h`.
- **4 `PhysicalMaterial`** créés dans `/Game/Casa/Physique/` (`PM_Asphalte`, `PM_Trottoir`, `PM_Sable`, `PM_Gazon`).

### 4. Audio, Joueur, IA & HUD (`CasaAmbiance`, `CasaControleur`, `CasaCirculation`, `CasaPietons`, `CasaProjectionHUD`)
- **Isolation acoustique habitacle** (`CasaAmbiance.cpp`) : filtre passe-bas à `1 650 Hz` dans la voiture vs `20 000 Hz` à pied + brise côtière renforcée près de la Corniche ; suppression du warning `sfx_Amb_VEH_CitySkids_meta`.
- **Bruitages de pas Foley async** (`CasaControleur.cpp`) : `MSS_FoleySound_Walk`, `Run`, `Land` par distance de foulée + klaxon préchargé en async + accélération sprint lissée.
- **Trafic & Piétons** : trafic actif `35 → 52` voitures + `18` garées + **klaxon IA spatialisé** quand le joueur bloque une voiture ; foule `30 → 48` piétons.
- **Nouveau HUD Canvas moderne** (`CasaProjectionHUD.cpp`) : compteur vitesse/RPM/rapport/phares/caméra/santé en bas à droite, badge `CASABLANCA | 16:00 | High` en haut à droite, prompts propres `[F] Conduire` / `[E] S'asseoir` et panneau d'aide `H` (masqué automatiquement pendant `-CasaTour`).

## Contrôle en jeu
- Planche 6 vues en jeu : `planche_amelioration_en_jeu.jpg`
- Captures : `captures_jeu/000_01_golden_hour_saham.jpg` .. `005_06_golden_hour_corniche.jpg`

## Correctifs V3 (retours utilisateur — 2026-11-28)
- **Conduite & caméra restaurées à l'identique d'avant** : retrait des 7 clés ajoutées dans les 11 `Donnees/voitures/*.json`, suppression des overrides grip/ABS/TCS, tirage dégâts, FOV dynamique, secousses et sweep caméra dans `CasaVoiture.h/.cpp`.
- **Couleurs d'avant par défaut + nouvelle lumière en option sur `U`** : `Donnees/lumiere.ini` restauré (`12.5h`), `CasaLumiere.h/.cpp` démarre sur les couleurs exactes d'avant et bascule sur `U` entre `Couleurs d'avant (Unreal)` → `Nouvelle lumière (Golden Hour / Cycle T)` → `Couleurs d'avant (Jeu)`.
- **Correction des lags/freezes** :
  - `CasaPietons` & `CasaFoule` : `NOMBRE=30`, clamp sur les 16 variantes préchargées + `FindObject` en priorité + skip préchargement Grooms + spawn lissé (`0,15 s`) → **0 `FlushAsyncLoading` en jeu**.
  - `CasaCirculation` : retour à `35 + 14` voitures + spawn lissé (`0,15 s`).
  - `CasaSonsVoiture` & `CasaDegatsVoiture` : suppression `Starter_Wind06` absent, passage en async de `M_Skidmark_Decal`, `NS_TireSmoke_Skid`, `NS_CarHood_Smoke`, `NS_Squib_Glass` + `/Game/Audio/SoundWaves/Ambient/Horns` ajouté au cook (`klaxon=1`).
  - `CasaLumiere` : `bRealTimeCapture=false` + `RecaptureSky()` ponctuel.
  - `DefaultScalability.ini` & `DefaultEngine.ini` : `r.TSR.History.ScreenPercentage=100`, pool texture `1200/1600/2200/2600 Mo`, lissage streaming World Partition (`3.0 ms / 2.0 ms`).
