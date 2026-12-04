# Halle à toiture en dents de scie — V3

Nouvelle reconstruction par Codex avec la méthode V3 « silhouette d’abord » issue des reprises Claude, complétée par les façades V2.3. Il n’existait pas de modèle antérieur pour ce bâtiment ; le comparatif montre donc la référence, les volumes gris et le modèle final. Aucune intégration dans la carte n’a été effectuée.

## Lecture et corrections

Les éléments déterminants de la référence sont les neuf plis du toit, le profil descendant de l’avant-corps, la cheminée étroite, l’encadrement connecté du bandeau vitré, la frise latérale grise, le soubassement et la porte double à fentes. Le premier rendu gris donnait trop de place à l’avant-corps ; la caméra a été corrigée, puis les sous-faces et angles ont été fermés. Le pilastre voisin de la porte a été ajusté au jambage pour éviter de traverser l’ouverture. Les murs se rejoignent bord à bord aux angles pour supprimer les faces coplanaires et leurs traits sombres.

## Éléments du relevé de silhouette

| Élément | État |
|---|---|
| Plan rectangulaire et avant-corps en saillie | Fait ; largeur et profondeur estimées |
| Profil de l’avant-corps descendant vers la première noue | Fait ; hauteur arrière et profondeur estimées |
| Neuf dents de toiture réellement plissées | Fait ; neuf crêtes et neuf versants testés par rayons |
| Débords de couverture et rives épaisses | Fait ; profondeur estimée |
| Bandeau gris et tympans triangulaires métalliques | Fait, joints et relief séparés |
| Bandeau avant de sept vitres visibles, groupes 2+2+2+1 | Relevé sur la référence, sept textures locales et vrais percements |
| Encadrement avant continu et vitrage en retrait | Fait ; profondeur estimée |
| Cheminée haute et étroite | Fait ; hauteur et section estimées |
| Pilastres, soubassement, porte métallique et poignées | Fait ; position longitudinale de la porte estimée |
| Fentes verticales des deux vantaux | Vrais trous et vitrages séparés, vérifiés |
| Petits objets gris sur les rives | Capots génériques simplifiés ; nature incertaine sur l’image |
| Arrière et face latérale masquée | Estimés et plus simples |

La dernière vue arrière de la planche suggère un pignon court à deux versants, contradictoire avec le toit plissé transversal continu des vues principale, latérale et aérienne. Cette variante de pignon n’a pas été reproduite : le schéma cohérent des neuf plis a été privilégié.

## Dimensions et origine

Dimensions de travail : corps de 16,4 × 63,7 m, avant-corps profond de 7 m, neuf travées de 6,3 m, noues à 7,05 m, crêtes à 9,65 m, cheminée à 12,4 m. Aucune cote n’était fournie.

Emprise réelle du GLB, débords et chapeau compris : **17.37 × 64.28 × 12.48 m**. Bornes mesurées sur les vrais sommets après réimport : `[-8.600000381469727, -0.5149999856948853, 0.0]` → `[8.769999504089355, 63.76499938964844, 12.479999542236328]` en axes Blender. Les mesures incluent les épaisseurs de toiture appliquées ; le contrôle à 1 mm après réimport passe.

Origine au sol, au centre de la façade avant en plan. Blender : +Z haut, bâtiment vers +Y, façade avant vers −Y. GLB : +Y haut, bâtiment vers −Z, façade avant vers +Z. Il n’existe pas de version déjà placée permettant une comparaison d’emprise ancien/nouveau.

## Livrable et contrôles

- `halle_dents_de_scie_v3.glb` : **40,992 triangles**, **2.82 Mo**, **11 images embarquées**, textures ≤ 2048 px, aucune extension obligatoire.
- `halle_dents_de_scie_v3.blend` : scène de construction.
- `silhouette.json`, `facade_annotations.json`, `reference_annotee.png` : hypothèses et relevés inspectables.
- `comparaison.jpg`, `apercu.jpg`, perspectives, élévations et détails : GLB réimporté, caméra et éclairage fixes pour le gris et le final.
- `validation.json` : 40 contrôles réussis, dont sept baies, ouverture de porte, fentes, murs pleins, neuf crêtes, neuf versants, bornes et textures.

Les textures de vitres proviennent de petites zones de l’image et conservent une partie de son éclairage ; leur détail est limité par cette résolution. L’enduit utilise un grain propre, sans projection de façade entière. Les intérieurs ne sont pas aménagés ; aucune collision simplifiée n’a été ajoutée. Les proportions et les élévations cachées restent des interprétations de la planche générée, sans score de fidélité prétendument mesuré.

## Reproduire

Depuis la racine du jeu : `bash tools/touche_claude/halle_dents_de_scie/run.sh`.

Le constructeur et les rendus utilisent Blender avec quatre threads. Tous les résultats restent dans ce dossier dédié. La comparaison est livrée pour relecture par l’utilisateur avant placement dans le jeu, conformément à la méthode V3.
