# Capture la fenetre du jeu par PrintWindow (ne vole pas le focus, marche meme si la
# fenetre est couverte par une autre application).
param(
    [string]$Sortie = 'C:\dev\game\resultats_opencode\domaine_actuel\capture.png',
    [string]$Processus = 'Casa',
    [int]$AttenteMs = 1500
)
Add-Type -AssemblyName System.Drawing
Add-Type @"
using System;
using System.Runtime.InteropServices;
public class Prise {
  [DllImport("user32.dll")] public static extern bool PrintWindow(IntPtr h, IntPtr hdc, uint flags);
  [DllImport("user32.dll")] public static extern bool GetWindowRect(IntPtr h, out R r);
  [StructLayout(LayoutKind.Sequential)] public struct R { public int l, t, r, b; }
}
"@
$p = Get-Process $Processus -ErrorAction SilentlyContinue | Where-Object { $_.MainWindowHandle -ne 0 } | Select-Object -First 1
if (-not $p) { Write-Host "pas de fenetre $Processus"; exit 2 }
Start-Sleep -Milliseconds $AttenteMs
$rect = New-Object Prise+R
[Prise]::GetWindowRect($p.MainWindowHandle, [ref]$rect) | Out-Null
$w = $rect.r - $rect.l; $h = $rect.b - $rect.t
if ($w -lt 64 -or $h -lt 64) { Write-Host "fenetre trop petite ($w x $h)"; exit 3 }
$bmp = New-Object System.Drawing.Bitmap $w, $h, ([System.Drawing.Imaging.PixelFormat]::Format32bppArgb)
$g = [System.Drawing.Graphics]::FromImage($bmp)
$hdc = $g.GetHdc()
[Prise]::PrintWindow($p.MainWindowHandle, $hdc, 2) | Out-Null
$g.ReleaseHdc($hdc); $g.Dispose()
New-Item -ItemType Directory -Force -Path (Split-Path $Sortie) | Out-Null
$bmp.Save($Sortie, [System.Drawing.Imaging.ImageFormat]::Png)
$bmp.Dispose()
Write-Host "capture $Sortie ($w x $h)"
