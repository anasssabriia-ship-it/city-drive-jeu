# Halle à neuf dents de toiture

Nouvelle reconstruction selon `tools/PIPELINE_V3_SILHOUETTE.md` et `tools/PIPELINE_V2_FIDELITE.md`, issues de la pipeline retravaillée avec Claude. Construction réalisée par Codex ; aucun ancien modèle n’a été remplacé.

Exécuter depuis la racine du dépôt :

```bash
bash tools/touche_claude/halle_dents_de_scie/run.sh
```

Blender 5 à quatre threads, Python avec NumPy, Pillow et OpenCV. Les étapes sont séquentielles : relevé et hypothèses, volumes gris et rendu, géométrie détaillée et matériaux V2.3, export, réimport et contrôles, rendus fixes, comparaison et notes.

Sortie : `assets/models_touche_claude/halle_dents_de_scie/`. Le GLB final est `halle_dents_de_scie_v3.glb`, accompagné de la scène Blender, des textures embarquées, de sept vues, de détails, du relevé annoté et des contrôles. `NOTES.md` distingue les éléments reconstruits, les dimensions estimées et les ambiguïtés de la référence.

La source utilisateur est copiée intacte en `reference.png`. Les rendus utilisent des noms distincts, notamment `reference_render.png`. `package.py` vérifie que les vues sont plus récentes que le GLB avant de composer la comparaison.
