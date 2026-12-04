# Améliorations V6 — Nuit & Pluie (inspirées de *Sleeping Dogs*)

Date : 2026-11-29  
Build Windows : `C:\dev\Casa-builds\Windows\Casa\Binaries\Win64\Casa.exe` (`BUILD SUCCESSFUL`, ExitCode=0, 0 Ensure, 0 `FlushAsyncLoading` en gameplay).

## Ce qui a été ajouté
1. **Lampadaires nocturnes automatiques (`CasaInstances.h/.cpp`)** : les **105 124 lampadaires** + **39 réverbères de terre-plein** s'allument automatiquement à la tombée de la nuit en ambre chaud HDR (`EmissiveIntensity=26`), avec **0 lumière dynamique** (coût GPU nul, reflets visibles sur l'asphalte mouillé).
2. **Phares & feux arrière du trafic IA (`CasaCirculation.h/.cpp`, `M_Casa_FeuAvant`, `M_Casa_FeuArriere`)** : chaque voiture du trafic allume automatiquement ses phares blancs et feux arrière rouges la nuit (0 lumière dynamique).
3. **Spray d'eau des pneus sous la pluie (`NS_Casa_SprayPluie` dans `CasaNiagaraBuilder.cpp` + `CasaSonsVoiture.h/.cpp`, `M_Casa_SprayPluie`)** : gerbes d'eau GPU Stateless derrière les roues arrière quand la pluie (`R`) est active et la vitesse dépasse `22 km/h`.
4. **Réaction de la foule sous la pluie (`CasaPietons.h/.cpp`)** : les piétons pressent le pas (`+32 %` vitesse de marche) lorsque la pluie est active.
5. **Paramètre global nuit (`MPC_Casa_Meteo.Nuit`)** : mis à jour automatiquement par `CasaLumiere.h/.cpp` selon l'heure (`T`), tout en conservant les couleurs d'avant par défaut au démarrage (`mode=0`, `12.5h`, touche `U` pour basculer).

## Vérification
- `BuildEditor exit=0`
- `creer_nuit_pluie_assets.py` -> `NUIT_PLUIE_OK` (`MPC_Casa_Meteo`, `M_Casa_FeuAvant`, `M_Casa_FeuArriere`, `M_Casa_SprayPluie`, `NS_Casa_SprayPluie`)
- `construire_windows.ps1 -EditeurCompile` -> `BUILD SUCCESSFUL` (`ExitCode=0`)
- Lancement `Casa.exe` (28 s) : `0 Ensure`, `0 FlushAsyncLoading` en jeu, `14 sons` d'ambiance chargés, `mode=0` préservé.


---

# Améliorations V7 — Lot P0 Conduite, Audio Pneus/Pluie, Phares & Flaques (inspirées de *Sleeping Dogs*)

Date : 2026-11-30  
Build Windows : `C:\dev\Casa-builds\Windows\Casa\Binaries\Win64\Casa.exe` (`BUILD SUCCESSFUL`, ExitCode=0, 0 Ensure, 0 erreur critique).

## Ce qui a été ajouté
1. **Boucles continues roulement pneus + chuintement route mouillée (`CasaSonsVoiture.h/.cpp`)** :
   - Préchargement asynchrone de `sfx_Veh_Shared_RoadNoiseAndWind_lp` (roulement bitume + vent aéro) et `sfx_Veh_Shared_TireRoll_Wet_Smooth_lp_01` (chuintement pneus sous la pluie `R`), modulés en volume et pitch selon la vitesse et le contact sol (`92` sons voiture chargés en arrière-plan).
2. **Extinction individuelle des phares avant sur choc (`CasaDegatsVoiture.h/.cpp`, `CasaSonsVoiture.cpp`)** :
   - Suivi d'usure indépendant gauche (`0`) / droit (`1`) sur impact avant (`UsurePhare[2]`, `PhareCasse(int32)`), éclats de verre Niagara et extinction physique individuelle du `USpotLightComponent` correspondant (le badge `PHARES` reflète les phares encore intacts).
3. **Détection d'obstacle d'ouverture portière (`CasaControleur.cpp`)** :
   - Vérification de débattement (`OverlapAnyTestByChannel`) avant l'entrée côté conducteur ; si la portière conducteur est bloquée par un mur, un bus ou une voiture, bascule automatique sur l'entrée côté passager (`Vehicle_HeroCar_Enter_C_Passenger_Morocco`) avec contournement propre.
4. **Caméra poursuite dynamique + Vue arrière (`CasaVoiture.h/.cpp`, `CasaProjectionHUD.cpp`)** :
   - FOV dynamique fluide (`75° -> 86°` de 25 à 160 km/h) sans modifier `TargetArmLength` (distance caméra <-> caisse rigoureusement invariante, zéro pompage).
   - Vue arrière instantanée maintenue sur **`C` / clic molette / stick droit** avec restitution de l'angle précédent au relâchement (ajoutée au panneau d'aide `H`).
5. **Ondulations de gouttes de pluie dans les flaques (`maj_asphalte_ripples.py` -> `M_Casa_Asphalte`)** :
   - 2 octaves d'ondulations concentriques procédurales animées sur la normale des flaques lorsque `MPC_Casa_Meteo.Pluie > 0` (`ASPHALTE_RIPPLES_OK`), rendu sec 100 % identique quand `Pluie == 0`, paramètres `Pluie` et `Nuit` préservés.

## Vérification
- `Build.bat CasaEditor Win64 Development` -> `Succeeded` (`20/20`, 0 erreur)
- `maj_asphalte_ripples.py` -> `ASPHALTE_RIPPLES_OK`
- `construire_windows.ps1 -EditeurCompile` -> `BUILD SUCCESSFUL` (`ExitCode=0`, `35 080` chunks IoStore)
- Exécution automatisée `Casa.exe -CasaTest` (`ExitCode=0`) : `Ensures=0`, `CriticalErrors=0`, `92` sons voiture chargés en arrière-plan, entrée véhicule + conduite jusqu'à `26,8 m/s` (~96,5 km/h) + freinage + sortie animée vérifiés dans `Casa.log`.


---

# Améliorations V8 — Lot P1 Radio Diégétique, Pas Contextuels, Piétons Vivants & Interior Mapping 3D

Date : 2026-11-30  
Build Windows : `C:\dev\Casa-builds\Windows\Casa\Binaries\Win64\Casa.exe` (`BUILD SUCCESSFUL`, ExitCode=0, 0 Ensure, 0 erreur critique).

## Ce qui a été ajouté
1. **Radio diégétique 4 stations + vignette HUD style `H-KLUB` (`CasaSonsVoiture.h/.cpp`, `CasaProjectionHUD.cpp`, `generer_audio_p1.py`)** :
   - 4 stations originales stéréo 44,1 kHz sans couture (100 % libres de droits, importées avec `looping=True` dans `/Game/Casa/Audio/Radio/`) :
     - `CFM` — **CASA FM 98.4** (*Gnaoua Groove*)
     - `COR` — **CORNICHE LOUNGE** (*Atlantic Sunset*)
     - `ANF` — **ANFA CLUB** (*Casablanca Nights*)
     - `JAZ` — **MAARIF JAZZ** (*Midnight Medina*)
   - Bascule par **`B`** (ou `DPad Droite`), vignette HUD en haut à gauche avec fondu doux (`4,5 s`), **spatialisation 3D + filtre passe-bas (`1850 Hz`)** quand le joueur descend de voiture radio allumée, et **ducking automatique** sur klaxon (`H`) ou gros choc (`96` sons voiture préchargés en arrière-plan).
2. **Bruits de pas contextuels par surface & flaques (`CasaControleur.h/.cpp`)** :
   - Trace verticale à chaque foulée pour superposer le clapotis de flaque (`S_Casa_PasFlaque`) sous la pluie (`R`), le son métallique (`S_Casa_PasMetal`) sur rails de tramway/grilles/caniveaux, et un pas plus sourd sur sable/plage/gazon (`klaxon=1 walk=1 run=1 land=1 flaque=1 metal=1`).
3. **Piétons vivants (`CasaPietons.h/.cpp`)** :
   - **Bousculades directionnelles** au contact du joueur à pied (poussée latérale amortie + pause + son Foley spatialisé, cooldown `2,6 s`).
   - **Parapluies colorés** (`M_Casa_Parapluie` + `M_Casa_MancheParapluie`, 6 teintes) déployés automatiquement sous la pluie (`R`) sur ~48 % des piétons.
   - **Smartphones lumineux la nuit** (`M_Casa_EcranTel` unlit HDR doux, 0 lumière dynamique) visibles de nuit par temps sec sur ~36 % des piétons sans parapluie.
4. **Interior Mapping 3D nocturne (`creer_p1_assets.py` -> `M_Casa_Fenetre_Interior` / `MI_Casa_Fenetre`)** :
   - Shader HLSL d'intersection de boîtes intérieures 3D (`3,2×3,2×3,0 m`, plafond/sol/murs/rideaux, ~56 % de pièces allumées en ambre chaud / tungstène / TV bleutée) piloté par `MPC_Casa_Meteo.Nuit` : verre sombre réfléchissant le jour (`Nuit=0`), vrais intérieurs 3D profonds la nuit (`0` polygone supplémentaire, `0` lumière dynamique).

## Vérification
- `Build.bat CasaEditor Win64 Development` -> `Succeeded` (`15/15`, 0 erreur)
- `creer_p1_assets.py` -> `ASSETS_P1_OK` (11/11 assets créés/importés)
- `construire_windows.ps1 -EditeurCompile` -> `BUILD SUCCESSFUL` (`ExitCode=0`, `35 098` chunks IoStore)
- `Casa.exe -CasaTest` (`ExitCode=0`) : `Ensures=0`, `CriticalErrors=0`, `audio joueur async : klaxon=1 walk=1 run=1 land=1 flaque=1 metal=1`, `sons voiture : 96 charges en arriere-plan`.


---

# Améliorations V9 — Lot P2 Action Ram, Saut de Véhicule en Marche & Parkour Léger

Date : 2026-11-30  
Build Windows : `C:\dev\Casa-builds\Windows\Casa\Binaries\Win64\Casa.exe` (`BUILD SUCCESSFUL` en 4 min via `-ReutiliserCuisson`, ExitCode=0, 0 Ensure, 0 erreur critique).

## Ce qui a été ajouté
1. **Action Ram latéral / frontal (`Maj Gauche` + `Q`/`D` ou neutre en voiture) — `CasaVoiture.h/.cpp`, `CasaSonsVoiture.h/.cpp`** :
   - Impulsion physique instantanée indépendante de la masse (`+720 cm/s` latéral + `+220 cm/s` avant, ou `+640 cm/s` frontal sans braquage) au-dessus de `18 km/h` (cooldown `1,6 s`).
   - Kick FOV caméra (`+4,5°` sur `0,30 s`, distance caméra strictement inchangée), effets sonores (`SonsCS_DerapageFort` + `SonsCS_SuspMoyen`), flamme d'échappement Niagara et ducking radio (`0,75 s`).
2. **Saut de véhicule en marche (*Bail-Out*, touche `F` au-dessus de ~18 km/h) — `CasaControleur.h/.cpp`** :
   - Ouverture de portière du côté dégagé (`LibreSaut`), frein à main bloqué sur la voiture abandonnée (traces de gomme), éjection + glissade/roulade amortie du joueur (`GroundFriction = 1,6` pendant `0,85 s` puis retour `8,0`), son Foley d'atterrissage et refermeture automatique de la portière (`2,6 s`).
3. **Parkour léger (*Vault*, `Maj Gauche + Espace` à pied) — `CasaControleur.h/.cpp`** :
   - Détection automatique d'obstacles franchissables (`42–138 cm` de haut : murets, barrières, garde-corps) avec prompt contextuel `[Maj+Espace] Franchir`.
   - Franchissement fluide par courbe de Bézier quadratique (`0,44 s`) par-dessus la crête avec conservation de l'élan de sprint (`420 cm/s`) et bruitages de départ/réception.
4. **Panneau d'aide (`H`) mis à jour — `CasaProjectionHUD.cpp`** :
   - Toutes les nouvelles commandes P0/P1/P2 documentées (`Maj+Q/D : Percuter`, `F en roulant : Sauter`, `Maj+Espace : Franchir`, `B : Radio`, `C : Vue arriere`).

## Vérification
- `construire_windows.ps1 -EditeurCompile -ReutiliserCuisson` -> `BUILD SUCCESSFUL` (`22/22`, `ExitCode=0`, `35 098` chunks IoStore)
- `Casa.exe -CasaTest` (`ExitCode=0`) : `Ensures=0`, `CriticalErrors=0`, `14` sons ambiance, `6` sons joueur async (`flaque=1 metal=1`), `96` sons voiture async, cycle complet marche/entrée/conduite/sortie validé.


---

# Correctif V9.1 — P2 v2 (Parkour `Maj+Espace` / `Espace` fiable avec GASP)

Date : 2026-11-30  
Build Windows : `C:\dev\Casa-builds\Windows\Casa\Binaries\Win64\Casa.exe` (`BUILD SUCCESSFUL`, ExitCode=0, `Ensures=0`, `CriticalErrors=0`).

## Correctifs (`CasaControleur.h/.cpp`)
1. **Résolution du conflit avec `IA_Jump` (GASP)** : `DetecterVault` tolère désormais jusqu'à `0,25 s` en l'air (`TempsEnAir <= 0.25f`) et `DemarrerVault` appelle `Ch->StopJumping()`, supprimant le blocage où GASP passait `IsFalling() == true` avant `PlayerTick`.
2. **Sweep sphérique `22 cm` dans l'axe caméra** : démarre `20 cm` derrière le centre du personnage (plus aucun rejet quand on est collé au mur/garde-corps) et capte barrières fines, murets et jardinières (`35–152 cm`).
3. **4 profondeurs d'atterrissage (`95 / 135 / 175 / 55 cm`)** : franchit aussi bien une rambarde fine qu'un muret large ou permet de monter sur une jardinière/plateforme. Déclenchement sur **`Maj+Espace`** ou **`Espace` en avançant vers l'obstacle**.


---

# Améliorations V10 — Lot P3 Combat Mêlée, Caméra Contextuelle, Drift Assist & Gerbe de Feuilles

Date : 2026-11-30  
Build Windows : `C:\dev\Casa-builds\Windows\Casa\Binaries\Win64\Casa.exe` (`BUILD SUCCESSFUL` en 10 min 19 s, cook incrémental complet, `35 099` chunks IoStore, `ExitCode=0`, `0` Ensure, `0` erreur critique).

## Ce qui a été ajouté
1. **Combat mêlée style *Sleeping Dogs* — `CasaAnimPersonnage.h/.cpp`, `CasaPietons.h/.cpp`, `CasaControleur.h/.cpp`, `CasaProjectionHUD.cpp`** :
   - **Combo 3 coups (`Clic Gauche`)** avec aimantation magnétique (`TrouverCibleCombat`, `250 cm`), 3e coup lourd projetant en ragdoll, et **overlay IK procédural temps réel** sur `morocco` (`Spine` twist ±28° + `SolveTwoBoneIK` bras gauche/droit).
   - **IA ennemie par jeton d'attaque unique** (`AttaquantActif`) : les adversaires en attente encerclent le joueur pendant qu'un seul attaque avec **télégraphie rouge (`0,68 s`)**.
   - **Contre-attaque prioritaire (`[E]`)** pendant la télégraphie rouge (KO ragdoll instantané + micro *hit-stop* `0,055 s` à `0,25x` + flash `CONTRE !`) et **Esquive directionnelle (`Clic Droit`)**.
   - **Audio Foley async** préchargé sans `FlushAsyncLoading` (`MSS_FoleySound_Punch`, `MSS_FoleySound_Kick`, `MSS_FoleySound_Scuff`) et **HUD Combat** (`COMBO xN` + jauge dorée, losange rouge projeté au-dessus de l'attaquant, alerte `[E] CONTRER !`, vignette rouge sur coup reçu, aide `H` mise à jour).
2. **Caméra contextuelle à pied — `CasaControleur.cpp` (`MajCameraPied`)** :
   - Cadrage asymétrique épaule (`SocketOffset.Y = +30 cm`), rapprochement automatique en ruelle étroite (`-65 cm` sur double sonde latérale `150 cm`), et dézoom d'arène recentré en combat (`+65 cm`, `Y = 0`).
3. **Aide arcade au contre-braquage en drift — `CasaVoiture.cpp`** :
   - Stabilisation douce de la vitesse de lacet (`±108 deg/s`) et rappel progressif au contre-braquage sous frein à main (`> 25 km/h`) sans modifier la distance caméra véhicule.
4. **Gerbe de feuilles sur collision arbre/palmier (`NS_Casa_Feuilles`) — `CasaNiagaraBuilder.cpp`, `CasaSonsVoiture.h/.cpp`, `creer_p3_assets.py`** :
   - 8e système GPU Stateless Niagara (`24–36` feuilles vert olive, gravité douce `-190`, `CurlNoiseForce`), préchargé en async (`feuil=1`) et déclenché à `+160 cm` au-dessus du point d'impact contre arbres/palmiers/haies.

## Vérification
- `CasaEditor Win64 Development` : compilé (`ExitCode=0`).
- `creer_p3_assets.py` : `Generation 8 systemes Niagara Casa : TOUT OK` (`NS_Casa_Feuilles.uasset` créé).
- `construire_windows.ps1 -EditeurCompile` : `BUILD SUCCESSFUL` (`ExitCode=0`, `35 099` chunks IoStore).
- `Casa.exe -CasaTest` (`ExitCode=0`, `t=41.0 fin`) : `Ensures=0`, `CriticalErrors=0`, `audio joueur async : klaxon=1 walk=1 run=1 land=1 flaque=1 metal=1 punch=1 kick=1 scuff=1`, `sons voiture : 96 charges en arriere-plan (niagara etinc=1 ech=1 flam=1 spray=1 feuil=1)`.
