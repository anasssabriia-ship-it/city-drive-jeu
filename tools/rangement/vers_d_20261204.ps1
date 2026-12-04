# (2026-12-04, Claude) suite de vers_cle_20261204.ps1 : la clé E: est en panne (« Full Repair Needed ») -> archives sur D:
# (disque interne). L'utilisateur : « ok ». robocopy /MOVE vers D:\archives_casa_20261204\<C_><chemin> (rien n'est
# effacé sans copie). Effacés sans copie : Casa\Saved\StagedBuilds (copie du build) et les .bak/.avant du build
# (les originaux restent dans C:\dev\Casa\Donnees ou sont archivés ici).
# Retour : robocopy D:\archives_casa_20261204\<...> <chemin d'origine> /MOVE /E
$Dst = 'D:\archives_casa_20261204'
function Libre { "libre C " + [math]::Round((Get-PSDrive C).Free/1GB,1) + " Go, D " + [math]::Round((Get-PSDrive D).Free/1GB,1) + " Go" }
function Deplacer($s) {
  if (-not (Test-Path $s)) { "absent : $s"; return }
  $d = Join-Path $Dst ($s.Substring(0,1) + '_' + $s.Substring(3))
  if (Test-Path $s -PathType Leaf) {
    robocopy (Split-Path $s) (Split-Path $d) (Split-Path $s -Leaf) /MOV /R:1 /W:1 /NFL /NDL /NJH /NJS /NP | Out-Null
  } else {
    robocopy $s $d /MOVE /E /R:1 /W:1 /NFL /NDL /NJH /NJS /NP /XJ | Out-Null
  }
  "$s : code $LASTEXITCODE ; reste " + ((Get-ChildItem $s -Recurse -File -Force -ErrorAction SilentlyContinue | Measure-Object).Count) + " fichiers"
}
"DEBUT " + (Get-Date) + " ; " + (Libre)
while (Get-Process Casa, UnrealEditor, UnrealEditor-Cmd -ErrorAction SilentlyContinue) { Start-Sleep 30 }

Remove-Item C:\dev\Casa\Saved\StagedBuilds -Recurse -Force -ErrorAction SilentlyContinue
Get-ChildItem C:\dev\Casa-builds\Windows\Casa\Donnees -Recurse -File | Where-Object { $_.Name -match '\.bak|\.avant' } | Remove-Item -Force
"StagedBuilds + .bak du build effacés ; " + (Libre)

# instances.bin : garder les 3 sauvegardes les plus récentes (date dans le nom)
$liste = @(Get-ChildItem C:\dev\Casa\Donnees -File -Filter 'instances.bin.bak-*' | Sort-Object Name -Descending | Select-Object -Skip 3 | ForEach-Object { $_.FullName })
$liste += @('C:\dev\GameAnimationSample', 'C:\dev\mygame', 'C:\dev\game\render-backups',
  'C:\dev\Casa\Saved\Logs', 'C:\dev\Casa\Saved\Crashes', 'C:\dev\Casa\Saved\Screenshots', 'C:\dev\Casa\Saved\MaterialStats',
  'C:\dev\Casa\Saved\ShaderDebugInfo', 'C:\dev\Casa\Saved\Validation')
$liste += @(Get-ChildItem C:\dev\Casa\Saved -File -Filter *.tmp | ForEach-Object { $_.FullName })
$cites = (Get-Content C:\dev\game\tools\zone24\zones.json -Raw)
foreach ($c in Get-ChildItem C:\dev\game\comparaisons -Directory) {
  $recent = Get-ChildItem $c.FullName -Recurse -File -ErrorAction SilentlyContinue | Where-Object { $_.LastWriteTime -ge [datetime]'2026-11-25' } | Select-Object -First 1
  if (-not $recent -and -not $cites.Contains($c.Name)) { $liste += $c.FullName }
}
"$($liste.Count) éléments à déplacer"
foreach ($s in $liste) { Deplacer $s }
"FINI " + (Get-Date) + " ; " + (Libre)
