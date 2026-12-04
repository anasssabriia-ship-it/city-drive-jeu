# Personnage Maroc #2 — `man_base_mesh` Rasé, Habillé, Riggé & Allégé (`morocco_visage.glb`)

- **Nouveau personnage de base** : `man_base_mesh.glb` (`8,39 Mio`, `37 874` triangles) — remplacé intégralement (visage, yeux bleus 3D, oreilles, crâne rasé lissé, cou, bras et mains anatomiques).
- **Tenue & Rig conservés 100 %** : maillot `#2 MAROC` (col V et bords de manches verts, écusson, flocages `2` et `MAROC 2`), jean denim bleu, baskets blanches, montre métallique au poignet gauche, et squelette **`MoroccoRig` + 5 animations (`GIFReference`, `Idle`, `Jump`, `Run`, `Walk`)**.
- **Livrables finaux** :
  - Modèle 3D riggé & animé (**`2,11 Mio` / `2,22 Mo`**, `-75 %` vs `man_base_mesh.glb`, 0 buffer mort) : [morocco_visage.glb](morocco_visage.glb)
  - Planche 4 vues visage (Face / 3/4 / Profil / Dos) : [comparaison_visage.jpg](comparaison_visage.jpg)
  - Planche 4 vues corps entier & animation (Face / 3/4 / Dos / Walk) : [comparaison_corps_complet.jpg](comparaison_corps_complet.jpg)

## Détail des opérations

1. **Suppression de la barbe & rasage complet des cheveux** :
   - Suppression intégrale des cartes 3D de barbe (`Object_5`, `2 271` tris), des 6 maillages de cheveux 3D (`Object_6..11`, `28 032` tris) et du short noir (`Object_2`).
   - Nettoyage chirurgical de la barbe peinte et de la chevelure directement sur les cartes PBR `2048×2048` (`BaseColor` et `Normal`), avec reconstruction des vrais pores de peau du modèle, lèvres/sourcils/oreilles/yeux bleus protégés à 100 % et transition nuque sans couture.
   - Subdivision douce ciblée du dôme crânien (`bmesh`) pour un crâne rasé parfaitement lisse et rond.
2. **Habillage avec les mêmes vêtements & rigging `MoroccoRig` (5 animations)** :
   - Retargeting anatomique 3 segments (`A-pose → Rest Pose MoroccoRig`) des bras et mains (mains isotropes `1:1`), centrage exact du cou dans le col V vert du maillot Maroc et alignement du poignet gauche dans la montre métallique.
   - Suppression des anciens bras/mains/cou du maillot ainsi que de la peau cachée sous les vêtements (zéro traversée de peau sur les épaules, le torse ou les manches, testé en animation `Walk`).
3. **Allègement fort sans perte visuelle (`8,39 Mio → 2,11 Mio`, `25 634` triangles)** :
   - Maillage optimisé : `17 744` tris pour la tenue complète + montre et `7 890` tris pour la peau visible de `man_base_mesh` (tête, cou, bras, mains).
   - Encodage PBR optimisé sans perte visible : `BaseColor` **2K (`2048²` JPEG)**, `Normal` **1K (`1024²` JPEG)**, `ORM` **512²** (yeux humides `R=0,08`, lèvres `0,38`, peau satinée `0,58`), et nettoyage complet de tous les anciens buffers inutilisés (`gc_glb.py`).
