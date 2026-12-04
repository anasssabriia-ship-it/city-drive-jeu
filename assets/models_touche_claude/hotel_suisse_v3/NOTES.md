# hotel_suisse_v3 — touche Claude (2026-10-29)

Source : `assets/all_new_models_v23/hotel_suisse_v3/hotel_suisse_3d_v3.glb` (Codex v23), modifié par
`tools/touche_claude/hotel_suisse_v3/improve.py` (tout reconstruire : `make_all.sh`).

## Écarts relevés (référence vs Codex)
- Loggias lues « plates » : fonds, joues et sous-faces du même blanc que la façade (la référence : intérieurs gris, ombres fortes).
- Couronnement : petites ailettes peu visibles ; la référence montre des nervures qui montent en cornes à profil concave (acrotère courbe).
- Porte-à-faux de l'aile accueil peu marqué (pas de ligne d'ombre sous la boîte).
- Bande rouge peu saillante et un peu sombre ; enseigne correcte mais petite.

## Changements
- Loggias : 3 matériaux ombrés (fond gris 0.33, joues 0.43, sous-faces 0.19, teinte froide comme la photo) sur ~4 900 faces (Murs, Planchers, Séparatifs) dans le volume des loggias.
- Acrotères : `Ailettes_toiture` remplacé par `Acroteres_courbes` (10 cornes concaves, +1,15 m, sur chaque nervure).
- Aile accueil : `Nez_dalle_accueil` (nez de dalle saillant à z 3,75–4,25) + sous-face du porte-à-faux sombre.
- Bande rouge : saillie 0,55 → 0,95 m, plus large de 0,24 m, rouge plus vif.
- Enseigne : ×1,12 en largeur, ×1,10 en hauteur (depuis le bas), légèrement émissive, cadre métal autour.
- Le reste (garde-corps, vitrages photo des 45 loggias, palmiers, voirie) est conservé.

## Chiffres
- Triangles : 58 412 → 59 044 ; poids : 5,59 Mo → 5,63 Mo.
- Bounds glTF (x, y-haut, z) : avant min [-6.94, -0.74, -13.2] max [59.64, 28.44, 16.45] ; après identique.
  Même origine, orientation et échelle : remplacement direct possible.

## Limites
- L'extrémité droite de l'aile accueil reste à angle vif (la référence est arrondie).
- La façade latérale gauche de la tour ne reprend pas les loggias en retour d'angle.
- Ombrage des loggias « peint » par matériau (pas d'AO calculée).
