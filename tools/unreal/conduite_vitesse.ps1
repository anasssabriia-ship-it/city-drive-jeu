# Essai de stabilite de camera a grande vitesse : monte dans la voiture (F), accelere
# au plancher (W) pendant Some secondes, sans toucher au volant.
param([int]$Secondes = 22)
Add-Type @"
using System;
using System.Runtime.InteropServices;
public class Vit {
  [DllImport("user32.dll")] public static extern void keybd_event(byte k, byte s, uint f, UIntPtr e);
  [DllImport("user32.dll")] public static extern uint MapVirtualKey(uint k, uint t);
  [DllImport("user32.dll")] public static extern bool SetForegroundWindow(IntPtr h);
  [DllImport("user32.dll")] public static extern bool ShowWindow(IntPtr h, int n);
}
"@
$p = Get-Process Casa -ErrorAction SilentlyContinue | Where-Object { $_.MainWindowHandle -ne 0 } | Select-Object -First 1
if (-not $p) { Write-Host 'pas de fenetre Casa'; exit 1 }
[Vit]::ShowWindow($p.MainWindowHandle, 9) | Out-Null
[Vit]::SetForegroundWindow($p.MainWindowHandle) | Out-Null
Start-Sleep -Milliseconds 900
$zero = [UIntPtr]::Zero; $UP = 0x0002; $SC = 0x0008
foreach ($k in @(0x46)) { # F : entrer dans la voiture
  $s = [Vit]::MapVirtualKey($k, 0)
  [Vit]::keybd_event($k, $s, $SC, $zero)
  Start-Sleep -Milliseconds 160
  [Vit]::keybd_event($k, $s, ($SC -bor $UP), $zero)
}
Start-Sleep -Seconds 6
$sw = [Vit]::MapVirtualKey(0x57, 0)
[Vit]::keybd_event(0x57, $sw, $SC, $zero)
Start-Sleep -Seconds $Secondes
[Vit]::keybd_event(0x57, $sw, ($SC -bor $UP), $zero)
Write-Host 'acceleration terminee'
