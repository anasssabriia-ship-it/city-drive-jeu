# Verifie la liaison du parametre -Cvars de lancer_jeu.ps1 sans lancer le jeu :
# on rejoue exactement la construction de la ligne de commande et on l'affiche.
param([switch]$Editeur, [string[]]$Options = @(), [string[]]$Cvars = @())
$dpc = @('r.Shadow.Virtual.Enable=0', 'sg.ShadowQuality=2') + $Cvars
Write-Host ('Cvars recus : ' + $Cvars.Count + ' -> [' + ($Cvars -join '|') + ']')
Write-Host ('dpcvars      : ' + ('-dpcvars=' + ($dpc -join ',')))
