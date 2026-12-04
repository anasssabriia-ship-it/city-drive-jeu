# calypso_v3 — touche Claude (2026-10-29)

Source : `assets/all_new_models_v23/calypso_v3/calypso_affine_3d_v3.glb` (Codex V23), retravaillé par
`tools/touche_claude/calypso_v3/build.py` (Blender `-t 4`). Rendus : `render.py` (caméra `ref` = caméra
ajustée sur la référence par Codex, `camera.json`), planche : `compose.py`.

## Écarts relevés (référence vs V23)
- Marquise quasi horizontale ; sur la référence c'est une grande tôle nervurée en pente vers le bandeau bleu,
  avec une croupe à l'angle.
- Toit gris clair très visible et arête fine ; la référence montre une arête noire épaisse, toit invisible.
- Totem CALYPSO petit et bas ; sur la référence il est large, noir, filets blancs, monte jusqu'à l'acrotère.
- Commerces voisins en boîtes lisses ; la référence a des bandeaux, balcon filant et un immeuble bleu vif.

## Changements
- Marquise, nervures, bandeau bleu, lanterneaux, poteaux : pente de 0,95 m (façade → bord), angle en croupe
  conique + 2 arêtiers + solins contre la façade.
- Toiture : membrane sombre, couvertine noire en débord (0,40 m) sur 4 côtés + larmiers côté rues, trappe basse.
- Totem refait : 1,45 × 0,50 × 5,05 m, lettres blanches 0,74 m, filets blancs, chapeau.
- Voisins : 3 bandeaux saillants blancs (R+0, R+1, couvertine), couvertines du pignon et de l'acrotère haut,
  balcon filant prolongé avec garde-corps, cadre saillant bleu vif + fin central + store sur la dernière travée.
- Fresques, vitrages, huisseries, terrasses rouges, enseignes : conservés tels quels.

## Chiffres
| | Avant (Codex) | Après (Claude) |
|---|---|---|
| Triangles | 18 172 | 19 712 |
| Poids GLB | 1,82 Mo | 1,99 Mo |
| Bounds min (Blender X,Y,Z) | (-0,10, -4,10, 0) | (-0,30, -4,10, 0) |
| Bounds max | (33,71, 35,40, 12,70) | (33,71, 35,40, 12,84) |

Même échelle, même orientation (+Y haut glTF), même origine au sol : remplacement direct possible.
Textures embarquées (celles du V23), pas d'extension obligatoire.

## Limites
- La pente de marquise couvre ~0,9 m du bas des fresques (comme sur la référence, mais la texture n'a pas été recadrée).
- Le bout gauche de la marquise montre la tranche inclinée sans joue.
- Les voisins restent approximatifs (enseignes du restaurant, palmiers, mobilier urbain non ajoutés).
