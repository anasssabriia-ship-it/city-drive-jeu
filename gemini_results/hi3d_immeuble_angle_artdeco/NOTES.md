# Reconstruction Architecturale 3D + Stuc PBR Propre v2 (< 3 Mo) — Immeuble d'Angle Art Déco

- **Source** : `C:\Users\anass\Pictures\Hi3D_Modèle 3D d'Immeuble d'Angle Art Déco Fotoréaliste_allparts_20261203_224019.glb`
  - Poids : **52,74 Mio** (`55 299 908` octets / `55,30 Mo`), `1 963 138` triangles, 2 textures `8192²`
- **Résultat final (v2 enrichi)** : [hi3d_immeuble_angle_artdeco_lite.glb](hi3d_immeuble_angle_artdeco_lite.glb)
  - Poids : **2,48 Mio** (`2 598 452` octets / `2,60 Mo`, soit **-95,3 %**, **21,3× plus léger**, strictement sous 3 Mo)
  - Format : **glTF 2.0 standard** sans Draco (`COLOR_0` quantifié `UNSIGNED_BYTE` sur l'enduit uniquement — compatible Unreal Engine 5.8, Blender, Three.js, visionneuse Windows)
  - Géométrie : **28 222 triangles** (`-98,6 %`), **56 444 sommets**, emprise et origine identiques à la source
  - **Enrichissements architecturaux v2** :
    - **Corniche, chapiteaux & coupole** : chapiteaux classiques sculptés en 3D (abaques + volutes) en sommet de chaque pilastre cannelé, rangée continue de denticules 3D sous la corniche débordante, frise sculptée avec carte normale dédiée (`artdeco_atlas_nrm.jpg`), tambour de coupole percé de lucarnes/persiennes cadrées, panneaux décoratifs en relief sur l'acrotère arrière.
    - **Fenêtres & ferronneries Art Déco** : encadrements moulurés (chambranles, linteaux, appuis à consoles, panneaux d'allège en relief), fenêtres à la française **petits carreaux** (dormants sombres + vantaux blancs + voilages subtils derrière verre PBR brillant), ferronneries fines Art Déco à double lisse, motifs losanges/croisillons et anneaux octogonaux au 4e étage.
    - **Enduit & enseignes** : enduit stuc PBR marocain isotrope + patine `COLOR_0`, coupole en ardoises normal-mappées à arêtes zinc lisses, enseigne vectorielle **`CAFÉ RESTAURANT · LES ARCHERS`**.
- **Planche comparative 5 vues (Avant / Après)** : [planche_avant_apres.jpg](planche_avant_apres.jpg)
- **Algorithme appliqué** : [ALGORITHME.md](../hi3d_immeuble_facade/ALGORITHME.md)
