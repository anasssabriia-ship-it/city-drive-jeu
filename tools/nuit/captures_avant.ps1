# Étape nuit (2026-12-01) : captures « avant » avec la version portable actuelle (pluie par la touche R)
Set-Location C:\dev\game
$env:PYTHONUTF8 = '1'
"DEBUT " + (Get-Date)
python -X utf8 tools\nuit\capturer.py avant bugs 12.5,16,19,21.5,23,21.5p toucheR
python -X utf8 tools\nuit\capturer.py avant rues 16,21.5,23,21.5p toucheR
"FINI " + (Get-Date)
