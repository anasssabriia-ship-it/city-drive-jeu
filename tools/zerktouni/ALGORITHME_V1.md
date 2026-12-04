# Algorithme de construction des immeubles d'après une planche (version 1)

Utilisé le 26/11/2026 pour les 11 immeubles Zerktouni et les 10 immeubles Bourgonne (avant la passe des vraies fenêtres).
Outils : `tools/zerktouni/` (grille.py, prep.py, batir.py, vue.py, comparer.py), une fiche par immeuble dans
`tools/zerktouni/fiches/<cle>.py`.

## Idée générale

Chaque façade du modèle 3D porte la photo de la planche, redressée.

Tout relief (loggia en creux, pilastre, cage d'escalier en saillie, dalle de balcon, auvent, corniche) reçoit la même photo, projetée à plat dans le plan de sa façade. Résultat :
- de face, on retrouve exactement l'image de référence ;
- de biais, on voit en plus la profondeur et les ombres.

C'est la méthode des immeubles v8 que l'utilisateur avait trouvés « trop bien faits ».

## Entrée

Une planche (image 1448 × 1086 générée par IA) montre le même immeuble sous plusieurs vues :
- trois-quarts (vue « héros ») ;
- élévations de face et de côté ;
- arrière ;
- vue plongeante ;
- parfois des zooms de détails.

Elle est copiée en `assets/<quartier>/planches/<cle>.png`.

## Étape 1 : mesurer la planche (grille.py)

1. Extraire des zones agrandies de la planche avec une grille de pixels étiquetée : `grille.py <cle> x0 y0 x1 y1 pas zoom`.
2. Sur l'élévation de face, relever en pixels :
   - les bords gauche et droit ;
   - le sol (trottoir) et le haut de l'acrotère ;
   - les étages (pas vertical régulier) ;
   - les travées, les saillies et les creux ;
   - les auvents ;
   - les objets du toit.
3. Fixer l'échelle en px/m : un étage courant fait environ 3,0 m, un rez-de-chaussée commercial 4 à 5 m. On en déduit la largeur et la hauteur réelles.
4. Prendre la profondeur sur l'élévation de côté. Les vues d'IA ne concordent pas toujours :
   - l'élévation de face fait foi ;
   - si les vues se contredisent, retenir une profondeur raisonnable (10 à 16 m).
5. Repérer tout ce qui est devant la façade (palmiers, arbres, poteaux, plantes hautes) : il faudra le retirer de la texture.

## Étape 2 : écrire la fiche de l'immeuble (python simple, sans Blender)

### Repère

- x le long de la façade avant ;
- y vers l'arrière (la façade avant est en y = 0 et regarde vers -y) ;
- z vers le haut, le sol est en z = 0.

Les contours au sol sont parcourus dans le sens trigonométrique, l'extérieur se trouvant à droite du sens de parcours. Dans la fiche, on écrit souvent les mesures en pixels avec des fonctions de conversion, par exemple `X = lambda px: (px - x_gauche) / S` et `Zf = lambda py: (y_sol - py) / S`.

### Contenu

| Clé | Rôle |
|---|---|
| `RETOUCHES` | Liste `(x0, y0, x1, y1, dx, dy)`. Recopie une zone propre de la planche par-dessus un obstacle. En général on prend la même zone un ou deux étages plus haut (dy = un multiple du pas d'étage) ou une travée voisine. Sert pour les couronnes de palmier, les troncs, les plantes. |
| `TEXTURES` | Pour chaque face, deux façons de la découper sur la planche : `rect=(x0, y0, x1, y1)` (élévation de face) ou `quad=(haut-gauche, haut-droit, bas-droit, bas-gauche)` (face prise sur une vue en perspective). S'y ajoutent les dimensions réelles `l`, `h`, et en option `u_noeuds` : étirement horizontal par morceaux, par exemple pour élargir un mur aveugle sans déformer les fenêtres. On ajoute aussi une texture `mur` (patch de mur nu, pour les édicules et les acrotères) et une texture `toit` (patch de dalle de toit pris sur la vue plongeante). |
| `PLANS` | Place chaque texture dans l'espace : `o` (origine au sol), `d` (direction le long de la façade), `l` (longueur), `z0` et `z1`. La texture couvre exactement le rectangle `o + d·[0, l] × [z0, z1]`. |
| `MURS` | Volumes en prisme : `sol` (contour, angles arrondis compris, l'arc étant découpé en segments), `z0`, `z1`, le plan de chaque arête (`None` = enduit) et `toit=dict(z=…)` (terrasse sous l'acrotère). |
| `RELIEFS` | Pour chaque plan, liste `(u0, z0, u1, z1, profondeur)` en mètres. Profondeur positive pour une saillie, négative pour un creux. Le dernier rectangle de la liste l'emporte, ce qui permet par exemple de creuser une loggia puis de remettre le nez de dalle au nu de la façade. |
| `DALLES` | Dalles de balcon ou corniches le long d'un chemin (droit ou courbe) : hauteur `z`, épaisseur `ep`, `saillie`, plan de la photo pour la tranche, et garde-corps éventuel. |
| `GARDE_CORPS` | Garde-corps seuls (devant une loggia) : chemin, hauteur, style `tubes` ou `barreaux`. |
| `AUVENTS` | Stores de boutique : plan, `u0`, `u1`, hauteur haute et basse, saillie. |
| `OBJETS` | Objets du toit : boîte (édicule, cage d'escalier), cylindre (réservoir), parabole, antenne, cheminée, climatiseur. |
| `EXTRA(k)` | Fonction propre à l'immeuble, qui reçoit les fonctions du kit. Sert pour les oriels, le pylône télécom, les grilles, les enseignes… |

## Étape 3 : préparer les textures (prep.py)

1. Charger la planche et appliquer les `RETOUCHES` dans l'ordre (copie de blocs de pixels).
2. Pour chaque texture :
   - redresser le rectangle ou le quadrilatère par homographie (PIL `Image.QUAD`, interpolation bicubique), en calculant le résultat à 2× la taille cible pour limiter l'escalier ;
   - appliquer l'étirement horizontal par morceaux si `u_noeuds` est donné ;
   - réduire à la taille cible (environ 32 px/m, au plus 2048 px) en Lanczos ;
   - accentuer légèrement (masque flou : rayon 1,6, 55 %).
3. Écrire `assets/<quartier>/textures/<cle>/<nom>.jpg`.

L'agrandissement par IA (Real-ESRGAN) n'a pas été utilisé, car torch ne fonctionne pas sur ce PC.

## Étape 4 : construire le modèle (batir.py, dans Blender)

### 1. Matériaux

- un matériau image par texture ;
- des couleurs unies : `enduit`, `beton`, `metal`, `toit`, `toile`, `blanc`, `parabole`, `verre` ;
- `enduit` est la médiane des pixels clairs (au-dessus du 55e percentile) de la texture `avant`, et `beton` vaut 0,9 × enduit.

### 2. Projection plane

Pour un point P et un plan :
- `u = ((P.xy − o) · d) / l` ;
- `v = (P.z − z0) / (z1 − z0)`.

Toutes les faces d'une façade et de ses reliefs utilisent cette projection. Les faces sans plan (dessus de dalle, toit, édicules) prennent une projection « boîte » : la texture se répète tous les 4 m, tous les 2,5 m pour la texture de mur.

### 3. Murs en champ de hauteur

Pour chaque arête du contour posée sur la ligne de son plan (même direction, distance au plan inférieure à 8 cm) :

1. Découper l'arête en une grille. Les abscisses S sont les bords de l'arête et des rectangles de relief, les hauteurs Z sont z0, z1 et les bas et hauts des rectangles.
2. Donner à chaque cellule la profondeur du dernier rectangle qui la couvre (0 par défaut).
3. Poser chaque cellule comme un quad décalé de sa profondeur le long de la normale extérieure. Les cellules voisines de même profondeur sont fusionnées dans une même colonne.
4. Raccorder deux colonnes voisines de profondeurs différentes par une face verticale tournée vers le côté le moins profond. Aux bouts de l'arête, la profondeur extérieure vaut 0.
5. Raccorder deux cellules superposées de profondeurs différentes par une face horizontale : dessus ou dessous d'une saillie, plafond ou sol d'un creux.
6. Donner à toutes ces faces la projection plane de la photo.

Une arête non alignée avec son plan, par exemple un segment d'angle arrondi, reçoit un simple quad projeté, sans relief.

### 4. Toit

1. Décaler le contour vers l'intérieur de 0,22 m (décalage en onglet).
2. Poser la terrasse à `toit.z` (texture `toit`).
3. Poser les faces intérieures de l'acrotère (texture `mur`) et la couvertine sur le dessus (béton).

### 5. Dalles

1. Prendre le chemin et le décaler de la saillie vers l'extérieur (onglet aux sommets).
2. Construire :
   - le dessus et le dessous de la dalle en béton ;
   - la tranche extérieure et les bouts avec la photo projetée, pour retrouver de face la bande de la photo.
3. Si un garde-corps est demandé, le poser à 5 cm du bord :
   - style « tubes » : main courante, 2 lisses, poteaux tous les 1,5 m au plus ;
   - style « barreaux » : main courante, lisse basse, barreaux tous les 12 cm ;
   - toutes les barres sont de fines boîtes en métal sombre.

### 6. Auvents

- toile inclinée de la hauteur haute (contre le mur) vers la hauteur basse (à la saillie), avec la photo projetée ;
- dessous en toile unie, décalé d'1,5 cm pour éviter le scintillement ;
- lambrequin vertical de 22 cm ;
- joues triangulaires.

### 7. Objets du toit et EXTRA

Les objets sont des boîtes et des cylindres (14 segments) :
- parabole : disque incliné et mât ;
- antenne : mât et 3 traverses ;
- cheminée : boîte et chapeau.

`EXTRA(k)` ajoute ensuite les éléments propres à l'immeuble.

### 8. Export

1. Rassembler tous les sommets, faces, UV et matériaux dans un seul maillage.
2. Mettre les faces en ombrage plat.
3. Exporter en GLB avec images JPEG : `assets/<quartier>/<cle>.glb`.

## Étape 5 : contrôler et corriger (vue.py, comparer.py)

1. Rendre 4 vues en Eevee : face (orthographique), trois-quarts avant droit, trois-quarts arrière et vue plongeante, avec un soleil incliné et un sol clair.
2. Composer une planche de comparaison : la référence à gauche, les 4 rendus à droite (`assets/<quartier>/rendus/<cle>_comparaison.jpg`).
3. Regarder la comparaison, corriger la fiche, puis relancer prep → batir → vue → comparer. Compter 2 à 4 tours par immeuble. Points à vérifier :
   - silhouette et proportions ;
   - saillies et creux ;
   - couleur ;
   - toit ;
   - aucun palmier peint, aucun fond blanc de la planche, aucune face noire ou trouée ;
   - moins de 25 000 faces.

## Organisation

- Un premier immeuble (deco_angle) est fait à la main pour valider la méthode.
- Les autres sont répartis entre 3 agents en parallèle, guidés par `tools/zerktouni/BRIEF.md`. Chaque agent n'écrit que ses fiches et ses sorties ; les outils partagés restent intouchés.
- Le dossier de sortie est déduit de l'emplacement de la planche (`assets/*/planches/<cle>.png`).

## Limites de la version 1

- Les fenêtres sont seulement peintes (photo), pas modélisées. La version 2 ajoute `ouvertures.py` et `OUVERTURES` : baies creusées et menuiseries modélisées.
- Quand la planche ne montre pas l'arrière ou un côté, ces faces répètent une façade ou un enduit. La version 2 les refait d'après les vraies vues, avec leurs volumes.
- Les vues d'IA se contredisent souvent : les profondeurs et certaines faces sont estimées.
- Les toits sont unis quand la vue plongeante est trop petite.
