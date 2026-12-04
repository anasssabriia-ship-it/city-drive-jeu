# (2026-11-27 soir) carte : seulement les quartiers modifiés ces derniers jours (calque HD), serveur de la carte relancé.
# (pas de capturer.refresh de Codex : il refait toute la carte générale)
Set-Location C:\dev\game
"DEBUT " + (Get-Date)
python tools/carte_hd/maj_quartiers.py
$C = 'C:\dev\game\resultats_codex\carte_interactive_casa'
Start-Process pythonw.exe -ArgumentList "$C\serveur.py" -WorkingDirectory $C
"FINI " + (Get-Date)
