# Zerktouni : immeubles d'après les planches de l'utilisateur (2026-11-26)

Demande de l'utilisateur : « je veux que tu génères ces modèles et tu les mets dans un dossier zerktouni, je veux avoir
les mêmes résultats que l'image référence ». Une planche par immeuble : `assets/zerktouni/planches/<cle>.png` (1448 x 1086,
vues : trois-quarts, élévations avant / côté, arrière, vue plongeante, parfois des zooms de détails).

## Méthode (déjà validée sur `deco_angle`, à suivre telle quelle)
Comme les immeubles v8 que l'utilisateur a trouvés « trop bien faits » : chaque façade porte la photo de la planche,
redressée ; tout relief (loggias en creux, pilastres et cages d'escalier en saillie, dalles de balcon, auvents,
corniches, oriels) reçoit la MÊME photo projetée à plat. De face on retrouve exactement l'image de référence, de biais on a
le relief et les ombres. Les garde-corps sont modélisés (barres), les objets du toit aussi (édicules, paraboles, antennes,
cheminées, réservoirs, climatiseurs).

Outils (dans `tools/zerktouni/`, NE PAS LES MODIFIER : partagés par plusieurs agents en parallèle) :
- `grille.py <cle> x0 y0 x1 y1 [pas] [zoom]` : extrait agrandi de la planche avec grille de pixels -> lire les mesures.
  Exemple : `ZK_TMP=<ton dossier temporaire> python tools/zerktouni/grille.py <cle> 760 80 1250 510 20 2.2` puis lire l'image.
  Lire les coordonnées sur les ÉTIQUETTES de la grille (rouge = multiples de 5 x pas).
- `fiches/<cle>.py` : LA fiche de l'immeuble (python simple, sans bpy) — c'est le seul fichier que tu écris par immeuble.
  Modèle complet et commenté : `tools/zerktouni/fiches/deco_angle.py`. Format décrit en tête de `batir.py` et `prep.py`.
- `prep.py <cle>` : retouches (palmiers, plantes, poteaux devant la façade : on recopie la même zone d'un étage voisin)
  puis textures redressées -> `assets/zerktouni/textures/<cle>/`.
- Blender : `"/c/Program Files/Blender Foundation/Blender 5.0/blender.exe" -b --python tools/zerktouni/batir.py -- <cle>`
  -> `assets/zerktouni/<cle>.glb`
- `... -b --python tools/zerktouni/vue.py -- <cle>` -> 4 rendus `assets/zerktouni/rendus/<cle>_{face,trois_quarts,arriere,dessus}.png`
- `python tools/zerktouni/comparer.py <cle>` -> `assets/zerktouni/rendus/<cle>_comparaison.jpg` (référence | modèle).

Besoin d'un élément que le kit n'a pas (oriel arrondi, pylône télécom, grille de clôture, jardinière...) : écris dans la
fiche une fonction `EXTRA(k)` ; `k` est le dictionnaire des fonctions du kit (`k['face'](pts, mat, uvs, normale)`,
`k['face_plan'](pts, plan, normale)`, `k['dalle'](...)`, `k['boite_axe'](p0, p1, zb, zh, w, mat)`, `k['cylindre'](...)`,
`k['garde_corps'](chemin, z, h, style)`, `k['facade'](a, b, z0, z1, plan)`, `k['np']`, `k['math']`).

## Étapes pour chaque immeuble
1. Regarder la planche entière, puis mesurer à la grille : élévation avant (bords, sol, haut de l'acrotère, étages,
   travées, saillies), élévation de côté (profondeur), arrière, toit (vue plongeante). Échelle px/m : hauteur d'étage
   courant ~3,0 m (rez-de-chaussée commercial 4-5 m). Les planches sont des images d'IA : les vues ne concordent pas
   toujours ; l'élévation avant fait foi ; profondeur raisonnable (10-16 m) si les vues se contredisent.
2. Écrire la fiche : RETOUCHES (tout ce qui est DEVANT la façade : palmiers, arbres, plantes en pot hautes, lampadaires,
   personnes -> recopier la zone propre d'un étage voisin / d'une travée voisine), TEXTURES (rect pour les élévations,
   quad pour une face prise sur une vue en perspective ; `u_noeuds` pour élargir un mur aveugle sans déformer les
   fenêtres), PLANS, MURS (contour au sol sens trigo, avant en y = 0), RELIEFS, DALLES / GARDE_CORPS, AUVENTS, OBJETS,
   textures 'mur' (mur nu) et 'toit' (dalles du toit) prises sur la planche.
3. prep -> batir -> vue -> comparer, puis REGARDER la comparaison et corriger (2 à 4 tours) jusqu'à ce que les vues
   ressemblent à la référence : silhouette, volumes, saillies, couleur, toit. Vérifier qu'il ne reste ni fond blanc de la
   planche dans les textures, ni palmier / arbre peint sur une façade, ni face noire / trouée.
4. Garder le modèle léger : < 25 000 faces par immeuble.

## Règles
- Ne lance RIEN dans Unreal ; ne ferme aucun programme ; ne supprime rien (sauf tes propres fichiers temporaires).
- Un Blender à la fois par agent ; pas de rendu Cycles (vue.py utilise Eevee).
- N'écris que : `tools/zerktouni/fiches/<tes clés>.py`, `assets/zerktouni/textures/<tes clés>/`,
  `assets/zerktouni/<tes clés>.glb`, `assets/zerktouni/rendus/<tes clés>_*`, et un fichier temporaire dans ton scratchpad.
- Les vues de la planche montrent des palmiers / arbres posés devant : ils NE font PAS partie du modèle.
- Réponds en français. Compte rendu final : pour chaque clé, faces, ce qui ressemble, ce qui reste imparfait.

## Passe d'affinage (2026-11-26, l'utilisateur : « c'est déjà pas mal ; maintenant je veux que les fenêtres soient de
## vraies fenêtres, et le derrière de quelques bâtiments est bizarre, je veux que ce soit comme l'image de référence » ;
## exemple de modèle « pas bien fait » montré par l'utilisateur : blanc_courbe)
Pour CHAQUE immeuble, dans cet ordre :
1. **Vraies fenêtres** (menuiseries modélisées comme les immeubles v8) :
   - `python tools/zerktouni/ouvertures.py <cle>` détecte les fenêtres sur chaque texture de façade
     (-> `<tex>.ouv.json` + image de contrôle `<tex>_ouv.jpg` : vert = vitré, orange = volet roulant ; trait = bas du volet).
     Réglage possible dans la fiche : `DETECTION = {'<tex>' ou '*': dict(seuil=1.0, wmin, wmax, hmin, hmax, remp)}`.
   - dans la fiche : `OUVERTURES = {plan: dict(zmin=, zmax=, umin=, umax=, exclure=[(u0, z0, u1, z1), ...],
     ajouter=[dict(u0, z0, u1, z1, etat='vitre'|'roulant'|'volets', volet=part fermée en haut 0..1, c_volet=(r, g, b)), ...],
     auto=True, profondeur=0.30, appui=True, cadre=(r, g, b) ou None (blanc), barreaux=False)}` (u, z en mètres du plan).
     Chaque baie est creusée (tableaux en enduit peint) et reçoit dormant + vitrage + petits bois + appui / linteau, et un
     volet roulant à lames si la photo en montre un. Exemple : `fiches/deco_angle.py` (dernières lignes).
   - REGARDER les images `_ouv.jpg` : exclure les faux positifs (ventelles, climatiseurs, enseignes, ciel, ombres),
     AJOUTER à la main les fenêtres manquées (surtout dans les loggias, derrière les garde-corps, sur les côtés et
     l'arrière), corriger l'état (vitré / volet). Toutes les faces visibles (avant, côtés, arrière) doivent avoir de vraies
     fenêtres. Le rez-de-chaussée commercial garde ses vitrines / rideaux (zmin au-dessus si besoin).
2. **Arrière et côtés comme la référence** : utiliser les vraies vues arrière / de côté de la planche (texture redressée
   par quad sur la vue où la face est la plus frontale), avec les VOLUMES qu'elles montrent (corps plus bas, retraits,
   cages d'escalier en saillie, gradins, annexes). Plus de façade avant recopiée à l'arrière, plus de mur gris uni / enduit
   étiré quand la planche montre des fenêtres. Si une face n'apparaît vraiment sur aucune vue : mur mitoyen aveugle propre
   (texture 'mur' de la planche, pas de gris uni), avec quelques petites fenêtres si les autres côtés en ont.
3. **Défauts visibles** : regarder chaque rendu d'un œil critique et corriger tout ce qui ne ressemble pas à la planche
   (nez arrondis en escalier, saillies qui n'existent pas, taches blanches de fond / ciel dans les textures, balcons
   flottants, proportions fausses, toits gris unis si la vue plongeante montre autre chose).
4. Fiche : `HEROS = 'g'` si la vue principale de la planche est prise depuis l'avant GAUCHE (sinon 'd') : `vue.py` rend
   maintenant aussi `trois_quarts_g` et `arriere_g`, et `comparer.py` met la vue de même côté que la planche.
5. prep -> ouvertures -> batir -> vue -> comparer ; 2 à 4 tours ; < 25 000 faces (les menuiseries en ajoutent beaucoup :
   rester raisonnable). Compte rendu : par clé, ce qui a changé, ce qui reste.

## 2e passe d'affinage (2026-11-26, l'utilisateur : « c'est pas mal ; t'as raté quelques trucs, surtout les immeubles de
## Bourgogne : quelques immeubles ont juste des fenêtres placées qui ne correspondent pas aux vraies fenêtres, et il y a
## des courbes que t'as ratées »)
1. **Chaque fenêtre modélisée = une vraie fenêtre de la photo** (même position, même largeur / hauteur, même état :
   vitrée, volet roulant à la même hauteur, porte-fenêtre). Interdit : grilles régulières « au rythme », fenêtres
   inventées sur une face que la planche montre, fenêtres « légères » sur une face visible de la planche.
   Contrôle OBLIGATOIRE après chaque batir : `python tools/zerktouni/controle_fenetres.py <cle>` ->
   `assets/<dossier>/rendus/<cle>_fenetres_<texture>.jpg` (chaque fenêtre posée dessinée sur la photo ; rouge = posée sur
   du mur nu). Regarder chaque image : tous les rectangles doivent encadrer une vraie baie, et toute vraie baie doit avoir
   son rectangle. Mesurer à la grille (grille.py sur la texture redressée si besoin : elle est dans
   assets/<dossier>/textures/<cle>/<tex>.jpg ; u = x / largeur * l, z = z0 + (1 - y / hauteur) * (z1 - z0)).
   Exemple du défaut : blanc_arrondi (`rendus/blanc_arrondi_fenetres_avant.jpg` : fenêtres réparties au hasard).
   Les fenêtres « légères » (EXTRA) ne sont tolérées que sur les faces qu'aucune vue de la planche ne montre.
2. **Courbes** : tout ce qui est arrondi sur la planche doit l'être en 3D (bouts arrondis des loggias et des bandeaux,
   balcons arrondis, angles arrondis, façades courbes, oriels courbes, rotondes, nez de dalle) : chemins en arcs de
   12 à 16 segments (DALLES avec chemin courbe, MURS avec contour courbe, ou EXTRA avec k['face'] / k['dalle']).
   Plus de coins carrés là où la planche montre un arrondi, plus de facettes en escalier.
3. Rester < 25 000 triangles par immeuble (compter TOUT le glb : `python -c "import sys; sys.path.insert(0,
   'C:/dev/game/tools/zone24'); from glb_monde import triangles; print(len(triangles('<glb>')))"`). Si ça dépasse :
   menuiseries complètes sur la façade principale, fenêtres modélisées plus simples ailleurs, mais TOUJOURS aux vraies
   positions.
