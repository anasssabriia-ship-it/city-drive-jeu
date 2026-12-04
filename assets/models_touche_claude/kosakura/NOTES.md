# KoSakura — V3 silhouette + façades V2.3

Nouvelle reconstruction par Codex suivant la pipeline retravaillée avec Claude. Source : « Planche architecturale KoSakura multifacette.png ». Aucun ancien modèle n’est remplacé ; la comparaison montre Référence / Gris / Final, avec caméra et éclairage fixes entre gris et final.

## Silhouette et dimensions

La façade approximative de 24 m indiquée sur la planche est interprétée comme l’ensemble du volume blanc (20,8 m) et de l’annexe bois (3,2 m). Le volume blanc mesure 8,50 m de haut. La partie bois, visiblement plus haute, est estimée à 9,30 m, avec un retrait frontal de 1,2 m. La profondeur de 11,7 m et les profondeurs des baies sont estimées.

Dimensions réelles du GLB, trottoir et débords inclus : **25.40 × 14.25 × 9.53 m**. Bornes sur vrais sommets réimportés (Blender) : `[-12.649999618530273, -2.049999952316284, -0.14000000059604645]` → `[12.75, 12.199999809265137, 9.390000343322754]`. Le bâtiment prend appui à Z=0 ; le trottoir descend à Z=−0,14 m. En GLB, Y est vertical et la façade regarde vers +Z. Le trottoir déborde des 24 m du bâtiment ; il ne faut pas confondre ces deux mesures.

## Éléments du relevé

| Élément | État |
|---|---|
| Volume blanc rectangulaire et annexe bois plus haute | Fait ; profondeur et annexe estimées |
| Six baies hautes de largeurs différentes | Relevées sur la vue de face, percées et vitrées en retrait |
| Quatre vitrines, entrée principale et accès secondaire | Relevés séparés, cadres/meneaux et marches en géométrie |
| Quatre fenêtres hautes arrière grillées | Relevées sur la vue arrière ; barreaux séparés |
| Porte de service et six grilles basses | Percements et fonds séparés ; dimensions estimées |
| Casquette haute, appui filant et couvertines | Fait ; débords estimés |
| Bardage vertical | Lames en géométrie, vrais interstices, retour supérieur habillé et socle continu |
| Deux enseignes noires | Caissons séparés, nom KōSakura en lettres de 0,16 m d’épaisseur |
| Fleurs à huit pétales | Contours courbes en métal, pas de logo plat sur un panneau |
| Restaurant japonais et texte « こさくら » | Lettres en géométrie ; typographie approchée depuis la référence |
| Mur gauche patiné et bande grise basse | Échantillon du mur aveugle de la vue gauche, sans fenêtres projetées |
| Patine de l’angle avant | Éclats localisés simplifiés, positions et formes estimées |
| Éclairage, caméra, interphone et descente d’eau | Petits équipements en géométrie, sans ajout de lumières au jeu |
| Toiture technique | Trois volumes de climatisation, ventilateurs et évents ; disposition interprétée |
| Trottoir arrondi et bornes à bagues claires | Fait ; largeur du trottoir et espacement estimés |

Le premier rendu gris a servi à ajuster l’angle de vue et les équipements de toit. La première passe texturée a conduit à agrandir les lettres, habiller le retour haut visible du bois et assurer le socle sous l’annexe. Les marches utilisent des volumes contigus pour éviter les surfaces superposées.

## Contrôles et fichiers

`kosakura_v3.glb` : **57,055 triangles**, **3.34 Mo**, **18 images embarquées**, textures ≤ 2048 px, aucune extension obligatoire. `44` contrôles réussis après réimport : ouvertures, murs pleins, quatre grilles arrière, lames et interstices du bois, socle, lettres et logos en géométrie, bornes des sommets et images.

Relevés : `silhouette.json`, `facade_annotations.json`, `reference_annotee.png`. Images : `comparaison.jpg`, `apercu.jpg`, neuf vues et détails, dont `enseigne.png`, `entree.png` et `bardage.png`. Construction : `kosakura_v3.blend`.

Les photos par baie conservent les reflets de palmiers de la référence ; il ne s’agit pas d’arbres réels ajoutés à la scène ni de reflets dynamiques. L’échantillon de patine et les vitrages sont limités par la résolution de la source. Le bois utilise une géométrie détaillée et des variantes de teinte, sans prétendre reconstituer chaque veinure. Les intérieurs, les équipements masqués et les côtes non indiquées restent simplifiés. Aucun score numérique de fidélité n’est annoncé.

La relecture visuelle du comparatif précède le placement dans le jeu. Aucun fichier de scène ni modèle déjà posé n’a été modifié.

## Reproduire

Depuis la racine du dépôt : `bash tools/touche_claude/kosakura/run.sh`. Blender 5 utilise quatre threads, en séquence : préparation et relevé, volumes gris, modèle final, validation du GLB réimporté, rendus et assemblage. Tous les résultats restent dans ce dossier dédié.
