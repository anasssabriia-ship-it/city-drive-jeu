# (2026-11-30, Claude) l'utilisateur : « j'ai mis une clé USB de 2 To, déplace tout ce dont on n'a pas besoin sur la clé
# pour libérer l'espace ». Déplacement (robocopy /MOVE, rien n'est effacé sans copie) vers E:\archives_casa_20261130\ en
# gardant le chemin d'origine (C_ ou D_ + chemin). Seulement des archives / sauvegardes / journaux qu'aucun outil n'utilise.
# Retour : robocopy E:\archives_casa_20261130\<...> <chemin d'origine> /MOVE /E
$Dst = 'E:\archives_casa_20261130'
$liste = @(
  'D:\archives_casa_supprimes_20261120', 'D:\archives_codex_20261121', 'D:\archives_codex_jeu_windows',
  'D:\Casa-backups', 'D:\Casa_optim_20261121\anciens_archives', 'D:\telechargements_sons',
  'C:\dev\GameAnimationSample', 'C:\dev\game\render-backups', 'C:\dev\game\old', 'C:\dev\game\resultats_opencode',
  'C:\dev\game\resultas_opencode', 'C:\dev\game\backup_lod_20261120', 'C:\dev\Casa\Saved\Logs', 'C:\dev\Casa\Saved\Screenshots',
  'C:\dev\Casa\Saved\MaterialStats', 'C:\dev\Casa\Saved\ShaderDebugInfo', 'C:\dev\Casa\Saved\Crashes'
)
"DEBUT " + (Get-Date) + " ; libre C " + [math]::Round((Get-PSDrive C).Free/1GB,1) + " Go, D " + [math]::Round((Get-PSDrive D).Free/1GB,1) + " Go"
foreach ($s in $liste) {
  if (-not (Test-Path $s)) { "absent : $s"; continue }
  $d = Join-Path $Dst ($s.Substring(0,1) + '_' + $s.Substring(3))
  robocopy $s $d /MOVE /E /R:1 /W:1 /NFL /NDL /NJH /NP /XJ | Select-Object -Last 6
  "$s -> $d : code $LASTEXITCODE ; reste " + ((Get-ChildItem $s -Recurse -File -ErrorAction SilentlyContinue | Measure-Object).Count) + " fichiers à la source"
}
"FINI " + (Get-Date) + " ; libre C " + [math]::Round((Get-PSDrive C).Free/1GB,1) + " Go, D " + [math]::Round((Get-PSDrive D).Free/1GB,1) + " Go"
