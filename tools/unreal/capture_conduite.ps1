# Capture en conduisant : monte dans la voiture (F), roule tout droit (W) et prend une
# image par seconde. Sert a verifier que la camera de poursuite ne se retracte pas d'un
# coup quand la sonde effleure un détail de la ville (bordure de piste cyclable, poteau...).
param(
    [int]$Secondes = 14,
    [string]$Dossier = 'C:\dev\game\resultats_opencode\camera_conduite'
)
Add-Type -AssemblyName System.Drawing
Add-Type @"
using System;
using System.Runtime.InteropServices;
public class Conduite {
  [DllImport("user32.dll")] public static extern void keybd_event(byte k, byte s, uint f, UIntPtr e);
  [DllImport("user32.dll")] public static extern uint MapVirtualKey(uint k, uint t);
  [DllImport("user32.dll")] public static extern bool SetForegroundWindow(IntPtr h);
  [DllImport("user32.dll")] public static extern bool ShowWindow(IntPtr h, int n);
  [DllImport("user32.dll")] public static extern bool PrintWindow(IntPtr h, IntPtr hdc, uint flags);
  [DllImport("user32.dll")] public static extern bool GetWindowRect(IntPtr h, out R r);
  [StructLayout(LayoutKind.Sequential)] public struct R { public int l, t, r, b; }
}
"@
New-Item -ItemType Directory -Force -Path $Dossier | Out-Null
$p = Get-Process Casa -ErrorAction SilentlyContinue | Where-Object { $_.MainWindowHandle -ne 0 } | Select-Object -First 1
if (-not $p) { Write-Host "pas de fenetre Casa"; exit 1 }
$h = $p.MainWindowHandle
[Conduite]::ShowWindow($h, 9) | Out-Null
[Conduite]::SetForegroundWindow($h) | Out-Null
Start-Sleep -Milliseconds 800
$zero = [UIntPtr]::Zero; $UP = 0x0002; $SC = 0x0008
$scanF = [Conduite]::MapVirtualKey(0x46, 0)
$scanW = [Conduite]::MapVirtualKey(0x57, 0)
# monter dans la voiture et attendre la fin de l'animation d'entree
[Conduite]::keybd_event(0x46, $scanF, $SC, $zero)
Start-Sleep -Milliseconds 180
[Conduite]::keybd_event(0x46, $scanF, ($SC -bor $UP), $zero)
Start-Sleep -Seconds 5
[Conduite]::keybd_event(0x57, $scanW, $SC, $zero)
for ($i = 0; $i -lt $Secondes; $i++) {
    Start-Sleep -Seconds 1
    $rect = New-Object Conduite+R
    [Conduite]::GetWindowRect($h, [ref]$rect) | Out-Null
    $w = $rect.r - $rect.l; $ht = $rect.b - $rect.t
    if ($w -lt 64 -or $ht -lt 64) { continue }
    $bmp = New-Object System.Drawing.Bitmap $w, $ht, ([System.Drawing.Imaging.PixelFormat]::Format32bppArgb)
    $g = [System.Drawing.Graphics]::FromImage($bmp)
    $hdc = $g.GetHdc()
    [Conduite]::PrintWindow($h, $hdc, 2) | Out-Null
    $g.ReleaseHdc($hdc); $g.Dispose()
    $bmp.Save((Join-Path $Dossier ("conduite_{0:d2}.png" -f $i)), [System.Drawing.Imaging.ImageFormat]::Png)
    $bmp.Dispose()
}
[Conduite]::keybd_event(0x57, $scanW, ($SC -bor $UP), $zero)
Write-Host ("captures : " + $Dossier)
