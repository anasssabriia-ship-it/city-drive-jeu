# KoSakura — pipeline V3 / V2.3

Construction par Codex suivant la méthode V3 « silhouette d’abord » issue des reprises Claude et les façades V2.3. Les règles sont celles de `tools/PIPELINE_V3_SILHOUETTE.md` et `tools/PIPELINE_V2_FIDELITE.md`.

Depuis la racine du jeu :

```bash
bash tools/touche_claude/kosakura/run.sh
```

Blender 5, quatre threads, une instance à la fois ; Python avec NumPy, OpenCV et Pillow. Les polices Lato et Droid Sans Fallback servent aux textes convertis en maillages ; le GLB ne dépend pas des polices installées sur la machine de destination.

La préparation copie la référence intacte, écrit les hypothèses de silhouette, mesure les baies et prépare les textures locales. Les matériaux et la typographie sont appliqués après le contrôle des volumes gris. La validation réimporte le GLB ; les rendus proviennent de cette réimportation. L’assemblage vérifie l’empreinte du modèle et la date des vues pour éviter de livrer des images d’une version antérieure.

Les résultats se trouvent dans `assets/models_touche_claude/kosakura/`. Aucun placement automatique dans `~/mygame` ou remplacement d’un modèle existant.
