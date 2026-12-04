# Pipeline V3 « silhouette d'abord » — méthode pour les bâtiments depuis une image

À lire **avant** toute reconstruction de bâtiment à partir d'une image de référence
(Codex comme Claude). Complète `tools/PIPELINE_V2_FIDELITE.md` (V2.3), sans la remplacer :
la V2.3 reste la bonne méthode pour **les façades** (relevé des baies, texture par vitre,
contrôles par rayons). La V3 ajoute ce qui lui manquait : **la silhouette et la profondeur**.

Origine : le 2026-10-29, les 24 bâtiments V2.3 ont été jugés « trop carrés, ne ressemblent pas
aux références ». Les 24 reprises (`tools/touche_claude/<clé>/`, résultats et comparaisons dans
`assets/models_touche_claude/`) montrent que **l'écart venait presque toujours des volumes, pas
des fenêtres**. Exemples typiques :

| Bâtiment | Problème V2.3 | Correction qui a tout changé |
|---|---|---|
| hotel_bellevue | cube 18×20 m | plan en L, angles arrondis r 2,5 m, bandeaux qui tournent l'angle |
| aksal_mall | verrière qui déborde devant le tambour, tour trapue 46 m | tambour à bandeaux sur l'ellipse, tour 62,6 m, toit chargé d'équipements |
| eurolux | peau de lames plate et sombre | caisson de lames détaché de 0,3–0,7 m, RDC vitré en retrait 0,8 m, pan coupé |
| commercial_orange | corniche plate, RDC aveugle | corniche en débord 1,5 m à nez arrondi, vitrines percées sur 12 m |
| complexe_terrasses | gradins sans débord | dalles épaisses en porte-à-faux (nez 0,7–1 m), jardinières en rive |
| residence_toits_rouges | pyramides posées sur une boîte | toits à croupes avec débord 0,7 m, chevrons, génoise, pavillons en avancée |
| mediatheque_hassan_ii | arcs peu creusés, tour basse | arcs creusés de 1,25 m, tour +4,5 m, merlons à degrés, oriels |
| restaurant_gusto | bâtiment écrasé | +2,4 m de hauteur, bandeau blanc en débord 1,4 m à bout arrondi |

## Ordre des étapes (obligatoire)

1. **Lecture de la référence — silhouette** (avant d'ouvrir Blender). Écrire dans
   `silhouette.json` du dossier de sortie, en mètres estimés :
   - plan : forme (rectangle, L, courbe, pan coupé), **rayons d'angle**, plis de façade ;
   - volumes : nombre, hauteurs **relatives** (rapport hauteur/largeur mesuré sur l'image),
     **retraits d'étages**, **porte-à-faux**, attiques, tours ;
   - débords : corniches, couvertines, nez de dalle, auvents/marquises, stores, casquettes ;
   - profondeurs : loggias, arcs, vitrines en retrait, caissons de lames ;
   - toiture : forme (plate/croupes/voûte), débord, équipements visibles depuis la rue ;
   - éléments signature : tour, totem, enseigne en relief, logo, drapeaux, structure de panneau.
   Pour chaque point, indiquer s'il est **visible** sur la référence ou **estimé**.
2. **Volumes** depuis `silhouette.json` avec `tools/silhouette_kit.py` (plan arrondi → prisme,
   retraits, porte-à-faux). Premier rendu **sans textures** sous l'angle de la référence, mis côte
   à côte avec elle : la silhouette doit déjà être reconnaissable en gris. Sinon, corriger ici.
3. **Façades V2.3** sur ces volumes (relevé des baies, textures par vitre, percements réels).
4. **Profondeur et débords** (kit : `cornice`, `slab_nose`, `canopy`, `louvers`, `sweep`).
5. **Signature et matériaux** : lettres en relief (`text3d`, épaisseur ≥ 0,15 m), teintes
   échantillonnées sur la référence.
6. **Contrôles** (V2.3 + V3, ci-dessous) puis `comparaison.jpg`.

## Ordres de grandeur qui ont marché

| Élément | Valeur typique |
|---|---|
| Corniche / couvertine (débord) | 0,4–0,6 m (immeuble), jusqu'à 1,5 m (corniche orange « signature ») |
| Nez de dalle / balcon filant | 0,7–1,0 m, épaisseur 0,3–0,4 m |
| Auvent / marquise | 1,0–2,0 m ; bandeau-auvent en béton 1,4 m |
| Store toile | 2,0 m, bombé, lambrequin |
| Rayon d'angle arrondi | 0,6–1,1 m (commerce), 2,5 m (streamline / Art déco) |
| Retrait de RDC vitré | 0,8–1,1 m |
| Lames détachées de la façade | 0,3–0,7 m, avec montants |
| Fond de loggia / profondeur d'arc | 1,0–1,25 m, fonds **plus sombres** que la façade |
| Lettres d'enseigne | épaisseur 0,15–0,45 m (pas 1–3 cm : invisibles en jeu) |

## Kit `tools/silhouette_kit.py`

```python
import sys; sys.path.insert(0, 'tools')
from silhouette_kit import *
plan = rr_loop(0, 0, 24, 12, {'sw': 2.5, 'se': 2.5})   # plan arrondi (boucle CCW)
prism('Corps', plan, 0, 11.6, enduit)                   # volume
cornice('Corniche', plan, 11.6, enduit, overhang=.6)    # corniche en débord + larmier
slab_nose('Nez R+1', plan, 4.0, beton, overhang=.8)     # nez de dalle épais
canopy('Marquise', 2, 10, 0, 3.5, depth=1.4, slope=.3)  # auvent devant une façade d'axe X
louvers('Brise-soleil', 2, 20, 0, 4.5, 11, gap=.5)      # caisson de lames détaché
text3d('Enseigne', 'HOTEL', (12, -.3, 8), 1.2, laiton, depth=.18)
sweep('Bandeau', offset(plan, .0), [(0, 0), (.25, 0), (.25, .3), (0, .3)], enduit, z=7.2)
lo, hi = bounds()                                       # vrais sommets
```
`offset(loop, d)` agrandit un plan en gardant les arrondis ; `sweep` fait suivre n'importe quel
profil (moulure, larmier, bandeau) le long d'un plan courbe ou plié. Les toits à croupes avec
débord, chevrons et génoise sont dans `tools/touche_claude/residence_toits_rouges/build.py`
(`hip_roof`), les murs percés et fenêtres en retrait dans `michwate_fes/build.py` (`recess_win`),
les garde-corps métalliques dans `bab_atlas/build.py` (`railing`).

## Modèles Hi3D (scans)

Ne pas remailler. Garder le scan, puis **ajouter de la géométrie nette par-dessus** (couvertines,
cornières d'angle, nez de dalle, caissons d'enseigne, auvents) placée par **lancer de rayons** sur
le GLB pour coller à la vraie façade. **Retirer** les parties floues du scan qu'on remplace
(treillis, garde-corps scannés : `bab_atlas`). Le gain reste limité aux zones couvertes.

## Pièges rencontrés (à éviter)

- **Surfaces coplanaires** : deux murs qui se chevauchent dans le même plan donnent des arêtes
  noires (z-fighting). Les murs se rejoignent bord à bord.
- **Équipements de toit qui percent la silhouette** vue de la rue (caissons de clim au-dessus de
  l'acrotère) : les vérifier sous l'angle de la référence.
- **Reconstruire depuis le script V2** fait perdre les relevés V2.3 (textures par vitre) : partir
  du script ou du GLB **V2.3**, pas de la V2.
- **Min/max des accesseurs glTF parfois faux** : mesurer les bounds sur les vrais sommets
  (`bounds()` du kit, ou `tools/touche_claude/size_compare.py`).
- **Origine** : sol à Y=0 (glTF), même origine, échelle et orientation que la version placée dans
  le jeu. Les anciens GLB `models9` (Opra, Bab Atlas) étaient centrés en hauteur : un
  changement d'origine oblige à corriger le nœud dans `~/mygame/main.tscn`.
- **Maillages instanciés** (partagés) : `single_user_meshes()` avant tout modificateur.
- **Dossier temporaire propre à chaque bâtiment** quand plusieurs générations tournent en
  parallèle (un rendu a été écrasé par un autre).
- Comparer **avant/après avec la même caméra et le même éclairage**, sinon le jugement est faux
  (un « après » délavé venait des teintes, pas de l'éclairage).

## Contrôles V3 (en plus de ceux de la V2.3)

- `comparaison.jpg` : **Référence | Gris (volumes seuls) | Final**, même angle que la référence.
  Le panneau gris doit déjà être reconnaissable : c'est **le critère d'acceptation principal**,
  avant les tests de rayons.
- Lister dans `NOTES.md` chaque point de `silhouette.json` : fait / estimé / non fait.
- Bounds par vrais sommets, comparés à la version placée dans le jeu (emprise ±0,5 m sauf débord
  voulu, documenté).
- Pas de lettres < 0,15 m d'épaisseur, pas de vitrage photo à la place d'un volume (vitrine,
  loggia, arc) qui devrait être creux.
- Après livraison, relecture visuelle par une autre IA ou par l'utilisateur sur
  `comparaison.jpg`, avant intégration dans `~/mygame`.
