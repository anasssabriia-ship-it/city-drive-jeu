# Pipeline des quatre images LE PERSHING — méthode réutilisable

## Important : ce qui s'est réellement passé

Les quatre images précédemment affichées ont été créées par **génération d'images IA**, en utilisant la référence visuelle et les indications de l'échange. **Elles ne sont PAS des rendus Blender et ne proviennent PAS d'un GLB calculé en 3D.** Je ne dispose pas du prompt exact interne utilisé par le service pour ces quatre générations. Les prompts ci-joints sont une **reconstitution détaillée et utilisable** de la méthode, et non un historique exact des arguments internes.

Les vues ne sont pas des projections d'une géométrie commune : selon l'angle, une IA peut modifier les détails et inventer des éléments cachés. Le script proposé génère de **nouvelles images similaires**, pas un résultat pixel à pixel identique.

## Étapes

1. **Image de référence** : `reference_pershing.png`, qui montre la façade de LE PERSHING et LA CROISETTE, le panneau Toyota et les enseignes.
2. **Description du design invariant** : consignes architecturales dans `prompts.json`, section `common`.
3. **Définition de quatre caméras visuelles** : face, 3/4 gauche, 3/4 droite, vue aérienne, dans `prompts.json` / `views`.
4. **Génération guidée par référence** : un modèle de génération d'images reçoit la référence et le prompt propre à chaque vue. Dans le script réutilisable, `images.edit` est employé ; cela ressemble au fonctionnement utilisé dans la conversation, sans être une reproduction exacte de son moteur interne.
5. **Cohérence entre images** : dans le script, les trois vues suivantes peuvent recevoir comme second repère une vue de face acceptée. Il faut toujours inspecter visuellement les vues, car la cohérence 3D n'est pas garantie.
6. **Contrôle manuel** : on vérifie les enseignes et la silhouette, on ajuste `prompts.json`, on relance une vue défaillante.
7. **Livrables** : images PNG uniquement. Pas de géométrie Blender et pas de `.glb` généré par ce pipeline.

## Lancer le script (Windows / Mac / Linux)

Nécessite Python, `openai`, un accès API et une clé API facturable indépendamment de ChatGPT.

```bash
pip install --upgrade openai
python generer_4_vues.py --dry-run
```

Définir `OPENAI_API_KEY` dans les variables d'environnement sans la mettre dans le code. Puis :

```bash
python generer_4_vues.py --out nouvelles_vues
```

Recréer seulement l'angle droit :

```bash
python generer_4_vues.py --view 03_vue_3_4_droite --out nouvelles_vues
```

Le modèle est paramétrable (`--model ...`), avec `gpt-image-2.5-sunburst` par défaut au moment de la rédaction. Les paramètres et la disponibilité des modèles peuvent évoluer.

## Contenu du dossier

- `reference_pershing.png` : référence visuelle fournie dans la conversation.
- `prompts.json` : prompt commun + quatre angles.
- `generer_4_vues.py` : script Python permettant de relancer de nouvelles générations (non exécuté avec l'API ici).
- `exemples/` : copies des quatre images générées précédemment dans la conversation pour comparaison.

## Différence avec un pipeline 3D réel

Pour de **vraies vues cohérentes d'un même modèle**, il faudrait importer le GLB dans Blender, nettoyer ou reconstruire sa géométrie, disposer des matériaux et rendre quatre caméras avec Blender/Cycles. Ce serait un **autre pipeline** avec des sorties fondées sur une même scène 3D.

## Documentation API

- https://developers.openai.com/api/reference/python/resources/images/methods/edit
- https://developers.openai.com/api/docs/guides/tools-image-generation
