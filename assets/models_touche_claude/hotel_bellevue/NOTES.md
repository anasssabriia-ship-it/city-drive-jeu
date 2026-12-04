# hotel_bellevue — touche Claude (2026-10-29)

Script : `tools/touche_claude/hotel_bellevue/build.py` (+ `render.py`, `compose.py`).
Réutilise les helpers V2 (`tools/building_3d_common.py`) et, en lecture seule, les textures photo
rectifiées et les intervalles de baies mesurés par Codex (`assets/all_new_models_v23/hotel_bellevue/`).

## Écarts relevés (référence vs Codex)
- Volume : un cube unique 18×20 m à angle **convexe** ; la photo montre un plan en **L concave** :
  aile hôtel (enseignes) au fond de la cour et longue aile droite qui avance vers la rue.
- Aucun arrondi alors que le style est streamline / Art déco ; pas de gradins de hauteur.
- Peu de bandeaux : façades plates, sans cordon, casquettes ni bandeaux qui filent sur les angles.
- Rez-de-chaussée restaurant beige en avancée sous un bandeau en porte-à-faux absent ; lame
  verticale d'angle et cage d'escalier au-dessus des toits absentes ; palmier absent.

## Changements
- Plan en L : aile hôtel X 0–15,5 / Y 9,5–19 (h 11,6 m) ; aile droite X 15,5–22,8 / Y −3,4–20,1
  (h 12,6 m) ; cour pavée fermée devant (cloture conservée et prolongée, latérale ajoutée).
- Angles arrondis R 2,5 m (avant-gauche aile hôtel, sud-est aile droite), auvent d'entrée arrondi.
- Bandeaux continus qui épousent les arrondis : cordon RDC, appuis bleus filants, casquettes
  blanches, bandeau haut, couvertines ; lettres en relief et caissons d'enseigne conservés.
- Gradins : lame verticale d'angle et cage d'escalier à 13,9 m, cage technique ; RDC restaurant
  beige en avancée (portes bois, grilles bleues, store arrondi à lettrage photo).
- Baies photo de Codex réutilisées (bandes « droite » sur la face cour de l'aile droite, sens corrigé).
- Drapeaux déplacés devant les enseignes, palmier + jardinières, haies ; teintes rééchantillonnées.
- Murs qui se touchent sans recouvrement coplanaire (supprimait des arêtes noires au rendu).
- Révision coordinateur : la façade rue de l'aile droite (face −Y) reçoit deux rangées de fenêtres
  en bandeau (vitres photo mesurées de Codex, appuis bleus et casquettes filants) qui se prolongent
  en **vitrage courbe** dans l'angle arrondi ; la grille de ventilation est réduite et remontée dans
  le bandeau haut.
- Contraste : l'éclairage et l'exposition des deux panneaux sont identiques (même `render.py`, même
  caméra, même soleil et même monde, vue « Standard »). Les teintes claires ont été assombries
  (enduit blanc 240→226, corniches 226→206, beige RDC, pierre, dallage), donc les enduits sont maintenant
  un peu plus sombres que ceux de Codex (231). Aucun matériau émissif. Luminosité moyenne de l'image :
  176 contre 168 pour l'Avant, à cause des grandes surfaces blanches et de la cour pavée claire.

## Chiffres (avant → après)
- Triangles : 40 758 → 44 016 ; poids GLB : 2 778 708 → 2 975 148 octets ; 44 images intégrées, pas
  d'extension obligatoire.
- Bounds (Blender, Z haut) : avant X[−0,50 ; 23,02] Y[−5,60 ; 20,10] Z[−0,16 ; 13,65]
  → après X[−0,51 ; 23,10] Y[−5,75 ; 20,40] Z[−0,16 ; 14,01]. Même origine au sol, même orientation
  (rue côté −Y Blender = +Z glTF), emprise quasi identique : remplaçable sur place.

## Limites
- **Attention** : l'aile hôtel recule de ~9,5 m dans l'emprise (la cour occupe l'avant gauche) ;
  vérifier dans le jeu que la façade principale reste lisible depuis la rue.
- Faces cachées (arrière, est, nord) estimées, fenêtres simples ; vitrages photo opaques.
- Hauteurs et longueur réelle des ailes estimées depuis une seule photo (image probablement générée,
  perspective incohérente au rez-de-chaussée).
