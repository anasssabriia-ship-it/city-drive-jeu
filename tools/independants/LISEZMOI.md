# Bâtiments indépendants : placer / supprimer / déplacer dans l'éditeur Unreal

(2026-11-30) Quartier test : **Bourgogne** (tuile `tile_-1_-1`) + **Zerktouni nord** (tuile `tile_-1_-2`).
Dans ce quartier, chaque bâtiment est un objet à part : on peut le sélectionner, le supprimer, le déplacer, le tourner,
et glisser de nouveaux immeubles depuis le catalogue. Nos scripts d'import respectent ensuite ces modifications.

## 1. Ouvrir l'éditeur

Fermer le jeu (Casa.exe) s'il est ouvert, puis double-cliquer `C:\dev\Casa\Casa.uproject` (ou lancer Unreal Editor 5.8
et ouvrir le projet Casa). Le niveau de la ville est `/Game/Maps/Casa`.

World Partition : la ville est découpée en cases ; pour voir Bourgogne, ouvrir **Fenêtre > World Partition** et
sélectionner / charger la zone (clic droit > *Charger la région sélectionnée*), ou se déplacer dans la vue.

## 2. Sélectionner un bâtiment

- Clic sur un bâtiment dans la vue : il est sélectionné **seul** (un bâtiment entier : murs, toit, étages, devantures).
- Dans l'**Outliner** (liste à droite) : dossier `Batiments/tile_-1_-1` (Bourgogne) et `Batiments/tile_-1_-2`
  (Zerktouni nord). Chaque bâtiment s'appelle `BAT_tile_-1_-1_0123` (numéro stable).
- Les immeubles que nous avons posés avant (catalogue Zerktouni / Bourgonne, quartier populaire...) sont dans
  `Casa/Reperes`, un objet par immeuble : ils se modifient de la même façon.

## 3. Supprimer, déplacer, tourner, agrandir

- **Supprimer** : sélectionner puis touche `Suppr`.
- **Déplacer** : touche `W` puis tirer les flèches (ou taper les valeurs dans le panneau *Détails > Transform*).
- **Tourner** : touche `E`. **Mettre à l'échelle** : touche `R`.
- Annuler : `Ctrl+Z`.

Ne pas toucher aux **tuiles** (`Casa/Tuiles`, le sol et les routes) ni aux dossiers `Casa/Instances`.

## 4. Ajouter un immeuble du catalogue

Dans le **Content Browser** (en bas) : dossier `Content/Casa/Catalogue`. Les noms suivent les listes illustrées :
- `Z01_angle_cafe` ... `Z15_...`, `B01_...` ... `B34_...` : les 49 immeubles Zerktouni / Bourgonne
  (liste : https://claude.ai/artifact/8ZVB85F34FsV34Jrn1ohuz) ;
- `P01_v7_6e85` ... `P23_base_blanc` : les 23 immeubles du quartier populaire
  (liste : https://claude.ai/artifact/8y5a7QzUkzpqc9ML8hhkhD).

Glisser l'immeuble dans la vue, puis le placer avec `W` / `E`. On peut aussi dupliquer un bâtiment existant
(`Ctrl+D` ou `Alt` + glisser) : la copie compte comme un ajout à la main.

## 5. Enregistrer, fermer, puis lancer la relecture

1. `Ctrl+Maj+S` (*Tout enregistrer*), puis **fermer l'éditeur**.
2. Dans PowerShell, copier-coller cette commande (une seule ligne) :

```
& "C:\Program Files\Epic Games\UE_5.8\Engine\Binaries\Win64\UnrealEditor.exe" C:\dev\Casa\Casa.uproject -ExecCmds="py C:/dev/game/tools/independants/relire_editeur.py" -unattended -nosplash
```

L'éditeur s'ouvre, lit le niveau (quelques minutes), écrit le résultat et se ferme tout seul.
Résumé lisible : `C:\dev\game\tools\independants\journaux\relire_editeur.txt` (supprimés, déplacés, ajoutés).

## 6. Ce qui se passe ensuite

La relecture écrit `C:\dev\game\assets\independants\editions.json` :
- **supprimés** : ils ne sont plus jamais reposés par nos imports ;
- **déplacés / tournés / mis à l'échelle** : nos imports les reposent à la nouvelle place ;
- **ajoutés à la main** (immeubles du catalogue, copies) : nos imports n'y touchent jamais.

Les imports (`tools/mur_foret/import_unreal.py`, `tools/independants/poser_batiments.py`, `reposer_reperes.py`...)
ne suppriment que les objets qu'ils ont posés eux-mêmes (étiquette `casa`) et respectent `editions.json`.
Les retraits par zone (`tools/zone24/retirer.py`) ne remettent pas les bâtiments indépendants dans les tuiles.
Pour que le jeu (Casa.exe) montre les changements : reconstruire (`tools\unreal\construire_windows.ps1`, ~8 min).

Important : lancer la relecture **après chaque séance** de modifications et **avant** de demander un nouvel import à
Claude. Sans relecture, un import qui repose un modèle remettrait un immeuble de repère déplacé à sa place d'origine.

## Pour les outils (Claude)

- `decouper.py` : découpe (une fois ; ids stables) -> `assets/independants/` (glb par tuile, `batiments.json`,
  `masques/`, `materiaux_blocs.glb`) ; tuiles / blocs allégés (sauvegardes `.avant_independants`).
- `importer_assets.py` (commandlet) : StaticMesh par bâtiment `/Game/Casa/Batiments/<tuile>/`, matériaux des blocs
  `/Game/Casa/Batiments/_Materiaux`, catalogue `/Game/Casa/Catalogue`.
- `poser_batiments.py` (éditeur) : un acteur par bâtiment (+ état de référence la 1re fois : `hors_gestion.json`, `poses.json`).
- `relire_editeur.py` (éditeur) : relecture -> `editions.json`. `regles.py` : la règle partagée (aussi dans `import_ville.reposer`).
- Par script dans l'éditeur, appeler `acteur.modify()` avant de changer tags / place d'un acteur existant (sinon World
  Partition ne l'enregistre pas). Garde-fou : `relire_editeur.py` refuse d'écrire plus de 200 suppressions nouvelles
  d'un coup (`CASA_INDEP_FORCER=1` pour accepter).
- `masques.py` : branché dans `tools/zone24/retirer.py`. `run.ps1` : chaîne complète ; `test/run_test.ps1` : test de bout en bout.
