# V2.1 — Façades relevées sur la référence

Évolution de la V2 : supprimer les trames et volets aléatoires sur les faces visibles. Application de référence : `ilot_residentiel_chantier_v2_1`, avec 94 ouvertures relevées sur l'image de travail 2048 × 1143.

1. Conserver la source intacte et déclarer une résolution de travail. Relever les limites des bâtiments, la ligne du sol, les couronnements et chaque rectangle d'ouverture. Stocker un identifiant stable, une position, une taille et le taux de fermeture du volet dans un JSON. Les mesures doivent être inspectables via une image annotée.
2. Convertir ces pixels en coordonnées de façade avec `v2_reference_facade.FacadeReference`. Une seule transformation relie silhouettes et ouvertures ; la profondeur reste une estimation explicite.
3. Construire de véritables trous et des retours en épaisseur. Mesurer séparément balcons saillants et loggias en retrait. Ne pas utiliser le même balcon à tous les étages. Éviter les encadrements répétés qui changent le rythme visuel de la référence.
4. Extraire une texture par ouverture identifiée : rideaux, verre et état intérieur propres à sa position. Conserver la géométrie des volets et cadres. Ne pas remplacer le relief par la photo de la façade entière. Ne pas projeter de fenêtres ou ombres d'objets sur l'enduit ; utiliser un grain nettoyé.
5. Produire un rendu orthographique frontal aligné sur le même repère, puis comparer source / V2 précédente / nouvelle V2.1. Comparer les silhouettes et rythmes avant les petits accessoires. Cette comparaison est visuelle : pas de score numérique de fidélité annoncé sans mesure indépendante.
6. Vérifier le GLB réimporté (ouvertures et structures), livrer sous un nouveau nom et conserver la version antérieure. Ajouter une perspective et un détail pour prouver le relief. Documenter ce qui est estimé et journaliser dans codex_changes.txt.

Cette évolution réduit les variations inventées. Elle ne résout pas les inconnues de profondeur, les effets de perspective, les textures à faible résolution ou les intérieurs masqués. Pour une façade oblique, rectifier son plan avant le relevé ; ne pas utiliser la même transformation sur plusieurs plans de profondeur différente sans les distinguer.

## Affinage V2.2

Quand la référence montre des bandes ou panneaux connectés, construire leur contour continu en profondeur et y découper les baies mesurées ; éviter une série d'encadrements indépendants autour de chaque fenêtre. Séparer le grain de l'enduit des coulures localisées. Placer les accessoires visibles depuis des points relevés dans l'image, notamment les climatiseurs, pour qu'ils ne se retrouvent pas devant les fenêtres par effet d'une formule d'étage. Garder chaque révision et son rendu aligné pour comparer.

## Géométrie visible V2.3

Relever les profils supérieurs et les hauteurs de dalles au même titre que les fenêtres. Un étage de chantier ou un volume de toiture ne doit pas être répété uniformément quand l'image montre autre chose. Couper les dalles et éliminer les fenêtres latérales au-dessus de ces profils. Relever les contours des panneaux connectés, pas seulement leur rectangle englobant. Quand les colonnes de fenêtres varient entre rangées, conserver des rectangles individuels.

Pour la patine, utiliser des échantillons propres de maçonnerie et des couches de coulures localisées. Une projection de façade même masquée peut garder des ombres, des logos ou des traces de balcons fantômes : l'abandonner si le rendu montre ces résidus. Les contrôles de rayons doivent alors inclure les nouvelles silhouettes, hauteurs de plateforme et niveaux de dalles, en plus des baies.
