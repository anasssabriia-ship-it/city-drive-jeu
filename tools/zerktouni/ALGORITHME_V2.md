# Algorithme de construction des immeubles d'après une planche (version 2)

Version 2 du 27/11/2026. Elle complète `ALGORITHME_V1.md` : les étapes 1 à 4 de la V1 (mesure, fiche, textures, construction)
restent valables et ne sont pas recopiées ici ; ce document dit **ce qui change** et **ce qui s'ajoute**, dans l'ordre où on
le fait.

D'où vient la V2 : les retours de l'utilisateur sur les 21 immeubles Zerktouni / Bourgonne et sur leur mise en place dans
la ville (Bourgogne 1, 2, 3, du 26 au 27/11) :

| Retour de l'utilisateur | Règle de la V2 |
|---|---|
| « je veux que les fenêtres soient de vraies fenêtres » | baies creusées + menuiseries modélisées (étape 3) |
| « le derrière de quelques bâtiments est bizarre » | arrière et côtés d'après les vraies vues, avec leurs volumes (étape 2) |
| « des fenêtres placées qui ne correspondent pas aux vraies fenêtres » | une fenêtre modélisée = une vraie baie de la photo, contrôle obligatoire (étape 4) |
| « des courbes que t'as ratées » | tout arrondi de la planche = vrai arc de 12 à 16 segments (étape 2) |
| « tu dois gérer bien les angles » | le modèle est découpé en corps et recomposé sur les vrais angles de l'îlot (étape 7) |
| « tu laisses des toits qui flottent et des parties du bâtiment » | retrait par bâtiments entiers sous les nouveaux immeubles (étape 8) |

Outils : `tools/zerktouni/` (grille.py, prep.py, **ouvertures.py**, batir.py, vue.py, comparer.py,
**controle_fenetres.py**), une fiche par immeuble `tools/zerktouni/fiches/<cle>.py` ; pour la mise en place :
`tools/bourgogne3/` (exemple le plus complet), `tools/zone24/` (retrait), `tools/mur_foret/import_unreal.py` (Unreal).

## Ordre de travail d'un immeuble

```
mesure (grille.py) -> fiche -> prep -> ouvertures -> [corriger OUVERTURES] -> batir -> controle_fenetres
     -> vue -> comparer -> regarder, corriger la fiche ; 2 à 4 tours
```

## Étape 1 : mesure (comme la V1, plus deux points)

- Relever **toutes les vues** de la planche, pas seulement l'élévation avant : on aura besoin de l'arrière et des côtés à
  l'étape 2.
- Noter de quel côté est prise la vue « héros » : `HEROS = 'g'` dans la fiche si elle montre l'avant **gauche** (sinon
  `'d'`). `vue.py` rend alors `trois_quarts_g` / `arriere_g` et `comparer.py` compare avec la vue du même côté.

## Étape 2 : volumes — arrière, côtés et courbes

1. **Arrière et côtés comme la planche.** Chaque face prend sa texture sur la vue où elle est la plus frontale
   (`quad=` sur une vue en perspective), avec les **volumes** que cette vue montre : corps plus bas, retraits, cages
   d'escalier en saillie, gradins, annexes.
   Interdit : la façade avant recopiée à l'arrière, un mur gris uni, un enduit étiré quand la planche montre des fenêtres.
2. Une face qu'**aucune** vue ne montre : mur mitoyen aveugle propre (texture `mur` prise sur la planche, jamais un gris
   uni), avec quelques petites fenêtres si les autres côtés en ont.
3. **Courbes.** Tout ce qui est arrondi sur la planche l'est en 3D : bouts de loggias et de bandeaux, balcons, angles,
   façades courbes, oriels, rotondes, nez de dalle. Chemins en **arcs de 12 à 16 segments** (`DALLES` à chemin courbe,
   `MURS` à contour courbe, ou `EXTRA` avec `k['face']` / `k['dalle']`). Plus de coin carré là où la planche montre un
   arrondi, plus de facettes en escalier.

## Étape 3 : vraies fenêtres (ouvertures.py + OUVERTURES)

1. `python tools/zerktouni/ouvertures.py <cle>` détecte les baies sur chaque texture de façade redressée :
   - couleur du mur = médiane des pixels clairs ; écart de couleur (Lab) et rayures horizontales (lames de volet) ->
     masque, fermeture / ouverture morphologiques, composantes -> rectangles ;
   - filtres en mètres (largeur 0,45..3,6 m, hauteur 0,5..2,8 m, remplissage >= 0,5) ; rectangles d'une rangée alignés ;
   - état de chaque baie : part du haut fermée par un volet roulant, le reste vitré ; couleurs du volet et de la vitre.
   Sorties : `<tex>.ouv.json` et l'image de contrôle `<tex>_ouv.jpg` (vert = vitré, orange = volet).
   Réglage par texture dans la fiche : `DETECTION = {'<tex>' ou '*': dict(seuil, wmin, wmax, hmin, hmax, remp)}`.
2. **La détection automatique se trompe souvent** (ventelles, climatiseurs, enseignes, ciel, ombres ; baies manquées
   dans les loggias et derrière les garde-corps). On corrige à la main dans la fiche :

   ```python
   OUVERTURES = {plan: dict(auto=True, zmin=, zmax=, umin=, umax=,
                            exclure=[(u0, z0, u1, z1), ...],
                            ajouter=[dict(u0, z0, u1, z1, etat='vitre'|'roulant'|'volets', volet=0..1, c_volet=(r, g, b))],
                            profondeur=0.30, appui=True, cadre=(r, g, b) ou None, barreaux=False)}
   ```
   (u, z en mètres dans le plan). Le rez-de-chaussée commercial garde ses vitrines et rideaux : `zmin` au-dessus.
3. `batir.py` creuse chaque baie (tableaux en enduit peint, fond sombre) et pose : dormant, vitrage, petits bois, appui et
   linteau, volet roulant à lames à la hauteur de la photo s'il y en a un. Il écrit les fenêtres réellement posées dans
   `textures/<cle>/_fenetres_posees.json`.

## Étape 4 : contrôle des fenêtres (obligatoire après chaque batir)

`python tools/zerktouni/controle_fenetres.py <cle>` -> `rendus/<cle>_fenetres_<texture>.jpg` : chaque fenêtre posée est
dessinée sur la photo de sa façade (vert = vitrée, orange = volet ; **rouge = posée sur du mur nu**).

Règle : **chaque rectangle encadre une vraie baie et chaque vraie baie a son rectangle** (même position, même taille,
même état). Interdit : grilles régulières « au rythme », fenêtres inventées sur une face montrée par la planche.
Pour mesurer une baie : `grille.py` sur la texture redressée ; `u = x / largeur * l`, `z = z0 + (1 - y / hauteur) * (z1 - z0)`.

## Étape 5 : budget de triangles

- Au plus **25 000 triangles** par glb, comptés sur TOUT le fichier :
  `python -c "import sys; sys.path.insert(0, 'C:/dev/game/tools/zone24'); from glb_monde import triangles; print(len(triangles('<glb>')))"`.
- Les menuiseries coûtent cher. Si ça dépasse : menuiseries complètes sur la façade principale, fenêtres modélisées plus
  simples ailleurs (« légères » : vitre + cadre, ou volet fermé avec photo au fond de la baie), mais **toujours aux vraies
  positions**. Les fenêtres « légères » inventées (EXTRA) ne sont tolérées que sur les faces qu'aucune vue ne montre.

## Étape 6 : contrôle visuel (comme la V1, liste complétée)

Rendus `vue.py` (face, trois-quarts du côté héros, arrière, dessus) et `comparer.py`, puis vérifier :
silhouette et proportions ; saillies et creux ; **courbes** ; couleur ; toit ; **fenêtres (images de l'étape 4)** ;
**arrière et côtés** ; ni palmier peint, ni fond blanc de la planche, ni face noire ou trouée, ni balcon flottant.

## Étape 7 : mise en place dans la ville — angles et rangées

La V1 s'arrêtait au glb. La mise en place suit `tools/bourgogne3/placer.py` (exemple le plus complet).

1. **Contour réel de l'îlot** : bord intérieur des trottoirs des tuiles (`export_unreal/tuiles`), pas OSM.
   Attention aux coordonnées : les sommets **bruts** des tuiles sont déjà dans le monde ; `GLB.geometry()` les rend en
   local, il faut alors ajouter l'origine de la tuile. Ne jamais faire « brut + origine » (bug des bordures du 23/11).
2. **Convention des repères** (modules glTF) : façade en z = 0, immeuble vers -z, x = largeur ; matrice en lignes
   `[s·d, haut, n, origine]`, n = normale extérieure de la façade, d = (n.y, -n.x). Façade à 0,3 m du trottoir + la
   saillie du module ; rien ne dépasse sur le trottoir.
3. **Angles.** Un modèle d'angle est fait pour UN angle (ex. 120° pour angle_loggias_rouges) ; les îlots ont des coins de
   66° à 125°. Ne jamais déformer le modèle entier : le **découper en corps** (`tools/bourgogne3/decouper_alr.py` : tour
   d'angle, aile blanche, aile beige ; faces triées par corps d'après le plan de la fiche ; bouts ouverts fermés par le
   pignon en miroir), puis poser la tour sur **chaque coin** (pan étroit sur la rue « entrante », coin avant droit sur la
   rue « sortante ») et les ailes le long des rues, étirées de x 0,85 à 1,15 au plus pour remplir.
4. **Rangées** (`tools/zone24/implanter.py`, `tools/bourgogne2/rangee_sans_chantier.py`) : immeubles collés en continu,
   largeur ajustée, sur le vrai bord du trottoir (le contour simplifié débordait jusqu'à 2,5 m) ; au coin, l'immeuble
   dont le côté a des balcons tourne vers la rue transversale.
5. Sorties : `assets/<zone>/reperes.json` (url + matrices) et `emprises.json` ; contrôle `vue_placement.py` -> image du
   dessus avec les emprises posées (`comparaisons/<zone>_<date>/placement.jpg`) **avant** Unreal.

## Étape 8 : retrait de l'existant sous les nouveaux immeubles

1. Zone dans `tools/zone24/zones.json` : `vider` (emprises), `vider_routes` (rues fermées), `couper`.
2. `python tools/zone24/retirer.py` repart toujours des originaux `.avant_zone24` et dégénère les triangles retirés.
3. **Bâtiments entiers** (`tools/zone24/batiments_entiers.py`) : les morceaux de tous les nœuds sont regroupés en bâtiments
   (emprises qui se recouvrent à 60 %, petits morceaux < 40 m² rattachés au voisin à moins de 1,5 m) ; dès qu'un morceau
   part (>= 40 % de son emprise dans la zone), tout le bâtiment part. Sinon : toits et étages qui flottent.
4. Contrôle : image rouge = retiré en plus (`retrait_entiers.jpg`), 0 morceau gardé au-dessus d'un morceau retiré.

## Étape 9 : Unreal

1. Filtrer les URL avec les empreintes (`python tools/mur_foret/empreintes.py a,b,c` : seuls les glb ou positions changés).
2. Import par lots de 15 (`import_unreal.py`, deux temps : imports monde déchargé, puis un seul chargement et repose).
   Environ 5 min par lot. Ajouter le dossier à `TOUJOURS_POSER` s'il n'a pas de matrice dans le manifeste.
3. `unreal_apres` si des tuiles ont changé, puis construction (`construire_windows.ps1`, ~8 min), puis captures
   (`capturer.py`, tour.csv) **seulement si l'utilisateur en veut**.
4. Lancer la chaîne détachée (`Invoke-CimMethod Win32_Process Create`) : la fin d'une session Claude tue ses processus
   enfants.
5. Noter dans `HISTORIQUE.md`.

## Limites de la version 2

- Les planches d'IA se contredisent : profondeurs et faces cachées restent estimées.
- La détection des fenêtres demande presque toujours des corrections à la main ; c'est le poste le plus long.
- Le budget de 25 000 triangles oblige à simplifier les menuiseries des faces secondaires ; plusieurs immeubles
  (longue_rose 88 k, deux_tours 49 k...) le dépassaient encore après la 1re passe.
- Un modèle d'angle découpé ne s'adapte qu'en posant ses corps séparément : l'arc de la tour garde son angle d'origine
  (pignon visible au coin de 66° de Bourgogne 3).
- Pas d'agrandissement par IA des textures (torch ne fonctionne pas sur ce PC) : environ 32 px/m.
