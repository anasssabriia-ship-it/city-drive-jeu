# Anfa Place Mall V2

Reproduire avec `tools/run_anfa_place_v2.sh` : Blender 5, Python, Pillow, NumPy et OpenCV. Référence conservée avec les sorties : Collage architectural du centre commercial Anfa Place.png.

Le plan rectangulaire et la distribution des façades sont interprétés depuis les vues panoramiques, l'entrée et la vue aérienne. Dimensions choisies pour la maquette : corps 144 × 82 m, hauteur 13,5 m, socle 165 × 103 m. Ces valeurs ne sont pas un relevé du bâtiment réel.

Façades vitrées avec vrais percements, menuiseries et vitrages en retrait, ailettes de pierre à épaisseur distincte, pans aveugles à chevrons réellement en relief (barrettes de pierre en mesh fermé), grand porche, escalier, rampe, garde-corps et portes arrière. Lettres ANFA PLACE MALL en relief ; logo coloré extrait de la référence sur support mince séparé et logos du totem projetés sur son volume.

La toiture est percée sous trois verrières en berceau : verre courbe, arcs et pannes, pignons. Locaux d'accès, centrales de climatisation, grilles, ventilateurs en géométrie, gaines et colliers, lanterneaux et acrotères. Jardin avec palmiers à troncs/rachis/folioles géométriques, palmes éventail plissées, agaves, arbustes à feuilles individuelles et fleurs bleu/blanc, murets blancs, bacs et terre. Bancs, éclairage et bornes ; pas de maillage de route ni de véhicules.

Matériaux locaux de vitrages et enseignes extraits/rectifiés depuis la référence. La pierre est recomposée avec teintes et reliefs ; pas une projection de l'image entière sur une boîte. Les palmes reprennent les fonctions géométriques sauvegardées de villa_tropicale_v2. La préparation copie localement son image d'écorce ; toutes les images du GLB sont intégrées.

Limites : architecture et plantations interprétées, dimensions et équipements non lisibles estimés, vitrages opaques photographiques sans intérieur complet. Le logo et les petits logos du totem restent des textures sur support 3D. Pas de plafond de 10 Mo selon la préférence utilisateur.

Sorties : assets/image_models_20261028/buildings_3d_v2/anfa_place/ ; copie prête à importer : assets/godot/anfa_place_v2.glb. Réimport du GLB et tests de rayons dans les baies, murs et toiture, vérification des textures, chevrons et plantations. Six rendus réels : façade, entrée, aérien, arrière, détail du parement, géométrie. Le projet Godot externe n'est pas modifié.
