# Îlot résidentiel et chantier V2

Lancer `tools/run_ilot_residentiel_chantier_v2.sh` (Blender 5, Python, OpenCV, NumPy et Pillow). Source : Gemini_Generated_Image_btac4fbtac4fbtac.jpeg, conservée avec les sorties. Pour les coordonnées de découpe, la préparation travaille sur une copie ramenée à 2048 × 1143 ; la référence d'origine est conservée intacte.

Trois immeubles habités distincts : hauteurs, trames et matériaux différenciés, vrais percements, menuiseries en retrait, appuis, lames de volets, encadrements et balcons, baie arrondie segmentée, garde-corps, linge plié en mesh, climatiseurs avec grilles/anneaux/supports, tuyaux, commerces avec grilles et rideaux métalliques, stores inclinés et enseignes extraites de la référence.

Le chantier est construit comme une ossature ouverte : neuf dalles de béton, poteaux/poutres, remplissages partiels en briques, arrière fermé en maçonnerie avec petites ouvertures, étais, contreventements, palettes de briques individuelles, sacs de ciment, gravats, deux mâts de levage à treillis, plateforme extérieure triangulée avec garde-corps, échafaudage latéral et échelles. Les palissades et panneaux du projet ont un volume distinct ; leurs textes et graffitis utilisent des découpes de l'image.

Textures locales pour vitrages, rideaux, enseignes et palissades ; enduits recomposés à partir du grain source, avec salissures discrètes, pour éliminer les objets et ombres parasites répétés sur les murs. Aucune projection de la façade entière sur un panneau. Fin socle de trottoir, sans grand sol gris au premier plan.

Limites : dimensions et profondeur estimées depuis une seule vue frontale ; faces arrière et latérales interprétées ; vitrages opaques avec rideaux/intérieurs photographiques, sans appartements complets. Les ouvertures du chantier permettent de voir sa vraie structure, les briques de remplissage utilisent une texture de joints sur leur volume ; briques stockées séparées en géométrie.

Sorties : assets/image_models_20261028/buildings_3d_v2/ilot_residentiel_chantier/. Copie à importer manuellement : assets/godot/ilot_residentiel_chantier_v2.glb. Six rendus du GLB réellement réimporté, dont détail du chantier et volumes neutres ; planche_rendus.jpg. Tests de rayons dans une fenêtre, un mur, une baie ouverte du chantier, un poteau et une dalle ; textures intégrées, pas d'extension obligatoire. Projet Godot externe non modifié ; import Godot non testé. Pas de plafond de 10 Mo.
