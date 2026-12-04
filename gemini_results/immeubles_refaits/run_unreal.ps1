$ErrorActionPreference = 'Stop'
Set-Location C:\dev\game
if (Get-Process Casa, UnrealEditor, UnrealEditor-Cmd -ErrorAction SilentlyContinue) {
    throw "UnrealEditor ou Casa tourne deja : attendre ou fermer avant."
}
$UE = 'C:\Program Files\Epic Games\UE_5.8\Engine\Binaries\Win64'
$PROJ = 'C:\dev\Casa\Casa.uproject'
$DIR = 'C:\dev\game\gemini_results\immeubles_refaits'
Write-Output ("DEBUT " + (Get-Date))

# 1. Reimport cible dans Unreal (18 StaticMeshes + 49 instances World Partition)
if (Test-Path "$DIR\import_unreal_v5.txt") { Remove-Item "$DIR\import_unreal_v5.txt" -Force }
$p = Start-Process "$UE\UnrealEditor.exe" -WindowStyle Hidden -ArgumentList $PROJ, '-ExecCmds="py C:/dev/game/gemini_results/immeubles_refaits/unreal_remplacer_immeubles.py"', '-unattended', '-nosplash', '-nullrhi', "-log=gemini_immeubles_v5.log" -PassThru
$p.WaitForExit()
Write-Output ("ImportUnreal exit=" + $p.ExitCode)
$logTxt = Get-Content "$DIR\import_unreal_v5.txt" -Raw -ErrorAction SilentlyContinue
Write-Output $logTxt
if ($p.ExitCode -ne 0 -or ($logTxt -notmatch 'SAUVE_OK')) {
    throw "Import/pose Unreal incomplet ! Voir import_unreal_v5.txt et gemini_immeubles_v5.log"
}

# 2. Build Windows (Casa.exe)
& C:\dev\game\tools\unreal\construire_windows.ps1 *> "$DIR\construire_v5.log"
Write-Output ("Build exit=" + $LASTEXITCODE)
Get-Content "$DIR\construire_v5.log" -Tail 8
if ($LASTEXITCODE -ne 0) {
    throw "Build Windows echoue !"
}

# 3. Captures de verification en jeu (6 vues sur Bourgogne 4)
python tools/villas_reference/capturer.py gemini_results/immeubles_refaits captures_jeu
python "$DIR\stitch_captures_jeu.py"
Write-Output ("FINI " + (Get-Date))
