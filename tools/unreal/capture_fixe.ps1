# Captures sans aucune entree clavier/souris : utile quand le jeu conduit tout seul
# (-CasaTest -CasaTestCamJeu) et qu'on veut observer la stabilite de la camera.
param(
    [int]$Images = 40,
    [int]$PasMs = 500,
    [int]$AttenteDepart = 0,
    [string]$Dossier = 'C:\dev\game\resultats_opencode\camera_fixe'
)
Add-Type -AssemblyName System.Drawing
Add-Type @"
using System;
using System.Runtime.InteropServices;
public class Fixe {
  [DllImport("user32.dll")] public static extern bool SetForegroundWindow(IntPtr h);
  [DllImport("user32.dll")] public static extern bool ShowWindow(IntPtr h, int n);
  [DllImport("user32.dll")] public static extern bool PrintWindow(IntPtr h, IntPtr hdc, uint flags);
  [DllImport("user32.dll")] public static extern bool GetWindowRect(IntPtr h, out R r);
  [StructLayout(LayoutKind.Sequential)] public struct R { public int l, t, r, b; }
}
"@
New-Item -ItemType Directory -Force -Path $Dossier | Out-Null
if ($AttenteDepart -gt 0) { Start-Sleep -Seconds $AttenteDepart }
for ($i = 0; $i -lt $Images; $i++) {
    $p = Get-Process Casa -ErrorAction SilentlyContinue | Where-Object { $_.MainWindowHandle -ne 0 } | Select-Object -First 1
    if (-not $p) { Write-Host "pas de fenetre Casa"; break }
    $h = $p.MainWindowHandle
    [Fixe]::ShowWindow($h, 9) | Out-Null
    [Fixe]::SetForegroundWindow($h) | Out-Null
    $rect = New-Object Fixe+R
    [Fixe]::GetWindowRect($h, [ref]$rect) | Out-Null
    $w = $rect.r - $rect.l; $ht = $rect.b - $rect.t
    if ($w -ge 64 -and $ht -ge 64) {
        $bmp = New-Object System.Drawing.Bitmap $w, $ht, ([System.Drawing.Imaging.PixelFormat]::Format32bppArgb)
        $g = [System.Drawing.Graphics]::FromImage($bmp)
        $hdc = $g.GetHdc()
        [Fixe]::PrintWindow($h, $hdc, 2) | Out-Null
        $g.ReleaseHdc($hdc); $g.Dispose()
        $bmp.Save((Join-Path $Dossier ("frame_{0:d2}.png" -f $i)), [System.Drawing.Imaging.ImageFormat]::Png)
        $bmp.Dispose()
    }
    Start-Sleep -Milliseconds $PasMs
}
Write-Host ("captures : " + $Dossier)
