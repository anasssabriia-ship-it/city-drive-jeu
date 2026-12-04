# Étape nuit (2026-12-01) : compile la cible éditeur (pour la boucle d'essai -game et les commandlets)
$UE = 'C:\Program Files\Epic Games\UE_5.8'
& "$UE\Engine\Build\BatchFiles\Build.bat" CasaEditor Win64 Development "-Project=C:\dev\Casa\Casa.uproject" -WaitMutex -NoHotReloadFromIDE
"code $LASTEXITCODE"
