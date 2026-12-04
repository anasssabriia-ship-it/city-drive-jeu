# (2026-12-02) version portable avec la mesure (nuit inchangée) puis mesures « avant »
Set-Location C:\dev\game
while (Get-Process Casa, UnrealEditor, UnrealEditor-Cmd -ErrorAction SilentlyContinue) { Start-Sleep -Seconds 20 }
"DEBUT " + (Get-Date)
& C:\dev\game\tools\unreal\construire_windows.ps1 -EditeurCompile *> C:\dev\game\tools\nuit\construire_lag1.log
"construire : code $LASTEXITCODE"
& powershell -ExecutionPolicy Bypass -File C:\dev\game\tools\nuit\mesures.ps1 -Nom avant
"FINI " + (Get-Date)
