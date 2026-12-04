# Algorithme de Transformation : Modèle Hi3D Brut → Modèle Architectural PBR (< 3 Mo)

Ce document formalise l'algorithme complet utilisé pour passer d'un modèle généré par IA (**Hi3D**, `48,73 Mio`, `1 957 088` triangles, textures 8K bruitées) à une façade architecturale 3D propre, nette et prête pour le temps réel (**glTF 2.0 standard sans Draco**, `2,38 Mio`, `21 212` triangles).

---

## 1. Résumé des entrées / sorties

| Métrique | Entrée (`Hi3D` brut) | Sortie (`hi3d_immeuble_facade_lite.glb`) | Variation |
| :--- | ---: | ---: | ---: |
| **Poids disque** | `48,73 Mio` (`51,10 Mo`) | **`2,38 Mio`** (`2,50 Mo`) | **-95,1 %** (`20,4×` plus léger) |
| **Triangles** | `1 957 088` | **`21 212`** | **-98,9 %** |
| **Sommets** | ~`980 000` | **`20 812`** | **-97,9 %** |
| **Format** | glTF 2.0 (maillage unique 8K) | **glTF 2.0 standard (sans Draco)** | Compatibilité universelle (UE 5.8, Blender, Three.js) |
| **Textures** | 2 × `8192²` (`6,16 Mio`, sans normal map) | **6 textures PBR optimisées (~`680 Kio` total)** | Haute densité de texels + grain physique PBR |
| **Emprise (BBox)** | `X ∈ [-0.5001, 0.5001]`, `Y ∈ [-0.1557, 0.1554]`, `Z ∈ [-0.2091, 0.2102]` | **Identique au millimètre** | Remplacement drop-in |

---

## 2. Vue d'ensemble du pipeline

```mermaid
flowchart LR
    A["Modèle Hi3D brut\n48,73 Mio · 1,96 M tris"] --> P1["Phase 1\nAudit & Extraction\northographique"]
    P1 --> P2["Phase 2\nSynthèse textures PBR\n~680 Kio total"]
    P1 --> P3["Phase 3\nReconstruction 3D\nmodulaire (bmesh)"]
    P2 --> P3
    P3 --> P4["Phase 4\nPatine architecturale\nCOLOR_0"]
    P4 --> P5["Phase 5\nExport glTF 2.0\n(< 3 Mo, sans Draco)"]
    P5 --> P6["Phase 6\nContrôle visuel\n5 vues Cycles GPU"]
    P6 --> B["Modèle final PBR\n2,38 Mio · 21 212 tris"]
```

---

## 3. Algorithme détaillé (6 phases)

### Phase 1 — Audit géométrique & extraction orthographique de référence

**Objectif** : Mesurer fidèlement l'enveloppe, les proportions des baies/balcons et les teintes exactes du modèle original, sans jamais dépendre de son maillage sur-densifié.

1. **Inspection du GLB source** :
   - Extraire le nombre de triangles, sommets, matériaux, résolutions de textures et poids par bloc (géométrie vs images).
   - Enregistrer la boîte englobante monde exacte : `X ∈ [x_min, x_max]`, `Y ∈ [y_min, y_max]`, `Z ∈ [z_min, z_max]`.
2. **Rendus orthographiques « Albedo pur » (sans ombres ni reflets)** :
   - Remplacer temporairement les shaders par `Emission(BaseColor)` dans Blender.
   - Rendre 5 projections orthographiques exactement cadrées sur la BBox : **Face (`-Y`)**, **Arrière (`+Y`)**, **Pignon Gauche (`-X`)**, **Pignon Droit (`+X`)**, **Toiture (`+Z`)**.
3. **Prise de cotes normalisées & échantillonnage des teintes** :
   - Superposer une grille graduée `(u, v) ∈ [0, 1]²` sur chaque vue orthographique.
   - Relever les limites de chaque immeuble (`B1` à `B7`), les niveaux de planchers, les travées de fenêtres/loggias/balcons et les enseignes RDC.
   - Prélever la **couleur RGB médiane** de chaque façade sur des zones propres de mur (évitant fenêtres, ombres portées et enseignes) pour obtenir la palette exacte (`crème chaud B1/B5/B7`, `blanc cassé B2/B3`, `blanc net B4`, `damier sable B5`, `gris ardoise B6`, `ocre loggias B7`, `gris foncé arrière B3`).

---

### Phase 2 — Synthèse de textures PBR légères (~680 Kio au total)

**Objectif** : Remplacer des photos 8K lourdes ou des projections inpaintées floues par un jeu de textures PBR haute définition, raccordables sans couture, qui tient dans moins de `700 Kio`.

1. **Enduit taloché marocain raccordable (génération fréquentielle FFT périodique)** :
   - Synthétiser un champ de hauteur périodique multi-octaves (truelle / taloche large + micro-grains de sable + fines variations minérales) en domaine fréquentiel FFT afin que la tuile soit **100 % raccordable** en `U` et `V`.
   - En dériver 3 cartes PBR cohérentes :
     - **`plaster_stucco_albedo.jpg`** (`1024×1024`, JPEG Q86, `~150 Kio`) : albedo neutre centré sur un blanc chaud pur pour être teinté sans dérive colorimétrique par la couleur de chaque immeuble.
     - **`plaster_stucco_normal.jpg`** (`768×768`, JPEG **4:4:4** Q82, `~249 Kio`) : dérivées Sobel du champ de hauteur, encodées sans sous-échantillonnage chroma (`4:4:4`) pour éviter les blocs sur les micro-reliefs.
     - **`plaster_stucco_orm.jpg`** (`512×512`, JPEG Q82, `~41 Kio`) : canal `R` = AO douce, canal `G` = Roughness réaliste (`0,76 – 0,92`), canal `B` = Metallic (`0`).
2. **Béton / terrasse de toiture (`roof_concrete.jpg`, `512×512`, `~31 Kio`)** :
   - Extrait et rendu raccordable depuis la vue `ortho_dessus` pour conserver la patine minérale des terrasses.
3. **Atlas d'enseignes & commerces (`signage_atlas.jpg`, `2048×1024`, `~207 Kio`)** :
   - **Typographie vectorielle nette** redessinée pour chaque enseigne (`PHARMACIE`, `PARAPHARMACIE`, `XAX`, `ASSURANCES`, `BUREAU DE CHANGE`).
   - **Éléments techniques procéduraux** : rideaux métalliques ondulés, grilles de climatiseurs, bandeaux.
   - **Vitrines intérieures** extraites de la vue face originale puis nettoyées/contrastées.
4. **Fond d'intérieur de fenêtre (`window_interior.jpg`, `512×512`, `~6 Kio`)** :
   - Dégradé d'intérieur sombre subtil placé derrière le vitrage PBR pour donner de la profondeur sans géométrie superflue.

---

### Phase 3 — Reconstruction 3D modulaire optimisée (`bmesh`)

**Objectif** : Recréer chaque élément architectural avec des arêtes franches, des courbes lisses et une topologie propre, tout en divisant le nombre de triangles par **~92×**.

1. **Bibliothèque de matériaux PBR partagés** :
   - Un matériau par teinte murale partageant le même trio de textures `plaster_stucco_*` via un nœud `Multiply` (`stucco_albedo × teinte_immeuble × COLOR_0`).
   - Matériaux dédiés : verre clair PBR (`Roughness 0,048`, `Coat 0,90`), verre turquoise teinté des balcons (`Roughness 0,06`, `Coat 0,95`), aluminium brossé (`Metallic 0,88`, `Roughness 0,24`), menuiseries sombres, enseignes, toiture.
   - **UVs en coordonnées monde (box-mapping métrique)** : garantit une taille de grain d'enduit strictement identique sur toutes les façades, retours de loggias et pignons, sans couture ni étirement.
2. **Murs percés optimisés (`add_wall_with_openings`)** :
   - Découper chaque façade selon une grille irrégulière formée par les coordonnées `X` et `Z` des ouvertures.
   - Supprimer les cellules correspondant aux baies, puis appliquer une **fusion gloutonne 2D** des cellules pleines adjacentes en grands rectangles maximaux (minimum de triangles, 0 T-junction critique).
   - Supprimer systématiquement les faces cachées (`skip_faces` : dessous enterrés, faces collées entre deux immeubles mitoyens).
3. **Primitives architecturales paramétriques** :
   - **`add_window_3d`** : embrasure creusée + cadre extérieur + meneaux + appui saillant + vitrage PBR + fond d'intérieur + (optionnel) volets à lames 3D ou grille métallique fine.
   - **`add_curved_balcony_turquoise`** (Immeuble 4) : dalle courbe lisse à **18 segments**, garde-corps en verre turquoise brillant courbé, main courante en aluminium brossé, porte-fenêtre coulissante vitrée en retrait.
   - **`add_curved_balcony_artdeco`** (Immeuble 1) : dalle courbe Art Déco à **14 segments**, muret/garde-corps propre et retours nets.
   - **`add_loggia_bay`** (Immeubles 3, 5, 6, 7) : volume creusé réel avec parois latérales, plafond, garde-corps 3D et baie vitrée au fond.
   - **`add_shop_bay`** : vitrines commerciales RDC, enseignes en relief, croix de pharmacie verte 3D, rideaux métalliques et unités extérieures de climatisation.
4. **Pignons gauche/droit & toitures** :
   - Modéliser de **vrais joints d'étages 3D horizontaux et verticaux** en creux/relief (remplaçant avantageusement les ombres peintes et floues du scan IA), couvertines d'acrotères, édicules techniques et claustras/fenêtres hautes.

---

### Phase 4 — Patine architecturale par couleurs aux sommets (`COLOR_0`)

**Objectif** : Donner le réalisme et l'ancrage au sol de l'original **sans** créer d'atlas photo géant ni introduire de taches d'inpainting.

Pour chaque sommet `v` du maillage final :
- **Si `v` appartient à un mur d'enduit** :
  1. Calculer la hauteur locale depuis le trottoir `h_base` → appliquer une **poussière de pied de mur** douce (`facteur 0,87 → 1,00` sur les premiers décimètres, légère teinte sable chaude).
  2. Calculer la distance sous l'acrotère/couvertine `h_top` → appliquer une **patine de ruissellement douce** (`facteur 0,90 → 1,00`).
  3. Appliquer un subtil assombrissement d'occlusion sous les bandeaux d'étage et dalles de balcons.
- **Si `v` appartient aux vitres, cadres, métaux ou enseignes** :
  - Fixer `COLOR_0 = (1, 1, 1, 1)` pour préserver une netteté et des blancs parfaits.

*Coût mémoire* : quasiment nul comparé à des textures uniques par façade, tout en restant 100 % net à n'importe quelle distance de caméra.

---

### Phase 5 — Assemblage, optimisation & export glTF 2.0 standard (< 3 Mo)

1. Fusionner les modules en un objet unique (`geometry_0`) proprement triangulé et normalisé sur l'origine et la BBox exactes du modèle Hi3D source.
2. Vérifier l'intégrité topologique (normales orientées vers l'extérieur, pas de faces dégénérées, matériaux assignés).
3. Exporter en **glTF 2.0 binaire (`.glb`) sans Draco** :
   - Inclure `POSITION`, `NORMAL`, `TEXCOORD_0`, `COLOR_0`.
   - **Exclure les `TANGENT` pré-calculées** (économie directe de `16 octets/sommet`, soit `~330 Kio` économisés ; UE5, Blender et Three.js les recalculent automatiquement via MikkTSpace).
   - Embarquer les 6 images JPEG optimisées (`~680 Kio`).
4. **Contrôle automatique du budget** : vérifier `taille_glb < 3 000 000 octets` (`2 499 228` octets atteints, soit `2,38 Mio` / `2,50 Mo`).

---

### Phase 6 — Contrôle visuel comparatif (Avant / Après)

1. Rendre le modèle source et le modèle reconstruit sous **5 caméras identiques** dans Cycles GPU (`Face`, `3/4 Droite`, `3/4 Gauche`, `Arrière`, `Gros plan balcons/fenêtres`) avec éclairage studio calibré.
2. Générer automatiquement les planches de comparaison :
   - [planche_avant_apres.jpg](planche_avant_apres.jpg) (5 vues Avant / Après côte à côte)
   - [comparaison_lissage_gros_plan.jpg](comparaison_lissage_gros_plan.jpg) (zoom 3 colonnes : Original / Reconstruit uni / Reconstruit + Stuc PBR)
3. Vérifier l'absence de faces inversées, de murs traversants, de dérives de teinte ou de flou de texture.

---

## 4. Pseudo-code de synthèse

```python
def hi3d_to_lite_architectural_glb(src_glb, dst_glb, max_bytes=3_000_000):
    # PHASE 1 — Mesure & références orthographiques
    bbox = inspect_glb_bbox(src_glb)
    orthos = render_unlit_orthos(src_glb, bbox, views=["front", "back", "left", "right", "top"])
    layout = measure_buildings_openings_and_balconies(orthos)   # grilles normalisées (u, v)
    palette = sample_median_wall_colors(orthos, layout)          # RGB médian par immeuble

    # PHASE 2 — Textures PBR légères (~680 Kio total)
    stucco_alb, stucco_nrm, stucco_orm = generate_seamless_fft_stucco_pbr(
        albedo_res=1024, normal_res=768, orm_res=512, normal_subsampling="4:4:4"
    )
    roof_tex = make_seamless_roof_texture(orthos["top"], res=512)
    signage_atlas = build_crisp_signage_and_shop_atlas(orthos["front"], res=(2048, 1024))
    win_interior = generate_window_interior_tex(res=512)

    # PHASE 3 — Reconstruction 3D modulaire (bmesh)
    bm = new_bmesh()
    mats = build_shared_pbr_materials(palette, stucco_alb, stucco_nrm, stucco_orm,
                                      roof_tex, signage_atlas, win_interior)

    for bldg in layout.buildings:
        add_wall_with_openings(bm, bldg.front_wall, bldg.front_openings, mats[bldg.wall_mat])
        add_wall_with_openings(bm, bldg.back_wall,  bldg.back_openings,  mats[bldg.wall_mat])
        for win in bldg.windows:
            add_window_3d(bm, win, mats)                 # cadre + meneaux + volets + verre PBR
        for balc in bldg.balconies:
            add_balcony_3d(bm, balc, mats)               # 18 segs turquoise / 14 segs Art Déco / loggias
        for shop in bldg.shops:
            add_shop_bay(bm, shop, mats)                 # enseignes + vitrines + rideaux + clims

    add_gables_with_3d_slab_joints(bm, layout.gables, mats)
    add_roofs_parapets_and_rooftop_units(bm, layout.roofs, mats)
    apply_world_space_box_uvs(bm, mats)                  # densité de grain uniforme

    # PHASE 4 — Patine architecturale en couleurs aux sommets (COLOR_0)
    bake_vertex_color_weathering(bm, base_dust=(0.87, 1.00), parapet_patina=(0.90, 1.00))

    # PHASE 5 — Export glTF 2.0 standard sans Draco (< 3 Mo)
    mesh_obj = finalize_single_mesh(bm, name="geometry_0", target_bbox=bbox)
    export_glb(mesh_obj, dst_glb, draco=False, export_tangents=False, export_vertex_colors=True)
    assert file_size(dst_glb) < max_bytes

    # PHASE 6 — Validation visuelle 5 vues Avant / Après
    render_5view_comparison(src_glb, dst_glb)
    return dst_glb
```

---

## 5. Approches testées et écartées (retours d'expérience)

| Approche écartée | Résultat obtenu | Raison de l'abandon |
| :--- | :--- | :--- |
| **Décimation QEM directe + baking GPU** (`v1`–`v5`) | `2,83 Mio` / `46k` tris | Le maillage Hi3D brut a des garde-corps « fondus », des fenêtres molles et des arêtes tordues que le lissage normal (`Taubin` / `WEIGHTED_NORMAL`) ne peut pas rendre vraiment géométriques. |
| **Re-dépliage `Smart UV Project`** (`v2`) | `97 062` sommets (`UINT32`) | Fragmente le maillage en milliers de micro-îlots, gaspille ~85 % de l'espace UV et gonfle inutilement le poids des buffers glTF. |
| **Atlas photo mural inpainté (`Telea`)** (`recon v3`) | `2,59 Mio` / `~58 px/m` | L'inpainting crée des traînées gris/marron floues près des acrotères et pignons, efface des motifs nets (damier B5) et reste trop basse définition en gros plan. |

---

## 6. Quand réutiliser cet algorithme ?

- **Idéal** pour les modèles IA (Hi3D, Meshy, Tripo, Rodin) représentant de l'**architecture urbaine** (façades, immeubles, commerces, ponts, mobilier rigide) destinés au temps réel (`Unreal Engine`, `Unity`, `Three.js`, `WebGL`) avec contrainte stricte de poids (`< 3 Mo`) et exigence de netteté en gros plan.
- **Complémentaire** à la décimation directe + baking normal, qui reste préférable uniquement pour les formes **organiques** (personnages, rochers, végétation, statues sculptées).
