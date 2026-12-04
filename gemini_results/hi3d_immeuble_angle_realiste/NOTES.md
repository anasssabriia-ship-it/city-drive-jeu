# Reconstruction Architecturale 3D + Stuc PBR Propre v2 (< 3 Mo) — Immeuble d'Angle Réaliste

- **Source** : `C:\Users\anass\Pictures\Hi3D_Modèle 3D d'immeuble d'angle réaliste_allparts_20261203_223844.glb`
  - Poids : **50,54 Mio** (`52 990 536` octets / `52,99 Mo`), `1 954 844` triangles, 2 textures `8192²`
- **Résultat final (v2 enrichi + balustres tournés galbés 3D)** : [hi3d_immeuble_angle_realiste_lite.glb](hi3d_immeuble_angle_realiste_lite.glb)
  - Poids : **2,84 Mio** (`2 973 108` octets / `2,97 Mo`, soit **-94,4 %**, **17,8× plus léger**, strictement sous 3 Mo)
  - Format : **glTF 2.0 standard** sans Draco (`COLOR_0` quantifié `UNSIGNED_BYTE` sur l'enduit uniquement — compatible Unreal Engine 5.8, Blender, Three.js, visionneuse Windows)
  - Géométrie : **39 826 triangles** (`-98,0 %`), **64 560 sommets**, emprise et origine identiques à la source
  - **Enrichissements architecturaux v2** :
    - **Balustres tournés galbés en 3D (façades & tourelles)** : chaque balustrade en pierre est composée de vrais balustres tournés lissés à profil en vase (base pincée, panse galbée, col fin), main courante moulurée à deux niveaux et fond sombre ajouré.
    - **Baies d'angle chanfreinées (45°)** : doubles portes-fenêtres verticales à petits carreaux encadrées de colonnes/pilastres cannelés, entablements moulurés par étage, balustrades sculptées en pierre + fenêtre verticale bleutée sur le pan de liaison droit.
    - **3 tourelles d'angle courbes** : 3 fenêtres courbes à petits carreaux par niveau, balcons courbes alternés pierre sculptée & fer forgé, médaillons octogonaux en terre cuite normal-mappés sous corniche + chapiteaux zinc moulurés.
    - **Pavillon central & toiture** : pilastres cannelés géminés, **arcs 3D plein cintre à clés de voûte** (grand arc d'attique + deux niches latérales), denticules sous corniches, **2 claustras terre cuite marocains normal-mappés** en acrotère droit, lucarne mansardée cintrée en zinc, penthouse mansardé incliné avec pinacles sommitaux et garde-corps fer forgé à croisillons X entre piles pierre.
    - **Aile arrière moderniste** : loggias rubans horizontales anthracite, angles arrière courbes à meneaux bois, façade arrière symétrique, toitures carrelées et rideaux métalliques ondulés normal-mappés.
- **Planche comparative 5 vues (Avant / Après)** : [planche_avant_apres.jpg](planche_avant_apres.jpg)
- **Algorithme appliqué** : [ALGORITHME.md](../hi3d_immeuble_facade/ALGORITHME.md)
