# Serie de captures de la fenetre du jeu (PrintWindow : meme si la fenetre est couverte).
# Entre deux captures : touche W enfoncee (code de touche) + mouvement de souris pour tourner
# la camera, ce qui balaie plusieurs points de vue du domaine visuel.
param(
    [int]$Images = 16,
    [int]$PasMs = 3000,
    [int]$AttenteDepart = 0,
    [string]$Dossier = 'C:\dev\game\resultats_opencode\domaine_actuel',
    [string]$Processus = 'Casa'
)
Add-Type -AssemblyName System.Drawing
Add-Type @"
using System;
using System.Runtime.InteropServices;
public class Entree {
  [DllImport("user32.dll")] public static extern void keybd_event(byte k, byte s, uint f, UIntPtr e);
  [DllImport("user32.dll")] public static extern uint MapVirtualKey(uint k, uint t);
  [DllImport("user32.dll")] public static extern void mouse_event(uint f, int dx, int dy, uint d, UIntPtr e);
  [DllImport("user32.dll")] public static extern bool SetForegroundWindow(IntPtr h);
  [DllImport("user32.dll")] public static extern bool ShowWindow(IntPtr h, int n);
  [DllImport("user32.dll")] public static extern bool PrintWindow(IntPtr h, IntPtr hdc, uint flags);
  [DllImport("user32.dll")] public static extern bool GetWindowRect(IntPtr h, out R r);
  [StructLayout(LayoutKind.Sequential)] public struct R { public int l, t, r, b; }
}
"@
New-Item -ItemType Directory -Force -Path $Dossier | Out-Null
$VK_W = 0x57; $VK_A = 0x41; $VK_D = 0x44; $VK_S = 0x53; $SC = 0x0008; $UP = 0x0002; $MOVE = 0x0001
$zero = [UIntPtr]::Zero
$scanW = [Entree]::MapVirtualKey($VK_W, 0)
$scanA = [Entree]::MapVirtualKey($VK_A, 0)
$scanD = [Entree]::MapVirtualKey($VK_D, 0)
$scanS = [Entree]::MapVirtualKey($VK_S, 0)
if ($AttenteDepart -gt 0) { Start-Sleep -Seconds $AttenteDepart }

for ($i = 0; $i -lt $Images; $i++) {
    $p = Get-Process $Processus -ErrorAction SilentlyContinue | Where-Object { $_.MainWindowHandle -ne 0 } | Select-Object -First 1
    if (-not $p) { Write-Host "pas de fenetre $Processus"; break }
    $h = $p.MainWindowHandle
    [Entree]::ShowWindow($h, 9) | Out-Null
    [Entree]::SetForegroundWindow($h) | Out-Null
    Start-Sleep -Milliseconds 400
    $rect = New-Object Entree+R
    [Entree]::GetWindowRect($h, [ref]$rect) | Out-Null
    $w = $rect.r - $rect.l; $ht = $rect.b - $rect.t
    if ($w -lt 64 -or $ht -lt 64) { Start-Sleep -Seconds 3; continue }

    # avance + leger pas de cote + rotation de camera ; la capture se fait PENDANT le
    # mouvement pour que le flou de mouvement du jeu soit visible, comme sur les videos de
    # reference (sinon la mesure de nettete compare du fixe contre du mouvement).
    # On alterne avance / pas de cote / marche arriere pour ne pas rester colle a un mur :
    # une frame bouchee par une geometrie noire fausse la luminance moyenne et le noir p1.
    # Attention : le $ est obligatoire. Sans lui, PowerShell lit « touche_avance = ... » comme un
    # appel de commande (CommandNotFoundException, non bloquant) et la touche reste vide : les
    # captures se faisaient toutes camera a l'arret, en rotation seule, ce qui appauvrit le
    # corpus sans que rien ne le signale.
    $touche_avance = @($VK_W, $VK_W, $VK_W, $VK_S)[$i % 4]
    $scan_avance = @($scanW, $scanW, $scanW, $scanS)[$i % 4]
    $touche_laterale = @(0, $VK_A, $VK_D, 0)[$i % 4]
    $scan_laterale = @(0, $scanA, $scanD, 0)[$i % 4]
    [Entree]::keybd_event($touche_avance, $scan_avance, $SC, $zero)
    if ($touche_laterale -ne 0) {
        [Entree]::keybd_event($touche_laterale, $scan_laterale, $SC, $zero)
    }
    $pas = [int]($PasMs / 14)
    for ($j = 0; $j -lt 14; $j++) {
        [Entree]::mouse_event($MOVE, $(if ($i % 4 -eq 3) { -14 } else { 14 }), 0, 0, $zero)
        Start-Sleep -Milliseconds $pas
    }

    $bmp = New-Object System.Drawing.Bitmap $w, $ht, ([System.Drawing.Imaging.PixelFormat]::Format32bppArgb)
    $g = [System.Drawing.Graphics]::FromImage($bmp)
    $hdc = $g.GetHdc()
    [Entree]::PrintWindow($h, $hdc, 2) | Out-Null
    $g.ReleaseHdc($hdc)
    $g.Dispose()
    $out = Join-Path $Dossier ("serie_{0:d2}.png" -f $i)
    $bmp.Save($out, [System.Drawing.Imaging.ImageFormat]::Png)
    $bmp.Dispose()
    [Entree]::keybd_event($touche_avance, $scan_avance, ($SC -bor $UP), $zero)
    if ($touche_laterale -ne 0) {
        [Entree]::keybd_event($touche_laterale, $scan_laterale, ($SC -bor $UP), $zero)
    }
    Write-Host ("capture {0} ({1}x{2}) touche=0x{3:X} laterale=0x{4:X}" -f $out, $w, $ht, $touche_avance, $touche_laterale)
}
