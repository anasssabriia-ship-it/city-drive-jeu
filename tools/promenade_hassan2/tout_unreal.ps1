# Partie Unreal du complexe balnéaire (tools/complexe_balneaire_2) et de la promenade Hassan II (tools/promenade_hassan2),
# 2026-11-21 — à lancer éditeur Unreal FERMÉ :
#   powershell -File tools/promenade_hassan2/tout_unreal.ps1
$ErrorActionPreference = 'Stop'
if (Get-Process | Where-Object { $_.ProcessName -match '^UnrealEditor' }) { throw 'Unreal est ouvert : le fermer avant.' }
$UE = 'C:\Program Files\Epic Games\UE_5.8\Engine\Binaries\Win64'; $P = 'C:\dev\Casa\Casa.uproject'; $J = 'C:\dev\game\tools\promenade_hassan2\journal'
New-Item -ItemType Directory -Force $J | Out-Null
function Cmdlet($script, $nom) {
    & "$UE\UnrealEditor-Cmd.exe" $P -run=pythonscript "-script=$script" -unattended -nosplash *> "$J\$nom.log"
    "$nom : code $LASTEXITCODE"
}
# 1. matériaux + réimport sur place promenade / station d'El Hank
Cmdlet 'C:/dev/game/tools/promenade_hassan2/unreal.py' '1_promenade_elhank'
# 2. garde-corps (importeur des clôtures)
$env:CASA_SEULS = 'SM_GardeCorps_Corniche'; Cmdlet 'C:/dev/game/tools/clotures_villas/importer_unreal.py' '2_garde_corps'; $env:CASA_SEULS = ''
# 3. repères posés (éditeur complet) : complexe balnéaire, marquage + plateaux, couches de marquage ; ancien complexe supprimé
$env:CASA_IMPORT_URLS = 'assets/complexe_balneaire/batiment.glb,assets/complexe_balneaire/jardin.glb,assets/promenade_hassan2/marquages.glb,assets/promenade_hassan2/plateaux.glb,assets/marquages_arrondis/m_-1_-1.glb,assets/marquages_arrondis/m_-1_0.glb,assets/marquages_arrondis/m_prom_-1_0.glb'
$env:CASA_SUPPRIMER = 'SM_complexe_balneaire_complexe_place'
$p = Start-Process "$UE\UnrealEditor.exe" -ArgumentList @($P, '-ExecCmds="py C:/dev/game/tools/mur_foret/import_unreal.py"', '-unattended', '-nosplash') -PassThru
$p.WaitForExit(); Copy-Item C:\dev\game\tools\mur_foret\import_unreal.txt "$J\3_reperes.txt"; '3_reperes : fini'
$env:CASA_IMPORT_URLS = ''; $env:CASA_SUPPRIMER = ''
# 4. marquage de tile_-1_0 masqué (ajoutée à assets/marquages_arrondis/tuiles.json)
$env:CASA_MARQ = 'assets/marquages_arrondis'; Cmdlet 'C:/dev/game/tools/unreal/marquages_lisses.py' '4_masque_tuiles'; $env:CASA_MARQ = ''
# 5. build + 6. captures
& C:\dev\game\tools\unreal\construire_windows.ps1 *> "$J\5_build.log"; "5_build : code $LASTEXITCODE"
Set-Location C:\dev\game
python tools/villas_reference/capturer.py comparaisons/promenade_20261121 apres
