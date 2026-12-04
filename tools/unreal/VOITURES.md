# Voitures Unreal

La génération des meshes séparés utilise `voiture_squelette.py`. Certains GLB lient les quatre roues au même datablock Blender. Avant correction, chaque export modifiait cette géométrie partagée et réduisait progressivement les roues arrière et côté droit.

## Régénérer les roues

Depuis PowerShell :

```powershell
C:\dev\game\tools\unreal\regenerer_roues_voitures.ps1
py C:\dev\game\tools\unreal\voitures_fiches.py
```

Le premier script réexporte les sept modèles depuis `assets/` et enregistre les centres/rayons propres à chaque roue dans `export_unreal/voitures/*.json`. Le second met à jour les fiches lues par le code C++ dans `C:\dev\Casa\Donnees\voitures`.

Importer ensuite les 28 meshes dans le projet :

```powershell
& 'C:\Program Files\Epic Games\UE_5.8\Engine\Binaries\Win64\UnrealEditor-Cmd.exe' C:\dev\Casa\Casa.uproject -run=pythonscript -script=C:/dev/game/tools/unreal/importer_roues_corrigees.py -unattended -nop4 -nosplash
```

Les anciennes roues ont leur copie de secours dans `C:\dev\Casa-backups\voitures-20261114`. `CasaVoiture` lit quatre meshes et quatre rayons par fiche, pour conserver les proportions et les rayons physiques propres à chaque essieu.
