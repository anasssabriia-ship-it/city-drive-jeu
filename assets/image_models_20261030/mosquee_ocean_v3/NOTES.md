# Mosquée au bord de l'océan — reconstruction V3, 30 octobre 2026

Référence fournie : `Mosquée majestueuse au bord de l’océan.png`, 1448 × 1086.
Cette interprétation suit la composition de cette image, différente de la
mosquée hybride placée actuellement dans le jeu. Nouvelle livraison séparée :
`assets/godot/mosquee_ocean_v3.glb`.

## Démarche et lecture de silhouette

`silhouette.json` a été écrit avant le premier lancement de Blender. Repère
frontal : centre X = 724 px, terrasse = 781,5 px ; hauteur du minaret fixée à
210 m pour rester cohérente avec l'échelle du modèle existant. Le rapport
0,27397 m/px sert à conserver les proportions de l'image, **pas à prétendre
à un relevé architectural réel**. Cette référence est une composition stylisée.

Premier rendu `gris_reference.png` contrôlé avant construction des façades :
hauteur/largeur du minaret, étagement de la salle et des deux toits, galerie
basse et soubassement sur piles reconnaissables. `comparaison.jpg` met côte
à côte **Référence | Gris, volumes seuls | Final**, même caméra orthographique
et même éclairage pour les deux rendus. Recadrage identique à 900 px de haut
pour conserver toute l'architecture et retirer le grand premier plan maritime.

## État de chaque point de silhouette.json

| Point | État | Réalisation / estimation |
| --- | --- | --- |
| Salle | Fait, profondeur estimée | Largeur 283,3 m et hauteur 39,6 m selon la projection ; profondeur 108 m interprétée. |
| Étage en retrait | Fait, profondeur estimée | Corps supérieur en retrait, petites baies réellement creusées ; motifs individuels de la photo. |
| Toit bas | Fait, profondeur estimée | Croupes tronquées, profondeur et débord, nervures de tuiles, arêtiers, fascia et corbeaux. |
| Toit haut | Fait, profondeur estimée | Couverture centrale surélevée selon les limites relevées dans l'image. |
| Minaret | Fait, côtés estimés | Fût carré, panneaux en retrait de 0,70 m, fenêtres à fonds reculés de 1,10 m, moulures et couronnement pointu. Motif frontal répété sur les côtés. |
| Lanternon, coupole et jamour | Fait, profondeur estimée | Quatre grilles en véritables barreaux croisés, coupole côtelée, nervures et boules dorées. |
| Six grands portails | Fait | Chaque centre et largeur relevés ; niches de 2,70 m, portes à 1,40 m supplémentaire, tableaux et encadrements géométriques. Fonds opaques. |
| Galerie avant | Fait, profondeur estimée | Neuf arches relevées individuellement, trois par groupe, deux pavillons à panneaux décorés, colonnes/capitaux et plafonds. |
| Socle sur piles | Fait, côtés estimés | 76 travées sur chaque grand côté, 32 sur les petits côtés, percements et pilastres. Parties basses assombries. Socle descendant à −24,25 m. |
| Corniches et débords | Fait, épaisseurs estimées | Corniche de salle, moulures du minaret, toits débordants et rives de terrasse. |
| Faces cachées | Estimé | Murs latéraux/arrière, grandes baies en retrait et enveloppe de toiture complétés. |
| Océan | Rendu seulement | Plan d'eau procédural dans l'aperçu en perspective, exclu du GLB. |

Corrections faites après inspection : galerie centrale ramenée de quatre à
trois arcs, positions des neuf ouvertures relevées individuellement ; retraits
des deux pavillons ajustés ; moulures de médaillons non conformes retirées ;
teinte des tuiles assombrie pour conserver le vert de la référence en lumière.

## Textures et relief

Textures locales extraites de cette image : façade, bandes du minaret,
lanternon, pierre et toiture. Atlas avec coordonnées propres à chaque face ;
les grandes niches, leurs tableaux, les portes, colonnes, corniches et grilles
sont bien géométriques. Les côtés cachés reprennent les motifs visibles.
Les textures et normales portent la **sculpture fine, le zellige et les
petits dessins** : tous les entrelacs ne sont pas sculptés en volume.
Les normales dérivées de la luminance restent une approximation du relief.

La photo n'a que 109 px de large sur le fût et environ 26 px sur chaque porte :
les gros plans ne peuvent pas retrouver des détails absents de la source.
Pas de salles intérieures complètes. Les fonds de portes restent opaques.

## Contrôles sur le GLB exporté puis réimporté

- **7 099 776 octets**, **102 436 triangles**, 43 maillages regroupés par
  partie/matériau, 10 images intégrées ; aucune extension obligatoire.
- Sommets réels finis ; aucun triangle dégénéré détecté dans le contrôle.
- 50 lancers de rayons de contrôle : six portes et fonds de niche, neuf
  traversées de galerie, cinq couples passage/pile au soubassement, deux
  fenêtres du minaret et 17 sondes de grille de lanternon.
- Retraits de portes mesurés à 1,40 m au-delà de la niche ; neuf rayons de
  galerie libres ; cinq passages sous le socle ouverts vers l'arrière ;
  six sondes de grille passent dans un trou et onze rencontrent un barreau.
  Les travées d'extrémité, reprises par les murs perpendiculaires du socle,
  ne sont pas comptées comme des traversées libres.
- Contrôles géométriques échantillonnés, pas une preuve d'absence de tout
  défaut ni un score numérique de fidélité. Rapport : `validation.json`.
- Relecture visuelle réelle de la silhouette, face, trois quarts et détails
  effectuée pendant la construction. Aucun rendu de référence généré par IA
  n'est présenté comme une capture de ce GLB.

## Origine, emprise et intégration

Origine sur l'axe du minaret à hauteur de terrasse ; X horizontal, Z vertical
dans Blender, Y vertical dans glTF/Godot. Terrasse à Y=0 dans le GLB, piles
sous le sol. Dimensions totales environ **377,33 × 157,62 m au sol**, hauteur
de −24,25 à 210 m.

Bounds Blender de la version placée : X [−111,33 ; 150,83], Y [−48,02 ; 171,03],
Z [−7,95 ; 209,5]. Nouvelle version : X [−188,80 ; 188,53], Y [−38,31 ; 119,31],
Z [−24,25 ; 210]. Cet écart important est voulu pour suivre la référence.
**Ce n'est pas un remplacement direct à emprise identique.** Placement,
terrain et zone de remplacement doivent être revus avant une intégration.

Le modèle de Claude, les fichiers de carte, la mer du jeu et le projet
Godot externe ont été conservés. Les empreintes des fichiers existants sont
contrôlées dans `protected_existing.json`. Pas de validation d'une session de
jeu complète ni de promesse de gain FPS.

## Fichiers utiles

- `reference.png`, `releves.png`, `silhouette.json` : source et relevés.
- `silhouette.blend`, `final.blend`, `mosquee_ocean_v3.glb` : travail 3D.
- `comparaison.jpg`, `planche_rendus.jpg`, `apercu_ocean.jpg` et cinq vues
  d'architecture en PNG transparent/JPEG : rendus réels du modèle.
- `manifest.json`, `validation.json`, `*_stats.json`, journaux : livraison.
- Scripts reproductibles : `tools/mosquee_ocean_v3/`, voir son README.
