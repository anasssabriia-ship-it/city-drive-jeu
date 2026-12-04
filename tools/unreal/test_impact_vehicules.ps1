# Test d'impact visual : dans le PAQUET, on prend le vehicule de livraison (touche T) puis on
# capture la carrosserie de pres. Un materiau reste en defaut = gris plat sans reflets.
param([string]$Dossier = 'C:\dev\game\resultats_opencode\domaine_testveh', [int]$Rebond = 0)
Add-Type -AssemblyName System.Drawing
Add-Type @"
using System;
using System.Runtime.InteropServices;
public class Touche {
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
$SC = 0x0008; $UP = 0x0002; $zero = [UIntPtr]::Zero
$p = Get-Process Casa -ErrorAction SilentlyContinue | Where-Object { $_.MainWindowHandle -ne 0 } | Select-Object -First 1
if (-not $p) { Write-Host 'pas de fenetre Casa'; exit 2 }
[void][Touche]::ShowWindow($p.MainWindowHandle, 9)
[void][Touche]::SetForegroundWindow($p.MainWindowHandle)
Start-Sleep -Milliseconds 600
# T = demarrer la livraison, puis un peu d'avance pour voir la carrosserie
$t = [Touche]::MapVirtualKey(0x54, 0)
[Touche]::keybd_event(0x54, $t, $SC, $zero); Start-Sleep -Milliseconds 120
[Touche]::keybd_event(0x54, $t, ($SC -bor $UP), $zero)
Start-Sleep -Seconds 6
$w = [Touche]::MapVirtualKey(0x57, 0)
[Touche]::keybd_event(0x57, $w, $SC, $zero); Start-Sleep -Milliseconds 2500
[Touche]::keybd_event(0x57, $w, ($SC -bor $UP), $zero)
Start-Sleep -Milliseconds 800
$rect = New-Object Touche+R
[void][Touche]::GetWindowRect($p.MainWindowHandle, [ref]$rect)
$wpx = $rect.r - $rect.l; $hpx = $rect.b - $rect.t
$bmp = New-Object System.Drawing.Bitmap $wpx, $hpx, ([System.Drawing.Imaging.PixelFormat]::Format32bppArgb)
$g = [System.Drawing.Graphics]::FromImage($bmp)
$hdc = $g.GetHdc()
[void][Touche]::PrintWindow($p.MainWindowHandle, $hdc, 2)
$g.ReleaseHdc($hdc); $g.Dispose()
$out = Join-Path $Dossier 'vehicule_paquet.png'
$bmp.Save($out, [System.Drawing.Imaging.ImageFormat]::Png); $bmp.Dispose()
Write-Host "capture $out ($wpx x $hpx)"
