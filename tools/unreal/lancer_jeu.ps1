# Lance le jeu Casa (Unreal, hors éditeur) avec des réglages que la carte graphique tient :
# les ombres virtuelles Nanite font planter la carte (DXGI_ERROR_DEVICE_HUNG) -> ombres classiques, qualité moyenne.
param(
    [switch]$Editeur, [switch]$Portable, [string[]]$Options = @(), [string[]]$Cvars = @()
)
$ErrorActionPreference = 'Stop'
# Les cvars supplementaires sont fusionnes dans le meme -dpcvars : Unreal ne retient qu'une
# occurrence de ce parametre, deux arguments separes s'annuleraient.
$dpc = @('r.Shadow.Virtual.Enable=0', 'sg.ShadowQuality=2', 'sg.GlobalIlluminationQuality=1',
         'sg.ReflectionQuality=2', 'r.DistanceFieldShadowing=0',
         # mode P : sans stencil, le masque M_Casa_Ombres_P vaut 0 partout (releve absent)
         'r.CustomDepth=3') + $Cvars
$Argument = @('-windowed', '-ResX=1600', '-ResY=900', ('-dpcvars=' + ($dpc -join ',')))
if (!($Options -match '^-CasaVoiture=')) { $Argument += '-CasaVoiture=bmw_m5_f90' }
# Trace du lancement : sans elle, on ne peut pas savoir apres coup si un cvar a vraiment ete
# transmis (le journal du jeu ne liste que ce qui arrive). Le 18/11, un balayage de cvars a
# produit six resultats identiques a 0,1 pres : la ligne de commande du jour montrait que
# les cvars n'avaient jamais ete transmis, et rien ne le signalait.
$trace = Join-Path $PSScriptRoot 'dernier_lancement.txt'

# (2026-11-21) les zones de heurt des voitures ont leur propre canal de collision « Heurt » (DefaultEngine.ini) :
# plus de profil Pawn modifié à réinjecter dans l'Engine.ini utilisateur.
function Lancer-Editeur {
    # Ne pas fermer un editeur qui peut contenir du travail non sauvegarde.
    if (Get-Process UnrealEditor -ErrorAction SilentlyContinue) { throw 'Unreal est déjà ouvert. Fermer normalement la session avant de relancer le jeu.' }
    Start-Process 'C:\Program Files\Epic Games\UE_5.8\Engine\Binaries\Win64\UnrealEditor.exe' -ArgumentList (@('C:\dev\Casa\Casa.uproject', '-game', '-windowed', '-ResX=1600', '-ResY=900', '-abslog=C:\dev\Casa\Saved\Logs\Jeu.log', ('-dpcvars=' + ($dpc -join ','))) + $Options)
}

$PortableExe = 'C:\dev\Casa-builds\Windows\Casa.exe'
if (!$Editeur -and (Test-Path $PortableExe)) {
    (($Argument + $Options) -join ' ') | Set-Content -Path $trace -Encoding utf8
    Write-Host ('[lancer] ' + (($Argument + $Options) -join ' '))
    Start-Process -FilePath $PortableExe -ArgumentList ($Argument + $Options) | Out-Null
    Start-Sleep -Seconds 6
    # (2026-11-19) Controle d'application Windows (VerifiedAndReputableDesktop) : des qu'un
    # build recompile change de hash, l'executable non signe est bloque (CreateProcess 0x11c7 =
    # 4551) et le lanceur affiche une boite "Erreur" sans jamais ecrire de journal. Repli
    # automatique sur UnrealEditor.exe -game, qui est signe et charge les DLL du projet.
    $Bloque = @(Get-Process Casa -ErrorAction SilentlyContinue | Where-Object { $_.MainWindowTitle -eq 'Erreur' })
    $Jeu = @(Get-Process Casa -ErrorAction SilentlyContinue | Where-Object { $_.MainWindowTitle -like 'Casa*' })
    if ($Bloque.Count -gt 0 -or $Jeu.Count -eq 0) {
        foreach ($P in $Bloque) { $P.CloseMainWindow() | Out-Null }
        Write-Host "[lancer] build portable bloque par le controle d'application (0x11c7) -> repli sur UnrealEditor -game"
        (($Argument + $Options) -join ' ') | Set-Content -Path $trace -Encoding utf8
        Lancer-Editeur
        return
    }
    Write-Host '[lancer] build portable demarre'
    return
}
(($Argument + $Options) -join ' ') | Set-Content -Path $trace -Encoding utf8
Write-Host ('[lancer] ' + (($Argument + $Options) -join ' '))
if ($Portable -and (Test-Path $PortableExe)) {
    Start-Process -FilePath $PortableExe -ArgumentList ($Argument + $Options) | Out-Null
    return
}
Lancer-Editeur
