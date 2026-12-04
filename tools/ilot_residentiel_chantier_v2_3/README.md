# Îlot résidentiel — V2.3

Reproduire avec `tools/run_ilot_residentiel_chantier_v2_3.sh`. Blender 5, Python, Pillow, NumPy et OpenCV. La V2.2 est conservée ; copie finale sous `assets/godot/ilot_residentiel_chantier_v2_3.glb`.

Cette révision corrige la géométrie visible plutôt que d'ajouter seulement des accessoires :

- Les rectangles d'ouverture du bloc blanc sont précisés rangée par rangée : leurs colonnes ne sont plus supposées alignées à chaque étage. Les 94 ouvertures et leurs volets gardent leurs identifiants et textures locales.
- Sept contours de panneaux sont relevés comme polygones. Des cellules pleines donnent leur épaisseur et leurs retraits en laissant les fenêtres réellement percées. Les piédroits blancs continus et petites aérations sont séparés du fond d'enduit gris.
- Les profils de toiture sont relevés par sections. Dalles et acrotères suivent les décrochements, sans locaux d'escalier génériques dépassant artificiellement la silhouette. Les ouvertures latérales/arrière au-dessus des nouveaux profils sont exclues.
- La terrasse supérieure du bloc blanc reçoit son petit accès, sa dalle et son parapet, plutôt qu'une loggia identique aux étages inférieurs.
- Neuf niveaux de dalles du chantier sont relevés : les hauteurs d'étage deviennent variables. Poteaux, remplissages en briques et étais suivent ces hauteurs. La plateforme et sa cabine sont positionnées au niveau de la photo (y image 490, soit environ 18,4 m dans l'échelle estimée).

Textures : les fenêtres restent des découpes locales. Le grain des murs provient uniquement de petits échantillons propres d'enduit, normalisés et assemblés dans des atlas distincts pour murs et panneaux. L'essai de patine projetée depuis la façade entière a été abandonné car il gardait des traces fantômes de balcons et enseignes. Aucun bâtiment complet n'est peint sur un panneau. Les coulures locales restent une couche séparée.

`facade_annotations.json` contient ouvertures, profils, panneaux et niveaux ; `releve_ouvertures.jpg` les superpose à la référence. `render.py` réimporte le GLB et contrôle fenêtres, murs, chantier ouvert, poteau, dalle, silhouette, hauteur de plateforme et espacement non uniforme des niveaux. Cinq rendus, dont un cadrage aligné, et une planche sont enregistrés. `compare_previous.py` rend explicitement le GLB V2.2 dans ce même cadrage. La comparaison finale est `comparaison_v22_v23.jpg` : référence / V2.2 / V2.3.

Limites : mesures manuelles sur une photographie frontale à légère perspective ; contours orthogonaux approchés par cellules ; échelle, profondeur, arrière et parties masquées estimés. Vitrages photographiques opaques sans intérieur complet. Les détails non lisibles du chantier restent interprétés. Import Godot non testé ; projet externe non modifié.
