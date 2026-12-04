$ErrorActionPreference = 'Stop'
Set-Location C:\dev\game
if (Get-Process Casa, UnrealEditor, UnrealEditor-Cmd -ErrorAction SilentlyContinue) {
    throw "UnrealEditor ou Casa tourne deja : attendre ou fermer avant."
}
$UE = 'C:\Program Files\Epic Games\UE_5.8\Engine\Binaries\Win64'
$PROJ = 'C:\dev\Casa\Casa.uproject'
$DIR = 'C:\dev\game\gemini_results\amelioration_complete'
Write-Output ("DEBUT " + (Get-Date))

# 1. Optimisation des assets dans Unreal (Palmiers Masked + 4 LODs, Nanite haies, PhysicalMaterials, M_Skidmark_Decal)
if (Test-Path "$DIR\optimiser_assets.txt") { Remove-Item "$DIR\optimiser_assets.txt" -Force }
$p = Start-Process "$UE\UnrealEditor.exe" -WindowStyle Hidden -ArgumentList $PROJ, '-ExecCmds="py C:/dev/game/gemini_results/amelioration_complete/optimiser_assets_unreal.py"', '-unattended', '-nosplash', '-nullrhi', "-log=gemini_opt_assets.log" -PassThru
$p.WaitForExit()
Write-Output ("OptimiserAssets exit=" + $p.ExitCode)
$optTxt = Get-Content "$DIR\optimiser_assets.txt" -Raw -ErrorAction SilentlyContinue
Write-Output $optTxt
if ($p.ExitCode -ne 0 -or ($optTxt -notmatch 'OPTIMISER_ASSETS_OK')) {
    throw "OptimiserAssets a echoue ! Voir optimiser_assets.txt"
}

# 2. Compilation C++ + Cook + Packaging Windows (Casa.exe)
& C:\dev\game\tools\unreal\construire_windows.ps1 *> "$DIR\construire_complete.log"
Write-Output ("Build exit=" + $LASTEXITCODE)
Get-Content "$DIR\construire_complete.log" -Tail 15
if ($LASTEXITCODE -ne 0) {
    throw "Build Windows echoue ! Voir construire_complete.log"
}

# 3. Captures en jeu (6 vues Golden Hour + SkyAtmosphere)
python tools/villas_reference/capturer.py gemini_results/amelioration_complete captures_jeu
python "$DIR\stitch_verif.py"
Write-Output ("FINI " + (Get-Date))
