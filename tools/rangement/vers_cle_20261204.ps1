# (2026-12-04, Claude) l'utilisateur : « je veux que tu supprimes tout ce qu'on n'utilise pas, mets la backup sur la clé usb ».
# Cause : C: plein (11 Go libres) -> le fichier d'échange ne peut plus grandir -> Unreal et la session Claude tués par
# manque de mémoire. Même méthode que vers_cle_20261130.ps1 : robocopy /MOVE vers E:\archives_casa_20261204\<C_><chemin>
# (rien n'est effacé sans copie sur la clé). Sauf :
#   - Casa\Saved\StagedBuilds : copie intermédiaire du build (identique à C:\dev\Casa-builds), refaite à chaque build -> effacée.
#   - caches regénérables (pip, Temp de plus de 2 jours) -> effacés.
#   - .git\lfs\objects : copié en entier sur la clé, puis `git lfs prune --verify-remote` (tout est aussi sur GitHub).
# Retour : robocopy E:\archives_casa_20261204\<...> <chemin d'origine> /MOVE /E
$Dst = 'E:\archives_casa_20261204'
function Libre { "libre C " + [math]::Round((Get-PSDrive C).Free/1GB,1) + " Go" }
function Deplacer($s) {
  if (-not (Test-Path $s)) { "absent : $s"; return }
  $d = Join-Path $Dst ($s.Substring(0,1) + '_' + $s.Substring(3))
  if (Test-Path $s -PathType Leaf) {
    robocopy (Split-Path $s) (Split-Path $d) (Split-Path $s -Leaf) /MOV /R:1 /W:1 /NFL /NDL /NJH /NJS /NP | Out-Null
  } else {
    robocopy $s $d /MOVE /E /R:1 /W:1 /NFL /NDL /NJH /NJS /NP /XJ | Out-Null
  }
  "$s -> $d : code $LASTEXITCODE ; reste " + ((Get-ChildItem $s -Recurse -File -Force -ErrorAction SilentlyContinue | Measure-Object).Count) + " fichiers ; " + (Libre)
}
"DEBUT " + (Get-Date) + " ; " + (Libre)
while (Get-Process Casa, UnrealEditor, UnrealEditor-Cmd -ErrorAction SilentlyContinue) { Start-Sleep 30 }

# 1. Effacés (copies / caches)
Remove-Item C:\dev\Casa\Saved\StagedBuilds -Recurse -Force -ErrorAction SilentlyContinue
"StagedBuilds effacé ; " + (Libre)
python -m pip cache purge
$lim = (Get-Date).AddDays(-2)
Get-ChildItem $env:LOCALAPPDATA\Temp -Force -ErrorAction SilentlyContinue | Where-Object { $_.Name -ne 'claude' -and $_.LastWriteTime -lt $lim } | Remove-Item -Recurse -Force -ErrorAction SilentlyContinue
"pip + Temp ; " + (Libre)

# 2. Déplacés sur la clé
$liste = @('C:\dev\GameAnimationSample', 'C:\dev\mygame', 'C:\dev\game\render-backups',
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

# 3. LFS : copie complète sur la clé, puis on ne garde en local que le récent (le reste est sur GitHub et sur la clé)
robocopy C:\dev\game\.git\lfs\objects "$Dst\C_dev\game\.git_lfs_objects" /E /R:1 /W:1 /NFL /NDL /NJH /NJS /NP | Out-Null
"LFS copié sur la clé : code $LASTEXITCODE ; " + (Libre)
if ($LASTEXITCODE -lt 8) { Set-Location C:\dev\game; git lfs prune --verify-remote 2>&1 | Select-Object -Last 5 }
"FINI " + (Get-Date) + " ; " + (Libre)
