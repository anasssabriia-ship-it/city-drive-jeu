# Effets Niagara GPU Stateless sur mesure pour Casa (2026-11-29)

## 5 matériaux procéduraux (0 texture externe, ~12 Ko chacun) dans `/Game/Casa/Effets/`
- `M_Casa_Etincelle` (`BLEND_ADDITIVE`, HDR `×22`)
- `M_Casa_Flamme` (`BLEND_ADDITIVE`, HDR `×28`)
- `M_Casa_Echappement` (`BLEND_TRANSLUCENT`, volutes douces)
- `M_Casa_Poussiere` (`BLEND_TRANSLUCENT`, grains dorés)
- `M_Casa_Pluie` (`BLEND_TRANSLUCENT`, traînées verticales fines)

## 6 systèmes Niagara GPU Lightweight (Stateless) dans `/Game/Casa/Effets/`
1. **`NS_Casa_Etincelles`** (`CasaSonsVoiture::Choc`) : gerbe d'étincelles HDR alignées sur la vitesse au point exact de choc/frottement (`Force >= 6`, cooldown `0,12 s`).
2. **`NS_Casa_Echappement`** (`CasaSonsVoiture`) : filet de fumée douce montant du pot quand la voiture est conduite (coupé automatiquement sur la Tesla électrique).
3. **`NS_Casa_Flamme`** (`CasaSonsVoiture`) : retour de flamme sec au pot sur les sportives (`son == "sport"`) au lâcher de gaz à vitesse soutenue.
4. **`NS_Casa_AmbianceRue`** (`CasaAmbiance`) : poussières dorées dans la brise atlantique autour de la caméra (`28/s`, boîte `42 m`, GPU Stateless).
5. **`NS_Casa_Papiers`** (`CasaAmbiance`) : feuilles/papiers `PaperDebris` de City Sample qui tourbillonnent dans le vent (`1,4/s`).
6. **`NS_Casa_Pluie`** (`CasaAmbiance` + `CasaReglages` touche **`R`**) : pluie GPU oblique au-dessus de la caméra (`440/s`, **éteinte par défaut**, 0 coût par temps sec).

## Vérification build & runtime
- `BUILD SUCCESSFUL` (`10m 41s`), **0 `Ensure`**, **0 `FlushAsyncLoading` en jeu**.
- `[optimisation] ambiance : 2 sons + niagara (poussiere=1 papiers=1 pluie=1) charges en arriere-plan`.
- `[optimisation] audio joueur async : klaxon=1 walk=1 run=1 land=1`.
- Couleurs d'avant (`mode=0`) et conduite d'origine intactes.
