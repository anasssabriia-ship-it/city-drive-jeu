# Capture fixe : une seule image de la fenetre du jeu, sans aucun appui clavier/souris.
# Deux lancements successifs depuis le meme point de depart donnent exactement le meme
# cadrage, ce qui permet de comparer pixel a pixel un rendu SANS LUT et un rendu AVEC LUT.
param(
    [string]$Sortie = 'C:\dev\game\resultats_opencode\capture_statique.png',
    [string]$Processus = 'Casa',
    [int]$Reessais = 12
)
Add-Type -AssemblyName System.Drawing
Add-Type @"
using System;
using System.Runtime.InteropServices;
public class Capt {
  [DllImport("user32.dll")] public static extern bool PrintWindow(IntPtr h, IntPtr hdc, uint flags);
  [DllImport("user32.dll")] public static extern bool GetWindowRect(IntPtr h, out R r);
  [StructLayout(LayoutKind.Sequential)] public struct R { public int l, t, r, b; }
}
"@
for ($k = 0; $k -lt $Reessais; $k++) {
    $p = Get-Process $Processus -ErrorAction SilentlyContinue | Where-Object { $_.MainWindowHandle -ne 0 } | Select-Object -First 1
    if ($p) {
        $rect = New-Object Capt+R
        [Capt]::GetWindowRect($p.MainWindowHandle, [ref]$rect) | Out-Null
        $w = $rect.r - $rect.l; $h = $rect.b - $rect.t
        if ($w -ge 640 -and $h -ge 400) {
            $bmp = New-Object System.Drawing.Bitmap $w, $h, ([System.Drawing.Imaging.PixelFormat]::Format32bppArgb)
            $g = [System.Drawing.Graphics]::FromImage($bmp)
            $hdc = $g.GetHdc()
            [Capt]::PrintWindow($p.MainWindowHandle, $hdc, 2) | Out-Null
            $g.ReleaseHdc($hdc); $g.Dispose()
            New-Item -ItemType Directory -Force -Path (Split-Path $Sortie) | Out-Null
            $bmp.Save($Sortie, [System.Drawing.Imaging.ImageFormat]::Png)
            $bmp.Dispose()
            Write-Host "statique $Sortie ($w x $h)"
            exit 0
        }
    }
    Start-Sleep -Seconds 5
}
Write-Host 'aucune fenetre exploitable'
exit 2
